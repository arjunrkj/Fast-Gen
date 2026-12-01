"""
frontend/app.py
────────────────
FastGen Streamlit frontend — GTA 6 theme edition.
"""
from __future__ import annotations

import io as _io
import os
import time

import streamlit as st
from dotenv import load_dotenv
from PIL import Image

load_dotenv()

import api_client
from api_client import BackendError

# ══════════════════════════════════════════════════════════════════════════════
#  PAGE CONFIG
# ══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="FastGen — AI Image Studio",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ══════════════════════════════════════════════════════════════════════════════
#  GTA 6 THEME CSS
#  Palette: deep violet-black bg · hot pink accent · cyan/turquoise secondary
#           neon lime highlight · coral orange tertiary
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Space+Grotesk:wght@400;600;700&display=swap');

:root {
  --bg-dark:       #0d0019;
  --bg-panel:      #180030;
  --bg-glass:      rgba(255,0,110,0.04);
  --accent:        #ff006e;
  --accent-light:  #ff4ecd;
  --accent-glow:   rgba(255,0,110,0.40);
  --cyan:          #00f5d4;
  --cyan-glow:     rgba(0,245,212,0.30);
  --lime:          #c8ff00;
  --coral:         #ff6b35;
  --green:         #00f5a0;
  --red:           #ff4444;
  --text-primary:  #fdf0ff;
  --text-muted:    #b48ec0;
  --border:        rgba(255,0,110,0.15);
  --radius:        16px;
}

/* ── App shell ─────────────────────────────────────────────────────── */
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

/* ── Animated hero banner ───────────────────────────────────────────── */
@keyframes gradientShift {
  0%   { background-position: 0% 50%; }
  50%  { background-position: 100% 50%; }
  100% { background-position: 0% 50%; }
}
.hero-banner {
  background: linear-gradient(135deg,
    #1a003a, #33003d, #0d0019, #2a001a, #001a2e, #0d0019);
  background-size: 400% 400%;
  animation: gradientShift 10s ease infinite;
  border-radius: var(--radius);
  padding: 2.5rem 2rem 2rem;
  margin-bottom: 1.5rem;
  border: 1px solid rgba(255,0,110,0.25);
  position: relative;
  overflow: hidden;
}
.hero-banner::before {
  content: '';
  position: absolute;
  inset: 0;
  background:
    radial-gradient(ellipse at 15% 60%, rgba(255,0,110,0.30) 0%, transparent 55%),
    radial-gradient(ellipse at 85% 20%, rgba(0,245,212,0.20) 0%, transparent 50%),
    radial-gradient(ellipse at 50% 100%, rgba(200,255,0,0.10) 0%, transparent 50%);
  pointer-events: none;
}
.hero-title {
  font-family: 'Space Grotesk', sans-serif;
  font-size: 2.6rem;
  font-weight: 700;
  letter-spacing: -0.5px;
  margin: 0;
  background: linear-gradient(90deg, #fff 0%, #ff4ecd 40%, #00f5d4 75%, #c8ff00 100%);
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
.badge-pink  { background: rgba(255,0,110,0.18); color: #ff4ecd; border: 1px solid rgba(255,0,110,0.40); }
.badge-cyan  { background: rgba(0,245,212,0.12); color: var(--cyan); border: 1px solid rgba(0,245,212,0.30); }
.badge-lime  { background: rgba(200,255,0,0.12); color: var(--lime); border: 1px solid rgba(200,255,0,0.30); }

/* ── Status pill ────────────────────────────────────────────────────── */
@keyframes pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(0,245,160,0.6); }
  50%       { box-shadow: 0 0 0 6px rgba(0,245,160,0); }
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
.status-ok   { background: rgba(0,245,160,0.10); color: var(--green);  border: 1px solid rgba(0,245,160,0.35); }
.status-err  { background: rgba(255,68,68,0.12); color: var(--red);    border: 1px solid rgba(255,68,68,0.35); }
.status-warn { background: rgba(200,255,0,0.10); color: var(--lime);   border: 1px solid rgba(200,255,0,0.30); }
.dot-animate { width: 8px; height: 8px; border-radius: 50%; background: var(--green); animation: pulse 1.5s infinite; }

/* ── Glass cards ────────────────────────────────────────────────────── */
.glass-card {
  background: rgba(255,0,110,0.04);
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

/* ── Speedup highlight ──────────────────────────────────────────────── */
@keyframes countUp {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: translateY(0); }
}
.speedup-box {
  background: linear-gradient(135deg, rgba(255,0,110,0.12), rgba(0,245,212,0.08));
  border: 1px solid rgba(255,0,110,0.30);
  border-radius: var(--radius);
  padding: 1.5rem;
  text-align: center;
  animation: countUp 0.6s ease;
}
.speedup-number {
  font-family: 'Space Grotesk', sans-serif;
  font-size: 3.2rem;
  font-weight: 700;
  background: linear-gradient(90deg, var(--accent-light), var(--cyan), var(--lime));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
.speedup-label { color: var(--text-muted); font-size: 0.9rem; margin-top: 0.2rem; }

/* ── Image reveal ───────────────────────────────────────────────────── */
@keyframes revealUp {
  from { opacity: 0; transform: translateY(20px) scale(0.98); }
  to   { opacity: 1; transform: translateY(0) scale(1); }
}
.img-reveal { animation: revealUp 0.55s cubic-bezier(0.16,1,0.3,1); }

/* ── Shimmer loading bar ────────────────────────────────────────────── */
@keyframes shimmer {
  0%   { background-position: -400px 0; }
  100% { background-position: 400px 0; }
}
.shimmer-bar {
  height: 3px;
  border-radius: 2px;
  background: linear-gradient(90deg,
    rgba(255,0,110,0.1) 25%,
    var(--accent) 50%,
    rgba(0,245,212,0.6) 65%,
    rgba(255,0,110,0.1) 75%);
  background-size: 400px 3px;
  animation: shimmer 1.2s infinite linear;
  margin: 0.5rem 0 1rem;
}

/* ── Buttons ────────────────────────────────────────────────────────── */
.stButton > button {
  background: linear-gradient(135deg, var(--accent), #8b004a) !important;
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
  background: linear-gradient(135deg, #ff3d8a, var(--accent)) !important;
}
.stButton > button:active { transform: translateY(0) !important; }

/* ── Download button ────────────────────────────────────────────────── */
[data-testid="stDownloadButton"] > button {
  background: rgba(0,245,212,0.08) !important;
  color: var(--cyan) !important;
  border: 1px solid rgba(0,245,212,0.30) !important;
  border-radius: 10px !important;
  font-weight: 600 !important;
  transition: all 0.2s ease !important;
  box-shadow: none !important;
}
[data-testid="stDownloadButton"] > button:hover {
  background: rgba(0,245,212,0.14) !important;
  transform: translateY(-1px) !important;
}

/* ── Inputs ─────────────────────────────────────────────────────────── */
.stTextArea textarea, .stTextInput input, .stNumberInput input {
  background: rgba(255,0,110,0.05) !important;
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
  color: var(--text-primary) !important;
  transition: border-color 0.2s ease !important;
}
.stTextArea textarea:focus, .stTextInput input:focus, .stNumberInput input:focus {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 2px var(--accent-glow) !important;
}

/* ── Radio ──────────────────────────────────────────────────────────── */
.stRadio > div { gap: 0.5rem !important; }
.stRadio label {
  background: rgba(255,0,110,0.04) !important;
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
  padding: 0.5rem 1rem !important;
  transition: all 0.2s ease !important;
  cursor: pointer !important;
}
.stRadio label:hover { border-color: var(--accent) !important; background: rgba(255,0,110,0.09) !important; }

/* ── Misc ───────────────────────────────────────────────────────────── */
hr { border-color: var(--border) !important; margin: 1rem 0 !important; }
.stSpinner > div { border-top-color: var(--accent) !important; }

/* ── Section headers ────────────────────────────────────────────────── */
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

/* ── Pipeline labels ────────────────────────────────────────────────── */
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
.label-baseline { background: rgba(255,107,53,0.18); color: #ff8c5a; }
.label-fastgen  { background: rgba(0,245,212,0.12); color: var(--cyan); }

/* ── Sidebar ────────────────────────────────────────────────────────── */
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
def _check_backend() -> dict | None:
    try:
        api_client.reload_env()
        return api_client.health_check()
    except BackendError:
        return None


# ══════════════════════════════════════════════════════════════════════════════
#  SESSION STATE
# ══════════════════════════════════════════════════════════════════════════════
if "last_result"  not in st.session_state: st.session_state.last_result  = None
if "last_compare" not in st.session_state: st.session_state.last_compare = None
if "last_drafts"  not in st.session_state: st.session_state.last_drafts  = None
if "last_refined" not in st.session_state: st.session_state.last_refined = None
if "health"       not in st.session_state: st.session_state.health       = None
if "health_ts"    not in st.session_state: st.session_state.health_ts    = 0.0


# ══════════════════════════════════════════════════════════════════════════════
#  SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("""
    <div style="text-align:center; padding: 1rem 0 1.5rem;">
      <div style="font-family:'Space Grotesk',sans-serif; font-size:1.6rem; font-weight:700;
                  background:linear-gradient(90deg,#ff4ecd,#00f5d4,#c8ff00);
                  -webkit-background-clip:text; -webkit-text-fill-color:transparent;
                  background-clip:text;">⚡ FastGen</div>
      <div style="color:#7a5a8a; font-size:0.75rem; margin-top:0.2rem;">LCM-LoRA · AI Image Studio</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="section-header">🔌 Backend</div>', unsafe_allow_html=True)

    backend_url = os.environ.get("FASTGEN_BACKEND_URL", "not set")
    st.markdown(f"""
    <div class="glass-card" style="padding:0.75rem 1rem;">
      <div class="card-label">Endpoint</div>
      <div style="font-size:0.78rem; color:#b48ec0; word-break:break-all;">{backend_url}</div>
    </div>
    """, unsafe_allow_html=True)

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
          <div style="font-size:0.85rem; color:#fdf0ff; font-weight:500;">{gpu_name}</div>
          <div style="font-size:0.75rem; color:#b48ec0;">{gpu_mem} GB VRAM</div>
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
        options=["baseline", "fastgen", "compare", "hybrid"],
        format_func=lambda x: {
            "baseline": "Baseline",
            "fastgen":  "FastGen",
            "compare":  "Compare Both",
            "hybrid":   "Hybrid (Draft & Refine)",
        }[x],
        index=1,
        label_visibility="collapsed",
    )

    seed = st.number_input("Random Seed", min_value=0, max_value=4_294_967_295, value=42, step=1)

    st.markdown("---")
    st.markdown("""
    <div style="color:#5a3a6a; font-size:0.72rem; line-height:1.6;">
      <b style="color:#7a5a8a;">Baseline</b> · SD 1.5 · DDIM · 30 steps · CFG 7.5<br>
      <b style="color:#7a5a8a;">FastGen</b> · SD 1.5 · LCM-LoRA · 4 steps · CFG 1.5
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
    Stable Diffusion 1.5 &nbsp;·&nbsp; LCM-LoRA acceleration &nbsp;·&nbsp; Colab GPU inference
  </div>
  <div class="hero-badges">
    <span class="badge badge-pink">SD 1.5</span>
    <span class="badge badge-cyan">LCM-LoRA</span>
    <span class="badge badge-lime">5.6× Speedup</span>
  </div>
</div>
""", unsafe_allow_html=True)

# ── Prompt input ──
st.markdown('<div class="section-header">✍️ Prompt</div>', unsafe_allow_html=True)
prompt = st.text_area(
    "prompt_input",
    placeholder="A neon-lit Miami skyline at sunset with palm trees, cinematic, 8k …",
    height=100,
    label_visibility="collapsed",
)

# ── Generate button row ──
col_btn, col_info = st.columns([1, 3])
with col_btn:
    generate_clicked = st.button("✨ Generate", use_container_width=True)
with col_info:
    mode_labels = {
        "baseline": "🎨 Baseline — 30 inference steps via DDIM",
        "fastgen":  "⚡ FastGen — 4 inference steps via LCM-LoRA",
        "compare":  "⚖️ Compare Both — runs pipelines sequentially",
        "hybrid":   "⚡ Hybrid — 4 rapid FastGen drafts, then refine your favorite with Baseline",
    }
    st.markdown(
        f'<div style="padding-top:0.6rem; color:#7a5a8a; font-size:0.85rem;">{mode_labels[pipeline_choice]}</div>',
        unsafe_allow_html=True,
    )

# ── Shimmer bar placeholder (shown only while generating) ──
shimmer_slot = st.empty()

# ══════════════════════════════════════════════════════════════════════════════
#  ACTION
# ══════════════════════════════════════════════════════════════════════════════
if generate_clicked:
    if not prompt.strip():
        st.warning("Please enter a prompt before generating.")
        st.stop()
    if not health or health.get("status") not in ("ok",):
        st.error("Backend is not reachable. Start the Colab backend first.")
        st.stop()

    # Show shimmer while working
    shimmer_slot.markdown('<div class="shimmer-bar"></div>', unsafe_allow_html=True)

    if pipeline_choice == "compare":
        with st.spinner("⚡ Running Baseline + FastGen on Colab GPU…"):
            try:
                result = api_client.compare(prompt=prompt.strip(), seed=int(seed))
                st.session_state.last_compare = result
                st.session_state.last_result  = None
                st.session_state.last_drafts  = None
                st.session_state.last_refined = None
            except BackendError as e:
                shimmer_slot.empty()
                st.error(f"❌ {e}")
                st.stop()
    elif pipeline_choice == "hybrid":
        with st.spinner("⚡ Generating 4 rapid FastGen drafts…"):
            try:
                result = api_client.generate_drafts(
                    prompt=prompt.strip(),
                    seed=int(seed),
                    count=4,
                )
                st.session_state.last_drafts  = result
                st.session_state.last_refined = None
                st.session_state.last_result  = None
                st.session_state.last_compare = None
            except BackendError as e:
                shimmer_slot.empty()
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
                st.session_state.last_result  = result
                st.session_state.last_compare = None
                st.session_state.last_drafts  = None
                st.session_state.last_refined = None
            except BackendError as e:
                shimmer_slot.empty()
                st.error(f"❌ {e}")
                st.stop()

    # Clear shimmer immediately after generation finishes
    shimmer_slot.empty()


# ══════════════════════════════════════════════════════════════════════════════
#  RESULTS — SINGLE
# ══════════════════════════════════════════════════════════════════════════════
if st.session_state.last_result:
    res     = st.session_state.last_result
    img     = api_client.b64_to_pil(res["image_b64"])
    cfg     = res["config"]
    elapsed = res["inference_time_seconds"]
    pl_name = res["pipeline"].capitalize()

    st.markdown(f'<div class="section-header">Result — {pl_name}</div>', unsafe_allow_html=True)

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
          <div style="font-size:0.82rem; color:#b48ec0; line-height:1.8;">
            <b style="color:#fdf0ff;">Pipeline</b> &nbsp; {res['pipeline']}<br>
            <b style="color:#fdf0ff;">Scheduler</b> &nbsp; {cfg['scheduler']}<br>
            <b style="color:#fdf0ff;">Steps</b> &nbsp; {cfg['steps']}<br>
            <b style="color:#fdf0ff;">Guidance</b> &nbsp; {cfg['guidance_scale']}<br>
            <b style="color:#fdf0ff;">Seed</b> &nbsp; {cfg['seed']}<br>
            <b style="color:#fdf0ff;">Size</b> &nbsp; {cfg['image_width']}×{cfg['image_height']}
          </div>
        </div>
        """, unsafe_allow_html=True)

        if cfg.get("lora_adapter"):
            st.markdown(f"""
            <div class="glass-card">
              <div class="card-label">LoRA Adapter</div>
              <div style="font-size:0.78rem; color:var(--cyan); word-break:break-all;">{cfg['lora_adapter']}</div>
            </div>
            """, unsafe_allow_html=True)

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
    cmp       = st.session_state.last_compare
    b_img     = api_client.b64_to_pil(cmp["baseline"]["image_b64"])
    f_img     = api_client.b64_to_pil(cmp["fastgen"]["image_b64"])
    b_time    = cmp["baseline"]["inference_time_seconds"]
    f_time    = cmp["fastgen"]["inference_time_seconds"]
    speedup   = cmp["speedup"]
    reduction = cmp["latency_reduction_percent"]

    st.markdown('<div class="section-header">Comparison Results</div>', unsafe_allow_html=True)

    st.markdown(f"""
    <div class="speedup-box">
      <div class="speedup-number">{speedup:.2f}×</div>
      <div class="speedup-label">speedup &nbsp;·&nbsp; {reduction:.1f}% latency reduction</div>
    </div>
    """, unsafe_allow_html=True)

    col_b, col_f = st.columns(2)

    with col_b:
        st.markdown('<span class="pipeline-label label-baseline">Baseline · DDIM · 30 steps</span>', unsafe_allow_html=True)
        st.markdown('<div class="img-reveal">', unsafe_allow_html=True)
        st.image(b_img, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown(f"""
        <div class="glass-card" style="margin-top:0.5rem;">
          <div class="card-label">Inference Time</div>
          <div class="metric-value">{b_time:.2f}<span class="metric-unit">s</span></div>
        </div>
        """, unsafe_allow_html=True)
        buf_b = _io.BytesIO()
        b_img.save(buf_b, format="PNG")
        st.download_button("⬇ Baseline PNG", data=buf_b.getvalue(),
                           file_name=f"baseline_seed{cmp['seed']}.png", mime="image/png",
                           use_container_width=True, key="dl_baseline")

    with col_f:
        st.markdown('<span class="pipeline-label label-fastgen">FastGen · LCM-LoRA · 4 steps</span>', unsafe_allow_html=True)
        st.markdown('<div class="img-reveal">', unsafe_allow_html=True)
        st.image(f_img, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown(f"""
        <div class="glass-card" style="margin-top:0.5rem;">
          <div class="card-label">Inference Time</div>
          <div class="metric-value" style="color:var(--cyan);">{f_time:.2f}<span class="metric-unit">s</span></div>
        </div>
        """, unsafe_allow_html=True)
        buf_f = _io.BytesIO()
        f_img.save(buf_f, format="PNG")
        st.download_button("⬇ FastGen PNG", data=buf_f.getvalue(),
                           file_name=f"fastgen_seed{cmp['seed']}.png", mime="image/png",
                           use_container_width=True, key="dl_fastgen")

    # ── Latency chart ──
    st.markdown('<div class="section-header" style="margin-top:1.5rem;">Latency Comparison</div>', unsafe_allow_html=True)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(7, 3.0))
        fig.patch.set_facecolor("#180030")
        ax.set_facecolor("#180030")

        bars = ax.barh(
            ["Baseline\n(DDIM, 30 steps)", "FastGen\n(LCM-LoRA, 4 steps)"],
            [b_time, f_time],
            color=["#ff6b35", "#00f5d4"],
            height=0.45, edgecolor="none", zorder=3,
        )
        for bar, t in zip(bars, [b_time, f_time]):
            ax.text(t + 0.05, bar.get_y() + bar.get_height() / 2,
                    f"{t:.2f}s", va="center", ha="left",
                    color="#fdf0ff", fontsize=11, fontweight="bold")

        ax.set_xlabel("Seconds (lower is better)", color="#b48ec0", fontsize=9)
        ax.tick_params(colors="#fdf0ff", labelsize=10)
        ax.spines[:].set_visible(False)
        ax.xaxis.grid(True, color="#2a0040", linewidth=0.8, zorder=0)
        ax.set_axisbelow(True)
        ax.set_xlim(0, max(b_time, f_time) * 1.25)
        plt.tight_layout()

        buf_chart = _io.BytesIO()
        plt.savefig(buf_chart, format="png", dpi=150, facecolor=fig.get_facecolor())
        plt.close(fig)
        buf_chart.seek(0)
        st.image(buf_chart, use_container_width=True)
    except Exception:
        st.info(f"Baseline: {b_time:.2f}s  |  FastGen: {f_time:.2f}s  |  Speedup: {speedup:.2f}×")


# ══════════════════════════════════════════════════════════════════════════════
#  RESULTS — HYBRID (DRAFT & REFINE)
# ══════════════════════════════════════════════════════════════════════════════
if st.session_state.last_drafts:
    draft_data = st.session_state.last_drafts
    draft_list = draft_data["drafts"]
    total_draft_time = draft_data["total_inference_time_seconds"]

    st.markdown('<div class="section-header">Hybrid Drafts — FastGen (4 steps)</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div style="color:#b48ec0; font-size:0.88rem; margin-bottom:1rem;">'
        f'Generated <b>{len(draft_list)} drafts</b> in <b>{total_draft_time:.2f}s</b> total. '
        f'Pick a composition below to refine with Baseline (30 steps).'
        f'</div>',
        unsafe_allow_html=True,
    )

    cols = st.columns(len(draft_list))
    for idx, item in enumerate(draft_list):
        d_img = api_client.b64_to_pil(item["image_b64"])
        d_seed = item["seed"]
        d_time = item["inference_time_seconds"]
        with cols[idx]:
            st.markdown('<div class="img-reveal">', unsafe_allow_html=True)
            st.image(d_img, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
            st.caption(f"Seed {d_seed} · {d_time:.2f}s")
            if st.button(f"Refine Seed {d_seed}", key=f"refine_{d_seed}", use_container_width=True):
                with st.spinner(f"Refining seed {d_seed} with Baseline (30 steps)…"):
                    try:
                        refined = api_client.generate(
                            prompt=draft_data["prompt"],
                            pipeline="baseline",
                            seed=int(d_seed),
                        )
                        st.session_state.last_refined = {
                            "seed": d_seed,
                            "draft_b64": item["image_b64"],
                            "draft_time": d_time,
                            "baseline": refined,
                        }
                    except BackendError as e:
                        st.error(f"❌ {e}")

if st.session_state.last_refined:
    ref = st.session_state.last_refined
    d_img = api_client.b64_to_pil(ref["draft_b64"])
    r_img = api_client.b64_to_pil(ref["baseline"]["image_b64"])
    d_time = ref["draft_time"]
    r_time = ref["baseline"]["inference_time_seconds"]
    r_seed = ref["seed"]

    st.markdown(f'<div class="section-header" style="margin-top:1.5rem;">Refined Result — Seed {r_seed}</div>', unsafe_allow_html=True)
    col_d, col_r = st.columns(2)
    with col_d:
        st.markdown('<span class="pipeline-label label-fastgen">FastGen Draft · 4 steps</span>', unsafe_allow_html=True)
        st.image(d_img, use_container_width=True)
        st.markdown(f"""
        <div class="glass-card" style="margin-top:0.5rem;">
          <div class="card-label">Draft Time</div>
          <div class="metric-value" style="color:var(--cyan);">{d_time:.2f}<span class="metric-unit">s</span></div>
        </div>
        """, unsafe_allow_html=True)
    with col_r:
        st.markdown('<span class="pipeline-label label-baseline">Baseline Refined · 30 steps</span>', unsafe_allow_html=True)
        st.markdown('<div class="img-reveal">', unsafe_allow_html=True)
        st.image(r_img, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown(f"""
        <div class="glass-card" style="margin-top:0.5rem;">
          <div class="card-label">Refinement Time</div>
          <div class="metric-value">{r_time:.2f}<span class="metric-unit">s</span></div>
        </div>
        """, unsafe_allow_html=True)
        buf_r = _io.BytesIO()
        r_img.save(buf_r, format="PNG")
        st.download_button(
            "⬇ Refined PNG",
            data=buf_r.getvalue(),
            file_name=f"refined_seed{r_seed}.png",
            mime="image/png",
            use_container_width=True,
            key="dl_refined",
        )


# ── Empty state ──
if (
    not st.session_state.last_result
    and not st.session_state.last_compare
    and not st.session_state.last_drafts
    and not generate_clicked
):
    st.markdown("""
    <div style="text-align:center; padding: 3rem 1rem; color: #3a1a4a;">
      <div style="font-size:4rem; margin-bottom:1rem;">🎨</div>
      <div style="font-size:1.1rem; font-weight:500; color:#5a3a6a;">Enter a prompt and click Generate</div>
      <div style="font-size:0.85rem; margin-top:0.5rem; color:#3a1a4a;">
        Your generated image will appear here
      </div>
    </div>
    """, unsafe_allow_html=True)
