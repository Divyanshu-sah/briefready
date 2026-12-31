

from __future__ import annotations

import html
import json
import re
from typing import List

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit.components.v1 import html as components_html

from briefready import (
    DEMO_HALLUCINATED_CLAIMS,
    VAGUE_TERMS,
    Analysis,
    analyze_request,
    evaluate_classifier,
    format_brief_markdown,
    format_followup_message,
    verify_claim,
)

st.set_page_config(
    page_title="BriefReady — Quote-Verified Project Brief Intelligence",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="collapsed",
)

SAMPLE_PRESETS = {
    "💬 Vague WhatsApp": (
        "Hey! Hope you're doing great. Need a modern, clean website for my bakery ASAP. "
        "Nothing too fancy, just something simple that looks really professional and pops on mobile. "
        "Maybe a few pages and an easy way for people to order or contact us. "
        "We'll sort out the photos and text soon. Let me know roughly how much and when you can finish!"
    ),
    "📧 Mixed Business Brief": (
        "Hi! We need a modern and simple website for our small business. "
        "Please build 5 pages, including a homepage, about, services, blog, and contact form. "
        "The copy and photos will be provided by us. "
        "We need it live ASAP, and the budget is around $2,000. "
        "Please make it look professional and include 2 revision rounds."
    ),
    "🛒 Clear E-Commerce": (
        "Build a 6-page Shopify storefront for our skincare brand including Home, Shop, Product Detail, "
        "Cart, About, and FAQ pages. Integrate Stripe checkout and newsletter signup. "
        "Our marketing team will provide all copy, brand assets, and product photos by 10 January 2027. "
        "Hard budget cap is $4,500 USD fixed fee, including 2 revision rounds. "
        "Final launch deadline is 20 February 2027. Handover is complete after staging QA approval and SSL setup."
    ),
    "⚡ Short Slack": "Need a fast dashboard with AI features ASAP. Keep it cheap and we'll figure out later.",
    "🎨 SaaS Redesign": (
        "We want a sleek redesign of our React analytics dashboard for 4 core screens. "
        "Our designer supplies Figma files and copy by 15 March 2027. "
        "Budget is $3,200 USD max. Need it launched in 3 weeks, pending final founder approval."
    ),
    "🤖 Startup AI MVP": (
        "Build a Python Streamlit MVP that analyzes CSV uploads and exports a PDF summary report. "
        "Use open-source MIT packages only, no external LLM APIs. "
        "Our founder owns sample data and acceptance testing. "
        "Target delivery is 10 April 2027 with a budget of Rs. 45,000."
    ),
}

# --- Executive Cobalt + Cyan + Midnight Slate Design System ---
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');

:root {
  --bg: #080C16;
  --card: rgba(15, 23, 42, 0.82);
  --border: rgba(148, 163, 184, 0.16);
  --text: #F8FAFC;
  --soft: #CBD5E1;
  --muted: #94A3B8;
  --cobalt: #2563EB;
  --sky: #38BDF8;
  --cyan: #06B6D4;
  --emerald: #10B981;
  --amber: #F59E0B;
  --coral: #F43F5E;
  --font-display: 'Space Grotesk', -apple-system, BlinkMacSystemFont, sans-serif;
  --font-body: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
  --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
}

@keyframes brFadeUp { 0% { opacity: 0; transform: translateY(18px); } 100% { opacity: 1; transform: translateY(0); } }
@keyframes brRingSweep { 0% { stroke-dashoffset: 276.46; } 100% { stroke-dashoffset: var(--ring-offset); } }
@keyframes brBarGrow { 0% { transform: scaleX(0); } 100% { transform: scaleX(1); } }
@keyframes brPulseLive { 0%, 100% { box-shadow: 0 0 0 0 rgba(16,185,129,0.72); } 50% { box-shadow: 0 0 0 8px rgba(16,185,129,0); } }
@keyframes brGradMove { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }
@keyframes brShimmer { 0% { left: -120%; } 100% { left: 150%; } }
@keyframes brBeam { 0% { background-position: -200% 0; } 100% { background-position: 200% 0; } }
@keyframes brFloat { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-4px); } }

html { scroll-behavior: smooth; }
html, body, [class*="css"] { font-family: var(--font-body); color: var(--text); }

#MainMenu, footer:not(.br-footer-full), [data-testid="stDecoration"], [data-testid="stToolbarActions"],
[data-testid="stAppDeployButton"], .stDeployButton { display: none !important; }
header[data-testid="stHeader"] { background: transparent !important; height: 1.4rem !important; }

.stApp {
  background-color: var(--bg) !important;
  background-image:
    radial-gradient(960px 540px at 50% -10%, rgba(37, 99, 235, 0.28), transparent 64%),
    radial-gradient(640px 420px at 6% 18%, rgba(6, 182, 212, 0.16), transparent 62%),
    radial-gradient(640px 440px at 95% 24%, rgba(16, 185, 129, 0.11), transparent 62%),
    radial-gradient(rgba(148, 163, 184, 0.10) 1px, transparent 1px) !important;
  background-size: 100% 100%, 100% 100%, 100% 100%, 30px 30px !important;
}
.block-container { max-width: 1320px !important; padding: 0.45rem 2rem 3.5rem 2rem !important; }
section[data-testid="stSidebar"] { background: #0B1120 !important; border-right: 1px solid var(--border) !important; }

/* Sticky Glass Navbar */
.br-navbar {
  position: sticky; top: 0.5rem; z-index: 50;
  display: flex; align-items: center; justify-content: space-between; gap: 1.2rem; flex-wrap: wrap;
  background: rgba(11, 17, 32, 0.88); backdrop-filter: blur(20px);
  border: 1px solid rgba(148, 163, 184, 0.18); border-radius: 18px;
  padding: 0.7rem 1.25rem; margin-bottom: 1.6rem;
  box-shadow: 0 20px 50px -22px rgba(0,0,0,0.85), inset 0 1px 0 rgba(255,255,255,0.06);
  animation: brFadeUp 0.45s cubic-bezier(0.22,1,0.36,1) both;
}
.br-nav-left { display: flex; align-items: center; gap: 0.75rem; }
.br-nav-logo {
  width: 40px; height: 40px; border-radius: 12px;
  background: linear-gradient(135deg, #2563EB 0%, #06B6D4 100%);
  display: flex; align-items: center; justify-content: center;
  box-shadow: 0 0 24px -4px rgba(6,182,212,0.65); animation: brFloat 5s ease-in-out infinite;
}
.br-nav-name { font-family: var(--font-display); font-size: 1.24rem; font-weight: 700; color: #FFFFFF; letter-spacing: -0.03em; }
.br-nav-ver { font-family: var(--font-mono); font-size: 0.64rem; font-weight: 600; color: #7DD3FC; background: rgba(56,189,248,0.12); border: 1px solid rgba(56,189,248,0.32); border-radius: 999px; padding: 0.14rem 0.5rem; }
.br-nav-links { display: flex; align-items: center; gap: 0.25rem; }
.br-nav-links a { text-decoration: none !important; color: #CBD5E1 !important; font-size: 0.84rem; font-weight: 600; padding: 0.4rem 0.8rem; border-radius: 10px; transition: all 0.18s ease; }
.br-nav-links a:hover { color: #FFFFFF !important; background: rgba(37,99,235,0.2); }
.br-nav-right { display: flex; align-items: center; gap: 0.6rem; }
.br-nav-status { display: inline-flex; align-items: center; gap: 0.4rem; font-family: var(--font-mono); font-size: 0.7rem; font-weight: 600; color: #A7F3D0; background: rgba(16,185,129,0.12); border: 1px solid rgba(16,185,129,0.35); border-radius: 999px; padding: 0.35rem 0.75rem; }
.br-dot-live { width: 7px; height: 7px; border-radius: 999px; background: #10B981; animation: brPulseLive 2.1s ease-out infinite; }
.br-nav-cta {
  text-decoration: none !important; display: inline-flex; align-items: center; gap: 0.35rem;
  background: linear-gradient(135deg, #2563EB 0%, #06B6D4 100%); color: #FFFFFF !important;
  font-family: var(--font-display); font-size: 0.82rem; font-weight: 700;
  padding: 0.46rem 1.02rem; border-radius: 11px; box-shadow: 0 8px 22px -6px rgba(37,99,235,0.75);
  transition: transform 0.18s ease;
}
.br-nav-cta:hover { transform: translateY(-2px); }

/* Centered Editorial Hero */
.br-hero {
  position: relative; overflow: hidden; text-align: center;
  padding: 2.65rem 2rem 2.25rem 2rem; margin-bottom: 1.8rem;
  background: linear-gradient(180deg, rgba(15,23,42,0.72) 0%, rgba(11,17,32,0.48) 100%);
  border: 1px solid rgba(56,189,248,0.18); border-radius: 26px;
  box-shadow: 0 30px 70px -30px rgba(0,0,0,0.85);
  animation: brFadeUp 0.55s cubic-bezier(0.22,1,0.36,1) 0.05s both;
}
.br-hero::before {
  content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2px;
  background: linear-gradient(90deg, transparent, #2563EB, #38BDF8, #10B981, transparent);
  background-size: 200% 100%; animation: brBeam 6s linear infinite;
}
.br-hero-badge {
  display: inline-flex; align-items: center; gap: 0.45rem;
  font-family: var(--font-mono); font-size: 0.7rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.12em;
  color: #7DD3FC; background: rgba(37,99,235,0.14); border: 1px solid rgba(56,189,248,0.32);
  border-radius: 999px; padding: 0.32rem 0.9rem; margin-bottom: 1.1rem;
}
.br-hero-h1 {
  font-family: var(--font-display); font-size: 3.1rem; font-weight: 700; line-height: 1.07; letter-spacing: -0.04em;
  color: #F8FAFC; margin: 0 auto 0.95rem auto !important; max-width: 960px; text-align: center !important;
}
.br-grad-text {
  background: linear-gradient(95deg, #38BDF8 0%, #60A5FA 35%, #34D399 78%, #FBBF24 100%);
  background-size: 220% auto; -webkit-background-clip: text; background-clip: text; color: transparent;
  animation: brGradMove 7s ease infinite;
}
.br-hero-sub { font-size: 1.05rem; line-height: 1.62; color: #CBD5E1; max-width: 780px !important; margin: 0 auto 1.6rem auto !important; text-align: center !important; }
.br-hero-actions { display: flex; align-items: center; justify-content: center; gap: 0.85rem; flex-wrap: wrap; margin-bottom: 2rem; }
.br-btn-hp {
  position: relative; overflow: hidden; text-decoration: none !important;
  display: inline-flex; align-items: center; gap: 0.48rem;
  background: linear-gradient(135deg, #2563EB 0%, #0EA5E9 55%, #06B6D4 100%); color: #FFFFFF !important;
  font-family: var(--font-display); font-size: 0.94rem; font-weight: 700;
  padding: 0.76rem 1.65rem; border-radius: 13px; box-shadow: 0 12px 32px -8px rgba(37,99,235,0.78);
  transition: transform 0.2s ease;
}
.br-btn-hp::after { content: ""; position: absolute; top: 0; left: -120%; width: 52%; height: 100%; background: linear-gradient(90deg, transparent, rgba(255,255,255,0.36), transparent); transform: skewX(-22deg); }
.br-btn-hp:hover { transform: translateY(-2px); }
.br-btn-hp:hover::after { animation: brShimmer 0.75s ease; }
.br-btn-hs {
  text-decoration: none !important; display: inline-flex; align-items: center; gap: 0.45rem;
  background: rgba(15,23,42,0.8); color: #E2E8F0 !important; font-family: var(--font-display); font-size: 0.92rem; font-weight: 600;
  padding: 0.74rem 1.48rem; border-radius: 13px; border: 1px solid rgba(148,163,184,0.3); transition: all 0.2s ease;
}
.br-btn-hs:hover { border-color: #38BDF8; background: rgba(37,99,235,0.16); color: #FFFFFF !important; transform: translateY(-2px); }

.br-proof-strip { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.85rem; max-width: 980px; margin: 0 auto; padding-top: 1.45rem; border-top: 1px solid rgba(148,163,184,0.14); }
.br-proof-item { background: rgba(11,17,32,0.68); border: 1px solid var(--border); border-radius: 16px; padding: 0.95rem 0.9rem; transition: transform 0.2s ease, border-color 0.2s ease; }
.br-proof-item:hover { transform: translateY(-3px); border-color: rgba(56,189,248,0.42); }
.br-proof-val { font-family: var(--font-display); font-size: 1.75rem; font-weight: 700; line-height: 1.1; font-variant-numeric: tabular-nums; }
.br-proof-lbl { font-family: var(--font-mono); font-size: 0.65rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.08em; color: #CBD5E1; margin-top: 0.28rem; }
.br-proof-sub { font-size: 0.72rem; color: #64748B; margin-top: 0.14rem; }

/* Section Headers */
.br-sec-head { margin: 2.7rem 0 1.2rem 0; scroll-margin-top: 5.5rem; }
.br-sec-head.center { text-align: center; }
.br-sec-eyebrow { display: inline-block; font-family: var(--font-mono); font-size: 0.69rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.14em; color: #38BDF8; background: rgba(56,189,248,0.10); border: 1px solid rgba(56,189,248,0.25); border-radius: 999px; padding: 0.22rem 0.74rem; margin-bottom: 0.55rem; }
.br-sec-title { font-family: var(--font-display); font-size: 1.92rem; font-weight: 700; color: #F8FAFC; letter-spacing: -0.03em; margin: 0; line-height: 1.15; }
.br-sec-head.center .br-sec-title { text-align: center !important; }
.br-sec-sub { font-size: 0.95rem; color: #94A3B8; margin: 0.35rem 0 0 0 !important; max-width: 720px !important; }
.br-sec-head.center .br-sec-sub { margin: 0.35rem auto 0 auto !important; text-align: center !important; }

/* Styled Native Streamlit Buttons */
.stButton > button[kind="primary"] {
  position: relative !important; overflow: hidden !important;
  background: linear-gradient(135deg, #2563EB 0%, #0EA5E9 55%, #06B6D4 100%) !important;
  border: 1px solid rgba(125,211,252,0.35) !important; border-radius: 12px !important; color: #FFFFFF !important;
  font-family: var(--font-display) !important; font-weight: 700 !important; font-size: 0.87rem !important;
  padding: 0.54rem 1rem !important; box-shadow: 0 10px 24px -8px rgba(37,99,235,0.75) !important;
  transition: transform 0.18s ease, box-shadow 0.2s ease !important;
}
.stButton > button[kind="primary"]:hover { transform: translateY(-2px) !important; box-shadow: 0 14px 30px -8px rgba(6,182,212,0.72) !important; }
.stButton > button[kind="secondary"] {
  background: rgba(15,23,42,0.86) !important; color: #E2E8F0 !important;
  border: 1px solid rgba(148,163,184,0.26) !important; border-radius: 12px !important;
  font-family: var(--font-display) !important; font-weight: 600 !important; font-size: 0.82rem !important;
  padding: 0.48rem 0.72rem !important; transition: all 0.18s ease !important;
}
.stButton > button[kind="secondary"]:hover { background: rgba(37,99,235,0.18) !important; border-color: #38BDF8 !important; color: #FFFFFF !important; transform: translateY(-2px) !important; }
.stDownloadButton > button {
  background: linear-gradient(135deg, rgba(16,185,129,0.16), rgba(6,182,212,0.16)) !important;
  color: #A7F3D0 !important; border: 1px solid rgba(52,211,153,0.42) !important; border-radius: 12px !important;
  font-family: var(--font-display) !important; font-weight: 700 !important; font-size: 0.84rem !important;
}
.stDownloadButton > button:hover { background: linear-gradient(135deg, #059669, #0891B2) !important; color: #FFFFFF !important; border-color: transparent !important; transform: translateY(-2px) !important; }

[data-testid="stVerticalBlockBorderWrapper"] { background: var(--card) !important; backdrop-filter: blur(16px) !important; border: 1px solid var(--border) !important; border-radius: 20px !important; padding: 1.15rem 1.25rem !important; box-shadow: 0 22px 48px -26px rgba(0,0,0,0.8) !important; }
textarea, input[type="text"] { background: rgba(8,12,22,0.88) !important; color: #F8FAFC !important; border: 1px solid rgba(148,163,184,0.24) !important; border-radius: 12px !important; font-family: var(--font-body) !important; font-size: 0.91rem !important; line-height: 1.6 !important; }
textarea:focus, input[type="text"]:focus { border-color: #38BDF8 !important; box-shadow: 0 0 0 3px rgba(56,189,248,0.22) !important; }

/* Pipeline Ribbon */
.br-pipe { display: grid; grid-template-columns: repeat(6, 1fr); gap: 0.58rem; margin: 0.85rem 0 1.2rem 0; }
.br-step { position: relative; overflow: hidden; background: rgba(15,23,42,0.80); border: 1px solid var(--border); border-radius: 14px; padding: 0.62rem 0.8rem; }
.br-step::after { content: ""; position: absolute; bottom: 0; left: 0; right: 0; height: 2px; background: linear-gradient(90deg, transparent, #2563EB, #06B6D4, #10B981, transparent); background-size: 200% 100%; animation: brBeam 4.5s linear infinite; }
.br-step-num { font-family: var(--font-mono); font-size: 0.62rem; font-weight: 700; color: #38BDF8; letter-spacing: 0.08em; }
.br-step-name { font-family: var(--font-display); font-size: 0.83rem; font-weight: 700; color: #F8FAFC; margin-top: 0.1rem; }
.br-step-val { font-family: var(--font-mono); font-size: 0.68rem; color: #94A3B8; margin-top: 0.12rem; }

.br-panel-eyebrow { font-family: var(--font-mono); font-size: 0.66rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.12em; color: #38BDF8; }
.br-panel-title { font-family: var(--font-display); font-size: 1.15rem; font-weight: 700; color: #F8FAFC; margin: 0.08rem 0 0.6rem 0; }

/* KPI Bento */
.br-kpi-card { position: relative; overflow: hidden; display: flex; flex-direction: column; justify-content: center; background: linear-gradient(160deg, rgba(17,25,44,0.92), rgba(11,17,32,0.95)); border: 1px solid var(--border); border-radius: 20px; padding: 1.1rem 1.3rem 1.25rem 1.3rem; min-height: 176px; }
.br-ring-flex { display: flex; align-items: center; gap: 1.1rem; }
.br-ring-box { position: relative; width: 100px; height: 100px; flex-shrink: 0; }
.br-ring-svg { width: 100px; height: 100px; transform: rotate(-90deg); }
.br-ring-track { fill: none; stroke: rgba(148,163,184,0.16); stroke-width: 9; }
.br-ring-prog { fill: none; stroke-width: 9; stroke-linecap: round; stroke-dasharray: 276.46; stroke-dashoffset: var(--ring-offset); animation: brRingSweep 1s cubic-bezier(0.22,1,0.36,1) 0.12s both; filter: drop-shadow(0 0 10px var(--ring-glow)); }
.br-ring-center { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.br-score-num { font-family: var(--font-display); font-size: 2rem; font-weight: 700; line-height: 1; font-variant-numeric: tabular-nums; }
.br-score-of { font-family: var(--font-mono); font-size: 0.65rem; color: #94A3B8; margin-top: 0.14rem; }
.br-k-label { font-family: var(--font-mono); font-size: 0.66rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.1em; color: #94A3B8; }
.br-band { display: inline-flex; margin-top: 0.32rem; padding: 0.25rem 0.72rem; border-radius: 999px; font-family: var(--font-display); font-size: 0.84rem; font-weight: 700; }
.band-good { background: rgba(16,185,129,0.16); color: #6EE7B7; border: 1px solid rgba(52,211,153,0.45); }
.band-warn { background: rgba(245,158,11,0.16); color: #FCD34D; border: 1px solid rgba(251,191,36,0.45); }
.band-risk { background: rgba(244,63,94,0.16); color: #FDA4AF; border: 1px solid rgba(251,113,133,0.45); }
.br-mini-counts { display: flex; gap: 0.45rem; flex-wrap: wrap; margin-top: 0.6rem; }
.br-mini-chip { font-family: var(--font-mono); font-size: 0.71rem; font-weight: 600; color: #E2E8F0; background: rgba(8,12,22,0.78); border: 1px solid var(--border); border-radius: 9px; padding: 0.2rem 0.54rem; display: inline-flex; align-items: center; gap: 0.35rem; }
.br-dot { width: 7px; height: 7px; border-radius: 999px; }
.dot-c { background: #10B981; box-shadow: 0 0 8px #10B981; }
.dot-u { background: #F59E0B; box-shadow: 0 0 8px #F59E0B; }
.dot-m { background: #F43F5E; box-shadow: 0 0 8px #F43F5E; }
.br-seg-bar { display: flex; position: absolute; bottom: 0; left: 0; right: 0; height: 5px; background: rgba(148,163,184,0.12); }
.br-seg { height: 100%; transform-origin: left center; animation: brBarGrow 0.65s ease 0.1s both; }
.seg-c { background: linear-gradient(90deg, #059669, #34D399); }
.seg-u { background: linear-gradient(90deg, #D97706, #FBBF24); }
.seg-m { background: linear-gradient(90deg, #E11D48, #FB7185); }
.br-donut-legend { display: flex; justify-content: center; gap: 0.6rem; font-family: var(--font-mono); font-size: 0.6rem; color: #CBD5E1; margin-top: -0.1rem; white-space: nowrap; }
.br-donut-legend span { display: inline-flex; align-items: center; gap: 0.25rem; }
.br-intel-grid { display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: 1fr 1fr; gap: 0.62rem; min-height: 176px; }
.br-intel-tile { background: linear-gradient(155deg, rgba(17,25,44,0.9), rgba(11,17,32,0.94)); border: 1px solid var(--border); border-radius: 16px; padding: 0.65rem 0.85rem; display: flex; flex-direction: column; justify-content: center; min-height: 82px; }
.br-intel-num { font-family: var(--font-display); font-size: 1.48rem; font-weight: 700; line-height: 1.1; font-variant-numeric: tabular-nums; }
.br-intel-lbl { font-family: var(--font-mono); font-size: 0.61rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: #94A3B8; margin-top: 0.22rem; white-space: nowrap; }

/* Segmented Tabs */
.stTabs [role="tablist"] { display: flex !important; gap: 0.4rem !important; background: rgba(11,17,32,0.88) !important; border: 1px solid var(--border) !important; border-radius: 14px !important; padding: 0.3rem !important; margin-bottom: 1rem !important; width: fit-content !important; }
.stTabs button[role="tab"] { background: transparent !important; border: none !important; outline: none !important; border-radius: 10px !important; padding: 0.45rem 0.95rem !important; color: #94A3B8 !important; font-family: var(--font-display) !important; font-size: 0.86rem !important; font-weight: 600 !important; height: auto !important; }
.stTabs button[role="tab"]:hover { color: #FFFFFF !important; background: rgba(56,189,248,0.12) !important; }
.stTabs button[role="tab"][aria-selected="true"] { color: #FFFFFF !important; font-weight: 700 !important; background: linear-gradient(135deg, #2563EB 0%, #06B6D4 100%) !important; box-shadow: 0 6px 18px -6px rgba(37,99,235,0.85) !important; }
.react-aria-SelectionIndicator, [data-baseweb="tab-highlight"], [data-baseweb="tab-border"] { display: none !important; }

/* 2x3 Matrix Bento */
.br-bento { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.85rem; }
.br-dim-card { display: flex; flex-direction: column; justify-content: space-between; height: 100%; background: linear-gradient(160deg, rgba(16,24,42,0.92), rgba(11,17,32,0.94)); border: 1px solid var(--border); border-top: 3px solid rgba(148,163,184,0.3); border-radius: 17px; padding: 1rem 1.1rem; transition: transform 0.2s ease; }
.br-dim-card:hover { transform: translateY(-3px); }
.br-dim-card.st-confirmed { border-top-color: #10B981; }
.br-dim-card.st-unclear { border-top-color: #F59E0B; }
.br-dim-card.st-missing { border-top-color: #F43F5E; }
.br-dim-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 0.55rem; margin-bottom: 0.5rem; }
.br-dim-name { font-family: var(--font-display); font-size: 0.95rem; font-weight: 700; color: #F8FAFC; }
.br-dim-wt { font-family: var(--font-mono); font-size: 0.63rem; color: #64748B; text-transform: uppercase; letter-spacing: 0.08em; margin-top: 0.12rem; }
.br-dim-note { font-size: 0.83rem; color: #CBD5E1; line-height: 1.5; margin-bottom: 0.5rem; }
.br-dim-quote { font-size: 0.78rem; color: #E2E8F0; font-style: italic; background: rgba(8,12,22,0.75); border-left: 2.5px solid #38BDF8; border-radius: 0 9px 9px 0; padding: 0.35rem 0.62rem; margin-bottom: 0.5rem; }
.br-dim-foot { display: flex; align-items: center; gap: 0.55rem; margin-top: auto; }
.br-g-chip { font-family: var(--font-mono); font-size: 0.65rem; font-weight: 600; color: #7DD3FC; background: rgba(56,189,248,0.12); border: 1px solid rgba(56,189,248,0.3); padding: 0.14rem 0.48rem; border-radius: 6px; white-space: nowrap; }
.br-g-track { flex: 1; height: 5px; background: rgba(148,163,184,0.18); border-radius: 999px; overflow: hidden; }
.br-g-fill { display: block; height: 100%; border-radius: 999px; background: linear-gradient(90deg, #2563EB, #06B6D4, #10B981); }

/* Pills, Highlights & Questions */
.br-pill { display: inline-flex; align-items: center; gap: 0.25rem; padding: 0.19rem 0.6rem; border-radius: 999px; font-family: var(--font-display); font-size: 0.71rem; font-weight: 700; white-space: nowrap; }
.p-confirmed { background: rgba(16,185,129,0.16); color: #6EE7B7; border: 1px solid rgba(52,211,153,0.42); }
.p-unclear { background: rgba(245,158,11,0.16); color: #FCD34D; border: 1px solid rgba(251,191,36,0.42); }
.p-missing { background: rgba(244,63,94,0.16); color: #FDA4AF; border: 1px solid rgba(251,113,133,0.42); }
.br-highlight { background: rgba(8,12,22,0.88); border: 1px solid rgba(56,189,248,0.22); border-radius: 14px; padding: 0.95rem 1.1rem; font-size: 0.89rem; line-height: 1.82; color: #E2E8F0; white-space: pre-wrap; }
.hl-v { background: rgba(245,158,11,0.22); color: #FDE68A; border-bottom: 2px solid #F59E0B; border-radius: 5px; padding: 0.05rem 0.28rem; font-weight: 600; }
.hl-e { background: rgba(6,182,212,0.20); color: #A5F3FC; border-bottom: 2px solid #06B6D4; border-radius: 5px; padding: 0.05rem 0.28rem; font-weight: 600; }

.br-q { background: rgba(15,23,42,0.88); border: 1px solid var(--border); border-left: 3px solid #38BDF8; border-radius: 15px; padding: 0.95rem 1.15rem; margin-bottom: 0.7rem; }
.br-q-top { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; margin-bottom: 0.4rem; }
.br-q-left { display: flex; align-items: center; gap: 0.5rem; }
.br-q-rank { font-family: var(--font-mono); font-size: 0.69rem; font-weight: 700; color: #FFFFFF; background: linear-gradient(135deg, #2563EB, #06B6D4); padding: 0.14rem 0.48rem; border-radius: 7px; }
.br-q-dim { font-family: var(--font-display); font-size: 0.84rem; font-weight: 700; color: #E2E8F0; }
.br-q-text { font-size: 0.94rem; font-weight: 600; color: #F8FAFC; line-height: 1.5; }
.br-q-why { font-size: 0.8rem; color: #94A3B8; margin-top: 0.25rem; }
.br-risk-row { display: flex; align-items: center; gap: 0.65rem; margin-top: 0.48rem; }
.br-risk-track { flex: 0 0 180px; width: 180px; height: 6px; background: rgba(148,163,184,0.20); border-radius: 999px; overflow: hidden; }
.br-risk-fill { display: block; height: 100%; border-radius: 999px; }
.br-risk-lbl { font-family: var(--font-mono); font-size: 0.69rem; font-weight: 600; color: #CBD5E1; }

/* Comparison, Before->After, Architecture, Roadmap & Footer */
.br-compare-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1.1rem; }
.br-cmp-card { border-radius: 20px; padding: 1.45rem 1.6rem; border: 1px solid var(--border); background: rgba(15,23,42,0.78); }
.br-cmp-card.bad { border-top: 3px solid #F43F5E; background: linear-gradient(160deg, rgba(42,18,28,0.42), rgba(15,23,42,0.88)); }
.br-cmp-card.good { border-top: 3px solid #10B981; background: linear-gradient(160deg, rgba(12,38,34,0.48), rgba(15,23,42,0.88)); border-color: rgba(16,185,129,0.28); }
.br-cmp-title { font-family: var(--font-display); font-size: 1.15rem; font-weight: 700; color: #F8FAFC; margin: 0 0 0.8rem 0; }
.br-cmp-list { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 0.6rem; font-size: 0.9rem; color: #CBD5E1; }

.br-ba-wrap { margin-top: 1.1rem; display: grid; grid-template-columns: 1fr 48px 1fr; gap: 0.75rem; align-items: stretch; }
.br-ba-card { border-radius: 18px; padding: 1.2rem 1.35rem; border: 1px solid var(--border); background: rgba(15,23,42,0.84); }
.br-ba-card.before { border-left: 3px solid #F59E0B; }
.br-ba-card.after { border-left: 3px solid #10B981; border-color: rgba(16,185,129,0.28); }
.br-ba-tag { font-family: var(--font-mono); font-size: 0.66rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 0.48rem; }
.br-ba-quote { font-size: 0.88rem; color: #E2E8F0; line-height: 1.65; font-style: italic; margin: 0; }
.br-ba-arrow { display: flex; align-items: center; justify-content: center; font-family: var(--font-display); font-size: 1.5rem; font-weight: 700; color: #38BDF8; }
.br-ba-items { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 0.36rem; font-size: 0.84rem; color: #CBD5E1; }
.br-ba-items b { color: #F8FAFC; }

.br-feat-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.95rem; }
.br-feat-card { background: linear-gradient(160deg, rgba(16,24,42,0.88), rgba(11,17,32,0.92)); border: 1px solid var(--border); border-radius: 18px; padding: 1.2rem 1.3rem; transition: transform 0.2s ease, border-color 0.2s ease; }
.br-feat-card:hover { transform: translateY(-4px); border-color: rgba(56,189,248,0.45); }
.br-feat-num { font-family: var(--font-mono); font-size: 0.64rem; color: #38BDF8; font-weight: 700; letter-spacing: 0.1em; }
.br-feat-title { font-family: var(--font-display); font-size: 1rem; font-weight: 700; color: #F8FAFC; margin: 0.22rem 0 0.35rem 0; }
.br-feat-desc { font-size: 0.84rem; color: #94A3B8; line-height: 1.54; margin: 0; }

.br-road-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; }
.br-road-card { border-radius: 20px; padding: 1.35rem 1.45rem; background: linear-gradient(160deg, rgba(16,24,42,0.90), rgba(11,17,32,0.94)); border: 1px solid var(--border); }
.br-road-card.r1 { border-top: 3px solid #10B981; }
.br-road-card.r2 { border-top: 3px solid #F59E0B; }
.br-road-card.r3 { border-top: 3px solid #38BDF8; }
.br-road-tag { font-family: var(--font-mono); font-size: 0.66rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 0.45rem; }
.br-road-title { font-family: var(--font-display); font-size: 1.06rem; font-weight: 700; color: #F8FAFC; margin: 0 0 0.45rem 0; }
.br-road-desc { font-size: 0.85rem; color: #CBD5E1; line-height: 1.55; margin: 0; }

.br-privacy-bar { margin-top: 1.1rem; display: flex; align-items: center; justify-content: space-between; gap: 1rem; flex-wrap: wrap; background: rgba(16,185,129,0.08); border: 1px solid rgba(52,211,153,0.28); border-radius: 16px; padding: 0.9rem 1.25rem; font-size: 0.84rem; color: #D1FAE5; }
.br-footer-full { margin-top: 2.8rem; padding: 1.9rem 1.5rem 1.3rem 1.5rem; background: rgba(11,17,32,0.82); border: 1px solid var(--border); border-radius: 22px; }
.br-foot-grid { display: grid; grid-template-columns: 1.6fr 1fr 1.4fr; gap: 1.6rem; padding-bottom: 1.2rem; border-bottom: 1px solid rgba(148,163,184,0.14); }
.br-foot-h { font-family: var(--font-display); font-size: 0.88rem; font-weight: 700; color: #F8FAFC; margin: 0 0 0.55rem 0; }
.br-foot-p { font-size: 0.82rem; color: #94A3B8; line-height: 1.55; margin: 0; }
.br-foot-links { display: flex; flex-direction: column; gap: 0.36rem; }
.br-foot-links a { text-decoration: none !important; color: #94A3B8 !important; font-size: 0.82rem; }
.br-foot-links a:hover { color: #38BDF8 !important; }
.br-chips { display: flex; flex-wrap: wrap; gap: 0.36rem; }
.br-chip { font-family: var(--font-mono); font-size: 0.68rem; color: #CBD5E1; background: rgba(15,23,42,0.9); border: 1px solid var(--border); padding: 0.2rem 0.52rem; border-radius: 7px; }
.br-foot-bottom { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 0.5rem; margin-top: 1rem; font-size: 0.76rem; color: #64748B; }
.br-note { font-size: 0.75rem; color: #94A3B8; margin-top: 0.45rem; }

[data-testid="stMetric"] { background: rgba(15,23,42,0.88); border: 1px solid var(--border); border-radius: 14px; padding: 0.8rem 1rem; }
[data-testid="stMetricValue"] { font-family: var(--font-display) !important; font-weight: 700 !important; color: #38BDF8 !important; }

@media (max-width: 1100px) {
  .br-pipe { grid-template-columns: repeat(3, 1fr); }
  .br-proof-strip { grid-template-columns: repeat(2, 1fr); }
  .br-feat-grid, .br-road-grid, .br-foot-grid, .br-compare-grid, .br-bento, .br-ba-wrap { grid-template-columns: 1fr; }
  .br-ba-arrow { transform: rotate(90deg); height: 28px; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: 0.01ms !important; animation-iteration-count: 1 !important; transition-duration: 0.01ms !important; }
}
</style>
""",
    unsafe_allow_html=True,
)


def _status_pill(status: str) -> str:
    if status == "Confirmed":
        return '<span class="br-pill p-confirmed">&#10003; Confirmed</span>'
    if status == "Unclear":
        return '<span class="br-pill p-unclear">&#9888; Unclear</span>'
    return '<span class="br-pill p-missing">&#10005; Missing</span>'


def _priority_pill(priority: str) -> str:
    cls = {"High": "p-missing", "Medium": "p-unclear", "Low": "p-confirmed"}.get(priority, "p-unclear")
    return f'<span class="br-pill {cls}">{html.escape(priority)}</span>'


def _render_highlights(text: str, entities: list[dict]) -> str:
    spans: List[tuple[int, int, str]] = [(e["start"], e["end"], "hl-e") for e in entities if "start" in e and "end" in e]
    for phrase in sorted(VAGUE_TERMS, key=len, reverse=True):
        for m in re.finditer(rf"(?<!\w){re.escape(phrase)}(?!\w)", text, re.IGNORECASE):
            spans.append((m.start(), m.end(), "hl-v"))
    spans.sort(key=lambda s: (-(1 if s[2] == "hl-v" else 0), -(s[1] - s[0]), s[0]))
    accepted: List[tuple[int, int, str]] = []
    for cand in spans:
        if any(not (cand[1] <= a[0] or cand[0] >= a[1]) for a in accepted):
            continue
        accepted.append(cand)
    accepted.sort(key=lambda s: s[0])
    out: List[str] = []
    cursor = 0
    for s, e, cls in accepted:
        if s > cursor:
            out.append(html.escape(text[cursor:s]))
        out.append(f'<span class="{cls}">{html.escape(text[s:e])}</span>')
        cursor = e
    if cursor < len(text):
        out.append(html.escape(text[cursor:]))
    return f'<div class="br-highlight">{"".join(out)}</div>'


def _build_html_report(analysis: Analysis, raw_text: str) -> str:
    rows = "".join(
        f"<tr><td><b>{html.escape(r['field'])}</b></td><td>{html.escape(r['status'])}</td>"
        f"<td>{html.escape(r['evidence'] or 'To be confirmed')}</td><td>{r['grounding_score']:.0f}%</td></tr>"
        for r in analysis.matrix
    )
    return (
        f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>BriefReady Report</title>"
        f"<style>body{{font-family:'Plus Jakarta Sans',sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem;color:#0F172A}}"
        f"table{{width:100%;border-collapse:collapse;margin:1rem 0}}th,td{{border:1px solid #CBD5E1;padding:8px 10px;text-align:left}}"
        f"th{{background:#F1F5F9}}pre{{background:#F8FAFC;border:1px solid #CBD5E1;padding:1rem;border-radius:10px;white-space:pre-wrap}}</style></head>"
        f"<body><h1>BriefReady Review Report</h1>"
        f"<p><b>Clarity Score:</b> {analysis.clarity_score}/100 ({html.escape(analysis.band)})</p>"
        f"<table><tr><th>Field</th><th>Status</th><th>Evidence</th><th>Grounding</th></tr>{rows}</table>"
        f"<h2>Client Follow-Up Questions</h2><pre>{html.escape(format_followup_message(analysis))}</pre>"
        f"<h2>Original Request</h2><pre>{html.escape(raw_text)}</pre></body></html>"
    )


def _donut_chart(analysis: Analysis, height: int = 116) -> go.Figure:
    fig = go.Figure(
        data=[go.Pie(
            labels=["Confirmed", "Unclear", "Missing"],
            values=[analysis.confirmed_count, analysis.unclear_count, analysis.missing_count],
            hole=0.72,
            marker=dict(colors=["#10B981", "#F59E0B", "#F43F5E"], line=dict(color="#0B1120", width=2.5)),
            textinfo="none", domain=dict(x=[0.04, 0.96], y=[0.04, 0.96]),
            hovertemplate="<b>%{label}</b>: %{value}/6<extra></extra>",
        )]
    )
    fig.update_layout(
        height=height, margin=dict(l=4, r=4, t=4, b=4), paper_bgcolor="rgba(0,0,0,0)", showlegend=False,
        annotations=[dict(text=f"<b style='font-size:17px;color:#F8FAFC'>{analysis.confirmed_count}/6</b><br><span style='font-size:9px;color:#94A3B8'>CONFIRMED</span>", x=0.5, y=0.5, showarrow=False)],
    )
    return fig


def _per_class_chart(metrics: dict) -> go.Figure:
    cats = metrics["labels"]
    f1s = [round(metrics["per_class"][c]["f1"] * 100, 1) for c in cats]
    fig = go.Figure(go.Bar(
        x=cats, y=f1s, marker=dict(color=["#2563EB", "#38BDF8", "#06B6D4", "#10B981"]),
        text=[f"{v:.1f}%" for v in f1s], textposition="outside",
        textfont=dict(size=11, color="#F8FAFC", family="JetBrains Mono, monospace"),
    ))
    fig.update_layout(
        height=275, margin=dict(l=16, r=16, t=36, b=24), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        title=dict(text="Per-Class F1 Score (Stratified CV)", font=dict(size=13, color="#E2E8F0", family="Space Grotesk, sans-serif")),
        yaxis=dict(range=[0, 118], showgrid=True, gridcolor="rgba(148,163,184,0.12)", ticksuffix="%", tickfont=dict(size=10, color="#94A3B8")),
        xaxis=dict(tickfont=dict(size=11, color="#CBD5E1")), showlegend=False,
    )
    return fig


def _confusion_chart(metrics: dict) -> go.Figure:
    labels = metrics["labels"]
    cm = metrics["confusion_matrix"]
    fig = go.Figure(data=go.Heatmap(
        z=cm, x=labels, y=labels, text=cm, texttemplate="%{text}",
        textfont=dict(color="#F8FAFC", size=12, family="JetBrains Mono, monospace"),
        colorscale=[[0, "#0F172A"], [0.5, "#1D4ED8"], [1.0, "#06B6D4"]], showscale=False,
    ))
    fig.update_layout(
        height=275, margin=dict(l=16, r=16, t=36, b=24), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        title=dict(text="Confusion Matrix (Predicted vs. Actual)", font=dict(size=13, color="#E2E8F0", family="Space Grotesk, sans-serif")),
        xaxis=dict(title="Predicted", tickfont=dict(size=10, color="#CBD5E1"), title_font=dict(size=10, color="#94A3B8")),
        yaxis=dict(title="Actual", autorange="reversed", tickfont=dict(size=10, color="#CBD5E1"), title_font=dict(size=10, color="#94A3B8")),
    )
    return fig


# --- Session State ---
_KEYS = list(SAMPLE_PRESETS.keys())
if "sample_choice" not in st.session_state:
    st.session_state.sample_choice = _KEYS[1]
if "request" not in st.session_state:
    st.session_state.request = SAMPLE_PRESETS[_KEYS[1]]
if "stress_ran" not in st.session_state:
    st.session_state.stress_ran = False

with st.sidebar:
    st.markdown("### Engine Settings")
    threshold = st.slider("Quote grounding threshold (%)", 55, 100, 72, 1)
    st.divider()
    st.caption("Privacy: Requests stay strictly in-memory per session. Zero database, zero API keys, zero tracking.")

try:
    metrics = evaluate_classifier()
except ValueError:
    metrics = None

f1_lbl = f"{metrics['f1']*100:.1f}%" if metrics else "N/A"
acc_lbl = f"{metrics['accuracy']*100:.1f}%" if metrics else "N/A"
rows_lbl = str(metrics["rows"]) if metrics else "120"
folds_lbl = str(metrics["folds"]) if metrics else "5"

# --- SECTION 1: STICKY GLASS NAVBAR ---
st.markdown(
    f'<nav class="br-navbar">'
    f'<div class="br-nav-left">'
    f'<div class="br-nav-logo" aria-hidden="true">'
    f'<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">'
    f'<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><path d="m9 15 2 2 4-4"/>'
    f'</svg></div>'
    f'<span class="br-nav-name">BriefReady</span><span class="br-nav-ver">v2.0</span></div>'
    f'<div class="br-nav-links">'
    f'<a href="#workspace">Workspace</a><a href="#why-briefready">Why BriefReady</a>'
    f'<a href="#how-it-works">Pipeline</a><a href="#benchmarks">Benchmarks</a><a href="#roadmap">Round 3</a>'
    f'</div>'
    f'<div class="br-nav-right">'
    f'<span class="br-nav-status"><span class="br-dot-live"></span>Guardrail {threshold}%</span>'
    f'<a class="br-nav-cta" href="#workspace">Try Analyzer &rarr;</a>'
    f'</div></nav>',
    unsafe_allow_html=True,
)

# --- SECTION 2: HERO + LIVE PROOF STRIP ---
st.markdown(
    f'<section class="br-hero">'
    f'<div class="br-hero-badge">&#9670; Round 2 Hackathon Submission &middot; Deterministic NLP Engine</div>'
    f'<h1 class="br-hero-h1">Stop Guessing From <span class="br-grad-text">Messy Client Messages.</span></h1>'
    f'<p class="br-hero-sub">Turn WhatsApp, Slack, or email requests into scored, editable, '
    f'<b>quote-verified project briefs</b> &mdash; separating Confirmed facts, Unclear wording, and Missing decisions '
    f'without silent hallucinations.</p>'
    f'<div class="br-hero-actions">'
    f'<a class="br-btn-hp" href="#workspace">&#9889; Launch Live Analyzer &rarr;</a>'
    f'<a class="br-btn-hs" href="#benchmarks">&#128202; Inspect Benchmarks</a>'
    f'</div>'
    f'<div class="br-proof-strip">'
    f'<div class="br-proof-item"><div class="br-proof-val" style="color:#38BDF8">{f1_lbl}</div><div class="br-proof-lbl">Weighted F1</div><div class="br-proof-sub">{rows_lbl} samples &middot; {folds_lbl}-fold CV</div></div>'
    f'<div class="br-proof-item"><div class="br-proof-val" style="color:#34D399">{acc_lbl}</div><div class="br-proof-lbl">CV Accuracy</div><div class="br-proof-sub">Word + char TF-IDF</div></div>'
    f'<div class="br-proof-item"><div class="br-proof-val" style="color:#FBBF24">{len(VAGUE_TERMS)}+</div><div class="br-proof-lbl">Vague Phrases</div><div class="br-proof-sub">Domain lexicon + NER</div></div>'
    f'<div class="br-proof-item"><div class="br-proof-val" style="color:#60A5FA">0</div><div class="br-proof-lbl">External API Keys</div><div class="br-proof-sub">100% private in-memory</div></div>'
    f'</div></section>',
    unsafe_allow_html=True,
)

# --- SECTION 3: INTERACTIVE WORKSPACE ---
st.markdown(
    '<div id="workspace" class="br-sec-head">'
    '<span class="br-sec-eyebrow">Interactive Studio</span>'
    '<h2 class="br-sec-title">Analyze a Client Request Live</h2>'
    '<p class="br-sec-sub">Pick a preset scenario or paste your own message to score ambiguity, edit structured tables, test anti-hallucination guardrails, and export reports.</p>'
    '</div>',
    unsafe_allow_html=True,
)

p_cols = st.columns(len(_KEYS))
for idx, key in enumerate(_KEYS):
    with p_cols[idx]:
        if st.button(key, key=f"preset_{idx}", type="primary" if st.session_state.sample_choice == key else "secondary", use_container_width=True):
            st.session_state.sample_choice = key
            st.session_state.request = SAMPLE_PRESETS[key]
            st.rerun()

analysis = analyze_request(st.session_state.request, threshold=float(threshold))

st.markdown(
    f'<div class="br-pipe">'
    f'<div class="br-step"><div class="br-step-num">STEP 01</div><div class="br-step-name">Ingest</div><div class="br-step-val">{len(st.session_state.request.split())} words</div></div>'
    f'<div class="br-step"><div class="br-step-num">STEP 02</div><div class="br-step-name">spaCy NER</div><div class="br-step-val">{len(analysis.entities)} entities</div></div>'
    f'<div class="br-step"><div class="br-step-num">STEP 03</div><div class="br-step-name">ML Classify</div><div class="br-step-val">{len(analysis.findings)} sents</div></div>'
    f'<div class="br-step"><div class="br-step-num">STEP 04</div><div class="br-step-name">Vagueness</div><div class="br-step-val">{analysis.vague_count} hits</div></div>'
    f'<div class="br-step"><div class="br-step-num">STEP 05</div><div class="br-step-name">RapidFuzz</div><div class="br-step-val">{analysis.grounding_rate:.0f}% grounded</div></div>'
    f'<div class="br-step"><div class="br-step-num">STEP 06</div><div class="br-step-name">Questions</div><div class="br-step-val">{len(analysis.questions)} ranked Qs</div></div>'
    f'</div>',
    unsafe_allow_html=True,
)

left, right = st.columns([0.38, 0.62], gap="large")

with left:
    with st.container(border=True):
        st.markdown('<div class="br-panel-eyebrow">Signal Intake</div><div class="br-panel-title">Original Request</div>', unsafe_allow_html=True)
        request = st.text_area("Paste the client request", key="request", height=240, label_visibility="collapsed", placeholder="Paste a client message, email, or project brief...")
        c1, c2 = st.columns([0.66, 0.34])
        with c1:
            if st.button("⚡ Analyze Request", type="primary", use_container_width=True):
                st.toast(f"Analyzed · Clarity Score {analysis.clarity_score}/100")
        with c2:
            if st.button("Clear", use_container_width=True):
                st.session_state.request = ""
                st.rerun()
        st.markdown('<p class="br-note">&#128274; Processed locally in session memory. Avoid passwords, payment details, or NDA secrets.</p>', unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown('<div class="br-panel-eyebrow">Live Text X-Ray</div><div class="br-panel-title">Ambiguity &amp; Entity Scan</div>', unsafe_allow_html=True)
        st.markdown(_render_highlights(request, analysis.entities), unsafe_allow_html=True)
        st.markdown('<p class="br-note"><span style="color:#FBBF24;font-weight:700;">&#9632;</span> Vague wording &nbsp;&nbsp; <span style="color:#06B6D4;font-weight:700;">&#9632;</span> Concrete anchor</p>', unsafe_allow_html=True)

with right:
    for w in analysis.warnings:
        st.warning(w)

    band_cls = "band-good" if analysis.clarity_score >= 80 else "band-warn" if analysis.clarity_score >= 50 else "band-risk"
    num_col = "#34D399" if analysis.clarity_score >= 80 else "#FBBF24" if analysis.clarity_score >= 50 else "#FB7185"
    ring_glow = "rgba(16,185,129,0.65)" if analysis.clarity_score >= 80 else "rgba(245,158,11,0.65)" if analysis.clarity_score >= 50 else "rgba(244,63,94,0.65)"
    ring_offset = round(276.46 * (1.0 - max(0, min(100, analysis.clarity_score)) / 100.0), 2)
    tot = max(1, len(analysis.matrix))

    k1, k2, k3 = st.columns([0.46, 0.27, 0.27], gap="small")
    with k1:
        st.markdown(
            f'<div class="br-kpi-card"><div class="br-ring-flex">'
            f'<div class="br-ring-box"><svg class="br-ring-svg" viewBox="0 0 108 108">'
            f'<circle class="br-ring-track" cx="54" cy="54" r="44"></circle>'
            f'<circle class="br-ring-prog" cx="54" cy="54" r="44" style="stroke:{num_col};--ring-offset:{ring_offset};--ring-glow:{ring_glow};"></circle></svg>'
            f'<div class="br-ring-center"><span class="br-score-num" style="color:{num_col}">{analysis.clarity_score}</span><span class="br-score-of">/ 100</span></div></div>'
            f'<div><div class="br-k-label">Clarity Score</div><div class="br-band {band_cls}">{html.escape(analysis.band)}</div>'
            f'<div class="br-mini-counts">'
            f'<span class="br-mini-chip"><span class="br-dot dot-c"></span>{analysis.confirmed_count}</span>'
            f'<span class="br-mini-chip"><span class="br-dot dot-u"></span>{analysis.unclear_count}</span>'
            f'<span class="br-mini-chip"><span class="br-dot dot-m"></span>{analysis.missing_count}</span>'
            f'</div></div></div>'
            f'<div class="br-seg-bar">'
            f'<div class="br-seg seg-c" style="width:{analysis.confirmed_count/tot*100:.1f}%;"></div>'
            f'<div class="br-seg seg-u" style="width:{analysis.unclear_count/tot*100:.1f}%;"></div>'
            f'<div class="br-seg seg-m" style="width:{analysis.missing_count/tot*100:.1f}%;"></div>'
            f'</div></div>',
            unsafe_allow_html=True,
        )
    with k2:
        with st.container(border=True):
            st.plotly_chart(_donut_chart(analysis, height=116), use_container_width=True, config={"displayModeBar": False})
            st.markdown('<div class="br-donut-legend"><span><span class="br-dot dot-c"></span>OK</span><span><span class="br-dot dot-u"></span>Unclear</span><span><span class="br-dot dot-m"></span>Missing</span></div>', unsafe_allow_html=True)
    with k3:
        st.markdown(
            f'<div class="br-intel-grid">'
            f'<div class="br-intel-tile"><div class="br-intel-num" style="color:#38BDF8">{len(analysis.entities)}</div><div class="br-intel-lbl">Entities</div></div>'
            f'<div class="br-intel-tile"><div class="br-intel-num" style="color:#FBBF24">{analysis.vague_count}</div><div class="br-intel-lbl">Vague</div></div>'
            f'<div class="br-intel-tile"><div class="br-intel-num" style="color:#34D399">{analysis.grounding_rate:.0f}%</div><div class="br-intel-lbl">Grounded</div></div>'
            f'<div class="br-intel-tile"><div class="br-intel-num" style="color:#60A5FA">{len(analysis.questions)}</div><div class="br-intel-lbl">Questions</div></div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)

    tabs = st.tabs(["Matrix (6)", "Editable Brief", "Checklist", f"Questions ({len(analysis.questions)})", "Guardrail Lab"])

    with tabs[0]:
        cards = []
        for item in analysis.matrix:
            cls = f"st-{item['status'].lower()}"
            q_html = (
                f'<div class="br-dim-quote">&ldquo;{html.escape(item["evidence"])}&rdquo;</div>'
                f'<div class="br-dim-foot"><span class="br-g-chip">GROUNDED {item["grounding_score"]:.0f}%</span>'
                f'<div class="br-g-track"><div class="br-g-fill" style="width:{min(100, item["grounding_score"]):.0f}%;"></div></div></div>'
                if item["evidence"]
                else '<div class="br-dim-foot"><span class="br-g-chip" style="color:#FDA4AF;border-color:rgba(251,113,133,0.38);background:rgba(244,63,94,0.12);">NO QUOTE IN SOURCE</span></div>'
            )
            cards.append(
                f'<div class="br-dim-card {cls}"><div><div class="br-dim-top">'
                f'<div><div class="br-dim-name">{html.escape(item["field"])}</div><div class="br-dim-wt">Weight {item["weight"]}/5</div></div>'
                f'{_status_pill(item["status"])}</div><div class="br-dim-note">{html.escape(item["reason"])}</div></div>{q_html}</div>'
            )
        st.markdown(f'<div class="br-bento">{"".join(cards)}</div>', unsafe_allow_html=True)
        with st.expander("Score factors & extracted entities"):
            for factor in analysis.score_factors:
                st.markdown(f"- {factor}")
            if analysis.entities:
                st.dataframe(pd.DataFrame([{"Entity": e["text"], "Type": e["label"]} for e in analysis.entities]), hide_index=True, use_container_width=True)

    with tabs[1]:
        brief_df = pd.DataFrame([
            {"Requirement": f.text, "Category": f.category, "Status": f.status, "Conf.": f.confidence, "Ground %": round(f.grounding_score, 0), "Source quote": f.quote or "To be confirmed"}
            for f in analysis.findings
        ])
        edited_brief = st.data_editor(
            brief_df, use_container_width=True, hide_index=True,
            column_config={"Status": st.column_config.SelectboxColumn(options=["Confirmed", "Unclear", "Missing"], required=True)},
            key="brief_editor",
        )
        brief_md = format_brief_markdown(analysis)
        b1, b2, b3, b4 = st.columns(4)
        with b1:
            if st.button("Copy Brief", use_container_width=True):
                txt = "\n".join(f"- [{r['Status']}] {r['Requirement']} ({r['Category']}: {r['Source quote']})" for _, r in edited_brief.iterrows())
                components_html(f"<script>navigator.clipboard.writeText({json.dumps(txt)});</script>", height=0)
                st.toast("Edited brief copied")
        with b2:
            st.download_button("⬇ .csv", edited_brief.to_csv(index=False).encode("utf-8"), "briefready-brief.csv", "text/csv", use_container_width=True)
        with b3:
            st.download_button("⬇ .md", brief_md.encode("utf-8"), "briefready-brief.md", "text/markdown", use_container_width=True)
        with b4:
            st.download_button("⬇ .html", _build_html_report(analysis, request).encode("utf-8"), "briefready-report.html", "text/html", use_container_width=True)
        with st.expander("Preview Markdown"):
            st.code(brief_md, language="markdown")

    with tabs[2]:
        matrix_df = pd.DataFrame([
            {"Field": m["field"], "Weight": m["weight"], "Status": m["status"], "Ground %": round(m["grounding_score"], 0), "Evidence": m["evidence"] or "To be confirmed"}
            for m in analysis.matrix
        ])
        edited_matrix = st.data_editor(
            matrix_df, use_container_width=True, hide_index=True,
            column_config={"Status": st.column_config.SelectboxColumn(options=["Confirmed", "Unclear", "Missing"], required=True)},
            key="matrix_editor",
        )
        st.download_button("⬇ Download checklist .csv", edited_matrix.to_csv(index=False).encode("utf-8"), "briefready-checklist.csv", "text/csv", use_container_width=True)

    with tabs[3]:
        if analysis.questions:
            for idx, q in enumerate(analysis.questions, start=1):
                r_col = "linear-gradient(90deg, #E11D48, #FB7185)" if q["priority"] == "High" else "linear-gradient(90deg, #D97706, #FBBF24)" if q["priority"] == "Medium" else "linear-gradient(90deg, #059669, #34D399)"
                st.markdown(
                    f'<div class="br-q"><div class="br-q-top"><span class="br-q-left"><span class="br-q-rank">#{idx}</span>'
                    f'<span class="br-q-dim">{html.escape(q["field"])} &middot; {q["status"]}</span></span>{_priority_pill(q["priority"])}</div>'
                    f'<div class="br-q-text">{html.escape(q["question"])}</div>'
                    f'<div class="br-q-why">{html.escape(q["reason"])}</div>'
                    f'<div class="br-risk-row"><div class="br-risk-track"><div class="br-risk-fill" style="width:{q["risk"]}%;background:{r_col};"></div></div>'
                    f'<span class="br-risk-lbl">RISK {q["risk"]}/100</span></div></div>',
                    unsafe_allow_html=True,
                )
        else:
            st.success("All 6 core brief dimensions are Confirmed — ready to quote!")
        followup = format_followup_message(analysis)
        st.text_area("Ready-to-send client message", value=followup, height=130, key="followup_box")
        if st.button("Copy Follow-Up Questions", type="primary", use_container_width=True):
            components_html(f"<script>navigator.clipboard.writeText({json.dumps(followup)});</script>", height=0)
            st.toast("Follow-up message copied")

    with tabs[4]:
        st.caption(f"Test any claim against the pasted request using **RapidFuzz** (threshold: **{threshold}%**). Unverified claims are downgraded to **Missing**.")
        gc1, gc2 = st.columns(2)
        with gc1:
            t_claim = st.text_input("Test claim", value="Client confirmed $12,000 USD budget")
        with gc2:
            t_quote = st.text_input("Proposed quote", value="Our confirmed budget is $12,000 USD fixed fee")
        gb1, gb2 = st.columns(2)
        with gb1:
            if st.button("Verify Claim", type="primary", use_container_width=True):
                res = verify_claim(request, t_quote, threshold=float(threshold))
                if res["verified"]:
                    st.success(f"Verified ({res['score']:.1f}% >= {threshold}%).")
                else:
                    st.error(f"Blocked & downgraded to Missing ({res['score']:.1f}% < {threshold}%).")
        with gb2:
            if st.button("Run 3-Claim Stress Test", use_container_width=True):
                st.session_state.stress_ran = True
        if st.session_state.stress_ran:
            st.dataframe(
                pd.DataFrame([
                    {"Claim": c["claim"], "Score %": r["score"], "Outcome": "Accepted" if r["verified"] else "Blocked → Missing"}
                    for c in DEMO_HALLUCINATED_CLAIMS
                    for r in [verify_claim(request, c["proposed_quote"], threshold=float(threshold))]
                ]),
                hide_index=True, use_container_width=True,
            )

# --- SECTION 4: WHY BRIEFREADY + BEFORE/AFTER ---
st.markdown(
    '<div id="why-briefready" class="br-sec-head center">'
    '<span class="br-sec-eyebrow">Differentiation</span>'
    '<h2 class="br-sec-title">Why Deterministic NLP Beats Black-Box AI</h2>'
    '<p class="br-sec-sub">Generic chatbots silently invent missing scope details. BriefReady proves every extracted fact against the raw client text.</p>'
    '</div>'
    '<div class="br-compare-grid">'
    '<div class="br-cmp-card bad"><h3 class="br-cmp-title"><span style="color:#FB7185;">&#10005;</span> Generic LLM Wrapper</h3>'
    '<ul class="br-cmp-list">'
    '<li><span style="color:#FB7185;">&#10005;</span> Silently invents budgets, pages, and deadlines when clients omit them.</li>'
    '<li><span style="color:#FB7185;">&#10005;</span> No mathematical quote check or hallucination rejection guardrail.</li>'
    '<li><span style="color:#FB7185;">&#10005;</span> Sends client messages to third-party APIs.</li>'
    '</ul></div>'
    '<div class="br-cmp-card good"><h3 class="br-cmp-title"><span style="color:#34D399;">&#10003;</span> BriefReady NLP Studio</h3>'
    '<ul class="br-cmp-list">'
    '<li><span style="color:#34D399;">&#10003;</span> Validates every record with <b>Pydantic</b> &mdash; unresolved stays <i>To be confirmed</i>.</li>'
    '<li><span style="color:#34D399;">&#10003;</span> Verifies every quote mathematically with <b>RapidFuzz</b>.</li>'
    '<li><span style="color:#34D399;">&#10003;</span> Zero API keys, zero database, 100% private in-memory session.</li>'
    '</ul></div></div>'
    '<div class="br-ba-wrap">'
    '<div class="br-ba-card before"><div class="br-ba-tag" style="color:#FBBF24;">Before &middot; Raw Client Message</div>'
    '<p class="br-ba-quote">&ldquo;Need a <span class="hl-v">modern</span>, <span class="hl-v">clean</span> website <span class="hl-v">ASAP</span>. Maybe <span class="hl-v">a few pages</span> and we&rsquo;ll <span class="hl-v">sort out</span> the budget <span class="hl-v">soon</span>!&rdquo;</p></div>'
    '<div class="br-ba-arrow">&rarr;</div>'
    '<div class="br-ba-card after"><div class="br-ba-tag" style="color:#34D399;">After &middot; BriefReady Structured Output</div>'
    '<ul class="br-ba-items">'
    '<li>&#9888; <b>Scope / Pages / Budget / Deadline:</b> Unclear &mdash; grounded verbatim</li>'
    '<li>&#10005; <b>Definition of Done:</b> Missing &mdash; locked to <i>To be confirmed</i></li>'
    '<li>&#128172; <b>Action:</b> Risk-ranked client follow-up message ready in 1 click</li>'
    '</ul></div></div>',
    unsafe_allow_html=True,
)

# --- SECTION 5: PIPELINE ARCHITECTURE ---
st.markdown(
    '<div id="how-it-works" class="br-sec-head center">'
    '<span class="br-sec-eyebrow">Architecture</span>'
    '<h2 class="br-sec-title">Six Transparent Data Science Stages</h2>'
    '<p class="br-sec-sub">Every score, badge, and clarifying question traces directly to auditable Python modules.</p>'
    '</div>'
    '<div class="br-feat-grid">'
    '<div class="br-feat-card"><div class="br-feat-num">STAGE 01 &middot; NLP &amp; NER</div><div class="br-feat-title">spaCy + Regex NER</div><p class="br-feat-desc">Segments chat/email sentences and extracts dates, money, URLs, emails, quantities, and platforms.</p></div>'
    '<div class="br-feat-card"><div class="br-feat-num">STAGE 02 &middot; ML MODEL</div><div class="br-feat-title">TF-IDF + LogReg</div><p class="br-feat-desc">Word + char_wb TF-IDF with balanced Logistic Regression classifies Deliverables, Constraints, Timeline, and Responsibility.</p></div>'
    '<div class="br-feat-card"><div class="br-feat-num">STAGE 03 &middot; SCORING</div><div class="br-feat-title">Vagueness Detector</div><p class="br-feat-desc">Expanded domain lexicon detects subjective adjectives, unanchored dates, open scope, and unowned actions.</p></div>'
    '<div class="br-feat-card"><div class="br-feat-num">STAGE 04 &middot; GUARDRAIL</div><div class="br-feat-title">RapidFuzz Grounding</div><p class="br-feat-desc">Verifies every cited quote against source text and auto-downgrades unsupported claims via Pydantic.</p></div>'
    '<div class="br-feat-card"><div class="br-feat-num">STAGE 05 &middot; MATRIX</div><div class="br-feat-title">6-Field Completeness</div><p class="br-feat-desc">Weighted schema checks Scope, Pages/Features, Content Owner, Deadline, Budget, and Definition of Done.</p></div>'
    '<div class="br-feat-card"><div class="br-feat-num">STAGE 06 &middot; ACTION</div><div class="br-feat-title">Risk-Ranked Questions</div><p class="br-feat-desc">Prioritizes follow-up questions with editable tables, clipboard copy, and CSV / Markdown / HTML export.</p></div>'
    '</div>',
    unsafe_allow_html=True,
)

# --- SECTION 6: LIVE BENCHMARKS ---
st.markdown(
    '<div id="benchmarks" class="br-sec-head center">'
    '<span class="br-sec-eyebrow">Empirical Proof</span>'
    '<h2 class="br-sec-title">Live Cross-Validated Evaluation Benchmarks</h2>'
    '<p class="br-sec-sub">Computed dynamically on <code>data/synthetic_requests.csv</code> via stratified cross-validation.</p>'
    '</div>',
    unsafe_allow_html=True,
)

if metrics:
    bm1, bm2, bm3, bm4 = st.columns(4)
    bm1.metric("Dataset Rows", f"{metrics['rows']}", f"{metrics['folds']}-fold CV")
    bm2.metric("CV Accuracy", f"{metrics['accuracy']*100:.1f}%")
    bm3.metric("Weighted Precision", f"{metrics['precision']*100:.1f}%")
    bm4.metric("Weighted F1", f"{metrics['f1']*100:.1f}%", f"Recall {metrics['recall']*100:.1f}%")
    ch1, ch2 = st.columns(2, gap="medium")
    with ch1:
        with st.container(border=True):
            st.plotly_chart(_per_class_chart(metrics), use_container_width=True, config={"displayModeBar": False})
    with ch2:
        with st.container(border=True):
            st.plotly_chart(_confusion_chart(metrics), use_container_width=True, config={"displayModeBar": False})

# --- SECTION 7: ROUND 3 ROADMAP ---
st.markdown(
    '<div id="roadmap" class="br-sec-head center">'
    '<span class="br-sec-eyebrow">What Comes Next</span>'
    '<h2 class="br-sec-title">Three Major Improvements for Round 3</h2>'
    '<p class="br-sec-sub">Clear, measurable next milestones built directly on the validated Round 2 engine.</p>'
    '</div>'
    '<div class="br-road-grid">'
    '<div class="br-road-card r1"><div class="br-road-tag" style="color:#34D399;">Improvement 01</div><h3 class="br-road-title">300+ Real-World Dataset &amp; Embeddings</h3><p class="br-road-desc">Expand beyond synthetic CSVs to anonymized freelance requests, benchmark transformer embeddings vs. TF-IDF + LogReg, and publish threshold curves.</p></div>'
    '<div class="br-road-card r2"><div class="br-road-tag" style="color:#FBBF24;">Improvement 02</div><h3 class="br-road-title">Multi-Turn Diffing &amp; Multilingual</h3><p class="br-road-desc">Compare follow-up client replies against the original brief to track Clarity Score deltas and scope creep, plus Hinglish/multilingual sentence handling.</p></div>'
    '<div class="br-road-card r3"><div class="br-road-tag" style="color:#38BDF8;">Improvement 03</div><h3 class="br-road-title">Public Launch &amp; User Validation</h3><p class="br-road-desc">Public cloud deployment, PDF/DOCX uploads, user feedback from freelancers, accessibility audit, and gated rewrite assist behind RapidFuzz checks.</p></div>'
    '</div>'
    '<div class="br-privacy-bar">'
    '<span><b>&#128274; Privacy &amp; Transparency Guarantee:</b> In-memory session only, zero accounts, zero DB, XSS-safe rendering. Evaluation CSV is transparently synthetic; no external LLM APIs used.</span>'
    '<span style="font-family:var(--font-mono);font-size:0.74rem;color:#6EE7B7;">100% DETERMINISTIC</span>'
    '</div>',
    unsafe_allow_html=True,
)

# --- SECTION 8: MULTI-COLUMN FOOTER ---
_CHIPS = "".join(f'<span class="br-chip">{t}</span>' for t in ["Streamlit", "spaCy", "scikit-learn", "RapidFuzz", "Pydantic", "Pandas", "NumPy", "Plotly", "Matplotlib"])
st.markdown(
    f'<div class="br-footer-full">'
    f'<div class="br-foot-grid">'
    f'<div><div class="br-foot-h">BriefReady</div><p class="br-foot-p">Data Science &amp; NLP project brief review tool turning informal client messages into scored, editable, quote-verified briefs.</p></div>'
    f'<div><div class="br-foot-h">Navigate</div><div class="br-foot-links">'
    f'<a href="#workspace">Workspace</a><a href="#why-briefready">Why BriefReady</a><a href="#how-it-works">Pipeline</a><a href="#benchmarks">Benchmarks</a><a href="#roadmap">Round 3</a>'
    f'</div></div>'
    f'<div><div class="br-foot-h">Disclosed Tech Stack</div><div class="br-chips">{_CHIPS}</div></div>'
    f'</div>'
    f'<div class="br-foot-bottom"><span>BriefReady &middot; Round 2 Submission (CodeCrafter3-0-2/Smartpaths_CC3H-143)</span><span>AI-assisted scaffolding disclosed &middot; Human-in-the-loop required</span></div>'
    f'</div>',
    unsafe_allow_html=True,
)
