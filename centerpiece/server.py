"""HTTP REST API and built-in Web GUI server for Centerpiece V5."""

from __future__ import annotations

from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import pathlib
import threading
import webbrowser
import chess

from .engine import CenterpieceEngine

WEB_DIR = pathlib.Path(__file__).parent / "web"


def create_server(
    engine: CenterpieceEngine,
    host: str = "127.0.0.1",
    port: int = 8420,
    default_sims: int = 16,
    serve_gui: bool = True,
) -> ThreadingHTTPServer:
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            pass

        def _send_json(self, code: int, payload: dict) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self) -> None:
            self.send_response(HTTPStatus.NO_CONTENT)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.end_headers()

        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0]
            if path == "/v1/health":
                self._send_json(
                    200,
                    {
                        "status": "ok",
                        "model": engine.meta.get("model_name", "Geocentric Centerpiece v5"),
                        "params": engine.meta.get("num_params"),
                        "device": engine.device_info.summary(),
                        "backend": engine.device_info.backend,
                        "default_sims": default_sims,
                    },
                )
                return

            if not serve_gui:
                self._send_json(404, {"error": "Not found. Use POST /v1/move or POST /v1/evaluate."})
                return

            rel = "index.html" if path in ("/", "") else path.lstrip("/")
            target = (WEB_DIR / rel).resolve()
            if not str(target).startswith(str(WEB_DIR.resolve())) or not target.is_file():
                self.send_error(HTTPStatus.NOT_FOUND)
                return

            mime, _ = mimetypes.guess_type(str(target))
            data = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", mime or "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self) -> None:
            path = self.path.split("?", 1)[0]
            if path not in ("/v1/move", "/v1/evaluate", "/v1/legal"):
                self._send_json(404, {"error": f"Unknown endpoint {path}"})
                return

            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                req = json.loads(raw.decode("utf-8"))
            except Exception as exc:
                self._send_json(400, {"error": f"Invalid JSON: {exc}"})
                return

            fen = req.get("fen", chess.STARTING_FEN)
            try:
                board = chess.Board(fen)
            except ValueError as exc:
                self._send_json(400, {"error": f"Invalid FEN: {exc}"})
                return

            if path == "/v1/legal":
                push_uci = req.get("push")
                if push_uci:
                    try:
                        mv = chess.Move.from_uci(push_uci)
                        if mv not in board.legal_moves:
                            self._send_json(400, {"error": f"Illegal move: {push_uci}"})
                            return
                        board.push(mv)
                    except ValueError as exc:
                        self._send_json(400, {"error": f"Invalid UCI move: {exc}"})
                        return
                self._send_json(
                    200,
                    {
                        "fen": board.fen(),
                        "turn": "w" if board.turn == chess.WHITE else "b",
                        "game_over": board.is_game_over(claim_draw=True),
                        "result": board.result(claim_draw=True) if board.is_game_over(claim_draw=True) else None,
                        "in_check": board.is_check(),
                        "legal_moves": [
                            {"uci": m.uci(), "san": board.san(m)} for m in board.legal_moves
                        ],
                    },
                )
                return

            if board.is_game_over(claim_draw=True):
                self._send_json(
                    200,
                    {
                        "game_over": True,
                        "result": board.result(claim_draw=True),
                        "fen": board.fen(),
                    },
                )
                return

            sims = int(req.get("sims", default_sims))
            top_k = int(req.get("top_k", 5))
            with lock:
                res = engine.evaluate(board, sims=sims, top_k=top_k)

            board_after = board.copy()
            board_after.push_uci(res.best_move)
            self._send_json(
                200,
                {
                    "best_move": res.best_move,
                    "best_san": res.best_san,
                    "fen_after": board_after.fen(),
                    "wdl": {"loss": res.wdl[0], "draw": res.wdl[1], "win": res.wdl[2]},
                    "cp_white": res.cp_white,
                    "top_moves": res.top_moves,
                    "sims": res.sims,
                    "latency_ms": res.latency_ms,
                    "game_over": board_after.is_game_over(claim_draw=True),
                    "result": board_after.result(claim_draw=True) if board_after.is_game_over(claim_draw=True) else None,
                    "device": engine.device_info.summary(),
                },
            )

    return ThreadingHTTPServer((host, port), Handler)


def serve_http(
    engine: CenterpieceEngine,
    host: str = "127.0.0.1",
    port: int = 8420,
    default_sims: int = 16,
    serve_gui: bool = True,
    open_browser: bool = False,
) -> None:
    srv = create_server(engine, host=host, port=port, default_sims=default_sims, serve_gui=serve_gui)
    url = f"http://{host}:{port}/"
    mode = "GUI + REST API" if serve_gui else "REST API"
    print(f"Geocentric Centerpiece V5 ({mode}) running on {url}")
    print(f"Accelerator: {engine.device_info.summary()} | Default sims: {default_sims}")
    print("Press Ctrl+C to stop.", flush=True)
    if open_browser and serve_gui:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        srv.server_close()
