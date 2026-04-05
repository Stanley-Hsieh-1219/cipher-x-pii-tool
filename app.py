# app.py
# Task 1: Skeleton Setup — Cyberpunk CSS & File Uploader
# Task 3: Interactive Sidebar — PII review & editing
# Orchestrates scanner.py and processor.py

import io
import logging
import os
import sys
import uuid
from pathlib import Path
from typing import List, Dict, Optional

import streamlit as st

# ─────────────────────────────────────────────
# Path & Logging Setup
# ─────────────────────────────────────────────

ROOT_DIR = Path(__file__).parent
sys.path.insert(0, str(ROOT_DIR))

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# Cloud startup: auto-download font if missing
# ─────────────────────────────────────────────

def _ensure_font():
    """Download Noto Sans TC font at startup for cloud environments."""
    assets_dir = ROOT_DIR / "assets"
    assets_dir.mkdir(exist_ok=True)
    font_dest = assets_dir / "NotoSansTC-Regular.ttf"
    if font_dest.exists():
        return
    import urllib.request
    FONT_MIRRORS = [
        "https://cdn.jsdelivr.net/gh/googlefonts/noto-cjk@main/Sans/OTF/TraditionalChinese/NotoSansCJKtc-Regular.otf",
        "https://github.com/googlefonts/noto-cjk/releases/download/Sans2.004R/14_NotoSansCJKtc-Regular.otf",
    ]
    for url in FONT_MIRRORS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                font_dest.write_bytes(resp.read())
            logger.info(f"Font downloaded from {url}")
            return
        except Exception as e:
            logger.warning(f"Font mirror failed ({url}): {e}")
    logger.warning("Font unavailable — falling back to system fonts.")

_ensure_font()

# ─────────────────────────────────────────────
# Streamlit Page Configuration
# ─────────────────────────────────────────────

st.set_page_config(
    page_title="⚡ CIPHER-X | PII De-identification",
    page_icon="🔐",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# ✦ CYBERPUNK CSS — Glassmorphism + Neon
# ─────────────────────────────────────────────

CYBERPUNK_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;600;700;900&family=Share+Tech+Mono&family=Inter:wght@300;400;500;600&display=swap');

/* ── Root Variables ── */
:root {
  --bg-primary:    #0D1117;
  --bg-secondary:  #0F1723;
  --bg-card:       rgba(15, 23, 42, 0.85);
  --neon-cyan:     #00F2FF;
  --neon-purple:   #7000FF;
  --neon-pink:     #FF006E;
  --neon-green:    #00FF88;
  --glass-border:  rgba(0, 242, 255, 0.15);
  --glass-bg:      rgba(0, 242, 255, 0.03);
  --text-primary:  #E2E8F0;
  --text-muted:    #64748B;
  --glow-cyan:     0 0 20px rgba(0,242,255,0.4), 0 0 40px rgba(0,242,255,0.15);
  --glow-purple:   0 0 20px rgba(112,0,255,0.4), 0 0 40px rgba(112,0,255,0.15);
  --font-display:  'Orbitron', monospace;
  --font-mono:     'Share Tech Mono', monospace;
  --font-body:     'Inter', sans-serif;
}

/* ── Global Reset ── */
html, body, [class*="css"] {
  font-family: var(--font-body) !important;
  color: var(--text-primary) !important;
}

.stApp {
  background: var(--bg-primary) !important;
  background-image:
    radial-gradient(ellipse at 20% 20%, rgba(112,0,255,0.08) 0%, transparent 50%),
    radial-gradient(ellipse at 80% 80%, rgba(0,242,255,0.08) 0%, transparent 50%),
    repeating-linear-gradient(
      0deg,
      transparent,
      transparent 80px,
      rgba(0,242,255,0.015) 80px,
      rgba(0,242,255,0.015) 81px
    ),
    repeating-linear-gradient(
      90deg,
      transparent,
      transparent 80px,
      rgba(0,242,255,0.015) 80px,
      rgba(0,242,255,0.015) 81px
    );
  min-height: 100vh;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
  background: rgba(9, 13, 24, 0.97) !important;
  border-right: 1px solid var(--glass-border) !important;
  backdrop-filter: blur(20px) !important;
}

[data-testid="stSidebar"] > div { padding-top: 1.5rem !important; }

/* ── Header Banner ── */
.cipher-header {
  text-align: center;
  padding: 2.5rem 1rem 1.5rem;
  position: relative;
  overflow: hidden;
}

.cipher-header::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0; bottom: 0;
  background: linear-gradient(135deg,
    rgba(112,0,255,0.12) 0%,
    rgba(0,242,255,0.06) 50%,
    rgba(112,0,255,0.12) 100%);
  border-radius: 16px;
  border: 1px solid var(--glass-border);
}

.cipher-title {
  font-family: var(--font-display) !important;
  font-size: 3rem !important;
  font-weight: 900 !important;
  background: linear-gradient(135deg, var(--neon-cyan) 0%, var(--neon-purple) 60%, var(--neon-pink) 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  letter-spacing: 4px;
  margin: 0;
  position: relative;
  text-shadow: none;
  filter: drop-shadow(0 0 30px rgba(0,242,255,0.3));
}

.cipher-subtitle {
  font-family: var(--font-mono) !important;
  color: var(--neon-cyan) !important;
  font-size: 0.8rem !important;
  letter-spacing: 3px;
  opacity: 0.7;
  margin-top: 0.5rem;
  position: relative;
}

.cipher-badge {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 0.65rem;
  color: var(--neon-green);
  border: 1px solid var(--neon-green);
  padding: 2px 10px;
  border-radius: 2px;
  letter-spacing: 2px;
  margin-top: 0.75rem;
  opacity: 0.8;
  position: relative;
  animation: pulse-border 2s ease-in-out infinite;
}

@keyframes pulse-border {
  0%, 100% { box-shadow: 0 0 0px rgba(0,255,136,0.4); }
  50%       { box-shadow: 0 0 12px rgba(0,255,136,0.6); }
}

/* ── Scan Line Animation ── */
.scan-line {
  width: 100%;
  height: 2px;
  background: linear-gradient(90deg, transparent, var(--neon-cyan), transparent);
  margin: 1.5rem 0;
  animation: scan 3s linear infinite;
  opacity: 0.5;
}

@keyframes scan {
  0%   { transform: scaleX(0); opacity: 0; }
  20%  { transform: scaleX(1); opacity: 0.6; }
  80%  { transform: scaleX(1); opacity: 0.6; }
  100% { transform: scaleX(0); opacity: 0; }
}

/* ── Glass Cards ── */
.glass-card {
  background: var(--glass-bg);
  border: 1px solid var(--glass-border);
  border-radius: 12px;
  padding: 1.5rem;
  backdrop-filter: blur(16px);
  margin-bottom: 1.25rem;
  position: relative;
  overflow: hidden;
  transition: border-color 0.3s ease, box-shadow 0.3s ease;
}

.glass-card::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 1px;
  background: linear-gradient(90deg, transparent, var(--neon-cyan), transparent);
  opacity: 0.5;
}

.glass-card:hover {
  border-color: rgba(0,242,255,0.35);
  box-shadow: var(--glow-cyan);
}

/* ── Section Labels ── */
.section-label {
  font-family: var(--font-mono) !important;
  font-size: 0.7rem !important;
  color: var(--neon-cyan) !important;
  letter-spacing: 3px !important;
  text-transform: uppercase;
  margin-bottom: 0.75rem;
  opacity: 0.8;
}

.section-label::before {
  content: '▶ ';
  color: var(--neon-purple);
}

/* ── PII Type Badges ── */
.pii-badge {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 0.6rem;
  font-weight: 700;
  letter-spacing: 1px;
  padding: 2px 8px;
  border-radius: 3px;
  text-transform: uppercase;
}

.badge-NAME     { background: rgba(112,0,255,0.25); color: #B07FFF; border: 1px solid rgba(112,0,255,0.5); }
.badge-ID_NUMBER{ background: rgba(0,242,255,0.15); color: #00F2FF; border: 1px solid rgba(0,242,255,0.4); }
.badge-ADDRESS  { background: rgba(0,255,136,0.12); color: #00FF88; border: 1px solid rgba(0,255,136,0.4); }
.badge-COMPANY  { background: rgba(255,0,110,0.15); color: #FF6EA8; border: 1px solid rgba(255,0,110,0.4); }

/* ── Entity Row ── */
.entity-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0.6rem 0.75rem;
  border-radius: 8px;
  border: 1px solid rgba(255,255,255,0.05);
  background: rgba(255,255,255,0.02);
  margin-bottom: 0.5rem;
  transition: all 0.2s ease;
}

.entity-row:hover {
  background: rgba(0,242,255,0.04);
  border-color: rgba(0,242,255,0.2);
}

.entity-original {
  font-family: var(--font-mono);
  font-size: 0.8rem;
  color: var(--text-primary);
  flex: 1;
}

.entity-arrow {
  color: var(--neon-purple);
  font-size: 0.8rem;
  opacity: 0.7;
}

.entity-masked {
  font-family: var(--font-mono);
  font-size: 0.8rem;
  color: var(--neon-cyan);
  flex: 1;
  background: rgba(0,242,255,0.05);
  padding: 2px 6px;
  border-radius: 4px;
}

/* ── File Uploader ── */
[data-testid="stFileUploader"] {
  border: 2px dashed var(--glass-border) !important;
  border-radius: 12px !important;
  background: var(--glass-bg) !important;
  transition: all 0.3s ease !important;
}

[data-testid="stFileUploader"]:hover {
  border-color: rgba(0,242,255,0.4) !important;
  box-shadow: var(--glow-cyan) !important;
}

/* ── Buttons ── */
.stButton > button {
  background: linear-gradient(135deg, rgba(0,242,255,0.15), rgba(112,0,255,0.25)) !important;
  border: 1px solid var(--neon-cyan) !important;
  color: var(--neon-cyan) !important;
  font-family: var(--font-mono) !important;
  font-size: 0.8rem !important;
  letter-spacing: 2px !important;
  padding: 0.6rem 1.5rem !important;
  border-radius: 6px !important;
  transition: all 0.3s ease !important;
  text-transform: uppercase !important;
}

.stButton > button:hover {
  background: linear-gradient(135deg, rgba(0,242,255,0.3), rgba(112,0,255,0.4)) !important;
  box-shadow: var(--glow-cyan) !important;
  transform: translateY(-1px) !important;
}

.stButton > button:active {
  transform: translateY(0) !important;
}

/* Download button special style */
[data-testid="stDownloadButton"] > button {
  background: linear-gradient(135deg, rgba(0,255,136,0.15), rgba(0,242,255,0.2)) !important;
  border: 1px solid var(--neon-green) !important;
  color: var(--neon-green) !important;
  font-family: var(--font-mono) !important;
  font-size: 0.85rem !important;
  letter-spacing: 2px !important;
  padding: 0.75rem 2rem !important;
  border-radius: 6px !important;
  width: 100% !important;
}

[data-testid="stDownloadButton"] > button:hover {
  box-shadow: 0 0 20px rgba(0,255,136,0.4) !important;
  transform: translateY(-2px) !important;
}

/* ── Toggle Checkbox ── */
.stCheckbox > label {
  font-family: var(--font-mono) !important;
  font-size: 0.75rem !important;
  color: var(--text-muted) !important;
}

/* ── Text Input ── */
.stTextInput > div > div > input {
  background: rgba(0,0,0,0.4) !important;
  border: 1px solid var(--glass-border) !important;
  border-radius: 6px !important;
  color: var(--neon-cyan) !important;
  font-family: var(--font-mono) !important;
  font-size: 0.8rem !important;
}

.stTextInput > div > div > input:focus {
  border-color: var(--neon-cyan) !important;
  box-shadow: 0 0 12px rgba(0,242,255,0.25) !important;
}

/* ── Progress Bar ── */
.stProgress > div > div {
  background: linear-gradient(90deg, var(--neon-purple), var(--neon-cyan)) !important;
  border-radius: 2px !important;
}

/* ── Metrics ── */
.stat-box {
  text-align: center;
  padding: 1.25rem;
  background: rgba(0,242,255,0.04);
  border: 1px solid var(--glass-border);
  border-radius: 10px;
  transition: all 0.3s ease;
}

.stat-box:hover {
  border-color: rgba(0,242,255,0.3);
  box-shadow: var(--glow-cyan);
}

.stat-number {
  font-family: var(--font-display) !important;
  font-size: 2rem !important;
  font-weight: 700 !important;
  background: linear-gradient(135deg, var(--neon-cyan), var(--neon-purple));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.stat-label {
  font-family: var(--font-mono) !important;
  font-size: 0.65rem !important;
  color: var(--text-muted) !important;
  letter-spacing: 2px !important;
  text-transform: uppercase !important;
  margin-top: 0.25rem;
}

/* ── Sidebar Title ── */
.sidebar-title {
  font-family: var(--font-display) !important;
  font-size: 0.9rem !important;
  font-weight: 600 !important;
  color: var(--neon-cyan) !important;
  letter-spacing: 3px !important;
  text-transform: uppercase !important;
  text-shadow: var(--glow-cyan) !important;
  margin-bottom: 1rem !important;
}

/* ── Sidebar PII Item ── */
.pii-item {
  background: rgba(0,242,255,0.03);
  border: 1px solid rgba(0,242,255,0.1);
  border-radius: 8px;
  padding: 0.75rem;
  margin-bottom: 0.5rem;
  transition: all 0.2s ease;
}

.pii-item:hover {
  border-color: rgba(0,242,255,0.25);
  background: rgba(0,242,255,0.06);
}

.pii-original-text {
  font-family: var(--font-mono) !important;
  font-size: 0.78rem !important;
  color: #94a3b8 !important;
}

.pii-masked-text {
  font-family: var(--font-mono) !important;
  font-size: 0.78rem !important;
  color: var(--neon-cyan) !important;
}

/* ── Terminal Log ── */
.terminal-box {
  font-family: var(--font-mono) !important;
  font-size: 0.72rem !important;
  background: rgba(0,0,0,0.6) !important;
  border: 1px solid rgba(0,255,136,0.2) !important;
  border-radius: 8px !important;
  padding: 1rem !important;
  color: var(--neon-green) !important;
  max-height: 180px;
  overflow-y: auto;
  line-height: 1.6;
}

/* ── Divider ── */
.cyber-divider {
  height: 1px;
  background: linear-gradient(90deg, transparent, var(--neon-purple), var(--neon-cyan), transparent);
  margin: 1.5rem 0;
  opacity: 0.5;
}

/* ── Alert Overrides ── */
.stAlert {
  border-radius: 8px !important;
  border: 1px solid var(--glass-border) !important;
  background: rgba(0,0,0,0.3) !important;
}

/* ── Selectbox ── */
.stSelectbox > div > div {
  background: rgba(0,0,0,0.4) !important;
  border: 1px solid var(--glass-border) !important;
  border-radius: 6px !important;
  color: var(--text-primary) !important;
}

/* ── Hide Streamlit Branding ── */
#MainMenu { visibility: hidden; }
footer    { visibility: hidden; }
header    { visibility: hidden; }

/* ── Glitch Animation on Title ── */
@keyframes glitch {
  0%   { clip-path: inset(20% 0 60% 0); transform: translate(-3px, 0); }
  20%  { clip-path: inset(80% 0 5%  0); transform: translate(3px, 0);  }
  40%  { clip-path: inset(40% 0 40% 0); transform: translate(-2px, 0); }
  60%  { clip-path: inset(70% 0 10% 0); transform: translate(2px, 0);  }
  80%  { clip-path: inset(5%  0 80% 0); transform: translate(-1px, 0); }
  100% { clip-path: inset(50% 0 30% 0); transform: translate(1px, 0);  }
}

/* ── Spinner ── */
.stSpinner > div {
  border-top-color: var(--neon-cyan) !important;
}

/* ── Tabs ── */
.stTabs [data-baseweb="tab"] {
  font-family: var(--font-mono) !important;
  font-size: 0.75rem !important;
  letter-spacing: 2px !important;
  color: var(--text-muted) !important;
}

.stTabs [aria-selected="true"] {
  color: var(--neon-cyan) !important;
  border-bottom-color: var(--neon-cyan) !important;
}

/* ── Expander ── */
.streamlit-expanderHeader {
  font-family: var(--font-mono) !important;
  font-size: 0.78rem !important;
  color: var(--neon-cyan) !important;
}

/* ── Scrollbar ── */
::-webkit-scrollbar        { width: 4px; height: 4px; }
::-webkit-scrollbar-track  { background: var(--bg-primary); }
::-webkit-scrollbar-thumb  { background: var(--neon-purple); border-radius: 2px; }
::-webkit-scrollbar-thumb:hover { background: var(--neon-cyan); }
</style>
"""

# ─────────────────────────────────────────────
# Constants & Config
# ─────────────────────────────────────────────

PII_LABEL_META = {
    "NAME":      {"icon": "👤", "color": "#B07FFF", "badge_class": "badge-NAME"},
    "ID_NUMBER": {"icon": "🪪", "color": "#00F2FF", "badge_class": "badge-ID_NUMBER"},
    "ADDRESS":   {"icon": "📍", "color": "#00FF88", "badge_class": "badge-ADDRESS"},
    "COMPANY":   {"icon": "🏢", "color": "#FF6EA8", "badge_class": "badge-COMPANY"},
}

SUPPORTED_TYPES = [".pdf", ".docx", ".doc"]

# ─────────────────────────────────────────────
# Session State Init
# ─────────────────────────────────────────────

def init_session_state():
    defaults = {
        "entities":        [],
        "file_bytes":      None,
        "file_name":       None,
        "file_type":       None,
        "scan_done":       False,
        "output_bytes":    None,
        "output_name":     None,
        "log_lines":       [],
        "use_spacy":       True,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

# ─────────────────────────────────────────────
# Logging Helper
# ─────────────────────────────────────────────

def log(msg: str, level: str = "INFO"):
    icon = {"INFO": "◈", "WARN": "⚠", "ERROR": "✗", "OK": "✓"}.get(level, "◈")
    st.session_state.log_lines.append(f"[{icon}] {msg}")
    logger.info(msg)


def render_log():
    if st.session_state.log_lines:
        lines_html = "<br>".join(st.session_state.log_lines[-20:])
        st.markdown(
            f'<div class="terminal-box">{lines_html}</div>',
            unsafe_allow_html=True
        )

# ─────────────────────────────────────────────
# UI Components
# ─────────────────────────────────────────────

def render_header():
    st.markdown(CYBERPUNK_CSS, unsafe_allow_html=True)
    st.markdown("""
    <div class="cipher-header">
      <h1 class="cipher-title">⚡ CIPHER-X</h1>
      <div class="cipher-subtitle">PERSONAL DATA REDACTION SYSTEM • v2.0.77</div>
      <div class="cipher-badge">● SECURE ENVIRONMENT ACTIVE</div>
    </div>
    <div class="scan-line"></div>
    """, unsafe_allow_html=True)


def render_stats(entities):
    total   = len(entities)
    enabled = sum(1 for e in entities if e.enabled)
    counts  = {k: sum(1 for e in entities if e.label == k) for k in PII_LABEL_META}

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.markdown(f"""
        <div class="stat-box">
          <div class="stat-number">{total}</div>
          <div class="stat-label">Total Found</div>
        </div>""", unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class="stat-box">
          <div class="stat-number">{enabled}</div>
          <div class="stat-label">Active Masks</div>
        </div>""", unsafe_allow_html=True)
    with col3:
        n = counts.get("NAME", 0)
        st.markdown(f"""
        <div class="stat-box">
          <div class="stat-number" style="color:#B07FFF">{n}</div>
          <div class="stat-label">Names</div>
        </div>""", unsafe_allow_html=True)
    with col4:
        n = counts.get("ID_NUMBER", 0)
        st.markdown(f"""
        <div class="stat-box">
          <div class="stat-number" style="color:#00F2FF">{n}</div>
          <div class="stat-label">ID Numbers</div>
        </div>""", unsafe_allow_html=True)
    with col5:
        n = counts.get("ADDRESS", 0) + counts.get("COMPANY", 0)
        st.markdown(f"""
        <div class="stat-box">
          <div class="stat-number" style="color:#00FF88">{n}</div>
          <div class="stat-label">Addr+Corp</div>
        </div>""", unsafe_allow_html=True)


def render_pii_badge(label: str) -> str:
    meta = PII_LABEL_META.get(label, {})
    cls = meta.get("badge_class", "")
    icon = meta.get("icon", "")
    return f'<span class="pii-badge {cls}">{icon} {label}</span>'

# ─────────────────────────────────────────────
# Task 3: Sidebar — Interactive PII Review
# ─────────────────────────────────────────────

def render_sidebar():
    with st.sidebar:
        st.markdown('<div class="sidebar-title">⚡ PII CONTROL PANEL</div>', unsafe_allow_html=True)

        if not st.session_state.scan_done or not st.session_state.entities:
            st.markdown(
                '<div style="font-family:\'Share Tech Mono\',monospace;font-size:0.75rem;'
                'color:#475569;text-align:center;padding:2rem 0;">'
                '[ NO ENTITIES DETECTED ]<br>Upload & scan a document first.</div>',
                unsafe_allow_html=True
            )
            return

        entities = st.session_state.entities

        # ── Filter by type ──
        st.markdown('<div class="section-label">Filter by Type</div>', unsafe_allow_html=True)
        filter_type = st.selectbox(
            "PII Type",
            ["ALL"] + list(PII_LABEL_META.keys()),
            label_visibility="collapsed",
        )

        # ── Bulk actions ──
        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("✓ ALL ON", use_container_width=True):
                for e in entities:
                    if filter_type == "ALL" or e.label == filter_type:
                        e.enabled = True
                st.rerun()
        with col_b:
            if st.button("✗ ALL OFF", use_container_width=True):
                for e in entities:
                    if filter_type == "ALL" or e.label == filter_type:
                        e.enabled = False
                st.rerun()

        st.markdown('<div class="cyber-divider"></div>', unsafe_allow_html=True)

        # ── Entity list ──
        visible = [e for e in entities if filter_type == "ALL" or e.label == filter_type]

        if not visible:
            st.info("No entities match the current filter.")
            return

        st.markdown(
            f'<div class="section-label">Detected Entities ({len(visible)})</div>',
            unsafe_allow_html=True
        )

        for entity in visible:
            meta = PII_LABEL_META.get(entity.label, {})
            icon = meta.get("icon", "•")
            color = meta.get("color", "#888")

            with st.expander(
                f"{icon} {entity.text[:24]}{'…' if len(entity.text) > 24 else ''}",
                expanded=False
            ):
                # Toggle on/off
                new_enabled = st.checkbox(
                    "Enable masking",
                    value=entity.enabled,
                    key=f"toggle_{entity.entity_id}"
                )
                if new_enabled != entity.enabled:
                    entity.enabled = new_enabled

                st.markdown(
                    f'<div class="pii-original-text">Original: <b>{entity.text}</b></div>',
                    unsafe_allow_html=True
                )
                st.markdown(
                    f'<div class="pii-masked-text">Masked: <b>{entity.effective_mask}</b></div>',
                    unsafe_allow_html=True
                )

                # Custom mask input
                custom = st.text_input(
                    "Custom mask (optional)",
                    value=entity.custom_mask,
                    key=f"custom_{entity.entity_id}",
                    placeholder=entity.masked,
                )
                if custom != entity.custom_mask:
                    entity.custom_mask = custom

                st.markdown(
                    f'<span class="pii-badge {meta.get("badge_class","")}">'
                    f'{entity.label}</span>',
                    unsafe_allow_html=True
                )

        st.markdown('<div class="cyber-divider"></div>', unsafe_allow_html=True)

        # ── Settings ──
        st.markdown('<div class="section-label">Settings</div>', unsafe_allow_html=True)
        use_spacy = st.checkbox(
            "Use spaCy NER (recommended)",
            value=st.session_state.use_spacy,
            key="spacy_toggle"
        )
        st.session_state.use_spacy = use_spacy


# ─────────────────────────────────────────────
# Main Processing Logic
# ─────────────────────────────────────────────

@st.cache_resource
def get_scanner(use_spacy: bool):
    from core.scanner import PIIScanner
    return PIIScanner(use_spacy=use_spacy)


def run_scan(file_bytes: bytes, file_type: str):
    """Scan uploaded document for PII entities."""
    from core.processor import extract_pdf_text_blocks, extract_docx_paragraphs

    scanner = get_scanner(st.session_state.use_spacy)

    log("Initializing PII scan engine...", "INFO")

    if file_type == "pdf":
        log("Extracting PDF text blocks...", "INFO")
        blocks = extract_pdf_text_blocks(file_bytes)
        log(f"Extracted {len(blocks)} page(s) of text.", "OK")
        entities = scanner.scan_pdf_text_blocks(blocks)
    else:  # docx / doc
        log("Extracting DOCX paragraph text...", "INFO")
        paragraphs = extract_docx_paragraphs(file_bytes)
        log(f"Extracted {len(paragraphs)} paragraph(s).", "OK")
        entities = scanner.scan_docx_paragraphs(paragraphs)

    log(f"Scan complete. Found {len(entities)} unique PII entities.", "OK")
    return entities


def run_process(file_bytes: bytes, file_type: str, entities):
    """Apply redaction/masking and produce output bytes."""
    from core.processor import PDFProcessor, DocxProcessor

    log("Starting redaction engine...", "INFO")

    if file_type == "pdf":
        processor = PDFProcessor()
        output = processor.process(file_bytes, entities)
        log("PDF redaction complete.", "OK")
        return output, "redacted.pdf"
    else:
        processor = DocxProcessor()
        output = processor.process(file_bytes, entities)
        log("DOCX replacement complete.", "OK")
        return output, "redacted.docx"


# ─────────────────────────────────────────────
# Main App
# ─────────────────────────────────────────────

def main():
    init_session_state()
    render_header()
    render_sidebar()

    # ── Main Content ──
    tab_upload, tab_review, tab_output = st.tabs([
        "  📤  UPLOAD  ",
        "  🔍  REVIEW  ",
        "  📥  OUTPUT  "
    ])

    # ══════════════════════════════════════════
    # TAB 1: UPLOAD
    # ══════════════════════════════════════════
    with tab_upload:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown('<div class="section-label">Document Upload</div>', unsafe_allow_html=True)

        uploaded = st.file_uploader(
            "Drop your document here",
            type=["pdf", "docx", "doc"],
            label_visibility="collapsed",
            key="file_uploader"
        )

        if uploaded:
            ext = Path(uploaded.name).suffix.lower().lstrip(".")
            file_bytes = uploaded.read()
            st.session_state.file_bytes = file_bytes
            st.session_state.file_name = uploaded.name
            st.session_state.file_type = "pdf" if ext == "pdf" else "docx"

            # File info
            size_kb = len(file_bytes) / 1024
            st.markdown(f"""
            <div style="margin-top:1rem;padding:0.75rem;background:rgba(0,255,136,0.05);
            border:1px solid rgba(0,255,136,0.2);border-radius:8px;
            font-family:'Share Tech Mono',monospace;font-size:0.78rem;">
              <span style="color:#00FF88">✓ LOADED</span>&nbsp;&nbsp;
              <span style="color:#94a3b8">{uploaded.name}</span>&nbsp;&nbsp;
              <span style="color:#64748b">({size_kb:.1f} KB)</span>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("</div>", unsafe_allow_html=True)

            # Scan options
            st.markdown('<div class="glass-card" style="margin-top:1.25rem;">', unsafe_allow_html=True)
            st.markdown('<div class="section-label">Scan Configuration</div>', unsafe_allow_html=True)

            col_opt1, col_opt2 = st.columns(2)
            with col_opt1:
                st.markdown("""
                <div style="font-family:'Share Tech Mono',monospace;font-size:0.72rem;
                color:#64748b;line-height:1.8;">
                  ◈ RegEx pattern matching (always active)<br>
                  ◈ spaCy NLP — Named Entity Recognition<br>
                  ◈ Multi-page document support<br>
                  ◈ Table & header scanning (DOCX)
                </div>""", unsafe_allow_html=True)
            with col_opt2:
                st.markdown("""
                <div style="font-family:'Share Tech Mono',monospace;font-size:0.72rem;
                color:#64748b;line-height:1.8;">
                  ◈ PII Types: 姓名 / 身分證 / 地址 / 公司<br>
                  ◈ Custom masking rules per spec<br>
                  ◈ Deduplication & merge logic<br>
                  ◈ Positional tracking
                </div>""", unsafe_allow_html=True)

            st.markdown("</div>", unsafe_allow_html=True)
            st.markdown('<div class="scan-line"></div>', unsafe_allow_html=True)

            if st.button("⚡  INITIALIZE SCAN", use_container_width=True):
                with st.spinner("Scanning document for PII entities..."):
                    try:
                        entities = run_scan(
                            st.session_state.file_bytes,
                            st.session_state.file_type
                        )
                        st.session_state.entities = entities
                        st.session_state.scan_done = True
                        st.session_state.output_bytes = None
                        log(f"Session initialized. {len(entities)} entities queued.", "OK")
                        st.success(f"✓ Scan complete — {len(entities)} PII entities detected. Switch to REVIEW tab.")
                        st.rerun()
                    except Exception as ex:
                        log(f"Scan error: {ex}", "ERROR")
                        st.error(f"Scan failed: {ex}")
        else:
            st.markdown("""
            <div style="text-align:center;padding:3rem;font-family:'Share Tech Mono',monospace;
            font-size:0.8rem;color:#334155;line-height:2.5;">
              ◈ Supported: PDF • DOCX • DOC<br>
              ◈ Traditional Chinese text supported<br>
              ◈ Max recommended size: 20 MB
            </div>
            """, unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

    # ══════════════════════════════════════════
    # TAB 2: REVIEW
    # ══════════════════════════════════════════
    with tab_review:
        if not st.session_state.scan_done:
            st.markdown("""
            <div style="text-align:center;padding:4rem;font-family:'Share Tech Mono',monospace;
            font-size:0.85rem;color:#334155;">
              [ Upload and scan a document first ]
            </div>
            """, unsafe_allow_html=True)
        else:
            entities = st.session_state.entities
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.markdown('<div class="section-label">Detection Summary</div>', unsafe_allow_html=True)
            render_stats(entities)
            st.markdown("</div>", unsafe_allow_html=True)

            if not entities:
                st.info("✓ No PII detected in this document. It is safe to use as-is.")
            else:
                st.markdown('<div class="glass-card">', unsafe_allow_html=True)
                st.markdown('<div class="section-label">Entity Map</div>', unsafe_allow_html=True)
                st.markdown("""
                <div style="font-family:'Share Tech Mono',monospace;font-size:0.7rem;color:#475569;
                margin-bottom:1rem;">
                  Use the sidebar to toggle individual entities on/off or override mask text.<br>
                  Enabled entities below will be redacted in the output document.
                </div>
                """, unsafe_allow_html=True)

                # Group by type
                for label, meta in PII_LABEL_META.items():
                    group = [e for e in entities if e.label == label]
                    if not group:
                        continue

                    badge = render_pii_badge(label)
                    enabled_count = sum(1 for e in group if e.enabled)
                    st.markdown(
                        f'<div style="margin:1rem 0 0.5rem;">'
                        f'{badge} '
                        f'<span style="font-family:\'Share Tech Mono\',monospace;font-size:0.7rem;'
                        f'color:#64748b;"> — {enabled_count}/{len(group)} active</span>'
                        f'</div>',
                        unsafe_allow_html=True
                    )

                    for entity in group:
                        status_color = meta["color"] if entity.enabled else "#334155"
                        status_icon = "●" if entity.enabled else "○"
                        st.markdown(f"""
                        <div class="entity-row">
                          <span style="color:{status_color};font-size:0.7rem;">{status_icon}</span>
                          <span class="pii-badge {meta['badge_class']}" style="min-width:80px;
                          text-align:center;">{label}</span>
                          <span class="entity-original">{entity.text}</span>
                          <span class="entity-arrow">→</span>
                          <span class="entity-masked">{entity.effective_mask if entity.enabled else '(disabled)'}</span>
                        </div>
                        """, unsafe_allow_html=True)

                st.markdown("</div>", unsafe_allow_html=True)

                st.markdown('<div class="scan-line"></div>', unsafe_allow_html=True)

                # Generate output button
                col_gen, col_info = st.columns([1, 2])
                with col_gen:
                    if st.button("🔐  APPLY REDACTIONS", use_container_width=True):
                        with st.spinner("Generating redacted document..."):
                            try:
                                out_bytes, out_name = run_process(
                                    st.session_state.file_bytes,
                                    st.session_state.file_type,
                                    entities
                                )
                                st.session_state.output_bytes = out_bytes
                                st.session_state.output_name = out_name
                                log(f"Output file ready: {out_name} ({len(out_bytes)//1024} KB)", "OK")
                                st.success("✓ Document redacted. Switch to OUTPUT tab to download.")
                            except Exception as ex:
                                log(f"Processing error: {ex}", "ERROR")
                                st.error(f"Processing failed: {ex}")
                with col_info:
                    enabled_count = sum(1 for e in entities if e.enabled)
                    st.markdown(f"""
                    <div style="font-family:'Share Tech Mono',monospace;font-size:0.72rem;
                    color:#64748b;padding:0.75rem;">
                      {enabled_count} of {len(entities)} entities will be masked.<br>
                      Use sidebar to toggle individual items.
                    </div>
                    """, unsafe_allow_html=True)

    # ══════════════════════════════════════════
    # TAB 3: OUTPUT
    # ══════════════════════════════════════════
    with tab_output:
        if not st.session_state.output_bytes:
            st.markdown("""
            <div style="text-align:center;padding:4rem;font-family:'Share Tech Mono',monospace;
            font-size:0.85rem;color:#334155;">
              [ Apply redactions in the REVIEW tab first ]
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.markdown('<div class="section-label">Redacted Document Ready</div>', unsafe_allow_html=True)

            out_size = len(st.session_state.output_bytes) / 1024
            entities = st.session_state.entities
            enabled_count = sum(1 for e in entities if e.enabled)

            st.markdown(f"""
            <div style="padding:1.5rem;background:rgba(0,255,136,0.04);
            border:1px solid rgba(0,255,136,0.2);border-radius:10px;margin-bottom:1.5rem;">
              <div style="display:flex;gap:2rem;align-items:center;
              font-family:'Share Tech Mono',monospace;font-size:0.8rem;">
                <div>
                  <div style="color:#00FF88;font-size:1.5rem;">✓</div>
                  <div style="color:#64748b;font-size:0.65rem;letter-spacing:2px;">STATUS</div>
                </div>
                <div>
                  <div style="color:#E2E8F0;">{st.session_state.output_name}</div>
                  <div style="color:#64748b;font-size:0.65rem;">{out_size:.1f} KB output</div>
                </div>
                <div>
                  <div style="color:#00F2FF;">{enabled_count}</div>
                  <div style="color:#64748b;font-size:0.65rem;letter-spacing:2px;">ENTITIES MASKED</div>
                </div>
              </div>
            </div>
            """, unsafe_allow_html=True)

            # Determine MIME type
            mime = "application/pdf" if st.session_state.file_type == "pdf" \
                else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

            st.download_button(
                label="⬇  DOWNLOAD REDACTED DOCUMENT",
                data=st.session_state.output_bytes,
                file_name=st.session_state.output_name,
                mime=mime,
                use_container_width=True
            )

            st.markdown("</div>", unsafe_allow_html=True)

            # ── Summary of masks applied ──
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.markdown('<div class="section-label">Redaction Report</div>', unsafe_allow_html=True)

            applied = [e for e in entities if e.enabled]
            for entity in applied:
                meta = PII_LABEL_META.get(entity.label, {})
                badge_cls = meta.get("badge_class", "")
                st.markdown(f"""
                <div class="entity-row">
                  <span class="pii-badge {badge_cls}">{entity.label}</span>
                  <span class="entity-original">{entity.text}</span>
                  <span class="entity-arrow">→</span>
                  <span class="entity-masked">{entity.effective_mask}</span>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("</div>", unsafe_allow_html=True)

            # ── Terminal log ──
            st.markdown('<div class="section-label" style="margin-top:1.5rem;">System Log</div>', unsafe_allow_html=True)
            render_log()


# ─────────────────────────────────────────────
# Entry Point
# ─────────────────────────────────────────────

if __name__ == "__main__":
    main()
