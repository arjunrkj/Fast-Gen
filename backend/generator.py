"""
backend/generator.py
─────────────────────
Image generation logic extracted directly from Phase 3 notebook Cell 13.

Key preservation from notebook:
  - torch.inference_mode() wraps every pipeline call.
  - torch.cuda.synchronize() before AND after (via metrics.timed_inference).
  - time.perf_counter() for wall-clock latency.
  - Seed: torch.Generator(device=DEVICE).manual_seed(seed).
  - Output is a PIL Image converted to Base64 PNG for HTTP transport.
"""
from __future__ import annotations

import base64
import io
import logging

import torch
from PIL import Image

from metrics import timed_inference
from model_loader import (
    BASELINE_GUIDANCE,
    BASELINE_STEPS,
    DEVICE,
    FASTGEN_GUIDANCE,
    FASTGEN_STEPS,
    IMAGE_HEIGHT,
    IMAGE_WIDTH,
    LCM_LORA_ID,
    BASE_MODEL_ID,
    get_baseline_pipe,
    get_fastgen_pipe,
    release_fastgen_to_cpu,
)
from schemas import GenerateResponse, GenerationConfig

logger = logging.getLogger(__name__)


# ── Utilities (mirror notebook Cell 13) ───────────────────────────────────────

def _make_generator(seed: int) -> torch.Generator:
    """Create a device-specific RNG — identical to notebook make_generator()."""
    return torch.Generator(device=DEVICE).manual_seed(int(seed))


def _pil_to_b64(image: Image.Image) -> str:
    """Encode a PIL image to a Base64 PNG string for JSON transport."""
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


# ── Single pipeline generation ─────────────────────────────────────────────────

def generate_image(pipeline_name: str, prompt: str, seed: int) -> GenerateResponse:
    """
    Generate one image with the requested pipeline.

    Parameters
    ----------
    pipeline_name : "baseline" or "fastgen"
    prompt        : text prompt (already validated upstream)
    seed          : integer random seed

    Returns
    -------
    GenerateResponse with Base64 PNG, pipeline name, latency, and config.
    """
    if pipeline_name == "baseline":
        pipe = get_baseline_pipe()
        steps = BASELINE_STEPS
        guidance = BASELINE_GUIDANCE
        scheduler_name = "DDIMScheduler"
        lora = None
    elif pipeline_name == "fastgen":
        pipe = get_fastgen_pipe()
        steps = FASTGEN_STEPS
        guidance = FASTGEN_GUIDANCE
        scheduler_name = "LCMScheduler"
        lora = LCM_LORA_ID
    else:
        raise ValueError(f"Unknown pipeline '{pipeline_name}'.")

    generator = _make_generator(seed)
    logger.info("Generating: pipeline=%s seed=%d steps=%d guidance=%.1f",
                pipeline_name, seed, steps, guidance)

    try:
        with timed_inference() as t:
            with torch.inference_mode():
                image: Image.Image = pipe(
                    prompt=prompt,
                    height=IMAGE_HEIGHT,
                    width=IMAGE_WIDTH,
                    num_inference_steps=steps,
                    guidance_scale=guidance,
                    generator=generator,
                ).images[0]
    except torch.cuda.OutOfMemoryError as exc:
        logger.error("CUDA OOM during %s generation: %s", pipeline_name, exc)
        raise RuntimeError(
            f"GPU ran out of memory during {pipeline_name} generation. "
            "Try reducing image size or restarting the runtime."
        ) from exc
    finally:
        if pipeline_name == "fastgen":
            release_fastgen_to_cpu()

    elapsed = t["elapsed_seconds"]
    logger.info("Done: pipeline=%s elapsed=%.3fs", pipeline_name, elapsed)

    return GenerateResponse(
        image_b64=_pil_to_b64(image),
        pipeline=pipeline_name,
        inference_time_seconds=round(elapsed, 4),
        config=GenerationConfig(
            base_model=BASE_MODEL_ID,
            scheduler=scheduler_name,
            steps=steps,
            guidance_scale=guidance,
            image_height=IMAGE_HEIGHT,
            image_width=IMAGE_WIDTH,
            seed=seed,
            lora_adapter=lora,
        ),
    )
