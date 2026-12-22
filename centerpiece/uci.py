"""Standard UCI chess protocol interface for Geocentric Centerpiece V5.

Allows plugging Centerpiece V5 directly into En Croissant, Arena, Cute Chess,
Lichess Bot, or any UCI-compatible chess client.
"""

from __future__ import annotations

import sys
import chess

from .engine import CenterpieceEngine


def run_uci(engine: CenterpieceEngine, default_sims: int = 16) -> None:
    board = chess.Board()
    sims = default_sims

    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        parts = line.split()
        cmd = parts[0]

        if cmd == "uci":
            print("id name Geocentric Centerpiece V5")
            print("id author Geocentric")
            print(f"option name Simulations type spin default {default_sims} min 0 max 512")
            print("uciok", flush=True)

        elif cmd == "isready":
            print("readyok", flush=True)

        elif cmd == "setoption":
            # setoption name Simulations value 48
            if "name" in parts and "value" in parts:
                ni = parts.index("name") + 1
                vi = parts.index("value")
                name = " ".join(parts[ni:vi]).lower()
                val = " ".join(parts[vi + 1 :])
                if name == "simulations":
                    try:
                        sims = max(0, int(val))
                    except ValueError:
                        pass

        elif cmd == "ucinewgame":
            board = chess.Board()

        elif cmd == "position":
            idx = 1
            if idx < len(parts) and parts[idx] == "startpos":
                board = chess.Board()
                idx += 1
            elif idx < len(parts) and parts[idx] == "fen":
                idx += 1
                fen_parts = []
                while idx < len(parts) and parts[idx] != "moves":
                    fen_parts.append(parts[idx])
                    idx += 1
                board = chess.Board(" ".join(fen_parts))
            if idx < len(parts) and parts[idx] == "moves":
                for uci in parts[idx + 1 :]:
                    board.push_uci(uci)

        elif cmd == "go":
            if board.is_game_over():
                print("bestmove 0000", flush=True)
                continue
            go_sims = sims
            if "nodes" in parts:
                try:
                    go_sims = max(0, int(parts[parts.index("nodes") + 1]))
                except (ValueError, IndexError):
                    pass
            res = engine.evaluate(board, sims=go_sims)
            cp_stm = res.cp_white if board.turn == chess.WHITE else -res.cp_white
            print(
                f"info depth {max(1, 1 + (go_sims > 1))} nodes {res.sims} "
                f"score cp {cp_stm} time {int(res.latency_ms)} pv {res.best_move}",
                flush=True,
            )
            print(f"bestmove {res.best_move}", flush=True)

        elif cmd == "stop":
            pass

        elif cmd == "quit":
            break
