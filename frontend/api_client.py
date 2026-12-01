"""
frontend/api_client.py
───────────────────────
HTTP client for the FastGen backend.

Reads FASTGEN_BACKEND_URL and FASTGEN_API_KEY from environment variables.
Never imports torch, diffusers, or any ML library.
"""
from __future__ import annotations

import base64
import io
import os
from typing import Any, Optional

import requests
from PIL import Image

# ── Configuration from environment ────────────────────────────────────────────
_BACKEND_URL = os.environ.get("FASTGEN_BACKEND_URL", "").rstrip("/")
_API_KEY = os.environ.get("FASTGEN_API_KEY", "")
_TIMEOUT_HEALTH = 8          # seconds — health check
_TIMEOUT_GENERATE = 300      # seconds — single image (baseline can take ~5-15s)
_TIMEOUT_COMPARE = 600       # seconds — both pipelines sequentially


class BackendError(Exception):
    """Raised when the backend returns an error or is unreachable."""


def _headers() -> dict[str, str]:
    return {"X-API-Key": _API_KEY, "Content-Type": "application/json"}


def _base_url() -> str:
    if not _BACKEND_URL:
        raise BackendError(
            "FASTGEN_BACKEND_URL is not set. Add it to your .env file."
        )
    return _BACKEND_URL


# ── Public API ─────────────────────────────────────────────────────────────────

def health_check() -> dict[str, Any]:
    """
    Call GET /health. Returns the JSON response dict.
    Raises BackendError on connection failure.
    """
    try:
        resp = requests.get(
            f"{_base_url()}/health",
            timeout=_TIMEOUT_HEALTH,
        )
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError as exc:
        raise BackendError(f"Cannot reach backend at {_base_url()}") from exc
    except requests.exceptions.Timeout:
        raise BackendError("Health check timed out.")
    except requests.exceptions.HTTPError as exc:
        raise BackendError(f"Backend returned HTTP {exc.response.status_code}") from exc


def generate(
    prompt: str,
    pipeline: str,
    seed: int,
) -> dict[str, Any]:
    """
    Call POST /generate. Returns the full JSON response dict.
    Raises BackendError on failure.
    """
    try:
        resp = requests.post(
            f"{_base_url()}/generate",
            headers=_headers(),
            json={"prompt": prompt, "pipeline": pipeline, "seed": seed},
            timeout=_TIMEOUT_GENERATE,
        )
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError as exc:
        raise BackendError(f"Cannot reach backend at {_base_url()}") from exc
    except requests.exceptions.Timeout:
        raise BackendError(
            "Generation request timed out. The backend may still be loading models."
        )
    except requests.exceptions.HTTPError as exc:
        try:
            detail = exc.response.json().get("detail", exc.response.text)
        except Exception:
            detail = exc.response.text
        raise BackendError(f"Backend error ({exc.response.status_code}): {detail}") from exc


def compare(
    prompt: str,
    seed: int,
) -> dict[str, Any]:
    """
    Call POST /compare. Returns the full JSON response dict.
    Raises BackendError on failure.
    """
    try:
        resp = requests.post(
            f"{_base_url()}/compare",
            headers=_headers(),
            json={"prompt": prompt, "seed": seed},
            timeout=_TIMEOUT_COMPARE,
        )
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError as exc:
        raise BackendError(f"Cannot reach backend at {_base_url()}") from exc
    except requests.exceptions.Timeout:
        raise BackendError(
            "Compare request timed out. This mode runs both pipelines sequentially."
        )
    except requests.exceptions.HTTPError as exc:
        try:
            detail = exc.response.json().get("detail", exc.response.text)
        except Exception:
            detail = exc.response.text
        raise BackendError(f"Backend error ({exc.response.status_code}): {detail}") from exc


def b64_to_pil(b64_string: str) -> Image.Image:
    """Decode a Base64 PNG string returned by the API into a PIL Image."""
    return Image.open(io.BytesIO(base64.b64decode(b64_string)))


def generate_drafts(
    prompt: str,
    seed: int,
    count: int = 4,
) -> dict[str, Any]:
    """
    Call POST /drafts. Returns multiple rapid FastGen drafts across seeds.
    Raises BackendError on failure.
    """
    try:
        resp = requests.post(
            f"{_base_url()}/drafts",
            headers=_headers(),
            json={"prompt": prompt, "seed": seed, "count": count},
            timeout=_TIMEOUT_GENERATE,
        )
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError as exc:
        raise BackendError(f"Cannot reach backend at {_base_url()}") from exc
    except requests.exceptions.Timeout:
        raise BackendError("Draft generation timed out.")
    except requests.exceptions.HTTPError as exc:
        try:
            detail = exc.response.json().get("detail", exc.response.text)
        except Exception:
            detail = exc.response.text
        raise BackendError(f"Backend error ({exc.response.status_code}): {detail}") from exc


def reload_env() -> None:
    """
    Re-read FASTGEN_BACKEND_URL and FASTGEN_API_KEY from the process
    environment (useful after the user updates .env at runtime).
    """
    global _BACKEND_URL, _API_KEY
    _BACKEND_URL = os.environ.get("FASTGEN_BACKEND_URL", "").rstrip("/")
    _API_KEY = os.environ.get("FASTGEN_API_KEY", "")
