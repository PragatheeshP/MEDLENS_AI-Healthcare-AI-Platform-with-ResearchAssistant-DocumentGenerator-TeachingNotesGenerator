"""
app.py — MEDLENS Unified Dashboard
Single entry point for all 3 modules.
Run: streamlit run app.py
"""

import sys
import os

# Add project root to sys.path so all "modules.*" and "shared.*" imports resolve
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st

st.set_page_config(
    page_title="MEDLENS Platform",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ─────────────────────────────────────────────
st.markdown("""
<style>
/* Tab bar styling */
.stTabs [data-baseweb="tab-list"] {
    gap: 4px;
    border-bottom: 2px solid #1e3a6e;
}
.stTabs [data-baseweb="tab"] {
    padding: 10px 22px;
    border-radius: 8px 8px 0 0;
    font-weight: 600;
    font-size: 0.92rem;
}
/* Header */
.medlens-top {
    background: linear-gradient(135deg, #071230 0%, #0a3d62 100%);
    border-bottom: 3px solid #00d2be;
    padding: 16px 28px 12px;
    border-radius: 10px;
    margin-bottom: 18px;
}
.medlens-top h1 { color: #00d2be; margin: 0; font-size: 1.7rem; font-weight: 700; }
.medlens-top p  { color: #7eaee8; margin: 4px 0 0; font-size: 0.82rem; }
</style>
""", unsafe_allow_html=True)

# ── Header ─────────────────────────────────────────────────
st.markdown("""
<div class="medlens-top">
  <h1>🏥 MEDLENS Healthcare Platform</h1>
  <p>
    AI Capability 2: Clinical Documentation &nbsp;·&nbsp;
    AI Capability 3: Educational Content &nbsp;·&nbsp;
    AI Capability 4: Research Assistant
  </p>
</div>
""", unsafe_allow_html=True)

# ── Tabs ───────────────────────────────────────────────────
tab_clinical, tab_educational, tab_research = st.tabs([
    "🏥  Clinical Documentation",
    "🎓  Educational Content",
    "🔬  Research Assistant",
])

with tab_clinical:
    from modules.clinical.render import render as render_clinical
    render_clinical()

with tab_educational:
    from modules.educational.render import render as render_educational
    render_educational()

with tab_research:
    from modules.research.render import render as render_research
    render_research()

# ── Footer ─────────────────────────────────────────────────
st.markdown("---")
st.caption("MEDLENS Healthcare Platform — Unified Dashboard · Prototype v2.0")
