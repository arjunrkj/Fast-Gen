"""
backend/model_loader.py
────────────────────────
Loads and caches the Baseline (SD 1.5 + DDIM) and FastGen (SD 1.5 + LCM-LoRA)
pipelines.  Mirrors the exact configuration from Phase 3 notebook Cell 13.

Design decisions
────────────────
1. Models are loaded once at application start and kept alive between requests.
2. Both pipelines share the same base checkpoint; only scheduler + adapter differ.
3. If available VRAM after loading the first pipeline is <5 GB, the second
   pipeline is kept on CPU and swapped to CUDA only during inference.
4. Model loading time is captured separately from inference time.
5. Never silently changes dtype, scheduler type, or LoRA configuration.
"""
from __future__ import annotations

import logging
import time
from typing import Optional

import torch
from diffusers import DDIMScheduler, LCMScheduler, StableDiffusionPipeline

from metrics import clear_cuda_cache, gpu_memory_total_gb, gpu_memory_used_gb

logger = logging.getLogger(__name__)

# ── Model identifiers (exact strings from Phase 3 notebook Cell 6) ─────────────
BASE_MODEL_ID: str = "sd-legacy/stable-diffusion-v1-5"
LCM_LORA_ID: str = "latent-consistency/lcm-lora-sdv1-5"

# ── Inference configuration (exact values from Phase 3 notebook Cell 6) ────────
IMAGE_HEIGHT: int = 512
IMAGE_WIDTH: int = 512
BASELINE_STEPS: int = 30
FASTGEN_STEPS: int = 4
BASELINE_GUIDANCE: float = 7.5
FASTGEN_GUIDANCE: float = 1.5

# ── Precision (from Phase 3 notebook Cell 4) ───────────────────────────────────
DEVICE: str = "cuda" if torch.cuda.is_available() else "cpu"
DTYPE: torch.dtype = torch.float16 if torch.cuda.is_available() else torch.float32

# TF32 matmul (from notebook Cell 4)
torch.backends.cuda.matmul.allow_tf32 = True

# ── Minimum free VRAM to keep second pipeline on GPU (GB) ─────────────────────
_VRAM_HEADROOM_GB: float = 5.0

# ── Module-level pipeline state ────────────────────────────────────────────────
_baseline_pipe: Optional[StableDiffusionPipeline] = None
_fastgen_pipe: Optional[StableDiffusionPipeline] = None

# Track whether the second pipeline must be swapped from CPU each call
_fastgen_on_cpu: bool = False
_baseline_load_seconds: float = 0.0
_fastgen_load_seconds: float = 0.0


def _build_pipeline(mode: str) -> tuple[StableDiffusionPipeline, float]:
    """
    Instantiate a pipeline from the base checkpoint, apply the correct
    scheduler and (for fastgen) load + fuse the LCM-LoRA adapter.

    Returns (pipeline, load_time_seconds).
    """
    logger.info("Loading %s pipeline from %s …", mode, BASE_MODEL_ID)
    t0 = time.perf_counter()

    pipe: StableDiffusionPipeline = StableDiffusionPipeline.from_pretrained(
        BASE_MODEL_ID,
        torch_dtype=DTYPE,
        use_safetensors=True,
    )

    if mode == "baseline":
        pipe.scheduler = DDIMScheduler.from_config(pipe.scheduler.config)
        logger.info("Scheduler: DDIMScheduler, steps=%d, guidance=%.1f",
                    BASELINE_STEPS, BASELINE_GUIDANCE)
    elif mode == "fastgen":
        pipe.scheduler = LCMScheduler.from_config(pipe.scheduler.config)
        logger.info("Scheduler: LCMScheduler; loading LCM-LoRA from %s …", LCM_LORA_ID)
        pipe.load_lora_weights(LCM_LORA_ID)
        pipe.fuse_lora()  # fuse adapter into UNet weights — no overhead per step
        logger.info("LCM-LoRA fused. steps=%d, guidance=%.1f",
                    FASTGEN_STEPS, FASTGEN_GUIDANCE)
    else:
        raise ValueError(f"Unknown mode '{mode}'. Expected 'baseline' or 'fastgen'.")

    pipe = pipe.to(DEVICE)
    pipe.set_progress_bar_config(disable=True)
    pipe.vae.enable_slicing()  # reduces peak VRAM (applied identically to both)

    load_seconds = time.perf_counter() - t0
    logger.info("%s pipeline ready in %.2f s.", mode, load_seconds)
    return pipe, load_seconds


def initialize_pipelines() -> None:
    """
    Load and cache both pipelines.  Called once at FastAPI startup.

    Strategy:
      1. Load baseline first.
      2. Check remaining free VRAM.
      3. If >_VRAM_HEADROOM_GB free: load fastgen to GPU.
         Otherwise:              load fastgen to CPU (swapped per request).
    """
    global _baseline_pipe, _fastgen_pipe, _fastgen_on_cpu
    global _baseline_load_seconds, _fastgen_load_seconds

    if not torch.cuda.is_available():
        logger.warning("CUDA not available — running on CPU (inference will be very slow).")

    # ── Baseline ──
    _baseline_pipe, _baseline_load_seconds = _build_pipeline("baseline")

    # Check VRAM headroom
    used_gb = gpu_memory_used_gb()
    total_gb = gpu_memory_total_gb()
    free_gb = total_gb - used_gb
    logger.info("VRAM after baseline load: %.2f / %.2f GB used (%.2f GB free)",
                used_gb, total_gb, free_gb)

    # ── FastGen ──
    _fastgen_pipe, _fastgen_load_seconds = _build_pipeline("fastgen")

    if torch.cuda.is_available() and free_gb < _VRAM_HEADROOM_GB:
        logger.warning(
            "Low VRAM headroom (%.2f GB free). FastGen pipeline will be swapped "
            "CPU ↔ GPU per request.", free_gb
        )
        _fastgen_pipe = _fastgen_pipe.to("cpu")
        _fastgen_on_cpu = True
    else:
        _fastgen_on_cpu = False

    logger.info(
        "Both pipelines initialized. baseline_load=%.2fs fastgen_load=%.2fs "
        "fastgen_on_cpu=%s",
        _baseline_load_seconds, _fastgen_load_seconds, _fastgen_on_cpu,
    )


def get_baseline_pipe() -> StableDiffusionPipeline:
    if _baseline_pipe is None:
        raise RuntimeError("Baseline pipeline is not initialized. Call initialize_pipelines() first.")
    return _baseline_pipe


def get_fastgen_pipe() -> StableDiffusionPipeline:
    if _fastgen_pipe is None:
        raise RuntimeError("FastGen pipeline is not initialized. Call initialize_pipelines() first.")
    if _fastgen_on_cpu:
        logger.debug("Swapping FastGen pipeline to GPU …")
        _fastgen_pipe.to(DEVICE)
    return _fastgen_pipe


def release_fastgen_to_cpu() -> None:
    """Move FastGen back to CPU after inference when memory is tight."""
    if _fastgen_on_cpu and _fastgen_pipe is not None:
        _fastgen_pipe.to("cpu")
        clear_cuda_cache()


def pipelines_ready() -> bool:
    return _baseline_pipe is not None and _fastgen_pipe is not None


def get_load_times() -> dict:
    return {
        "baseline_load_seconds": _baseline_load_seconds,
        "fastgen_load_seconds": _fastgen_load_seconds,
    }
