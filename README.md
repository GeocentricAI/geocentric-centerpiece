# Geocentric Centerpiece V5

**Geocentric Centerpiece V5** (`centerpiece_v5_2d_planning_pv_q_wdl`) is a **122M-parameter 2D-planning chess transformer** with explicit multi-ply Principal Variation (PV) planning, Q-value, and Win/Draw/Loss (WDL) heads.

This repository hosts:
- The **V5 model weights & metadata** (`best_model.pt`, `model.pt`, `v5_meta.json`) under [GitHub Releases (`v5.0.0`)](https://github.com/GeocentricAI/geocentric-centerpiece/releases/tag/v5.0.0)
- The **Python inference engine** with first-class acceleration for **NVIDIA CUDA**, **AMD ROCm**, **Apple Silicon MPS**, and **CPU**
- A **built-in browser GUI** (`centerpiece gui`) for playing and inspecting games locally
- A **REST API server** (`centerpiece serve`) for integrating into your own apps
- A **standard UCI engine driver** (`centerpiece uci`) for **En Croissant**, Arena, Cute Chess, and Lichess Bot

---

## Benchmarks

Evaluated directly from `best_model.pt` on Apple Silicon (MPS):

| Mode | Calibrated Match Elo (vs. Stockfish 19) | Sound Move Rate (≤50 cp) | Avg Centipawn Loss | Latency / Move |
| --- | ---: | ---: | ---: | ---: |
| **Centerpiece V5 (1-pass)** | **1655 Elo** | 80.0% | 33.9 cp | 17.9 ms |
| **Centerpiece V5 (MCTS-16)** | **1811 Elo** | 80.0% | 31.9 cp | 289 ms |
| **Centerpiece V5 (MCTS-48)** | — | **88.3%** | **22.6 cp** | 853 ms |
| Centerpiece V4 (1-pass, 85M) | 1522 Elo | 90.0% | 31.5 cp | 13.7 ms |
| Centerpiece V2 (1-pass, 77M) | <1050 Elo | 53.3% | 133.8 cp | 13.8 ms |

In live 12-game alternating-color head-to-head matches (1-pass), **V5 beats V4 62.5%** (`+5 =5 -2`) and **beats V2 91.7%** (`+10 =2 -0`).

---

## Installation

Install PyTorch for your accelerator, then install `geocentric-centerpiece`:

### Apple Silicon (MPS)
```bash
pip install torch python-chess
pip install git+https://github.com/GeocentricAI/geocentric-centerpiece.git
```

### NVIDIA GPU (CUDA)
```bash
pip install torch --index-url https://download.pytorch.org/whl/cu124
pip install git+https://github.com/GeocentricAI/geocentric-centerpiece.git
```

### AMD GPU (ROCm)
```bash
pip install torch --index-url https://download.pytorch.org/whl/rocm6.2
pip install git+https://github.com/GeocentricAI/geocentric-centerpiece.git
```

Weights (`best_model.pt`, ~488 MB) and `v5_meta.json` are automatically downloaded from GitHub Releases on first run into `~/.cache/geocentric/centerpiece-v5/`, or you can pass `--weights path/to/best_model.pt --meta path/to/v5_meta.json`.

---

## Usage

### 1. Built-in GUI
Play against Centerpiece V5 in your browser:

```bash
centerpiece gui --device auto --sims 16
```

### 2. HTTP / JSON API Server (for custom apps)
```bash
centerpiece serve --host 127.0.0.1 --port 8420 --device auto --sims 16
```

Query a move from any language:
```bash
curl -X POST http://127.0.0.1:8420/v1/move \
  -H "Content-Type: application/json" \
  -d '{"fen": "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1", "sims": 16}'
```

Endpoints:
- `GET /v1/health` — model & accelerator status
- `POST /v1/move` / `POST /v1/evaluate` — best move, SAN, `fen_after`, WDL, White centipawns, top-k moves, latency
- `POST /v1/legal` — legal moves and game-over state for any FEN

### 3. Standard UCI Engine (En Croissant, Arena, Cute Chess)
Add `centerpiece uci --device auto --sims 16` as a local UCI engine in **En Croissant** or any UCI GUI:

```bash
centerpiece uci --device auto --sims 16
```

### 4. One-Shot CLI Evaluation
```bash
centerpiece eval --fen "r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4"
```

### Python API
```python
import chess
from centerpiece import CenterpieceEngine

engine = CenterpieceEngine(device="auto")  # auto-selects CUDA, ROCm, MPS, or CPU
res = engine.evaluate(chess.Board(), sims=16)
print(res.best_san, res.best_move, res.cp_white, res.wdl)
```

---

## Licence & Credits

- Code and weights: **Apache License 2.0** (see [LICENSE](LICENSE)).
- Built-in GUI board audio uses Lichess's open-source chess sound effects.
