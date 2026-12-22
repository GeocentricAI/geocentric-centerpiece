"""Geocentric Centerpiece V5 — 122M 2D-planning chess transformer engine."""

__version__ = "5.0.0"

from .device import DeviceInfo, detect_device
from .engine import CenterpieceEngine, EvalResult
from .model import CenterpieceV5, encode_board

__all__ = [
    "__version__",
    "DeviceInfo",
    "detect_device",
    "CenterpieceV5",
    "CenterpieceEngine",
    "EvalResult",
    "encode_board",
]
