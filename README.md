# FastGen

Distributed text-to-image application comparing **Stable Diffusion 1.5 (DDIM, 30 steps)** against **FastGen (LCM-LoRA, 4 steps)**.

- **Frontend:** Streamlit (local or Streamlit Community Cloud).
- **Backend:** FastAPI on GPU (Google Colab + ngrok, or 24/7 serverless on Modal).

---

## Project Structure

```
FastGen/
├── backend/         # FastAPI server, model loader, generator, metrics, schemas, modal_app.py
├── frontend/        # Streamlit UI and HTTP API client
├── colab/           # FastGen_Backend_Launcher.ipynb (run on Google Colab)
├── notebooks/       # Original Phase 3 benchmark notebook
├── .env.example     # Environment variable template
└── README.md
```

---

## Option A: Run Locally + Google Colab GPU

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

## Option B: 24/7 Free Deployment (Modal + Streamlit Community Cloud)

Modal provides a permanent HTTPS endpoint on a T4 GPU that scales to zero when idle (covered by its free monthly starter credits for low usage).

### 1. Deploy the Backend to Modal

```powershell
pip install modal
modal setup
modal secret create fastgen-secrets FASTGEN_API_KEY=your_same_random_secret
modal deploy backend/modal_app.py
```

Copy the permanent `https://...modal.run` URL printed after deployment.

### 2. Deploy the Frontend to Streamlit Community Cloud

1. Go to https://share.streamlit.io and connect your GitHub repository (`arjunrkj/Fast-Gen`).
2. Set **Main file path** to `frontend/app.py`.
3. In **Advanced settings -> Secrets**, add:

```toml
FASTGEN_BACKEND_URL = "https://your-app--fastgen-api-fastapi-entrypoint.modal.run"
FASTGEN_API_KEY = "your_same_random_secret"
```

4. Click **Deploy**.

---

## API Endpoints

- `GET /health` — Backend readiness and GPU information.
- `POST /generate` — Generate an image using `baseline` or `fastgen` (requires `X-API-Key` header).
- `POST /compare` — Run both pipelines sequentially with the same prompt and seed (requires `X-API-Key` header).
