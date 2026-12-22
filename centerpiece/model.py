"""Geocentric Centerpiece V5 PyTorch architecture (centerpiece_v5_2d_planning_pv_q_wdl)."""

from __future__ import annotations

import math
import chess
import torch
import torch.nn as nn
import torch.nn.functional as F

PIECE_TO_TOK = {
    (chess.PAWN, chess.WHITE): 1,
    (chess.KNIGHT, chess.WHITE): 2,
    (chess.BISHOP, chess.WHITE): 3,
    (chess.ROOK, chess.WHITE): 4,
    (chess.QUEEN, chess.WHITE): 5,
    (chess.KING, chess.WHITE): 6,
    (chess.PAWN, chess.BLACK): 7,
    (chess.KNIGHT, chess.BLACK): 8,
    (chess.BISHOP, chess.BLACK): 9,
    (chess.ROOK, chess.BLACK): 10,
    (chess.QUEEN, chess.BLACK): 11,
    (chess.KING, chess.BLACK): 12,
}


def encode_board(board: chess.Board) -> list[int]:
    """Encode a python-chess Board into Centerpiece V5's 70-token 2D representation."""
    toks = [0] * 70
    for sq in range(64):
        piece = board.piece_at(sq)
        if piece is not None:
            r, f = divmod(sq, 8)
            toks[(7 - r) * 8 + f] = PIECE_TO_TOK[(piece.piece_type, piece.color)]
    toks[64] = 13 if board.turn == chess.WHITE else 14
    toks[65] = 16 if board.has_kingside_castling_rights(chess.WHITE) else 15
    toks[66] = 16 if board.has_queenside_castling_rights(chess.WHITE) else 15
    toks[67] = 16 if board.has_kingside_castling_rights(chess.BLACK) else 15
    toks[68] = 16 if board.has_queenside_castling_rights(chess.BLACK) else 15
    toks[69] = (18 + chess.square_file(board.ep_square)) if board.ep_square is not None else 17
    return toks


class RMSNorm(nn.Module):
    def __init__(self, dim: int, eps: float = 1e-6):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(dim))
        self.eps = eps

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + self.eps) * self.weight


class SwiGLU(nn.Module):
    def __init__(self, dim: int, hidden: int = 2048):
        super().__init__()
        self.gate = nn.Linear(dim, hidden, bias=False)
        self.up = nn.Linear(dim, hidden, bias=False)
        self.down = nn.Linear(hidden, dim, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.down(F.silu(self.gate(x)) * self.up(x))


class GQAAttn2D(nn.Module):
    def __init__(self, dim: int = 768, n_head: int = 12, n_kv_head: int = 4):
        super().__init__()
        self.n_head = n_head
        self.n_kv_head = n_kv_head
        self.head_dim = dim // n_head
        self.q_proj = nn.Linear(dim, dim, bias=False)
        self.k_proj = nn.Linear(dim, n_kv_head * self.head_dim, bias=False)
        self.v_proj = nn.Linear(dim, n_kv_head * self.head_dim, bias=False)
        self.proj = nn.Linear(dim, dim, bias=False)
        self.rel_bias = nn.Embedding(226, n_head)

    def forward(self, x: torch.Tensor, rel_idx: torch.Tensor) -> torch.Tensor:
        B, T, C = x.shape
        q = self.q_proj(x).view(B, T, self.n_head, self.head_dim).transpose(1, 2)
        k = self.k_proj(x).view(B, T, self.n_kv_head, self.head_dim).transpose(1, 2)
        v = self.v_proj(x).view(B, T, self.n_kv_head, self.head_dim).transpose(1, 2)
        rep = self.n_head // self.n_kv_head
        k = k.repeat_interleave(rep, dim=1)
        v = v.repeat_interleave(rep, dim=1)
        bias = self.rel_bias(rel_idx).permute(2, 0, 1).unsqueeze(0).to(q.dtype)
        out = F.scaled_dot_product_attention(q, k, v, attn_mask=bias)
        return self.proj(out.transpose(1, 2).contiguous().view(B, T, C))


class TransformerBlock(nn.Module):
    def __init__(self, dim: int = 768, n_head: int = 12, n_kv_head: int = 4):
        super().__init__()
        self.ln_1 = RMSNorm(dim)
        self.attn = GQAAttn2D(dim, n_head, n_kv_head)
        self.ln_2 = RMSNorm(dim)
        self.mlp = SwiGLU(dim, 2048)

    def forward(self, x: torch.Tensor, rel_idx: torch.Tensor) -> torch.Tensor:
        x = x + self.attn(self.ln_1(x), rel_idx)
        return x + self.mlp(self.ln_2(x))


class CenterpieceV5(nn.Module):
    """122M-parameter 2D-planning chess transformer with Policy, 4-ply PV, Q, and WDL heads."""

    def __init__(self, meta: dict):
        super().__init__()
        dim = meta["n_embd"]
        n_head = meta["n_head"]
        n_kv_head = meta["n_kv_head"]
        seq_len = meta["seq_len"]
        n_moves = len(meta["move_vocab"])
        self.plan_steps = meta["plan_steps"]
        self.pv_plies = meta["pv_plan_plies"]

        self.register_buffer("rel_idx", torch.zeros(seq_len, seq_len, dtype=torch.long))
        self.register_buffer("from_idx", torch.zeros(n_moves, dtype=torch.long))
        self.register_buffer("to_idx", torch.zeros(n_moves, dtype=torch.long))

        self.tok_emb = nn.Embedding(meta["board_vocab"], dim)
        self.pos_emb = nn.Embedding(seq_len, dim)
        self.backbone = nn.ModuleList([TransformerBlock(dim, n_head, n_kv_head) for _ in range(meta["n_backbone"])])
        self.plan_step_emb = nn.Embedding(self.plan_steps, dim)
        self.plan_blocks = nn.ModuleList([TransformerBlock(dim, n_head, n_kv_head) for _ in range(meta["n_plan_layers"])])
        self.plan_gate = nn.Linear(dim * 2, dim)
        self.ln_f = RMSNorm(dim)

        self.spatial_proj = nn.Linear(dim, 64, bias=False)
        self.spatial_mlp = nn.Sequential(nn.Linear(64 * seq_len, 1280), nn.SiLU(), RMSNorm(1280))

        self.pv_bias_heads = nn.ModuleList([nn.Linear(1280, n_moves) for _ in range(self.pv_plies)])
        self.pv_src_projs = nn.ModuleList([nn.Linear(dim, 128, bias=False) for _ in range(self.pv_plies)])
        self.pv_dst_projs = nn.ModuleList([nn.Linear(dim, 128, bias=False) for _ in range(self.pv_plies)])

        self.q_bias_head = nn.Linear(1280, n_moves)
        self.q_src_proj = nn.Linear(dim, 128, bias=False)
        self.q_dst_proj = nn.Linear(dim, 128, bias=False)

        self.wdl_head = nn.Sequential(nn.Linear(1280, 512), nn.SiLU(), nn.Linear(512, 3))

    def forward(self, idx: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        B, T = idx.shape
        pos = torch.arange(T, device=idx.device)
        x = self.tok_emb(idx) + self.pos_emb(pos)
        for blk in self.backbone:
            x = blk(x, self.rel_idx)
        h0 = x
        for s in range(self.plan_steps):
            z = x + self.plan_step_emb.weight[s]
            for blk in self.plan_blocks:
                z = blk(z, self.rel_idx)
            g = torch.sigmoid(self.plan_gate(torch.cat([h0, z], dim=-1)))
            x = h0 + g * (z - h0)
        x = self.ln_f(x)
        feat = self.spatial_mlp(self.spatial_proj(x).reshape(B, -1))

        sq = x[:, :64, :]
        scale = 1.0 / math.sqrt(128.0)
        src = self.pv_src_projs[0](sq)
        dst = self.pv_dst_projs[0](sq)
        policy_logits = self.pv_bias_heads[0](feat) + (src[:, self.from_idx, :] * dst[:, self.to_idx, :]).sum(-1) * scale

        q_src = self.q_src_proj(sq)
        q_dst = self.q_dst_proj(sq)
        q_logits = self.q_bias_head(feat) + (q_src[:, self.from_idx, :] * q_dst[:, self.to_idx, :]).sum(-1) * scale

        wdl_logits = self.wdl_head(feat)
        return policy_logits, q_logits, wdl_logits
