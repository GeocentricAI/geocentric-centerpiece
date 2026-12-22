"""Hardware acceleration detection for NVIDIA CUDA, AMD ROCm (HIP), Apple MPS, and CPU."""

from __future__ import annotations

from dataclasses import dataclass
import torch


@dataclass(frozen=True)
class DeviceInfo:
    backend: str          # "cuda" | "rocm" | "mps" | "cpu"
    torch_device: torch.device
    name: str
    dtype: torch.dtype

    def summary(self) -> str:
        return f"{self.backend.upper()} ({self.name}, {str(self.dtype).replace('torch.', '')})"


def _is_rocm() -> bool:
    return bool(getattr(torch.version, "hip", None))


def _resolve_dtype(backend: str, precision: str) -> torch.dtype:
    p = precision.lower()
    if p == "fp32":
        return torch.float32
    if p == "fp16":
        return torch.float16
    if p == "bf16":
        return torch.bfloat16
    # auto: fp32 on CPU/MPS for numerical stability; bf16 on modern CUDA/ROCm if supported, else fp16
    if backend in ("cuda", "rocm"):
        if torch.cuda.is_bf16_supported():
            return torch.bfloat16
        return torch.float16
    return torch.float32


def detect_device(requested: str = "auto", precision: str = "auto") -> DeviceInfo:
    """Select the best available accelerator across CUDA, ROCm, MPS, and CPU."""
    req = requested.lower().strip()

    if req == "auto":
        if torch.cuda.is_available():
            backend = "rocm" if _is_rocm() else "cuda"
            name = torch.cuda.get_device_name(0)
            return DeviceInfo(backend, torch.device("cuda"), name, _resolve_dtype(backend, precision))
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return DeviceInfo("mps", torch.device("mps"), "Apple Silicon GPU (MPS)", _resolve_dtype("mps", precision))
        return DeviceInfo("cpu", torch.device("cpu"), "CPU", _resolve_dtype("cpu", precision))

    if req in ("cuda", "rocm"):
        if not torch.cuda.is_available():
            raise RuntimeError(
                f"Requested --device {req}, but torch.cuda.is_available() is False. "
                "Install a CUDA or ROCm build of PyTorch, or pass --device auto."
            )
        actual = "rocm" if _is_rocm() else "cuda"
        name = torch.cuda.get_device_name(0)
        return DeviceInfo(actual, torch.device("cuda"), name, _resolve_dtype(actual, precision))

    if req == "mps":
        if not (hasattr(torch.backends, "mps") and torch.backends.mps.is_available()):
            raise RuntimeError("Requested --device mps, but Apple Silicon MPS is not available.")
        return DeviceInfo("mps", torch.device("mps"), "Apple Silicon GPU (MPS)", _resolve_dtype("mps", precision))

    if req == "cpu":
        return DeviceInfo("cpu", torch.device("cpu"), "CPU", _resolve_dtype("cpu", precision))

    raise ValueError(f"Unknown device '{requested}'. Choose from: auto, cuda, rocm, mps, cpu.")
