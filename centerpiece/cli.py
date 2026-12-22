"""Command-line interface for Geocentric Centerpiece V5."""

from __future__ import annotations

import argparse
import json
import sys
import chess

from .download import ensure_model_files
from .engine import CenterpieceEngine
from .server import serve_http
from .uci import run_uci


def _add_common_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--weights", default=None, help="Path to best_model.pt (auto-downloads from GitHub Releases if omitted)")
    p.add_argument("--meta", default=None, help="Path to v5_meta.json (auto-downloads from GitHub Releases if omitted)")
    p.add_argument("--device", default="auto", choices=["auto", "cuda", "rocm", "mps", "cpu"], help="Accelerator backend")
    p.add_argument("--precision", default="auto", choices=["auto", "fp32", "fp16", "bf16"], help="Inference dtype")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="centerpiece",
        description="Geocentric Centerpiece V5 — 122M 2D-planning chess engine (CUDA, ROCm, MPS, CPU)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # centerpiece gui
    p_gui = sub.add_parser("gui", help="Launch the built-in interactive chess GUI in your browser")
    _add_common_args(p_gui)
    p_gui.add_argument("--host", default="127.0.0.1")
    p_gui.add_argument("--port", type=int, default=8420)
    p_gui.add_argument("--sims", type=int, default=16, help="Default MCTS simulations (0=1-pass, 16=1811 Elo, 48=high accuracy)")
    p_gui.add_argument("--no-browser", action="store_true", help="Do not auto-open the browser tab")

    # centerpiece serve
    p_srv = sub.add_parser("serve", help="Host the HTTP/JSON inference API for your own apps")
    _add_common_args(p_srv)
    p_srv.add_argument("--host", default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=8420)
    p_srv.add_argument("--sims", type=int, default=16)

    # centerpiece uci
    p_uci = sub.add_parser("uci", help="Run as a standard UCI chess engine (En Croissant, Arena, Cute Chess)")
    _add_common_args(p_uci)
    p_uci.add_argument("--sims", type=int, default=16)

    # centerpiece eval
    p_eval = sub.add_parser("eval", help="Evaluate a single FEN position from the terminal")
    _add_common_args(p_eval)
    p_eval.add_argument("--fen", default=chess.STARTING_FEN, help="Position FEN (defaults to startpos)")
    p_eval.add_argument("--sims", type=int, default=0, help="MCTS simulations (0 for single 18ms forward pass)")
    p_eval.add_argument("--json", action="store_true", help="Print machine-readable JSON")

    # centerpiece download
    p_dl = sub.add_parser("download", help="Download V5 weights & metadata from GitHub Releases into local cache")
    p_dl.add_argument("--weights", default=None)
    p_dl.add_argument("--meta", default=None)

    args = parser.parse_args(argv)

    if args.command == "download":
        w, m = ensure_model_files(weights_path=args.weights, meta_path=args.meta)
        print(f"Weights: {w}\nMeta:    {m}")
        return 0

    engine = CenterpieceEngine(
        weights_path=args.weights,
        meta_path=args.meta,
        device=args.device,
        precision=args.precision,
    )

    if args.command == "gui":
        serve_http(engine, host=args.host, port=args.port, default_sims=args.sims, serve_gui=True, open_browser=not args.no_browser)
    elif args.command == "serve":
        serve_http(engine, host=args.host, port=args.port, default_sims=args.sims, serve_gui=False, open_browser=False)
    elif args.command == "uci":
        run_uci(engine, default_sims=args.sims)
    elif args.command == "eval":
        board = chess.Board(args.fen)
        res = engine.evaluate(board, sims=args.sims)
        if args.json:
            print(json.dumps({
                "best_move": res.best_move,
                "best_san": res.best_san,
                "cp_white": res.cp_white,
                "wdl": res.wdl,
                "top_moves": res.top_moves,
                "sims": res.sims,
                "latency_ms": res.latency_ms,
                "device": engine.device_info.summary(),
            }, indent=2))
        else:
            print(f"Device:    {engine.device_info.summary()}")
            print(f"Best move: {res.best_san} ({res.best_move}) | Eval (White): {res.cp_white/100:+.2f} | {res.latency_ms:.1f} ms ({res.sims} evals)")
            print(f"WDL (STM): Win {res.wdl[2]*100:.1f}% · Draw {res.wdl[1]*100:.1f}% · Loss {res.wdl[0]*100:.1f}%")
            print("Top moves:")
            for m in res.top_moves:
                print(f"  {m['san']:6s} ({m['uci']})  prior={m['prob']*100:5.1f}%  q_wp={m['q_wp']*100:5.1f}%  visits={m['visits']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
