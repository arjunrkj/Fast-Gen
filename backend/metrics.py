"""
backend/metrics.py
──────────────────
Timing helpers that mirror the Phase 3 notebook methodology exactly.

Rules (from notebook Cell 12 / Cell 13):
  - torch.cuda.synchronize() before AND after each pipeline call.
  - time.perf_counter() for wall-clock measurement.
  - Model load time is NEVER mixed into inference time.
"""
from __future__ import annotations

import time
import gc
from contextlib import contextmanager
from typing import Generator

import torch


def synchronize_if_cuda() -> None:
    """Flush the CUDA work queue so wall-clock timing is accurate."""
    if torch.cuda.is_available():
        torch.cuda.synchronize()


def clear_cuda_cache() -> None:
    """Run Python GC then release PyTorch's cached CUDA memory blocks."""
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


@contextmanager
def timed_inference() -> Generator[dict, None, None]:
    """
    Context manager that returns a dict with 'elapsed_seconds' after the block.

    Usage:
        with timed_inference() as t:
            image = pipe(...).images[0]
        seconds = t["elapsed_seconds"]
    """
    result: dict = {}
    synchronize_if_cuda()
    start = time.perf_counter()
    try:
        yield result
    finally:
        synchronize_if_cuda()
        result["elapsed_seconds"] = time.perf_counter() - start


def gpu_memory_used_gb() -> float:
    """Return currently reserved GPU memory in GB (0.0 if no GPU)."""
    if not torch.cuda.is_available():
        return 0.0
    return torch.cuda.memory_reserved(0) / (1024 ** 3)


def gpu_memory_total_gb() -> float:
    """Return total GPU memory in GB (0.0 if no GPU)."""
    if not torch.cuda.is_available():
        return 0.0
    return torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
