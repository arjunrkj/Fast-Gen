"""
frontend/app.py
────────────────
FastGen Streamlit frontend — Phase 4.

Communicates exclusively with the FastAPI backend via HTTP.
Never imports torch, diffusers, or any ML library.
Reads FASTGEN_BACKEND_URL and FASTGEN_API_KEY from environment / .env file.
"""
from __future__ import annotations

import os
import time

import streamlit as st
from dotenv import load_dotenv
from PIL import Image

# Load .env on startup (safe if file missing)
load_dotenv()

import api_client
from api_client import BackendError

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE CONFIG  (must be first Streamlit call)
# ══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="FastGen — AI Image Studio",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ══════════════════════════════════════════════════════════════════════════════
#  GLOBAL CSS  — dark glass-morphism theme + animations
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
/* ── Google Fonts ───────────────────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Space+Grotesk:wght@400;600;700&display=swap');

/* ── Root variables ─────────────────────────────────────────────── */
:root {
  --bg-dark:       #0d0f1a;
  --bg-panel:      #13162a;
  --bg-glass:      rgba(255,255,255,0.04);
  --accent:        #7c5cfc;
  --accent-light:  #a78bfa;
  --accent-glow:   rgba(124,92,252,0.35);
  --teal:          #22d3ee;
  --teal-glow:     rgba(34,211,238,0.3);
  --green:         #4ade80;
  --red:           #f87171;
  --text-primary:  #f1f5f9;
  --text-muted:    #94a3b8;
  --border:        rgba(255,255,255,0.08);
  --radius:        16px;
}

/* ── App shell ─────────────────────────────────────────────────── */
html, body, [data-testid="stAppViewContainer"] {
  background: var(--bg-dark) !important;
  font-family: 'Inter', sans-serif;
  color: var(--text-primary);
}
[data-testid="stSidebar"] {
  background: var(--bg-panel) !important;
  border-right: 1px solid var(--border);
}
[data-testid="stHeader"] { background: transparent !important; }
footer { visibility: hidden; }

/* ── Animated gradient hero banner ────────────────────────────── */
@keyframes gradientShift {
  0%   { background-position: 0% 50%; }
  50%  { background-position: 100% 50%; }
  100% { background-position: 0% 50%; }
}
.hero-banner {
  background: linear-gradient(135deg, #1e1b4b, #312e81, #0f172a, #1e3a5f, #0f172a);
  background-size: 400% 400%;
  animation: gradientShift 10s ease infinite;
  border-radius: var(--radius);
  padding: 2.5rem 2rem 2rem;
  margin-bottom: 1.5rem;
  border: 1px solid var(--border);
  position: relative;
  overflow: hidden;
}
.hero-banner::before {
  content: '';
  position: absolute;
  inset: 0;
  background: radial-gradient(ellipse at 20% 50%, var(--accent-glow) 0%, transparent 60%),
              radial-gradient(ellipse at 80% 20%, var(--teal-glow) 0%, transparent 50%);
  pointer-events: none;
}
.hero-title {
  font-family: 'Space Grotesk', sans-serif;
  font-size: 2.6rem;
  font-weight: 700;
  letter-spacing: -0.5px;
  margin: 0;
  background: linear-gradient(90deg, #fff 0%, var(--accent-light) 50%, var(--teal) 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
.hero-sub {
  margin-top: 0.5rem;
  font-size: 1.0rem;
  color: var(--text-muted);
  font-weight: 400;
}
.hero-badges { margin-top: 1rem; display: flex; gap: 0.5rem; flex-wrap: wrap; }
.badge {
  padding: 0.25rem 0.75rem;
  border-radius: 999px;
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.5px;
  text-transform: uppercase;
}
.badge-purple { background: rgba(124,92,252,0.2); color: var(--accent-light); border: 1px solid rgba(124,92,252,0.4); }
.badge-teal   { background: rgba(34,211,238,0.15); color: var(--teal); border: 1px solid rgba(34,211,238,0.3); }
.badge-green  { background: rgba(74,222,128,0.15); color: var(--green); border: 1px solid rgba(74,222,128,0.3); }

/* ── Status pill ──────────────────────────────────────────────── */
@keyframes pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(74,222,128,0.6); }
  50%       { box-shadow: 0 0 0 6px rgba(74,222,128,0); }
}
.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.3rem 0.9rem;
  border-radius: 999px;
  font-size: 0.8rem;
  font-weight: 600;
}
.status-ok   { background: rgba(74,222,128,0.12); color: var(--green);  border: 1px solid rgba(74,222,128,0.35); }
.status-err  { background: rgba(248,113,113,0.12); color: var(--red);   border: 1px solid rgba(248,113,113,0.35); }
.status-warn { background: rgba(251,191,36,0.12);  color: #fbbf24;      border: 1px solid rgba(251,191,36,0.35); }
.dot-animate { width: 8px; height: 8px; border-radius: 50%; background: var(--green); animation: pulse 1.5s infinite; }

/* ── Glass cards ─────────────────────────────────────────────── */
.glass-card {
  background: var(--bg-glass);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.25rem 1.5rem;
  margin-bottom: 1rem;
  backdrop-filter: blur(10px);
}
.card-label {
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 1px;
  text-transform: uppercase;
  color: var(--text-muted);
  margin-bottom: 0.4rem;
}
.metric-value {
  font-family: 'Space Grotesk', sans-serif;
  font-size: 1.9rem;
  font-weight: 700;
  color: var(--text-primary);
}
.metric-unit {
  font-size: 0.85rem;
  color: var(--text-muted);
  margin-left: 0.3rem;
}

/* ── Speedup highlight ───────────────────────────────────────── */
@keyframes countUp {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: translateY(0); }
}
.speedup-box {
  background: linear-gradient(135deg, rgba(124,92,252,0.15), rgba(34,211,238,0.1));
  border: 1px solid rgba(124,92,252,0.3);
  border-radius: var(--radius);
  padding: 1.5rem;
  text-align: center;
  animation: countUp 0.6s ease;
}
.speedup-number {
  font-family: 'Space Grotesk', sans-serif;
  font-size: 3.2rem;
  font-weight: 700;
  background: linear-gradient(90deg, var(--accent-light), var(--teal));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
.speedup-label { color: var(--text-muted); font-size: 0.9rem; margin-top: 0.2rem; }

/* ── Image reveal animation ──────────────────────────────────── */
@keyframes revealUp {
  from { opacity: 0; transform: translateY(20px) scale(0.98); }
  to   { opacity: 1; transform: translateY(0) scale(1); }
}
.img-reveal { animation: revealUp 0.55s cubic-bezier(0.16,1,0.3,1); }

/* ── Progress shimmer ────────────────────────────────────────── */
@keyframes shimmer {
  0%   { background-position: -400px 0; }
  100% { background-position: 400px 0; }
}
.shimmer-bar {
  height: 4px;
  border-radius: 2px;
  background: linear-gradient(90deg, var(--bg-glass) 25%, var(--accent) 50%, var(--bg-glass) 75%);
  background-size: 400px 4px;
  animation: shimmer 1.4s infinite linear;
  margin: 0.5rem 0 1rem;
}

/* ── Buttons ─────────────────────────────────────────────────── */
.stButton > button {
  background: linear-gradient(135deg, var(--accent), #5b21b6) !important;
  color: #fff !important;
  border: none !important;
  border-radius: 10px !important;
  font-weight: 600 !important;
  font-size: 1rem !important;
  padding: 0.65rem 2rem !important;
  transition: all 0.2s ease !important;
  letter-spacing: 0.3px;
  box-shadow: 0 4px 20px var(--accent-glow) !important;
}
.stButton > button:hover {
  transform: translateY(-2px) !important;
  box-shadow: 0 8px 30px var(--accent-glow) !important;
  background: linear-gradient(135deg, #9d79ff, var(--accent)) !important;
}
.stButton > button:active { transform: translateY(0) !important; }

/* ── Inputs ──────────────────────────────────────────────────── */
.stTextArea textarea, .stTextInput input, .stNumberInput input {
  background: rgba(255,255,255,0.05) !important;
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
  color: var(--text-primary) !important;
  font-family: 'Inter', sans-serif !important;
  transition: border-color 0.2s ease !important;
}
.stTextArea textarea:focus, .stTextInput input:focus, .stNumberInput input:focus {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 2px var(--accent-glow) !important;
}

/* ── Radio buttons ───────────────────────────────────────────── */
.stRadio > div { gap: 0.5rem !important; }
.stRadio label {
  background: rgba(255,255,255,0.04) !important;
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
  padding: 0.5rem 1rem !important;
  transition: all 0.2s ease !important;
  cursor: pointer !important;
}
.stRadio label:hover { border-color: var(--accent) !important; background: rgba(124,92,252,0.08) !important; }

/* ── Divider ─────────────────────────────────────────────────── */
hr { border-color: var(--border) !important; margin: 1rem 0 !important; }

/* ── Error / warning boxes ───────────────────────────────────── */
.stAlert { border-radius: var(--radius) !important; }

/* ── Spinner override ────────────────────────────────────────── */
.stSpinner > div { border-top-color: var(--accent) !important; }

/* ── Section headers ─────────────────────────────────────────── */
.section-header {
  font-family: 'Space Grotesk', sans-serif;
  font-size: 1.1rem;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 0.75rem;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}
.section-header::after {
  content: '';
  flex: 1;
  height: 1px;
  background: var(--border);
}

/* ── Comparison image labels ─────────────────────────────────── */
.pipeline-label {
  font-size: 0.78rem;
  font-weight: 600;
  letter-spacing: 0.5px;
  text-transform: uppercase;
  margin-bottom: 0.4rem;
  padding: 0.25rem 0.6rem;
  border-radius: 6px;
  display: inline-block;
}
.label-baseline { background: rgba(99,102,241,0.2); color: #a5b4fc; }
.label-fastgen  { background: rgba(34,211,238,0.15); color: var(--teal); }

/* ── Sidebar labels ──────────────────────────────────────────── */
[data-testid="stSidebar"] .stMarkdown h3 {
  font-family: 'Space Grotesk', sans-serif;
  font-size: 0.95rem;
  color: var(--text-muted);
  letter-spacing: 1px;
  text-transform: uppercase;
}
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def _fmt_time(seconds: float) -> str:
    return f"{seconds:.2f}s"


def _check_backend() -> dict | None:
    """Return health dict or None on error. Caches for 10 s."""
    try:
        api_client.reload_env()
        return api_client.health_check()
    except BackendError:
        return None


# ══════════════════════════════════════════════════════════════════════════════
#  SESSION STATE
# ══════════════════════════════════════════════════════════════════════════════
if "last_result" not in st.session_state:
    st.session_state.last_result = None
if "last_compare" not in st.session_state:
    st.session_state.last_compare = None
if "health" not in st.session_state:
    st.session_state.health = None
if "health_ts" not in st.session_state:
    st.session_state.health_ts = 0.0


# ══════════════════════════════════════════════════════════════════════════════
#  SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    # Logo area
    st.markdown("""
    <div style="text-align:center; padding: 1rem 0 1.5rem;">
      <div style="font-family:'Space Grotesk',sans-serif; font-size:1.6rem; font-weight:700;
                  background:linear-gradient(90deg,#a78bfa,#22d3ee);
                  -webkit-background-clip:text; -webkit-text-fill-color:transparent;
                  background-clip:text;">⚡ FastGen</div>
      <div style="color:#64748b; font-size:0.75rem; margin-top:0.2rem;">Phase 4 · LCM-LoRA Studio</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="section-header">🔌 Backend</div>', unsafe_allow_html=True)

    # Backend URL display
    backend_url = os.environ.get("FASTGEN_BACKEND_URL", "not set")
    st.markdown(f"""
    <div class="glass-card" style="padding:0.75rem 1rem;">
      <div class="card-label">Endpoint</div>
      <div style="font-size:0.78rem; color:#94a3b8; word-break:break-all;">{backend_url}</div>
    </div>
    """, unsafe_allow_html=True)

    # Health check
    now = time.time()
    if now - st.session_state.health_ts > 10:
        st.session_state.health = _check_backend()
        st.session_state.health_ts = now

    health = st.session_state.health
    if health and health.get("status") == "ok":
        gpu_name = health.get("gpu_name", "unknown")
        gpu_mem  = health.get("gpu_memory_gb", "?")
        st.markdown(f"""
        <div style="margin-bottom:0.75rem;">
          <span class="status-pill status-ok">
            <span class="dot-animate"></span> Connected
          </span>
        </div>
        <div class="glass-card" style="padding:0.75rem 1rem;">
          <div class="card-label">GPU</div>
          <div style="font-size:0.85rem; color:#f1f5f9; font-weight:500;">{gpu_name}</div>
          <div style="font-size:0.75rem; color:#94a3b8;">{gpu_mem} GB VRAM</div>
        </div>
        """, unsafe_allow_html=True)
    elif health and health.get("status") == "initializing":
        st.markdown('<span class="status-pill status-warn">⏳ Initializing models…</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="status-pill status-err">✕ Offline</span>', unsafe_allow_html=True)
        st.caption("Set FASTGEN_BACKEND_URL in your .env file and start the Colab backend.")

    if st.button("↺ Refresh Status", use_container_width=True):
        st.session_state.health_ts = 0.0
        st.rerun()

    st.markdown("---")
    st.markdown('<div class="section-header">⚙️ Generation</div>', unsafe_allow_html=True)

    pipeline_choice = st.radio(
        "Pipeline",
        options=["baseline", "fastgen", "compare"],
        format_func=lambda x: {
            "baseline": "🎨 Baseline  (SD 1.5 + DDIM, 30 steps)",
            "fastgen":  "⚡ FastGen  (LCM-LoRA, 4 steps)",
            "compare":  "⚖️ Compare Both",
        }[x],
        index=1,
        label_visibility="collapsed",
    )

    seed = st.number_input("Random Seed", min_value=0, max_value=4_294_967_295, value=42, step=1)

    st.markdown("---")
    st.markdown("""
    <div style="color:#475569; font-size:0.72rem; line-height:1.6;">
      <b style="color:#64748b;">Baseline</b> · SD 1.5 · DDIM · 30 steps · CFG 7.5<br>
      <b style="color:#64748b;">FastGen</b> · SD 1.5 · LCM-LoRA · 4 steps · CFG 1.5
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN AREA
# ══════════════════════════════════════════════════════════════════════════════

# ── Hero banner ──
st.markdown("""
<div class="hero-banner">
  <div class="hero-title">⚡ FastGen AI Image Studio</div>
  <div class="hero-sub">
    Stable Diffusion 1.5 &nbsp;·&nbsp; LCM-LoRA acceleration &nbsp;·&nbsp;
    Colab GPU inference &nbsp;·&nbsp; Phase 4
  </div>
  <div class="hero-badges">
    <span class="badge badge-purple">SD 1.5</span>
    <span class="badge badge-teal">LCM-LoRA</span>
    <span class="badge badge-green">5.6× Speedup</span>
  </div>
</div>
""", unsafe_allow_html=True)

# ── Prompt input ──
st.markdown('<div class="section-header">✍️ Prompt</div>', unsafe_allow_html=True)
prompt = st.text_area(
    "prompt_input",
    placeholder="A majestic golden dragon soaring above snow-capped mountains at sunset, cinematic lighting, 8k …",
    height=100,
    label_visibility="collapsed",
)

# ── Generate button ──
col_btn, col_info = st.columns([1, 3])
with col_btn:
    generate_clicked = st.button("✨ Generate", use_container_width=True)
with col_info:
    mode_labels = {
        "baseline": "🎨 Baseline — 30 inference steps via DDIM",
        "fastgen":  "⚡ FastGen — 4 inference steps via LCM-LoRA",
        "compare":  "⚖️ Compare Both — runs pipelines sequentially",
    }
    st.markdown(
        f'<div style="padding-top:0.6rem; color:#64748b; font-size:0.85rem;">{mode_labels[pipeline_choice]}</div>',
        unsafe_allow_html=True,
    )

# ── Action ────────────────────────────────────────────────────────────────────
if generate_clicked:
    if not prompt.strip():
        st.warning("Please enter a prompt before generating.")
        st.stop()

    if not health or health.get("status") not in ("ok",):
        st.error("Backend is not reachable. Start the Colab backend first.")
        st.stop()

    # Shimmer progress bar
    st.markdown('<div class="shimmer-bar"></div>', unsafe_allow_html=True)

    if pipeline_choice == "compare":
        with st.spinner("⚡ Running Baseline + FastGen on Colab GPU…"):
            try:
                result = api_client.compare(prompt=prompt.strip(), seed=int(seed))
                st.session_state.last_compare = result
                st.session_state.last_result = None
            except BackendError as e:
                st.error(f"❌ {e}")
                st.stop()
    else:
        label = "Baseline" if pipeline_choice == "baseline" else "FastGen"
        with st.spinner(f"⚡ Generating with {label} on Colab GPU…"):
            try:
                result = api_client.generate(
                    prompt=prompt.strip(),
                    pipeline=pipeline_choice,
                    seed=int(seed),
                )
                st.session_state.last_result = result
                st.session_state.last_compare = None
            except BackendError as e:
                st.error(f"❌ {e}")
                st.stop()


# ══════════════════════════════════════════════════════════════════════════════
#  RESULTS — SINGLE
# ══════════════════════════════════════════════════════════════════════════════
if st.session_state.last_result:
    res = st.session_state.last_result
    img = api_client.b64_to_pil(res["image_b64"])
    cfg = res["config"]
    elapsed = res["inference_time_seconds"]
    pl_name = res["pipeline"].capitalize()

    st.markdown(f'<div class="section-header">🖼️ Result — {pl_name}</div>', unsafe_allow_html=True)

    col_img, col_meta = st.columns([3, 2])

    with col_img:
        st.markdown('<div class="img-reveal">', unsafe_allow_html=True)
        st.image(img, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with col_meta:
        st.markdown(f"""
        <div class="glass-card">
          <div class="card-label">Inference Time</div>
          <div class="metric-value">{elapsed:.2f}<span class="metric-unit">s</span></div>
        </div>
        <div class="glass-card">
          <div class="card-label">Configuration</div>
          <div style="font-size:0.82rem; color:#94a3b8; line-height:1.8;">
            <b style="color:#f1f5f9;">Pipeline</b> &nbsp; {cfg['pipeline'] if 'pipeline' in cfg else res['pipeline']}<br>
            <b style="color:#f1f5f9;">Scheduler</b> &nbsp; {cfg['scheduler']}<br>
            <b style="color:#f1f5f9;">Steps</b> &nbsp; {cfg['steps']}<br>
            <b style="color:#f1f5f9;">Guidance</b> &nbsp; {cfg['guidance_scale']}<br>
            <b style="color:#f1f5f9;">Seed</b> &nbsp; {cfg['seed']}<br>
            <b style="color:#f1f5f9;">Size</b> &nbsp; {cfg['image_width']}×{cfg['image_height']}
          </div>
        </div>
        """, unsafe_allow_html=True)

        if cfg.get("lora_adapter"):
            st.markdown(f"""
            <div class="glass-card">
              <div class="card-label">LoRA Adapter</div>
              <div style="font-size:0.78rem; color:#22d3ee; word-break:break-all;">{cfg['lora_adapter']}</div>
            </div>
            """, unsafe_allow_html=True)

        # Download button
        import io as _io
        buf = _io.BytesIO()
        img.save(buf, format="PNG")
        st.download_button(
            label="⬇ Download PNG",
            data=buf.getvalue(),
            file_name=f"fastgen_{res['pipeline']}_seed{cfg['seed']}.png",
            mime="image/png",
            use_container_width=True,
        )


# ══════════════════════════════════════════════════════════════════════════════
#  RESULTS — COMPARE
# ══════════════════════════════════════════════════════════════════════════════
if st.session_state.last_compare:
    cmp = st.session_state.last_compare

    b_img  = api_client.b64_to_pil(cmp["baseline"]["image_b64"])
    f_img  = api_client.b64_to_pil(cmp["fastgen"]["image_b64"])
    b_time = cmp["baseline"]["inference_time_seconds"]
    f_time = cmp["fastgen"]["inference_time_seconds"]
    speedup = cmp["speedup"]
    reduction = cmp["latency_reduction_percent"]

    st.markdown('<div class="section-header">⚖️ Comparison Results</div>', unsafe_allow_html=True)

    # Speedup banner
    st.markdown(f"""
    <div class="speedup-box">
      <div class="speedup-number">{speedup:.2f}×</div>
      <div class="speedup-label">speedup &nbsp;·&nbsp; {reduction:.1f}% latency reduction</div>
    </div>
    """, unsafe_allow_html=True)

    # Side-by-side images
    col_b, col_f = st.columns(2)

    with col_b:
        st.markdown('<span class="pipeline-label label-baseline">🎨 Baseline · DDIM · 30 steps</span>', unsafe_allow_html=True)
        st.markdown('<div class="img-reveal">', unsafe_allow_html=True)
        st.image(b_img, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown(f"""
        <div class="glass-card" style="margin-top:0.5rem;">
          <div class="card-label">Inference Time</div>
          <div class="metric-value">{b_time:.2f}<span class="metric-unit">s</span></div>
        </div>
        """, unsafe_allow_html=True)
        import io as _io2
        buf_b = _io2.BytesIO()
        b_img.save(buf_b, format="PNG")
        st.download_button("⬇ Baseline PNG", data=buf_b.getvalue(),
                           file_name=f"baseline_seed{cmp['seed']}.png", mime="image/png",
                           use_container_width=True, key="dl_baseline")

    with col_f:
        st.markdown('<span class="pipeline-label label-fastgen">⚡ FastGen · LCM-LoRA · 4 steps</span>', unsafe_allow_html=True)
        st.markdown('<div class="img-reveal">', unsafe_allow_html=True)
        st.image(f_img, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown(f"""
        <div class="glass-card" style="margin-top:0.5rem;">
          <div class="card-label">Inference Time</div>
          <div class="metric-value" style="color:#22d3ee;">{f_time:.2f}<span class="metric-unit">s</span></div>
        </div>
        """, unsafe_allow_html=True)
        buf_f = _io2.BytesIO()
        f_img.save(buf_f, format="PNG")
        st.download_button("⬇ FastGen PNG", data=buf_f.getvalue(),
                           file_name=f"fastgen_seed{cmp['seed']}.png", mime="image/png",
                           use_container_width=True, key="dl_fastgen")

    # Latency bar chart
    import io as _io3
    st.markdown('<div class="section-header" style="margin-top:1.5rem;">📊 Latency Comparison</div>', unsafe_allow_html=True)

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import matplotlib.patches as mpatches
        import numpy as np

        fig, ax = plt.subplots(figsize=(7, 3.2))
        fig.patch.set_facecolor("#13162a")
        ax.set_facecolor("#13162a")

        pipelines = ["Baseline\n(DDIM, 30 steps)", "FastGen\n(LCM-LoRA, 4 steps)"]
        times = [b_time, f_time]
        colors = ["#6366f1", "#22d3ee"]
        bars = ax.barh(pipelines, times, color=colors, height=0.45,
                       edgecolor="none", zorder=3)

        for bar, t in zip(bars, times):
            ax.text(t + 0.05, bar.get_y() + bar.get_height() / 2,
                    f"{t:.2f}s", va="center", ha="left",
                    color="#f1f5f9", fontsize=11, fontweight="bold")

        ax.set_xlabel("Seconds (lower is better)", color="#94a3b8", fontsize=9)
        ax.tick_params(colors="#f1f5f9", labelsize=10)
        ax.spines[:].set_visible(False)
        ax.xaxis.grid(True, color="#1e293b", linewidth=0.8, zorder=0)
        ax.set_axisbelow(True)
        ax.set_xlim(0, max(times) * 1.25)
        plt.tight_layout()

        buf_chart = _io3.BytesIO()
        plt.savefig(buf_chart, format="png", dpi=150, facecolor=fig.get_facecolor())
        plt.close(fig)
        buf_chart.seek(0)
        st.image(buf_chart, use_container_width=True)
    except Exception:
        st.info(f"Baseline: {b_time:.2f}s  |  FastGen: {f_time:.2f}s  |  Speedup: {speedup:.2f}×")


# ── Empty state ──
if not st.session_state.last_result and not st.session_state.last_compare and not generate_clicked:
    st.markdown("""
    <div style="text-align:center; padding: 3rem 1rem; color: #334155;">
      <div style="font-size:4rem; margin-bottom:1rem;">🎨</div>
      <div style="font-size:1.1rem; font-weight:500; color:#475569;">Enter a prompt and click Generate</div>
      <div style="font-size:0.85rem; margin-top:0.5rem;">
        Your generated image will appear here
      </div>
    </div>
    """, unsafe_allow_html=True)
