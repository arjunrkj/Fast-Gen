# FastGen — AI Image Generation Studio

> **Phase 4** · Distributed Streamlit + FastAPI · Stable Diffusion 1.5 + LCM-LoRA

FastGen is a benchmarked text-to-image application that demonstrates how **LCM-LoRA** (Latent Consistency Model LoRA) achieves a **5.6× speedup** over the DDIM baseline while maintaining comparable image quality.

| | Baseline | FastGen |
|---|---|---|
| Scheduler | DDIM | LCM |
| Steps | 30 | 4 |
| Guidance | 7.5 | 1.5 |
| Latency (T4) | ~4.74 s | ~0.84 s |
| **Speedup** | — | **5.63×** |

---

## Architecture

```
Your laptop (Windows)                 Google Colab (GPU)
┌────────────────────┐                ┌─────────────────────────────┐
│                    │   HTTP + JSON  │                             │
│  Streamlit UI      │◄──────────────►│  FastAPI (port 8000)        │
│  frontend/app.py   │                │  backend/app.py             │
│                    │   ngrok tunnel │                             │
└────────────────────┘                │  ┌─────────────────────┐   │
                                      │  │  model_loader.py    │   │
                                      │  │  generator.py       │   │
                                      │  │  metrics.py         │   │
                                      │  │  schemas.py         │   │
                                      │  └─────────────────────┘   │
                                      │         GPU (T4)            │
                                      └─────────────────────────────┘
```

**The laptop never runs any ML model.** It only renders the UI and sends HTTP requests.

---

## Project Structure

```
FastGen/
├── frontend/
│   ├── app.py              # Streamlit UI with animations
│   ├── api_client.py       # HTTP client (requests → FastAPI)
│   └── requirements.txt
├── backend/
│   ├── app.py              # FastAPI application
│   ├── model_loader.py     # Pipeline initialization & caching
│   ├── generator.py        # Image generation logic
│   ├── metrics.py          # Timing utilities (mirrors Phase 3 notebook)
│   ├── schemas.py          # Pydantic request/response models
│   └── requirements.txt
├── notebooks/
│   └── FastGen_Phase3_Implementation_and_Benchmark.ipynb
├── colab/
│   └── FastGen_Backend_Launcher.ipynb   # Run this in Colab
├── .env.example
├── .gitignore
└── README.md
```

---

## Quickstart

### Prerequisites

- Python 3.10+ on your Windows laptop
- Google account with access to Google Colab
- ngrok account (free) — https://dashboard.ngrok.com
- Hugging Face account (optional but recommended)

---

### Step 1 — Set up Colab Secrets

In Google Colab, click the **🔑 key icon** in the left sidebar and add:

| Secret name | Value |
|---|---|
| `NGROK_AUTHTOKEN` | Your token from https://dashboard.ngrok.com/get-started/your-authtoken |
| `FASTGEN_API_KEY` | Any strong random string (e.g. `openssl rand -hex 32`) |
| `HF_TOKEN` | *(optional)* Your Hugging Face read token |

---

### Step 2 — Start the backend in Colab

1. Open `colab/FastGen_Backend_Launcher.ipynb` in Google Colab.
2. Set the runtime to **T4 GPU**: Runtime → Change runtime type → T4 GPU.
3. Run all cells **in order** (Ctrl+F9).
4. After Step 6, copy the displayed ngrok URL, e.g.:
   ```
   https://xxxx-xx-xx-xxx-xx.ngrok-free.app
   ```

The backend takes **30–90 seconds** to load model weights on first run.
The `/health` polling cell (Step 7) will tell you when it's ready.

---

### Step 3 — Configure the local frontend

```bash
# In your IDE terminal, from the FastGen/ root:
cp .env.example .env
```

Edit `.env`:
```ini
FASTGEN_BACKEND_URL=https://xxxx-xx-xx-xxx-xx.ngrok-free.app   # from Colab Step 6
FASTGEN_API_KEY=your_strong_random_secret                        # same as Colab Secret
```

---

### Step 4 — Install frontend dependencies

```bash
cd frontend
pip install -r requirements.txt
```

---

### Step 5 — Run the Streamlit frontend

```bash
# From the frontend/ directory:
streamlit run app.py
```

The app opens at **http://localhost:8501**.

---

## Using the Application

### Single pipeline mode

1. Enter a text prompt.
2. Select **Baseline** or **FastGen** in the sidebar.
3. Set a random seed (default 42).
4. Click **✨ Generate**.
5. The generated image, inference time, and configuration are displayed.
6. Download the PNG with the download button.

### Compare Both mode

1. Select **⚖️ Compare Both** in the sidebar.
2. Enter a prompt and seed.
3. Click **✨ Generate**.
4. Both images appear side-by-side with:
   - Per-pipeline inference times.
   - Speedup factor.
   - Latency reduction percentage.
   - A bar chart comparison.

---

## API Reference

All endpoints are served by the FastAPI backend.

### `GET /health`

No authentication required.

```json
{
  "status": "ok",
  "gpu_available": true,
  "gpu_name": "Tesla T4",
  "gpu_memory_gb": 15.0,
  "baseline_loaded": true,
  "fastgen_loaded": true,
  "cuda_version": "12.2"
}
```

### `POST /generate`

**Header:** `X-API-Key: <FASTGEN_API_KEY>`

```json
{
  "prompt": "A golden dragon above snow-capped mountains",
  "pipeline": "fastgen",
  "seed": 42
}
```

Returns `image_b64` (Base64 PNG), `pipeline`, `inference_time_seconds`, and `config`.

### `POST /compare`

**Header:** `X-API-Key: <FASTGEN_API_KEY>`

```json
{
  "prompt": "A golden dragon above snow-capped mountains",
  "seed": 42
}
```

Returns both pipeline results, `speedup`, and `latency_reduction_percent`.

---

## Model Configuration

Extracted verbatim from Phase 3 notebook (Cell 6):

```python
BASE_MODEL_ID = "sd-legacy/stable-diffusion-v1-5"
LCM_LORA_ID   = "latent-consistency/lcm-lora-sdv1-5"

# Baseline
DDIM scheduler | 30 steps | guidance_scale=7.5

# FastGen
LCM scheduler | pipe.load_lora_weights(LCM_LORA_ID) | pipe.fuse_lora() | 4 steps | guidance_scale=1.5
```

Both pipelines use `torch.float16`, `use_safetensors=True`, and `vae.enable_slicing()`.

---

## Security

- API endpoints are protected by a shared API key (`X-API-Key` header).
- Tokens are read from **Colab Secrets** and local **`.env`** files — never hardcoded.
- `.env` is in `.gitignore` and is never committed.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| "Cannot reach backend" | Check that the Colab session is still running and the ngrok URL in `.env` is current. |
| "Models initializing" | Wait 60–90 seconds after starting the Colab backend, then refresh. |
| `401 Unauthorized` | Ensure `FASTGEN_API_KEY` in `.env` matches the Colab Secret exactly. |
| GPU OOM | The backend automatically swaps the FastGen pipeline to CPU when VRAM is tight. If OOM still occurs, restart the Colab runtime. |
| Slow Baseline | Expected — 30 DDIM steps take ~4–8 s on a T4. Use FastGen for speed. |

---

## Phase 3 Benchmark Results (Tesla T4)

| Metric | Value |
|---|---|
| Baseline median latency | 4.74 s |
| FastGen median latency | 0.84 s |
| Speedup | **5.63×** |
| Latency reduction | 82.23% |
| Steps reduction | 86.67% |
| Mean baseline CLIP similarity | 0.3134 |
| Mean FastGen CLIP similarity | 0.3019 |
| CLIP difference | −0.0115 (3.6%) |

> Phase 4 inference times will vary based on Colab's current GPU allocation.

---

## References

1. Luo et al. (2023). *Latent Consistency Models.* arXiv:2310.04378
2. Luo et al. (2023). *LCM-LoRA: A Universal Stable-Diffusion Acceleration Module.* arXiv:2311.05556
3. Hugging Face Diffusers — LCM-LoRA inference guide
4. Rombach et al. (2022). *High-Resolution Image Synthesis with Latent Diffusion Models.* CVPR 2022
