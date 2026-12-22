"""Auto-download Geocentric Centerpiece V5 weights & metadata from GitHub Releases."""

from __future__ import annotations

import os
import pathlib
import sys
import urllib.request

DEFAULT_REPO = "GeocentricAI/geocentric-centerpiece"
DEFAULT_TAG = "v5.0.0"
DEFAULT_CACHE_DIR = pathlib.Path(os.environ.get("CENTERPIECE_CACHE_DIR", pathlib.Path.home() / ".cache" / "geocentric" / "centerpiece-v5"))


def _download_file(url: str, dst: pathlib.Path) -> pathlib.Path:
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "geocentric-centerpiece/5.0.0"})
    print(f"Downloading {dst.name} from {url} ...", file=sys.stderr, flush=True)
    with urllib.request.urlopen(req) as resp, open(tmp, "wb") as out:
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = resp.read(1024 * 512)
            if not chunk:
                break
            out.write(chunk)
            done += len(chunk)
            if total > 0:
                pct = 100.0 * done / total
                print(f"\r  {dst.name}: {done / (1024*1024):.1f} / {total / (1024*1024):.1f} MB ({pct:.1f}%)", end="", file=sys.stderr, flush=True)
    print("", file=sys.stderr)
    tmp.replace(dst)
    return dst


def ensure_model_files(
    weights_path: str | pathlib.Path | None = None,
    meta_path: str | pathlib.Path | None = None,
    repo: str = DEFAULT_REPO,
    tag: str = DEFAULT_TAG,
    cache_dir: pathlib.Path = DEFAULT_CACHE_DIR,
) -> tuple[pathlib.Path, pathlib.Path]:
    """Return local (weights_path, meta_path), downloading from GitHub Releases if absent."""
    w = pathlib.Path(weights_path).expanduser() if weights_path else (cache_dir / "best_model.pt")
    m = pathlib.Path(meta_path).expanduser() if meta_path else (cache_dir / "v5_meta.json")

    base_url = f"https://github.com/{repo}/releases/download/{tag}"
    if not m.exists():
        _download_file(f"{base_url}/v5_meta.json", m)
    if not w.exists():
        _download_file(f"{base_url}/best_model.pt", w)
    return w, m
