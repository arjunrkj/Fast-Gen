# FastGen

Distributed text-to-image application comparing **Stable Diffusion 1.5 (DDIM, 30 steps)** against **FastGen (LCM-LoRA, 4 steps)**.

- **Frontend:** Streamlit running locally on your machine.
- **Backend:** FastAPI running on a Google Colab GPU, exposed via ngrok.

---

## Hybrid Draft & Refine Workflow

Standard diffusion forces users to wait 30 steps (~5 seconds per image) on every trial-and-error prompt or random seed, wasting GPU compute on discarded compositions.

FastGen introduces a **two-stage Hybrid Draft & Refine** mode:
1. **Rapid Drafting:** Uses FastGen (4-step LCM-LoRA) to generate 4 candidate compositions across consecutive seeds in ~3 seconds total instead of ~19 seconds.
2. **Selective Refinement:** Runs the 30-step DDIM Baseline only on the user's chosen winning seed, combining fast creative exploration with full-detail output.

---

## Project Structure

```
FastGen/
├── backend/         # FastAPI server, model loader, generator, metrics, schemas
├── frontend/        # Streamlit UI and HTTP API client
├── colab/           # FastGen_Backend_Launcher.ipynb (run on Google Colab)
├── notebooks/       # Original Phase 3 benchmark notebook
├── .env.example     # Environment variable template
└── README.md
```

---

## How to Run

### 1. Add Secrets in Google Colab

Open `colab/FastGen_Backend_Launcher.ipynb` in Google Colab, click the **Secrets** (key icon) in the left sidebar, and add:

| Secret | Description |
|---|---|
| `NGROK_AUTHTOKEN` | Your ngrok auth token from https://dashboard.ngrok.com/get-started/your-authtoken |
| `FASTGEN_API_KEY` | Any strong random string (must match your local `.env` file) |
| `HF_TOKEN` | Optional Hugging Face read token |

Enable **Notebook access** for each secret.

### 2. Start the Backend in Colab

1. Set the Colab runtime to **T4 GPU** (`Runtime -> Change runtime type -> T4 GPU`).
2. Run Cells 1 through 7 in order.
3. Copy the public ngrok URL printed in Step 6 (for example, `https://xxxx.ngrok-free.app`).
4. Wait for Step 7 to report `status=ok` (first run takes 30-90 seconds to download weights).
5. Keep the Colab session open. Only run Step 9 when you want to shut down the backend.

### 3. Configure Environment Variables Locally

From the `FastGen/` root directory, copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

Edit `.env`:

```ini
FASTGEN_BACKEND_URL=https://xxxx.ngrok-free.app
FASTGEN_API_KEY=your_same_random_secret
```

### 4. Start the Streamlit Frontend

```powershell
cd frontend
pip install -r requirements.txt
streamlit run app.py
```

Open http://localhost:8501 in your browser.

---

## API Endpoints

- `GET /health` — Backend readiness and GPU information.
- `POST /generate` — Generate an image using `baseline` or `fastgen` (requires `X-API-Key` header).
- `POST /compare` — Run both pipelines sequentially with the same prompt and seed (requires `X-API-Key` header).
- `POST /drafts` — Generate multiple rapid FastGen drafts across consecutive seeds for Hybrid Draft & Refine mode (requires `X-API-Key` header).
