"""
backend/modal_app.py
─────────────────────
Serverless 24/7 deployment wrapper for FastGen on Modal (https://modal.com).

Provides a permanent HTTPS endpoint on a T4 GPU that scales to zero when idle
(costing $0 while unused) and wakes up automatically on incoming requests.

Deploy:
    pip install modal
    modal setup
    modal secret create fastgen-secrets FASTGEN_API_KEY=<your_key>
    modal deploy backend/modal_app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import modal

_BACKEND_DIR = Path(__file__).resolve().parent

app = modal.App("fastgen-api")

# Persistent volume so Hugging Face model weights are cached across cold starts
hf_cache = modal.Volume.from_name("fastgen-hf-cache", create_if_missing=True)

image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install(
        "fastapi==0.111.0",
        "uvicorn[standard]==0.29.0",
        "python-multipart==0.0.9",
        "pydantic>=2.7.0",
        "torch>=2.2.0",
        "diffusers>=0.27.0",
        "transformers>=4.40.0",
        "accelerate>=0.29.0",
        "peft>=0.10.0",
        "safetensors>=0.4.3",
        "Pillow>=10.0.0",
        "huggingface_hub>=0.22.0",
    )
    .add_local_dir(str(_BACKEND_DIR), remote_path="/root/backend")
)


@app.function(
    image=image,
    gpu="T4",
    volumes={"/root/.cache/huggingface": hf_cache},
    secrets=[modal.Secret.from_name("fastgen-secrets")],
    scaledown_window=120,
    timeout=600,
)
@modal.asgi_app()
def fastapi_entrypoint():
    sys.path.insert(0, "/root/backend")
    from app import app as fastapi_app

    return fastapi_app
