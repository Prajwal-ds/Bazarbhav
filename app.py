"""BazarBhav (बाजारभाव) — Bilingual Agri-Price & Weather Intelligence Agent.

Run locally with:
    streamlit run app.py
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.analytics import (
    AnalyticsSummary,
    COMMODITY_NAMES_MR,
    MANDI_NAMES_MR,
    SIGNAL_HOLD,
    SIGNAL_SELL,
    SIGNAL_WATCH,
    build_chart_takeaway,
    compute_analytics,
    filter_series,
    list_commodities,
    list_mandis,
    load_mandi_data,
)
from core.audio import build_spoken_script, generate_audio_brief
from core.graphics import (
    get_weather_icon_svg,
    render_brand_header_html,
    render_crop_hero_card_html,
    render_kpi_card_html,
)
from core.llm_brief import BriefResult, build_whatsapp_url, generate_bazar_brief, has_valid_api_key
from data.generate_data import DEFAULT_OUTPUT_PATH, generate_data, needs_regeneration
from eval.run_eval import DEFAULT_RESULTS_PATH, run_evaluation

# ---------------------------------------------------------------------------
# Page Config & Agri-Fintech Custom CSS
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="BazarBhav (बाजारभाव) | Maharashtra Mandi Intelligence",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

AGRI_FINTECH_CSS = """
<style>
    /* Layered soft Agri-Fintech gradient + subtle organic dot texture */
    .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"] {
        background: linear-gradient(135deg, #EEF6F0 0%, #F7FAF8 45%, #EAF3EC 100%) !important;
        color: #111827 !important;
    }
    .stApp::before {
        content: "";
        position: fixed;
        inset: 0;
        pointer-events: none;
        background-image: radial-gradient(rgba(27, 67, 50, 0.08) 1px, transparent 1px);
        background-size: 26px 26px;
        opacity: 0.55;
        z-index: 0;
    }
    header[data-testid="stHeader"] {
        background: transparent !important;
        height: 2.5rem !important;
    }
    [data-testid="stToolbar"] button,
    [data-testid="stToolbar"] svg {
        color: #1B4332 !important;
        fill: #1B4332 !important;
    }
    .block-container,
    [data-testid="stMainBlockContainer"] {
        position: relative;
        z-index: 1;
        max-width: 100% !important;
        width: 100% !important;
        padding-top: 3.2rem !important;
        padding-bottom: 1.5rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
    }
    /* Smooth CSS animations */
    @keyframes fadeSlideUp {
        0% {
            opacity: 0;
            transform: translateY(10px);
        }
        100% {
            opacity: 1;
            transform: translateY(0);
        }
    }
    @keyframes floatY {
        0%, 100% {
            transform: translateY(0px);
        }
        50% {
            transform: translateY(-6px);
        }
    }
    @keyframes pulseDot {
        0% {
            box-shadow: 0 0 0 0 currentColor;
            opacity: 1;
        }
        70% {
            box-shadow: 0 0 0 8px rgba(0, 0, 0, 0);
            opacity: 0.85;
        }
        100% {
            box-shadow: 0 0 0 0 rgba(0, 0, 0, 0);
            opacity: 1;
        }
    }
    .bb-crop-float {
        animation: floatY 3s ease-in-out infinite;
    }
    .bb-pulse-dot {
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 999px;
        margin-right: 0.45rem;
        vertical-align: middle;
        animation: pulseDot 1.9s ease-out infinite;
    }
    /* High-contrast native Streamlit text, labels, captions */
    .stApp p,
    .stApp li,
    .stApp label,
    [data-testid="stWidgetLabel"] p,
    [data-testid="stWidgetLabel"] label,
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li {
        color: #111827 !important;
    }
    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p {
        color: #475569 !important;
        font-size: 0.84rem !important;
    }
    .stApp h1, .stApp h2, .stApp h3, .stApp h4 {
        color: #1B4332 !important;
    }
    /* High-contrast Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
        background-color: #FFFFFF;
        padding: 0.35rem 0.5rem;
        border-radius: 14px;
        border: 1px solid #D1DDD5;
        margin-bottom: 0.65rem;
    }
    .stTabs button[data-baseweb="tab"] {
        background-color: transparent !important;
        color: #334155 !important;
        font-weight: 700 !important;
        font-size: 0.96rem !important;
        padding: 0.5rem 1.05rem !important;
        border-radius: 10px !important;
        border: none !important;
    }
    .stTabs button[data-baseweb="tab"] p {
        color: #334155 !important;
        font-weight: 700 !important;
        margin: 0 !important;
    }
    .stTabs button[data-baseweb="tab"]:hover {
        background-color: #ECFDF5 !important;
        color: #1B4332 !important;
    }
    .stTabs button[data-baseweb="tab"]:hover p {
        color: #1B4332 !important;
    }
    .stTabs button[data-baseweb="tab"][aria-selected="true"] {
        background-color: #1B4332 !important;
        color: #FFFFFF !important;
    }
    .stTabs button[data-baseweb="tab"][aria-selected="true"] p {
        color: #FFFFFF !important;
    }
    .stTabs [data-baseweb="tab-highlight"] {
        display: none !important;
    }
    /* High-contrast Selectboxes & Dropdown Menus */
    [data-baseweb="select"] > div {
        background-color: #FFFFFF !important;
        color: #111827 !important;
        border: 1.5px solid #CBD5E1 !important;
        border-radius: 10px !important;
    }
    [data-baseweb="select"] span,
    [data-baseweb="select"] div,
    [data-baseweb="select"] input {
        color: #111827 !important;
    }
    [data-baseweb="select"] svg {
        fill: #1B4332 !important;
        color: #1B4332 !important;
    }
    ul[data-baseweb="menu"],
    div[data-baseweb="popover"] > div {
        background-color: #FFFFFF !important;
        color: #111827 !important;
        border: 1px solid #CBD5E1 !important;
    }
    li[role="option"] {
        background-color: #FFFFFF !important;
        color: #111827 !important;
    }
    li[role="option"]:hover,
    li[role="option"][aria-selected="true"] {
        background-color: #ECFDF5 !important;
        color: #1B4332 !important;
        font-weight: 700 !important;
    }
    /* High-contrast Radio Language Toggle */
    [data-testid="stRadio"] > div {
        background-color: #FFFFFF !important;
        border: 1.5px solid #CBD5E1 !important;
        border-radius: 999px !important;
        padding: 0.22rem 0.65rem !important;
        justify-content: flex-end;
        gap: 0.85rem;
    }
    [data-testid="stRadio"] label,
    [data-testid="stRadio"] label p,
    [data-testid="stRadio"] label div {
        color: #111827 !important;
        font-weight: 700 !important;
        margin-bottom: 0 !important;
    }
    /* High-contrast Expanders */
    [data-testid="stExpander"] {
        background-color: #FFFFFF !important;
        border: 1px solid #D1DDD5 !important;
        border-radius: 14px !important;
        margin-bottom: 0.7rem !important;
    }
    [data-testid="stExpander"] details summary {
        background-color: #FFFFFF !important;
        color: #1B4332 !important;
        font-weight: 700 !important;
        border-radius: 14px !important;
        padding: 0.55rem 0.9rem !important;
    }
    [data-testid="stExpander"] details summary p,
    [data-testid="stExpander"] details summary span,
    [data-testid="stExpander"] details summary svg {
        color: #1B4332 !important;
        fill: #1B4332 !important;
        font-weight: 700 !important;
    }
    /* High-contrast Buttons & Link Buttons with hover lift */
    .stButton > button[kind="primary"],
    .stButton > button[data-testid="stBaseButton-primary"] {
        background-color: #1B4332 !important;
        color: #FFFFFF !important;
        border: 1.5px solid #1B4332 !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        padding: 0.52rem 1rem !important;
        transition: transform 0.22s ease, box-shadow 0.22s ease, background-color 0.22s ease !important;
    }
    .stButton > button[kind="primary"]:hover,
    .stButton > button[data-testid="stBaseButton-primary"]:hover {
        background-color: #15803D !important;
        border-color: #15803D !important;
        transform: translateY(-2px);
        box-shadow: 0 8px 18px rgba(21, 128, 61, 0.22) !important;
    }
    .stButton > button[kind="primary"] p,
    .stButton > button[data-testid="stBaseButton-primary"] p {
        color: #FFFFFF !important;
    }
    .stButton > button[kind="secondary"],
    .stButton > button[data-testid="stBaseButton-secondary"],
    .stLinkButton > a {
        background: rgba(255, 255, 255, 0.94) !important;
        color: #1B4332 !important;
        border: 1.5px solid #1B4332 !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        padding: 0.52rem 1rem !important;
        text-decoration: none !important;
        transition: transform 0.22s ease, box-shadow 0.22s ease, background-color 0.22s ease !important;
    }
    .stButton > button[kind="secondary"] p,
    .stButton > button[data-testid="stBaseButton-secondary"] p,
    .stLinkButton > a p {
        color: #1B4332 !important;
    }
    .stButton > button[kind="secondary"]:hover,
    .stButton > button[data-testid="stBaseButton-secondary"]:hover,
    .stLinkButton > a:hover {
        background-color: #DCFCE7 !important;
        transform: translateY(-2px);
        box-shadow: 0 8px 18px rgba(27, 67, 50, 0.14) !important;
    }
    /* High-contrast Text Input (City Search) */
    [data-testid="stTextInput"] input {
        background-color: rgba(255, 255, 255, 0.95) !important;
        color: #111827 !important;
        border: 1.5px solid #CBD5E1 !important;
        border-radius: 10px !important;
        padding: 0.48rem 0.85rem !important;
    }
    [data-testid="stTextInput"] input::placeholder {
        color: #64748B !important;
    }
    [data-testid="stTextInput"] input:focus {
        border-color: #1B4332 !important;
        box-shadow: 0 0 0 2px rgba(27, 67, 50, 0.15) !important;
    }
    /* Clean light code preview & JSON viewer */
    [data-testid="stCodeBlock"] pre,
    [data-testid="stCode"] pre {
        background-color: #F8FAFC !important;
        color: #0F172A !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 10px !important;
    }
    [data-testid="stJson"] {
        background-color: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 12px !important;
        padding: 0.6rem !important;
    }
    /* Tighten vertical spacing between Streamlit elements */
    [data-testid="stVerticalBlock"] {
        gap: 0.65rem !important;
    }
    hr {
        margin: 0.7rem 0 !important;
        border-color: #D1DDD5 !important;
    }
    /* Brand Header */
    .bb-header-wrap {
        display: flex;
        align-items: center;
        gap: 0.85rem;
        padding: 0.1rem 0;
    }
    .bb-logo-box {
        flex-shrink: 0;
        display: flex;
        align-items: center;
    }
    .bb-title-row {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 0.55rem;
    }
    .bb-brand-title {
        font-size: 1.55rem;
        font-weight: 800;
        color: #1B4332;
        letter-spacing: -0.02em;
        line-height: 1.15;
    }
    .bb-brand-tag {
        background: #DCFCE7;
        color: #1B4332;
        border: 1px solid #86EFAC;
        font-size: 0.78rem;
        font-weight: 700;
        padding: 0.14rem 0.6rem;
        border-radius: 999px;
    }
    .bb-brand-sub {
        font-size: 0.9rem;
        color: #475569;
        margin-top: 0.12rem;
    }
    /* Crop Hero Card — Glassmorphic elevated + hover lift */
    .bb-hero-card {
        display: grid;
        grid-template-columns: 1.45fr 1fr 1.15fr;
        gap: 1rem;
        align-items: center;
        background: rgba(255, 255, 255, 0.92);
        backdrop-filter: blur(8px);
        -webkit-backdrop-filter: blur(8px);
        border: 1px solid rgba(209, 221, 213, 0.95);
        border-radius: 18px;
        padding: 0.95rem 1.25rem;
        margin: 0.25rem 0 0.5rem 0;
        box-shadow: 0 8px 24px rgba(27, 67, 50, 0.08);
        animation: fadeSlideUp 0.45s ease-out both;
        transition: transform 0.25s ease, box-shadow 0.25s ease;
    }
    .bb-hero-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 12px 24px rgba(27, 67, 50, 0.10);
    }
    .bb-hero-left {
        display: flex;
        align-items: center;
        gap: 1rem;
        min-width: 0;
    }
    .bb-crop-art {
        flex-shrink: 0;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    .bb-hero-identity {
        min-width: 0;
    }
    .bb-hero-crop {
        font-size: 1.38rem;
        font-weight: 800;
        color: #1B4332;
        line-height: 1.2;
    }
    .bb-hero-mandi {
        font-size: 0.88rem;
        color: #475569;
        margin-top: 0.25rem;
        font-weight: 500;
    }
    .bb-trend-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        border: 1px solid;
        border-radius: 999px;
        padding: 0.22rem 0.72rem;
        margin-top: 0.55rem;
        font-size: 0.84rem;
        font-weight: 700;
    }
    .bb-hero-center {
        border-left: 1px solid #E2E8F0;
        padding-left: 1.2rem;
    }
    .bb-hero-kpi-lbl {
        font-size: 0.78rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #64748B;
    }
    .bb-hero-price {
        font-size: 2.35rem;
        font-weight: 800;
        color: #0F172A;
        line-height: 1.08;
        margin: 0.18rem 0;
    }
    .bb-hero-unit {
        font-size: 0.84rem;
        font-weight: 600;
        color: #475569;
    }
    .bb-hero-right {
        display: flex;
        justify-content: stretch;
    }
    .bb-action-badge {
        width: 100%;
        border: 2px solid;
        border-radius: 16px;
        padding: 0.9rem 1.05rem;
    }
    .bb-action-title {
        font-size: 1.18rem;
        font-weight: 800;
        line-height: 1.25;
    }
    .bb-action-reason {
        font-size: 0.85rem;
        font-weight: 600;
        margin-top: 0.32rem;
        line-height: 1.4;
        opacity: 0.94;
    }
    /* Elevated Content Cards — Glassmorphic */
    .bb-panel-card {
        background: rgba(255, 255, 255, 0.92);
        backdrop-filter: blur(8px);
        -webkit-backdrop-filter: blur(8px);
        border: 1px solid rgba(209, 221, 213, 0.9);
        border-radius: 16px;
        padding: 1rem 1.2rem;
        height: 100%;
        box-shadow: 0 6px 18px rgba(27, 67, 50, 0.06);
        animation: fadeSlideUp 0.45s ease-out both;
        transition: transform 0.25s ease, box-shadow 0.25s ease;
    }
    .bb-panel-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 12px 24px rgba(27, 67, 50, 0.10);
    }
    .bb-panel-head {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        font-size: 0.92rem;
        font-weight: 800;
        color: #1B4332;
        text-transform: uppercase;
        letter-spacing: 0.03em;
        margin-bottom: 0.55rem;
    }
    .bb-panel-title {
        font-size: 1.08rem;
        font-weight: 800;
        color: #0F172A;
        margin-bottom: 0.4rem;
    }
    .bb-panel-text {
        font-size: 0.98rem;
        line-height: 1.62;
        color: #334155;
        margin: 0;
    }
    .bb-weather-stats {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 0.5rem;
        margin-top: 0.85rem;
    }
    .bb-w-chip {
        background: #F7F9F7;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 0.5rem 0.65rem;
        text-align: center;
    }
    .bb-w-val {
        font-size: 0.98rem;
        font-weight: 800;
        color: #0F172A;
    }
    .bb-w-lbl {
        font-size: 0.72rem;
        font-weight: 600;
        color: #64748B;
    }
    /* Analyst KPI Cards — Glassmorphic */
    .bb-kpi-card {
        background: rgba(255, 255, 255, 0.92);
        backdrop-filter: blur(8px);
        -webkit-backdrop-filter: blur(8px);
        border: 1px solid rgba(209, 221, 213, 0.9);
        border-radius: 14px;
        padding: 0.9rem 1.05rem;
        height: 100%;
        box-shadow: 0 5px 16px rgba(27, 67, 50, 0.06);
        animation: fadeSlideUp 0.45s ease-out both;
        transition: transform 0.25s ease, box-shadow 0.25s ease;
    }
    .bb-kpi-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 12px 24px rgba(27, 67, 50, 0.10);
    }
    .bb-kpi-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 0.4rem;
        margin-bottom: 0.35rem;
    }
    .bb-kpi-lbl {
        font-size: 0.78rem;
        font-weight: 700;
        color: #475569;
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }
    .bb-kpi-badge {
        font-size: 0.72rem;
        font-weight: 700;
        padding: 0.14rem 0.52rem;
        border-radius: 999px;
        white-space: nowrap;
    }
    .bb-kpi-val {
        font-size: 1.55rem;
        font-weight: 800;
        color: #1B4332;
        line-height: 1.15;
    }
    .bb-kpi-cap {
        font-size: 0.8rem;
        color: #64748B;
        margin-top: 0.25rem;
    }
    /* Dynamic Chart Takeaway Banner */
    .bb-takeaway {
        background: #ECFDF5;
        border: 1px solid #A7F3D0;
        border-left: 5px solid #15803D;
        border-radius: 12px;
        padding: 0.75rem 1rem;
        color: #064E3B;
        font-size: 0.94rem;
        font-weight: 600;
        margin-top: 0.35rem;
        margin-bottom: 1.15rem;
    }
    /* Telemetry Pills */
    .bb-pill {
        display: inline-block;
        padding: 0.32rem 0.78rem;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 700;
        margin: 0 0.4rem 0.45rem 0;
        border: 1px solid transparent;
    }
    .bb-telemetry-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 1.05rem 1.2rem;
        box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04);
    }
    @media (max-width: 900px) {
        .bb-hero-card {
            grid-template-columns: 1fr;
        }
        .bb-hero-center {
            border-left: none;
            border-top: 1px solid #E2E8F0;
            padding-left: 0;
            padding-top: 0.85rem;
        }
        .bb-hero-price {
            font-size: 2rem;
        }
    }
</style>
"""
st.markdown(AGRI_FINTECH_CSS, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Auto-Generate Data (if missing or <15 cities) & City Search Helpers
# ---------------------------------------------------------------------------
if needs_regeneration(DEFAULT_OUTPUT_PATH):
    generate_data(output_path=DEFAULT_OUTPUT_PATH, force=True)

# Search aliases so legacy city names and nearby Maharashtra towns match cleanly.
CITY_ALIASES: Dict[str, str] = {
    "aurangabad": "Chhatrapati Sambhajinagar",
    "sambhajinagar": "Chhatrapati Sambhajinagar",
    "औरंगाबाद": "Chhatrapati Sambhajinagar",
    "संभाजीनगर": "Chhatrapati Sambhajinagar",
    "ahmednagar": "Ahilyanagar",
    "nagar": "Ahilyanagar",
    "अहमदनगर": "Ahilyanagar",
    "नगर": "Ahilyanagar",
    "bhusaval": "Bhusawal",
    "nasik": "Nashik",
    "poona": "Pune",
    "solapoor": "Solapur",
    "sholapur": "Solapur",
}

NEAREST_MAJOR_MANDI: Dict[str, str] = {
    "wardha": "Nagpur",
    "वर्धा": "Nagpur",
    "chandrapur": "Nagpur",
    "चंद्रपूर": "Nagpur",
    "bhandara": "Nagpur",
    "भंडारा": "Nagpur",
    "gondia": "Nagpur",
    "गोंदिया": "Nagpur",
    "gadchiroli": "Nagpur",
    "गडचिरोली": "Nagpur",
    "jalna": "Chhatrapati Sambhajinagar",
    "जालना": "Chhatrapati Sambhajinagar",
    "beed": "Chhatrapati Sambhajinagar",
    "बीड": "Chhatrapati Sambhajinagar",
    "parbhani": "Latur",
    "परभणी": "Latur",
    "hingoli": "Latur",
    "हिंगोली": "Latur",
    "nanded": "Latur",
    "नांदेड": "Latur",
    "osmanabad": "Latur",
    "dharashiv": "Latur",
    "धाराशिव": "Latur",
    "buldhana": "Akola",
    "बुलढाणा": "Akola",
    "washim": "Akola",
    "वाशिम": "Akola",
    "mumbai": "Pune",
    "मुंबई": "Pune",
    "thane": "Pune",
    "ठाणे": "Pune",
    "navi mumbai": "Pune",
    "raigad": "Pune",
    "रायगड": "Pune",
    "palghar": "Nashik",
    "पालघर": "Nashik",
    "baramati": "Pune",
    "बारामती": "Pune",
    "pimpri": "Pune",
    "malegaon": "Lasalgaon",
    "मालेगाव": "Lasalgaon",
    "shirdi": "Ahilyanagar",
    "शिर्डी": "Ahilyanagar",
    "kopargaon": "Ahilyanagar",
    "ichalkaranji": "Kolhapur",
    "इचलकरंजी": "Kolhapur",
    "karad": "Satara",
    "कराड": "Satara",
    "miraj": "Sangli",
    "मिरज": "Sangli",
    "sindhudurg": "Ratnagiri",
    "सिंधुदुर्ग": "Ratnagiri",
    "chiplun": "Ratnagiri",
    "चिपळूण": "Ratnagiri",
    "alibag": "Ratnagiri",
    "chopda": "Jalgaon",
    "चोपडा": "Jalgaon",
    "chalisgaon": "Jalgaon",
    "चाळीसगाव": "Jalgaon",
    "pachora": "Jalgaon",
    "पाचोरा": "Jalgaon",
    "jamner": "Jalgaon",
    "जामनेर": "Jalgaon",
    "shirpur": "Dhule",
    "शिरपूर": "Dhule",
}


def filter_mandis_by_query(
    all_mandis: list[str], query: str
) -> Tuple[list[str], Optional[str]]:
    """Filter mandis by English/Marathi substring or alias; fallback to nearest major mandi."""
    q = (query or "").strip().lower()
    if not q:
        return all_mandis, None

    prefix_matches: list[str] = []
    substring_matches: list[str] = []
    for m in all_mandis:
        mr = MANDI_NAMES_MR.get(m, "")
        m_low = m.lower()
        mr_low = mr.lower()
        if m_low.startswith(q) or mr_low.startswith(q):
            prefix_matches.append(m)
        elif q in m_low or q in mr_low:
            substring_matches.append(m)

    matches = prefix_matches + [m for m in substring_matches if m not in prefix_matches]

    for alias_key, canonical in CITY_ALIASES.items():
        if q in alias_key and canonical in all_mandis and canonical not in matches:
            matches.append(canonical)

    if matches:
        return matches, None

    nearest = "Pune"
    for town_key, hub in NEAREST_MAJOR_MANDI.items():
        if town_key in q or q in town_key:
            if hub in all_mandis:
                nearest = hub
                break
    return [nearest], nearest


@st.cache_data(show_spinner=False)
def get_dataset(csv_mtime: float) -> pd.DataFrame:
    _ = csv_mtime  # Invalidates cache whenever CSV is regenerated.
    return load_mandi_data(DEFAULT_OUTPUT_PATH)


def get_cached_brief(summary: AnalyticsSummary, allow_llm: bool = True) -> BriefResult:
    cache: Dict[str, BriefResult] = st.session_state.setdefault("brief_cache", {})
    key = f"{summary.mandi}|{summary.commodity}|{summary.latest_date}|{allow_llm}"
    if key not in cache:
        cache[key] = generate_bazar_brief(summary, allow_llm=allow_llm)
    return cache[key]


def load_eval_results() -> Optional[Dict[str, Any]]:
    if not DEFAULT_RESULTS_PATH.exists():
        return None
    try:
        return json.loads(DEFAULT_RESULTS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return None


# ---------------------------------------------------------------------------
# High-Readability Plotly Charts (plotly_white)
# ---------------------------------------------------------------------------
def make_price_forecast_chart(series_df: pd.DataFrame, summary: AnalyticsSummary) -> go.Figure:
    """Chart 1: Actual Modal Price vs. 7-Day Forecast + Confidence Band + Anomalies."""
    fig = go.Figure()

    band_df = series_df.dropna(subset=["forecast_7d", "forecast_upper", "forecast_lower"])
    if not band_df.empty:
        fig.add_trace(
            go.Scatter(
                x=band_df["date"],
                y=band_df["forecast_upper"],
                mode="lines",
                line=dict(width=0),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=band_df["date"],
                y=band_df["forecast_lower"],
                mode="lines",
                line=dict(width=0),
                fill="tonexty",
                fillcolor="rgba(59, 130, 246, 0.14)",
                name="Baseline Confidence Band",
                hoverinfo="skip",
            )
        )

    fig.add_trace(
        go.Scatter(
            x=series_df["date"],
            y=series_df["modal_price"],
            mode="lines",
            name="Actual Modal Price (₹/qtl)",
            line=dict(color="#1B4332", width=2.8),
            hovertemplate="<b>%{x|%d %b %Y}</b><br>Actual: ₹%{y:,.0f}/qtl<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=series_df["date"],
            y=series_df["forecast_7d"],
            mode="lines",
            name="7-Day Rolling Forecast",
            line=dict(color="#3B82F6", width=2.2, dash="dash"),
            hovertemplate="7-Day Baseline: ₹%{y:,.0f}/qtl<extra></extra>",
        )
    )

    anomalies = series_df[series_df["is_anomaly"]]
    if not anomalies.empty:
        fig.add_trace(
            go.Scatter(
                x=anomalies["date"],
                y=anomalies["modal_price"],
                mode="markers",
                name="Anomaly (|z| ≥ 2.0)",
                marker=dict(
                    color="#DC2626",
                    size=11,
                    symbol="diamond",
                    line=dict(color="#FFFFFF", width=1.4),
                ),
                customdata=anomalies[["anomaly_type", "price_zscore", "arrival_zscore"]],
                hovertemplate=(
                    "<b>Anomaly · %{x|%d %b %Y}</b><br>"
                    "Modal Price: ₹%{y:,.0f}/qtl<br>"
                    "Type: %{customdata[0]}<br>"
                    "Price Z: %{customdata[1]:+.2f} | Arrival Z: %{customdata[2]:+.2f}<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        template="plotly_white",
        title=dict(
            text=f"{summary.mandi} — {summary.commodity}: Actual Price vs. 7-Day Baseline & Anomalies",
            x=0.01,
            font=dict(size=16, color="#1B4332"),
        ),
        height=410,
        margin=dict(l=18, r=18, t=78, b=24),
        hovermode="x unified",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0.0,
            bgcolor="rgba(255,255,255,0.8)",
        ),
        yaxis=dict(title="Price (₹ / Quintal)", gridcolor="#E2E8F0"),
        xaxis=dict(title="", gridcolor="#F1F5F9"),
    )
    return fig


def make_weather_arrival_chart(series_df: pd.DataFrame, summary: AnalyticsSummary) -> go.Figure:
    """Chart 2: Dual-panel Arrival Volume vs. Temperature & Rainfall with thresholds."""
    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.10,
        subplot_titles=(
            "Arrival Volume (tonnes) vs. Temperature (°C)",
            "Daily Rainfall (mm) & Spoilage Threshold",
        ),
        specs=[[{"secondary_y": True}, {"secondary_y": False}]],
    )

    fig.add_trace(
        go.Bar(
            x=series_df["date"],
            y=series_df["arrival_tonnes"],
            name="Arrivals (t)",
            marker_color="rgba(27, 67, 50, 0.34)",
            hovertemplate="Arrivals: %{y:.1f} t<extra></extra>",
        ),
        row=1,
        col=1,
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=series_df["date"],
            y=series_df["temp_c"],
            mode="lines",
            name="Temperature (°C)",
            line=dict(color="#D97706", width=2.2),
            hovertemplate="Temp: %{y:.1f}°C<extra></extra>",
        ),
        row=1,
        col=1,
        secondary_y=True,
    )
    fig.add_hline(
        y=summary.temp_threshold_c,
        line_dash="dot",
        line_color="#DC2626",
        annotation_text=f"Heat Limit {summary.temp_threshold_c:.1f}°C",
        annotation_position="top left",
        row=1,
        col=1,
        secondary_y=True,
    )

    fig.add_trace(
        go.Bar(
            x=series_df["date"],
            y=series_df["rainfall_mm"],
            name="Rainfall (mm)",
            marker_color="rgba(37, 99, 235, 0.62)",
            hovertemplate="Rainfall: %{y:.1f} mm<extra></extra>",
        ),
        row=1,
        col=2,
    )
    fig.add_hline(
        y=summary.rain_threshold_mm,
        line_dash="dot",
        line_color="#DC2626",
        annotation_text=f"Rain Limit {summary.rain_threshold_mm:.0f} mm",
        annotation_position="top left",
        row=1,
        col=2,
    )

    fig.update_yaxes(title_text="Tonnes", row=1, col=1, secondary_y=False, gridcolor="#E2E8F0")
    fig.update_yaxes(title_text="Temp (°C)", row=1, col=1, secondary_y=True, showgrid=False)
    fig.update_yaxes(title_text="Rainfall (mm)", row=1, col=2, gridcolor="#E2E8F0")
    fig.update_layout(
        template="plotly_white",
        height=320,
        margin=dict(l=18, r=18, t=68, b=20),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.08, xanchor="left", x=0.0),
    )
    return fig


def make_per_crop_mape_chart(eval_data: Dict[str, Any]) -> go.Figure:
    """Horizontal bar chart comparing average MAPE (%) across all 5 crops."""
    per_crop = eval_data.get("summary", {}).get("per_crop_mape", {})
    if not per_crop:
        df_sc = pd.DataFrame(eval_data.get("scenarios", []))
        if not df_sc.empty:
            per_crop = df_sc.groupby("commodity")["mape_pct"].mean().round(2).to_dict()

    items = sorted(per_crop.items(), key=lambda kv: kv[1], reverse=True)
    crops = [k for k, _ in items]
    vals = [float(v) for _, v in items]
    colors = ["#15803D" if v < 3.5 else ("#0F766E" if v < 5.0 else "#D97706") for v in vals]

    fig = go.Figure(
        data=[
            go.Bar(
                y=crops,
                x=vals,
                orientation="h",
                marker_color=colors,
                text=[f"{v:.2f}%" for v in vals],
                textposition="outside",
                hovertemplate="<b>%{y}</b><br>Avg MAPE: %{x:.2f}%<extra></extra>",
            )
        ]
    )
    x_max = max(vals) * 1.28 if vals else 10.0
    fig.update_layout(
        template="plotly_white",
        title=dict(text="Per-Crop Forecast Error (Avg MAPE %)", x=0.01, font=dict(size=15, color="#1B4332")),
        height=340,
        margin=dict(l=12, r=28, t=48, b=22),
        xaxis=dict(title="MAPE (%) — Lower is Better", range=[0, x_max], gridcolor="#E2E8F0"),
        yaxis=dict(title=""),
    )
    return fig


def _style_eval_dataframe(df_scenarios: pd.DataFrame):
    """Apply subtle color coding to signals and schema validation cells."""

    def _color_signal(val: object) -> str:
        s = str(val)
        if s == SIGNAL_SELL:
            return "background-color: #DCFCE7; color: #166534; font-weight: 700;"
        if s == SIGNAL_HOLD:
            return "background-color: #FEF3C7; color: #92400E; font-weight: 700;"
        if s == SIGNAL_WATCH:
            return "background-color: #FEE2E2; color: #B91C1C; font-weight: 700;"
        return ""

    def _color_schema(val: object) -> str:
        if bool(val):
            return "background-color: #DCFCE7; color: #166534; font-weight: 700;"
        return "background-color: #FEE2E2; color: #B91C1C; font-weight: 700;"

    styler = df_scenarios.style.map(_color_signal, subset=["action_signal"]).map(
        _color_schema, subset=["schema_valid"]
    )
    return styler.format(
        {
            "modal_price_inr": "₹{:,.0f}",
            "change_7d_pct": "{:+.1f}%",
            "mae_inr": "₹{:,.1f}",
            "mape_pct": "{:.2f}%",
            "brief_latency_ms": "{:.2f} ms",
        }
    )


# ---------------------------------------------------------------------------
# Load Dataset & Top Brand Header
# ---------------------------------------------------------------------------
df_all = get_dataset(DEFAULT_OUTPUT_PATH.stat().st_mtime)
mandis = list_mandis(df_all)
commodities = list_commodities(df_all)

if "lang" not in st.session_state:
    st.session_state["lang"] = "mr"

hdr_left, hdr_right = st.columns([3.8, 1.2], vertical_alignment="center")
with hdr_right:
    chosen_lang = st.radio(
        "Language / भाषा",
        options=["मराठी", "English"],
        index=0 if st.session_state["lang"] == "mr" else 1,
        horizontal=True,
        label_visibility="collapsed",
        key="lang_toggle",
    )
    st.session_state["lang"] = "mr" if chosen_lang == "मराठी" else "en"

lang = st.session_state["lang"]
is_mr = lang == "mr"

with hdr_left:
    st.markdown(render_brand_header_html(is_mr), unsafe_allow_html=True)

st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Two Main Views: Field Mode & Analyst & Eval Dashboard
# ---------------------------------------------------------------------------
tab_field_lbl = "🌾 शेतकरी मोड (Field Mode)" if is_mr else "🌾 Field Mode (शेतकरी मोड)"
tab_analyst_lbl = (
    "📊 विश्लेषक व मूल्यमापन डॅशबोर्ड" if is_mr else "📊 Analyst & Eval Dashboard"
)
tab_field, tab_analyst = st.tabs([tab_field_lbl, tab_analyst_lbl])

# ---------------------------------------------------------------------------
# TAB 1: FIELD MODE (Uncluttered, Mobile-Friendly + City Search)
# ---------------------------------------------------------------------------
with tab_field:
    s_col, f1, f2 = st.columns([1.8, 1.2, 1.0])
    with s_col:
        city_query = st.text_input(
            "🔍 शहर / बाजार समिती शोधा" if is_mr else "🔍 Search City / Mandi",
            value="",
            placeholder=(
                "उदा. नागपूर, पुणे, रावेर, नाशिक..."
                if is_mr
                else "e.g., Nagpur, Pune, Raver, Nashik..."
            ),
            key="city_search_input",
        )

    filtered_mandis, fallback_hub = filter_mandis_by_query(mandis, city_query)
    if fallback_hub is not None:
        hub_mr = MANDI_NAMES_MR.get(fallback_hub, fallback_hub)
        notice_txt = (
            f"'{city_query.strip()}' साठी थेट मंडी माहिती उपलब्ध नाही — जवळची प्रमुख महाराष्ट्र मंडी दाखवत आहे: {hub_mr} ({fallback_hub})."
            if is_mr
            else f"Exact mandi data unavailable for '{city_query.strip()}' — showing nearest major Maharashtra mandi: {fallback_hub} ({hub_mr})."
        )
        st.info(notice_txt)

    default_idx = filtered_mandis.index("Jalgaon") if "Jalgaon" in filtered_mandis else 0
    with f1:
        mandi = st.selectbox(
            "📍 बाजार समिती (Mandi)" if is_mr else "📍 Mandi",
            options=filtered_mandis,
            index=default_idx,
            format_func=lambda m: (
                f"{MANDI_NAMES_MR.get(m, m)} ({m})" if is_mr else f"{m} ({MANDI_NAMES_MR.get(m, m)})"
            ),
            key="mandi_select",
        )
    with f2:
        commodity = st.selectbox(
            "🌱 पीक (Crop)" if is_mr else "🌱 Crop",
            options=commodities,
            index=commodities.index("Banana") if "Banana" in commodities else 0,
            format_func=lambda c: (
                f"{COMMODITY_NAMES_MR.get(c, c)} ({c})"
                if is_mr
                else f"{c} ({COMMODITY_NAMES_MR.get(c, c)})"
            ),
            key="commodity_select",
        )

    series_raw = filter_series(df_all, mandi, commodity)
    series_df, summary = compute_analytics(series_raw, z_threshold=2.0)
    brief_result = get_cached_brief(summary, allow_llm=True)
    brief = brief_result.brief

    # Prominent Visual Crop Hero Card with inline SVG
    st.markdown(render_crop_hero_card_html(summary, is_mr), unsafe_allow_html=True)

    # Side-by-side Daily Brief + Weather Alert Cards
    bc1, bc2 = st.columns(2)
    with bc1:
        brief_head = "दैनिक बाजार सारांश" if is_mr else "Daily Market Brief"
        headline = brief.headline_mr if is_mr else brief.headline_en
        body = brief.summary_mr if is_mr else brief.summary_en
        trend_svg = get_weather_icon_svg("up" if summary.change_7d_abs >= 0 else "down", size=22)
        st.markdown(
            (
                f'<div class="bb-panel-card">'
                f'<div class="bb-panel-head">{trend_svg}<span>{html.escape(brief_head)}</span></div>'
                f'<div class="bb-panel-title">{html.escape(headline)}</div>'
                f'<p class="bb-panel-text">{html.escape(body)}</p>'
                f'</div>'
            ),
            unsafe_allow_html=True,
        )

    with bc2:
        w_head = "हवामान व नासधूस इशारा" if is_mr else "Weather & Spoilage Alert"
        w_svg = get_weather_icon_svg(summary.weather_kind, size=24)
        alert_txt = brief.weather_alert_mr if is_mr else brief.weather_alert_en
        w_status = (
            ("जोखीम: दक्षता घ्या" if is_mr else "Risk Active — Protect Stock")
            if summary.weather_risk
            else ("अनुकूल हवामान" if is_mr else "Conditions Favorable")
        )
        w_color = "#DC2626" if summary.weather_risk else "#15803D"
        st.markdown(
            (
                f'<div class="bb-panel-card">'
                f'<div class="bb-panel-head">{w_svg}<span>{html.escape(w_head)}</span></div>'
                f'<div class="bb-panel-title" style="color:{w_color};">{html.escape(w_status)}</div>'
                f'<p class="bb-panel-text">{html.escape(alert_txt)}</p>'
                f'<div class="bb-weather-stats">'
                f'<div class="bb-w-chip"><div class="bb-w-val">{summary.latest_temp_c:.1f}°C</div><div class="bb-w-lbl">{"तापमान" if is_mr else "Temp"}</div></div>'
                f'<div class="bb-w-chip"><div class="bb-w-val">{summary.latest_rainfall_mm:.1f} mm</div><div class="bb-w-lbl">{"पाऊस" if is_mr else "Rainfall"}</div></div>'
                f'<div class="bb-w-chip"><div class="bb-w-val">{summary.latest_arrival_tonnes:,.0f} {"टन" if is_mr else "t"}</div><div class="bb-w-lbl">{"आवक" if is_mr else "Arrivals"}</div></div>'
                f'</div></div>'
            ),
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)

    # Audio Read-Aloud & One-Click WhatsApp Share
    act1, act2 = st.columns(2)
    audio_cache: Dict[str, Any] = st.session_state.setdefault("audio_cache", {})
    audio_key = f"{summary.mandi}|{summary.commodity}|{summary.latest_date}|{lang}"

    with act1:
        listen_lbl = "🔊 ऐका (मराठी ऑडिओ सारांश)" if is_mr else "🔊 Listen (Audio Brief)"
        if st.button(listen_lbl, type="primary", width="stretch", key="btn_listen"):
            spoken = build_spoken_script(brief, summary, lang=lang)
            with st.spinner("ऑडिओ तयार होत आहे..." if is_mr else "Generating audio brief..."):
                audio_cache[audio_key] = generate_audio_brief(spoken, lang=lang)

    with act2:
        wa_url = build_whatsapp_url(brief.whatsapp_message)
        wa_lbl = "📲 WhatsApp वर शेअर करा" if is_mr else "📲 Share on WhatsApp"
        st.link_button(wa_lbl, url=wa_url, width="stretch")

    if audio_key in audio_cache:
        audio_res = audio_cache[audio_key]
        if audio_res.success and audio_res.audio_bytes:
            st.audio(audio_res.audio_bytes, format="audio/mp3")
        else:
            st.info(audio_res.error_message or "Audio playback is unavailable offline.")

    with st.expander(
        "📋 WhatsApp संदेश पहा / कॉपी करा" if is_mr else "📋 WhatsApp Message Preview / Copy",
        expanded=False,
    ):
        st.code(brief.whatsapp_message, language=None)

# ---------------------------------------------------------------------------
# TAB 2: ANALYST & EVAL DASHBOARD (High-Clarity + Reading Guide)
# ---------------------------------------------------------------------------
with tab_analyst:
    # 1. Built-in Reading Guide
    with st.expander("📖 How to Read This Dashboard (Quick Guide)", expanded=True):
        st.markdown(
            """
1. **Price & Forecast Chart:** Compare the solid **forest-green actual price line** against the dashed **slate-blue 7-day baseline** and its shaded confidence band. **Red diamonds** mark statistically unusual spikes or drops (`|z| >= 2.0`).
2. **Accuracy Metrics (MAE & MAPE):** **MAE** shows the average rupee gap (`₹/quintal`) between forecast and actual price; **MAPE** expresses that gap as a percentage. Under **10%** is strong for volatile agri-commodities (BazarBhav targets `< 5%`).
3. **AI Brief & Reliability Check:** Every generated brief must pass strict **Pydantic (`BazarBrief`) schema validation** with tracked latency (`ms`). If `GEMINI_API_KEY` is absent or unavailable, deterministic bilingual fallback keeps the UI 100% crash-proof.
            """.strip()
        )

    # Load evaluation snapshot for top KPI row & eval panel
    eval_data = load_eval_results()
    if eval_data is None:
        with st.spinner("Running initial 15-scenario evaluation..."):
            eval_data = run_evaluation(use_llm=True, save_path=DEFAULT_RESULTS_PATH)
    ev_sum = eval_data.get("summary", {})

    # 2. Top KPI Row (4 Styled Metric Cards with native help tooltips via caption/st.metric)
    k1, k2, k3, k4 = st.columns(4)
    mape_badge = "Strong (<10%)" if summary.mape_pct < 10 else "Watch"
    schema_rate = float(ev_sum.get("schema_validation_pass_rate_pct", 100.0))
    median_lat = float(ev_sum.get("median_brief_latency_ms", brief_result.latency_ms))

    with k1:
        st.markdown(
            render_kpi_card_html(
                label="Forecast Error (MAPE)",
                value=f"{summary.mape_pct:.2f}%",
                caption="Avg % gap vs actual price",
                accent="#15803D",
                badge_text=mape_badge,
            ),
            unsafe_allow_html=True,
        )
        st.caption("ℹ️ Metric definition", help="Mean Absolute Percentage Error: average percentage difference between the 7-day rolling forecast and actual modal prices. Below 10% indicates strong accuracy.")

    with k2:
        st.markdown(
            render_kpi_card_html(
                label="Avg Rupee Error (MAE)",
                value=f"₹{summary.mae_inr:,.1f}/qtl",
                caption=f"For {summary.mandi} {summary.commodity}",
                accent="#1B4332",
            ),
            unsafe_allow_html=True,
        )
        st.caption("ℹ️ Metric definition", help="Mean Absolute Error: average rupee deviation per quintal between predicted baseline and actual mandi modal price.")

    with k3:
        st.markdown(
            render_kpi_card_html(
                label="Detected Anomalies",
                value=f"{summary.total_anomaly_count}",
                caption=f"{summary.recent_30d_total_anomalies} in last 30d (|z| ≥ 2.0)",
                accent="#DC2626",
                badge_text=f"Z={summary.latest_price_zscore:+.2f}",
                badge_bg="#FEE2E2" if abs(summary.latest_price_zscore) >= 2.0 else "#F1F5F9",
                badge_fg="#B91C1C" if abs(summary.latest_price_zscore) >= 2.0 else "#334155",
            ),
            unsafe_allow_html=True,
        )
        st.caption("ℹ️ Metric definition", help="Count of days where price or arrival volume deviated by at least 2.0 standard deviations from the prior 21-day rolling average.")

    with k4:
        st.markdown(
            render_kpi_card_html(
                label="AI Schema Pass Rate",
                value=f"{schema_rate:.0f}% Valid",
                caption=f"Median latency: {median_lat:.2f} ms",
                accent="#D97706",
                badge_text="Pydantic",
                badge_bg="#FEF3C7",
                badge_fg="#92400E",
            ),
            unsafe_allow_html=True,
        )
        st.caption("ℹ️ Metric definition", help="Share of 15 evaluated briefs strictly passing BazarBrief Pydantic schema validation, alongside median generation time in milliseconds.")

    # 3. High-Readability Interactive Plotly Charts
    st.plotly_chart(
        make_price_forecast_chart(series_df, summary),
        width="stretch",
    )

    # Dynamic 1-sentence plain-English takeaway banner directly below Chart 1
    takeaway = build_chart_takeaway(summary)
    st.markdown(
        f'<div class="bb-takeaway">💡 {html.escape(takeaway)}</div>',
        unsafe_allow_html=True,
    )

    # Chart 2: Weather & Arrival Context
    st.plotly_chart(
        make_weather_arrival_chart(series_df, summary),
        width="stretch",
    )

    st.divider()

    # 4. AI Brief Telemetry & Structured Output Viewer
    st.subheader("AI Brief Telemetry & Structured Output (`BazarBrief`)")
    t_left, t_right = st.columns([1.45, 1.0])

    with t_left:
        st.json(json.loads(brief_result.raw_json), expanded=True)

    with t_right:
        is_live = brief_result.source == "gemini-2.5-flash"
        mode_bg = "#DCFCE7" if is_live else "#FEF3C7"
        mode_fg = "#166534" if is_live else "#92400E"
        mode_lbl = "Live Gemini (gemini-2.5-flash)" if is_live else "Deterministic Fallback"
        schema_bg = "#DCFCE7" if brief_result.schema_valid else "#FEE2E2"
        schema_fg = "#166534" if brief_result.schema_valid else "#B91C1C"
        schema_lbl = "Schema Validation: Passed" if brief_result.schema_valid else "Schema Validation: Failed"

        st.markdown(
            (
                f'<div class="bb-telemetry-card">'
                f'<div style="font-weight:800;color:#1B4332;margin-bottom:0.65rem;">Runtime Reliability Status</div>'
                f'<div>'
                f'<span class="bb-pill" style="background:{mode_bg};color:{mode_fg};border-color:{mode_fg}33;">Mode: {html.escape(mode_lbl)}</span>'
                f'<span class="bb-pill" style="background:{schema_bg};color:{schema_fg};border-color:{schema_fg}33;">{html.escape(schema_lbl)}</span>'
                f'<span class="bb-pill" style="background:#E0F2FE;color:#075985;border-color:#7DD3FC;">Latency: {brief_result.latency_ms:.2f} ms</span>'
                f'</div>'
                f'<p style="font-size:0.89rem;color:#475569;line-height:1.55;margin-top:0.55rem;">'
                f'Strict <b>Pydantic (<code>BazarBrief</code>)</b> validation guarantees every required '
                f'bilingual field, action enum, and WhatsApp message length constraint is met before rendering. '
                f'This prevents malformed LLM JSON or missing fields from ever breaking the farmer-facing UI.'
                f'</p>'
                f'<div style="font-size:0.8rem;color:#64748B;margin-top:0.4rem;">'
                f'GEMINI_API_KEY configured: <b>{has_valid_api_key()}</b>'
                f'{" · Fallback reason: " + html.escape(brief_result.fallback_reason) if brief_result.fallback_reason else ""}'
                f'</div>'
                f'</div>'
            ),
            unsafe_allow_html=True,
        )
        st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
        if st.button("🔄 Regenerate Current Brief", width="stretch", key="btn_regen_brief"):
            st.session_state["brief_cache"].pop(
                f"{summary.mandi}|{summary.commodity}|{summary.latest_date}|True",
                None,
            )
            st.rerun()

    st.divider()

    # 5. 15-Case Model Evaluation Panel
    eh1, eh2 = st.columns([3.2, 1.3], vertical_alignment="center")
    with eh1:
        st.subheader("15-Case Model Evaluation (`eval/eval_results.json`)")
        st.caption(
            f"Overall Avg MAE: **₹{float(ev_sum.get('avg_mae_inr', 0)):,.2f}/qtl** · "
            f"Overall Avg MAPE: **{float(ev_sum.get('avg_mape_pct', 0)):.2f}%** · "
            f"Total Anomalies: **{int(ev_sum.get('total_anomalies_detected', 0))}** · "
            f"Mode: `{eval_data.get('mode', 'deterministic-fallback')}`"
        )
    with eh2:
        if st.button("▶ Re-run 15-Case Eval", type="primary", width="stretch", key="btn_rerun_eval"):
            with st.spinner("Running 15 scenarios across all 5 mandis & 5 crops..."):
                eval_data = run_evaluation(use_llm=True, save_path=DEFAULT_RESULTS_PATH)
            st.success("Evaluation refreshed!")

    ev_left, ev_right = st.columns([1.0, 1.45])
    with ev_left:
        st.plotly_chart(make_per_crop_mape_chart(eval_data), width="stretch")

    with ev_right:
        df_sc = pd.DataFrame(eval_data.get("scenarios", []))
        if not df_sc.empty:
            cols = [
                "id",
                "mandi",
                "commodity",
                "action_signal",
                "modal_price_inr",
                "change_7d_pct",
                "mae_inr",
                "mape_pct",
                "anomaly_count",
                "schema_valid",
                "brief_latency_ms",
            ]
            show_cols = [c for c in cols if c in df_sc.columns]
            st.dataframe(
                _style_eval_dataframe(df_sc[show_cols]),
                width="stretch",
                hide_index=True,
                height=340,
            )
