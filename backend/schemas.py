"""
backend/schemas.py
──────────────────
Pydantic request and response models for the FastGen API.
"""
from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


# ── Request bodies ─────────────────────────────────────────────────────────────

class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=1000, description="Text prompt for image generation.")
    pipeline: Literal["baseline", "fastgen"] = Field("fastgen", description="Pipeline to use.")
    seed: int = Field(42, ge=0, le=2**32 - 1, description="Random seed for reproducibility.")

    @field_validator("prompt")
    @classmethod
    def prompt_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("prompt must not be blank")
        return stripped


class CompareRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=1000)
    seed: int = Field(42, ge=0, le=2**32 - 1)

    @field_validator("prompt")
    @classmethod
    def prompt_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("prompt must not be blank")
        return stripped


# ── Response bodies ────────────────────────────────────────────────────────────

class GenerationConfig(BaseModel):
    base_model: str
    scheduler: str
    steps: int
    guidance_scale: float
    image_height: int
    image_width: int
    seed: int
    lora_adapter: Optional[str] = None


class GenerateResponse(BaseModel):
    image_b64: str = Field(..., description="Base64-encoded PNG image.")
    pipeline: str
    inference_time_seconds: float
    config: GenerationConfig


class CompareResponse(BaseModel):
    prompt: str
    seed: int
    baseline: GenerateResponse
    fastgen: GenerateResponse
    speedup: float
    latency_reduction_percent: float


class DraftsRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=1000)
    seed: int = Field(42, ge=0, le=2**32 - 1)
    count: int = Field(4, ge=2, le=6)

    @field_validator("prompt")
    @classmethod
    def prompt_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("prompt must not be blank")
        return stripped


class DraftItem(BaseModel):
    seed: int
    image_b64: str
    inference_time_seconds: float


class DraftsResponse(BaseModel):
    prompt: str
    drafts: list[DraftItem]
    total_inference_time_seconds: float


class HealthResponse(BaseModel):
    status: str
    gpu_available: bool
    gpu_name: Optional[str]
    gpu_memory_gb: Optional[float]
    baseline_loaded: bool
    fastgen_loaded: bool
    cuda_version: Optional[str]
