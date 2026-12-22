"""High-level inference & PUCT MCTS search engine for Geocentric Centerpiece V5."""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
import pathlib
import time
import chess
import torch
import torch.nn.functional as F

from .device import DeviceInfo, detect_device
from .download import ensure_model_files
from .model import CenterpieceV5, encode_board


@dataclass
class EvalResult:
    best_move: str
    best_san: str
    wdl: tuple[float, float, float]  # (loss, draw, win) from side-to-move POV
    cp_white: int                     # approximate centipawns from White's POV
    top_moves: list[dict]
    sims: int
    latency_ms: float


class _MCTSNode:
    __slots__ = ("prior", "visits", "val_sum", "children")

    def __init__(self, prior: float = 0.0):
        self.prior = prior
        self.visits = 0
        self.val_sum = 0.0
        self.children: dict[chess.Move, _MCTSNode] | None = None


class CenterpieceEngine:
    """Thread-safe inference wrapper supporting 1-pass policy and PUCT MCTS on CUDA/ROCm/MPS/CPU."""

    def __init__(
        self,
        weights_path: str | pathlib.Path | None = None,
        meta_path: str | pathlib.Path | None = None,
        device: str = "auto",
        precision: str = "auto",
    ):
        w_path, m_path = ensure_model_files(weights_path=weights_path, meta_path=meta_path)
        self.meta: dict = json.loads(m_path.read_text(encoding="utf-8"))
        self.move_vocab: list[str] = self.meta["move_vocab"]
        self.move_to_id: dict[str, int] = {m: i for i, m in enumerate(self.move_vocab)}
        self.wp_temp: float = float(self.meta.get("wp_temp", 250.0))

        self.device_info: DeviceInfo = detect_device(requested=device, precision=precision)
        self.model = CenterpieceV5(self.meta)
        sd = torch.load(w_path, map_location="cpu", weights_only=False)
        self.model.load_state_dict(sd, strict=True)
        self.model.to(device=self.device_info.torch_device, dtype=self.device_info.dtype)
        self.model.eval()

    @torch.inference_mode()
    def _eval_raw(self, board: chess.Board) -> tuple[list[chess.Move], list[float], list[float], tuple[float, float, float]]:
        x = torch.tensor([encode_board(board)], dtype=torch.long, device=self.device_info.torch_device)
        pol, q, wdl = self.model(x)
        legal = list(board.legal_moves)
        ids = [self.move_to_id[m.uci()] for m in legal]
        probs = F.softmax(pol[0, ids].float(), dim=-1).cpu().tolist()
        q_wp = torch.sigmoid(q[0, ids].float()).cpu().tolist()
        wdl_p = F.softmax(wdl[0].float(), dim=-1).cpu().tolist()  # [L, D, W]
        return legal, probs, q_wp, (wdl_p[0], wdl_p[1], wdl_p[2])

    def _wdl_to_white_cp(self, wdl: tuple[float, float, float], turn: chess.Color) -> int:
        wp_stm = wdl[2] + 0.5 * wdl[1]
        wp_w = wp_stm if turn == chess.WHITE else (1.0 - wp_stm)
        wp_w = max(0.002, min(0.998, wp_w))
        cp = int(round(self.wp_temp * math.log(wp_w / (1.0 - wp_w))))
        return max(-1500, min(1500, cp))

    def evaluate(self, board: chess.Board, sims: int = 0, cpuct: float = 1.4, top_k: int = 5) -> EvalResult:
        """Evaluate a position and choose the best move using 1-pass policy (sims=0) or PUCT MCTS."""
        if board.is_game_over():
            raise ValueError("Cannot evaluate a terminal chess position.")

        t0 = time.perf_counter()
        legal, probs, q_wp, wdl = self._eval_raw(board)

        if sims <= 1 or len(legal) == 1:
            order = sorted(range(len(legal)), key=lambda i: probs[i], reverse=True)
            best_m = legal[order[0]]
            top = [
                {
                    "uci": legal[i].uci(),
                    "san": board.san(legal[i]),
                    "prob": round(probs[i], 4),
                    "q_wp": round(q_wp[i], 4),
                    "visits": 1 if idx == 0 else 0,
                }
                for idx, i in enumerate(order[:top_k])
            ]
            cp_w = self._wdl_to_white_cp(wdl, board.turn)
            return EvalResult(
                best_move=best_m.uci(),
                best_san=board.san(best_m),
                wdl=tuple(round(v, 4) for v in wdl),  # type: ignore[arg-type]
                cp_white=cp_w,
                top_moves=top,
                sims=1,
                latency_ms=round((time.perf_counter() - t0) * 1000.0, 1),
            )

        # PUCT MCTS search using Centerpiece V5's policy + WDL value head
        root = _MCTSNode(1.0)
        root.children = {m: _MCTSNode(p) for m, p in zip(legal, probs)}
        root.visits = 1

        for _ in range(sims):
            b = board.copy(stack=False)
            node = root
            path = [node]
            while node.children is not None:
                sqrt_n = math.sqrt(node.visits)
                best_s = -1e9
                best_m = None
                best_c = None
                for m, c in node.children.items():
                    q_v = (-c.val_sum / c.visits) if c.visits > 0 else 0.0
                    s = q_v + cpuct * c.prior * sqrt_n / (1 + c.visits)
                    if s > best_s:
                        best_s, best_m, best_c = s, m, c
                assert best_m is not None and best_c is not None
                b.push(best_m)
                node = best_c
                path.append(node)
                if b.is_game_over(claim_draw=True):
                    break

            if b.is_game_over(claim_draw=True):
                res = b.result(claim_draw=True)
                if res == "1/2-1/2":
                    v = 0.0
                else:
                    v = 1.0 if ((res == "1-0") == (b.turn == chess.WHITE)) else -1.0
            else:
                leg, pr, _, w = self._eval_raw(b)
                node.children = {m: _MCTSNode(p) for m, p in zip(leg, pr)}
                v = w[2] - w[0]

            for nd in reversed(path):
                nd.visits += 1
                nd.val_sum += v
                v = -v

        ranked = sorted(root.children.items(), key=lambda kv: (kv[1].visits, kv[1].prior), reverse=True)
        best_m = ranked[0][0]
        # Estimate root win prob from best child's backed-up value
        best_c = ranked[0][1]
        v_root = (-best_c.val_sum / best_c.visits) if best_c.visits > 0 else (wdl[2] - wdl[0])
        wp_stm = max(0.002, min(0.998, 0.5 * (v_root + 1.0)))
        wp_w = wp_stm if board.turn == chess.WHITE else (1.0 - wp_stm)
        cp_w = max(-1500, min(1500, int(round(self.wp_temp * math.log(wp_w / (1.0 - wp_w))))))

        top = [
            {
                "uci": m.uci(),
                "san": board.san(m),
                "prob": round(c.prior, 4),
                "visits": c.visits,
                "q_wp": round(0.5 * ((-c.val_sum / c.visits) + 1.0), 4) if c.visits > 0 else 0.5,
            }
            for m, c in ranked[:top_k]
        ]
        return EvalResult(
            best_move=best_m.uci(),
            best_san=board.san(best_m),
            wdl=tuple(round(v, 4) for v in wdl),  # type: ignore[arg-type]
            cp_white=cp_w,
            top_moves=top,
            sims=sims,
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 1),
        )
