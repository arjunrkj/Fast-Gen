"""
backend/app.py
───────────────
FastAPI application for FastGen Phase 4.

Endpoints:
  GET  /health        — Backend status, GPU info, pipeline readiness.
  POST /generate      — Generate a single image (baseline or fastgen).
  POST /compare       — Generate both pipelines sequentially, return both.

Security:
  All endpoints (except /health) require the X-API-Key header to match the
  FASTGEN_API_KEY environment variable.

Startup:
  initialize_pipelines() is called once at application start. This may take
  30–60 seconds on the first run while model weights are downloaded to Colab.
"""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import torch
from fastapi import FastAPI, HTTPException, Security, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security.api_key import APIKeyHeader

from generator import generate_image
from model_loader import (
    initialize_pipelines,
    pipelines_ready,
    get_load_times,
)
from schemas import (
    CompareRequest,
    CompareResponse,
    DraftItem,
    DraftsRequest,
    DraftsResponse,
    GenerateRequest,
    GenerateResponse,
    HealthResponse,
)

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ── API key security ──────────────────────────────────────────────────────────
_API_KEY_ENV = "FASTGEN_API_KEY"
_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def _require_api_key(key: str = Security(_api_key_header)) -> str:
    expected = os.environ.get(_API_KEY_ENV, "")
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Server is not configured with an API key (FASTGEN_API_KEY not set).",
        )
    if key != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing API key.")
    return key


# ── Lifespan (replaces @app.on_event) ────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("FastGen backend starting — initializing pipelines …")
    try:
        initialize_pipelines()
        logger.info("Pipelines ready. FastGen backend is live.")
    except Exception as exc:
        logger.error("Pipeline initialization failed: %s", exc, exc_info=True)
        # Allow the server to start so /health can report the failure.
    yield
    logger.info("FastGen backend shutting down.")


# ── Application ───────────────────────────────────────────────────────────────
app = FastAPI(
    title="FastGen API",
    description="Stable Diffusion 1.5 baseline vs LCM-LoRA inference API.",
    version="4.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health() -> HealthResponse:
    """Return backend status, GPU info, and pipeline readiness."""
    gpu_available = torch.cuda.is_available()
    gpu_name: str | None = None
    gpu_mem: float | None = None
    cuda_version: str | None = None

    if gpu_available:
        gpu_name = torch.cuda.get_device_name(0)
        gpu_mem = round(
            torch.cuda.get_device_properties(0).total_memory / (1024 ** 3), 2
        )
        cuda_version = torch.version.cuda

    ready = pipelines_ready()
    return HealthResponse(
        status="ok" if ready else "initializing",
        gpu_available=gpu_available,
        gpu_name=gpu_name,
        gpu_memory_gb=gpu_mem,
        baseline_loaded=ready,
        fastgen_loaded=ready,
        cuda_version=cuda_version,
    )


@app.post("/generate", response_model=GenerateResponse, tags=["Inference"])
async def generate(
    request: GenerateRequest,
    _key: str = Depends(_require_api_key),
) -> GenerateResponse:
    """Generate an image with the specified pipeline."""
    if not pipelines_ready():
        raise HTTPException(
            status_code=503,
            detail="Models are still initializing. Retry in a moment.",
        )
    try:
        return generate_image(request.pipeline, request.prompt, request.seed)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/compare", response_model=CompareResponse, tags=["Inference"])
async def compare(
    request: CompareRequest,
    _key: str = Depends(_require_api_key),
) -> CompareResponse:
    """Generate the same prompt with both pipelines and return a comparison."""
    if not pipelines_ready():
        raise HTTPException(
            status_code=503,
            detail="Models are still initializing. Retry in a moment.",
        )
    try:
        baseline_result = generate_image("baseline", request.prompt, request.seed)
        fastgen_result = generate_image("fastgen", request.prompt, request.seed)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    b_time = baseline_result.inference_time_seconds
    f_time = fastgen_result.inference_time_seconds
    speedup = round(b_time / f_time, 3) if f_time > 0 else 0.0
    reduction = round((b_time - f_time) / b_time * 100, 2) if b_time > 0 else 0.0

    return CompareResponse(
        prompt=request.prompt,
        seed=request.seed,
        baseline=baseline_result,
        fastgen=fastgen_result,
        speedup=speedup,
        latency_reduction_percent=reduction,
    )


@app.post("/drafts", response_model=DraftsResponse, tags=["Inference"])
async def drafts(
    request: DraftsRequest,
    _key: str = Depends(_require_api_key),
) -> DraftsResponse:
    """Generate multiple rapid FastGen drafts across consecutive seeds."""
    if not pipelines_ready():
        raise HTTPException(
            status_code=503,
            detail="Models are still initializing. Retry in a moment.",
        )

    items: list[DraftItem] = []
    total_time = 0.0
    try:
        for i in range(request.count):
            seed_i = (request.seed + i) % (2**32)
            res = generate_image("fastgen", request.prompt, seed_i)
            total_time += res.inference_time_seconds
            items.append(
                DraftItem(
                    seed=seed_i,
                    image_b64=res.image_b64,
                    inference_time_seconds=res.inference_time_seconds,
                )
            )
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return DraftsResponse(
        prompt=request.prompt,
        drafts=items,
        total_inference_time_seconds=round(total_time, 4),
    )
