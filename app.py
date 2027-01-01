"""BazarBhav (बाजारभाव) — Bilingual Agri-Price & Weather Intelligence Agent.

Run locally with:
    streamlit run app.py
"""

from __future__ import annotations

import html
import json
import re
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
from core.farmer_tools import (
    MSP_REFERENCE_2026_27,
    calculate_farm_khata,
    check_msp_status,
    compare_mandi_net_profit,
    get_maharashtra_schemes,
)
from core.graphics import (
    get_crop_svg,
    get_farm_background_html,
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
    /* Transparent Streamlit shell so the animated rural farm scenery shows through */
    html,
    body {
        background-color: #FAF7F2 !important;
    }
    .stApp,
    [data-testid="stAppViewContainer"] {
        background: transparent !important;
        color: #111827 !important;
    }
    [data-testid="stMain"] {
        background: transparent !important;
        position: relative;
        z-index: 1;
        color: #111827 !important;
    }
    /* Frosted glassmorphism overrides so all cards stay razor-sharp over farm scenery */
    .bb-hero-card,
    .bb-panel-card,
    .bb-kpi-card,
    .bb-trust-card,
    .bb-khata-card,
    .bb-msp-card,
    .bb-scheme-card,
    .bb-telemetry-card,
    .bb-crop-tile,
    .bb-context-strip {
        background: rgba(255, 255, 255, 0.88) !important;
        backdrop-filter: blur(10px) !important;
        -webkit-backdrop-filter: blur(10px) !important;
        border: 1px solid rgba(27, 67, 50, 0.12) !important;
        box-shadow: 0 8px 24px rgba(27, 67, 50, 0.08) !important;
    }
    .bb-crop-tile-active {
        background: rgba(253, 243, 225, 0.92) !important;
        border: 2.5px solid #C88A2E !important;
        box-shadow: 0 8px 22px rgba(200, 138, 46, 0.24) !important;
    }
    .bb-winner-banner {
        background: linear-gradient(135deg, rgba(236, 253, 245, 0.92) 0%, rgba(220, 252, 231, 0.92) 100%) !important;
        backdrop-filter: blur(10px) !important;
        -webkit-backdrop-filter: blur(10px) !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        background: rgba(255, 255, 255, 0.88) !important;
        backdrop-filter: blur(10px) !important;
        -webkit-backdrop-filter: blur(10px) !important;
    }
    [data-testid="stExpander"] {
        background: rgba(255, 255, 255, 0.88) !important;
        backdrop-filter: blur(10px) !important;
        -webkit-backdrop-filter: blur(10px) !important;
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
    /* High-contrast Number Inputs (Farmer Tools) */
    [data-testid="stNumberInput"] > div > div {
        background-color: rgba(255, 255, 255, 0.96) !important;
        border: 1.5px solid #CBD5E1 !important;
        border-radius: 10px !important;
    }
    [data-testid="stNumberInput"] input {
        background-color: transparent !important;
        color: #111827 !important;
        font-weight: 700 !important;
    }
    [data-testid="stNumberInput"] button {
        background-color: #F1F5F9 !important;
        color: #1B4332 !important;
        border-color: #CBD5E1 !important;
    }
    [data-testid="stNumberInput"] button:hover {
        background-color: #DCFCE7 !important;
    }
    /* Farmer Tools — Context Strip, Winner Banner, Khata Bar, MSP & Schemes */
    .bb-context-strip {
        display: inline-flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.65rem;
        background: rgba(255, 255, 255, 0.9);
        border: 1px solid #CBD5E1;
        border-radius: 999px;
        padding: 0.35rem 0.95rem;
        font-size: 0.88rem;
        font-weight: 700;
        color: #1B4332;
        margin-bottom: 0.35rem;
    }
    .bb-winner-banner {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 0.85rem;
        background: linear-gradient(135deg, #ECFDF5 0%, #DCFCE7 100%);
        border: 1.5px solid #86EFAC;
        border-left: 6px solid #15803D;
        border-radius: 16px;
        padding: 0.95rem 1.25rem;
        margin: 0.3rem 0 0.6rem 0;
        box-shadow: 0 6px 18px rgba(21, 128, 61, 0.10);
        animation: fadeSlideUp 0.4s ease-out both;
    }
    .bb-winner-kicker {
        font-size: 0.78rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #166534;
    }
    .bb-winner-title {
        font-size: 1.28rem;
        font-weight: 800;
        color: #064E3B;
        line-height: 1.25;
        margin-top: 0.15rem;
    }
    .bb-winner-sub {
        font-size: 0.9rem;
        font-weight: 600;
        color: #14532D;
        margin-top: 0.2rem;
    }
    .bb-winner-chip {
        background: #15803D;
        color: #FFFFFF;
        font-size: 0.95rem;
        font-weight: 800;
        padding: 0.48rem 0.95rem;
        border-radius: 12px;
        white-space: nowrap;
    }
    .bb-khata-card {
        background: rgba(255, 255, 255, 0.94);
        border: 1px solid #D1DDD5;
        border-radius: 16px;
        padding: 1rem 1.2rem;
        margin-top: 0.35rem;
        box-shadow: 0 6px 18px rgba(27, 67, 50, 0.06);
    }
    .bb-khata-head {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.5rem;
        margin-bottom: 0.6rem;
    }
    .bb-khata-track {
        position: relative;
        width: 100%;
        height: 22px;
        background: #E2E8F0;
        border-radius: 999px;
        overflow: visible;
        margin: 0.85rem 0 0.5rem 0;
    }
    .bb-khata-fill {
        height: 100%;
        border-radius: 999px;
        transition: width 0.35s ease;
    }
    .bb-khata-marker {
        position: absolute;
        top: -6px;
        width: 4px;
        height: 34px;
        background: #0F172A;
        border-radius: 2px;
        transform: translateX(-50%);
    }
    .bb-khata-marker-lbl {
        position: absolute;
        top: -24px;
        transform: translateX(-50%);
        font-size: 0.72rem;
        font-weight: 800;
        color: #0F172A;
        white-space: nowrap;
        background: #F8FAFC;
        border: 1px solid #CBD5E1;
        border-radius: 6px;
        padding: 0.05rem 0.35rem;
    }
    .bb-khata-legend {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 0.5rem;
        font-size: 0.84rem;
        font-weight: 700;
        color: #334155;
        margin-top: 0.3rem;
    }
    .bb-expense-strip {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 0.5rem;
        margin-top: 0.85rem;
    }
    .bb-msp-card {
        background: rgba(255, 255, 255, 0.94);
        border: 1.5px solid #CBD5E1;
        border-radius: 16px;
        padding: 1.05rem 1.25rem;
        margin-bottom: 0.75rem;
        box-shadow: 0 6px 18px rgba(27, 67, 50, 0.06);
        animation: fadeSlideUp 0.4s ease-out both;
    }
    .bb-msp-top {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.6rem;
        margin-bottom: 0.6rem;
    }
    .bb-msp-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 0.7rem;
        margin: 0.65rem 0;
    }
    .bb-msp-box {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 0.65rem 0.85rem;
    }
    .bb-scheme-card {
        background: rgba(255, 255, 255, 0.94);
        backdrop-filter: blur(8px);
        -webkit-backdrop-filter: blur(8px);
        border: 1px solid #D1DDD5;
        border-radius: 16px;
        padding: 1rem 1.15rem;
        height: 100%;
        margin-bottom: 0.55rem;
        box-shadow: 0 6px 18px rgba(27, 67, 50, 0.06);
        animation: fadeSlideUp 0.42s ease-out both;
        transition: transform 0.22s ease, box-shadow 0.22s ease;
    }
    .bb-scheme-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 12px 22px rgba(27, 67, 50, 0.10);
    }
    .bb-scheme-head {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 0.55rem;
        margin-bottom: 0.45rem;
    }
    .bb-scheme-title {
        font-size: 1.04rem;
        font-weight: 800;
        color: #1B4332;
        line-height: 1.3;
    }
    .bb-scheme-text {
        font-size: 0.91rem;
        line-height: 1.55;
        color: #334155;
        margin: 0 0 0.45rem 0;
    }
    .bb-scheme-meta {
        font-size: 0.83rem;
        line-height: 1.48;
        color: #475569;
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 0.5rem 0.7rem;
        margin-bottom: 0.45rem;
    }
    .bb-scheme-foot {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.45rem;
        font-size: 0.82rem;
        font-weight: 700;
        color: #166534;
    }
    .bb-scheme-link {
        color: #1D4ED8 !important;
        text-decoration: none;
        font-weight: 700;
    }
    .bb-scheme-link:hover {
        text-decoration: underline;
    }
    @media (max-width: 900px) {
        .bb-expense-strip,
        .bb-msp-grid {
            grid-template-columns: repeat(2, 1fr);
        }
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
        background: #FDF3E1;
        color: #7C4D0C;
        border: 1.5px solid #C88A2E;
        font-size: 0.78rem;
        font-weight: 800;
        padding: 0.16rem 0.65rem;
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
        font-size: 2.6rem;
        font-weight: 800;
        color: #111827;
        line-height: 1.05;
        letter-spacing: -0.02em;
        margin: 0.18rem 0;
    }
    /* Tap-to-Select Crop Cards (Soil & Harvest + Harvest Gold active state) */
    .bb-crop-section-lbl {
        font-size: 0.88rem;
        font-weight: 800;
        color: #1B4332;
        margin: 0.25rem 0 0.2rem 0;
    }
    .bb-crop-tile {
        background: rgba(255, 255, 255, 0.96);
        border: 1.5px solid #E5DCCB;
        border-radius: 16px;
        padding: 0.65rem 0.5rem 0.55rem 0.5rem;
        text-align: center;
        box-shadow: 0 4px 12px rgba(27, 67, 50, 0.05);
        transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
        margin-bottom: 0.25rem;
    }
    .bb-crop-tile-active {
        background: linear-gradient(180deg, #FFFDF7 0%, #FDF3E1 100%);
        border: 2.5px solid #C88A2E;
        box-shadow: 0 8px 20px rgba(200, 138, 46, 0.22);
    }
    .bb-crop-tile-svg {
        display: flex;
        justify-content: center;
        align-items: center;
        margin-bottom: 0.22rem;
    }
    .bb-crop-tile-name {
        font-size: 0.94rem;
        font-weight: 800;
        color: #1B4332;
        line-height: 1.2;
    }
    .bb-crop-tile-sub {
        font-size: 0.74rem;
        font-weight: 600;
        color: #64748B;
        margin-top: 0.08rem;
    }
    .bb-crop-tile-price {
        font-size: 0.96rem;
        font-weight: 800;
        color: #111827;
        margin-top: 0.22rem;
    }
    .bb-crop-tile-badge {
        display: inline-block;
        background: #C88A2E;
        color: #FFFFFF;
        font-size: 0.68rem;
        font-weight: 800;
        padding: 0.08rem 0.45rem;
        border-radius: 999px;
        margin-top: 0.2rem;
    }
    .bb-crop-tile-idle {
        display: inline-block;
        background: #F3EFE6;
        color: #64748B;
        font-size: 0.68rem;
        font-weight: 700;
        padding: 0.08rem 0.45rem;
        border-radius: 999px;
        margin-top: 0.2rem;
    }
    /* Trust-Building Price & Profit Clarity Strip */
    .bb-trust-strip {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 0.75rem;
        margin: 0.25rem 0 0.55rem 0;
    }
    .bb-trust-card {
        background: rgba(255, 255, 255, 0.95);
        border: 1.5px solid #E5DCCB;
        border-left: 5px solid #C88A2E;
        border-radius: 14px;
        padding: 0.72rem 0.95rem;
        box-shadow: 0 4px 12px rgba(27, 67, 50, 0.05);
    }
    .bb-trust-lbl {
        font-size: 0.74rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.03em;
        color: #64748B;
    }
    .bb-trust-val {
        font-size: 1.18rem;
        font-weight: 800;
        color: #111827;
        margin-top: 0.14rem;
        line-height: 1.25;
    }
    .bb-trust-sub {
        font-size: 0.79rem;
        font-weight: 600;
        color: #475569;
        margin-top: 0.15rem;
        line-height: 1.35;
    }
    /* My Farm (माझी शेती) Bar */
    .bb-myfarm-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        background: #FDF3E1;
        border: 1.5px solid #C88A2E;
        color: #7C4D0C;
        border-radius: 999px;
        padding: 0.28rem 0.85rem;
        font-size: 0.84rem;
        font-weight: 800;
    }
    @media (max-width: 900px) {
        .bb-trust-strip {
            grid-template-columns: 1fr;
        }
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


def _compact_html(snippet: str) -> str:
    """Collapse whitespace so Streamlit Markdown never treats HTML lines as code."""
    return re.sub(r"\s+", " ", snippet).strip()


def make_mandi_profit_chart(comp_df: pd.DataFrame, is_mr: bool, crop_label: str) -> go.Figure:
    """Horizontal bar chart comparing Net Take-Home Profit across top 5 nearby mandis."""
    plot_df = comp_df.sort_values("net_profit", ascending=True).copy()
    labels = [
        (
            f"{row.mandi_mr} ({row.mandi})"
            if is_mr
            else f"{row.mandi} ({row.mandi_mr})"
        )
        + (" ★" if row.is_best else "")
        for row in plot_df.itertuples(index=False)
    ]
    colors = [
        "#15803D" if row.is_best else ("#0F766E" if row.is_home else "#3B82F6")
        for row in plot_df.itertuples(index=False)
    ]
    vals = plot_df["net_profit"].tolist()
    custom = plot_df[
        ["distance_km", "modal_price", "transport_cost", "mandi_fees", "extra_vs_local_inr"]
    ].to_numpy()

    hover_tpl = (
        "<b>%{y}</b><br>"
        "निव्वळ नफा: ₹%{x:,.0f}<br>"
        "अंतर: %{customdata[0]:.1f} km<br>"
        "बाजारभाव: ₹%{customdata[1]:,.0f}/qtl<br>"
        "वाहतूक: ₹%{customdata[2]:,.0f}<br>"
        "हमाली+आडत: ₹%{customdata[3]:,.0f}<br>"
        "स्थानिकपेक्षा फरक: ₹%{customdata[4]:+,.0f}<extra></extra>"
        if is_mr
        else "<b>%{y}</b><br>"
        "Net Profit: ₹%{x:,.0f}<br>"
        "Est. Road Dist: %{customdata[0]:.1f} km<br>"
        "Modal Rate: ₹%{customdata[1]:,.0f}/qtl<br>"
        "Transport: ₹%{customdata[2]:,.0f}<br>"
        "Fees: ₹%{customdata[3]:,.0f}<br>"
        "vs Local: ₹%{customdata[4]:+,.0f}<extra></extra>"
    )

    fig = go.Figure(
        data=[
            go.Bar(
                y=labels,
                x=vals,
                orientation="h",
                marker_color=colors,
                text=[f"₹{v:,.0f}" for v in vals],
                textposition="outside",
                customdata=custom,
                hovertemplate=hover_tpl,
            )
        ]
    )
    max_val = max(vals) if vals else 1.0
    min_val = min(vals) if vals else 0.0
    x_low = min(0.0, min_val * 1.15)
    x_high = max(max_val * 1.24, 1.0)
    title_txt = (
        f"{crop_label} — जवळच्या ५ बाजारांमधील निव्वळ नफा तुलना (₹)"
        if is_mr
        else f"{crop_label} — Net Take-Home Profit Across Top 5 Nearby Mandis (₹)"
    )
    x_title = (
        "अंदाजित निव्वळ नफा (₹) — वाहतूक व शुल्क वजा करून"
        if is_mr
        else "Estimated Net Take-Home Profit (₹) — After Transport & Fees"
    )
    fig.update_layout(
        template="plotly_white",
        title=dict(text=title_txt, x=0.01, font=dict(size=15, color="#1B4332")),
        height=320,
        margin=dict(l=16, r=36, t=52, b=36),
        xaxis=dict(title=x_title, range=[x_low, x_high], gridcolor="#E2E8F0"),
        yaxis=dict(title=""),
    )
    return fig


def _style_mandi_compare_df(comp_df: pd.DataFrame, is_mr: bool):
    """Build a crisp, styled comparison table for the Net-Profit Mandi Comparator."""
    if is_mr:
        display_df = pd.DataFrame(
            {
                "क्रम": comp_df["rank"],
                "बाजार समिती": [
                    f"{r.mandi_mr} ({r.mandi})"
                    + (" ⭐ सर्वोत्तम" if r.is_best else "")
                    + (" • स्थानिक" if r.is_home else "")
                    for r in comp_df.itertuples(index=False)
                ],
                "अंतर (km)": comp_df["distance_km"],
                "बाजारभाव (₹/qtl)": comp_df["modal_price"],
                "वाहतूक (₹)": comp_df["transport_cost"],
                "शुल्क व हमाली (₹)": comp_df["mandi_fees"],
                "निव्वळ नफा (₹)": comp_df["net_profit"],
                "निव्वळ (₹/qtl)": comp_df["net_per_qtl"],
                "स्थानिकपेक्षा (₹)": comp_df["extra_vs_local_inr"],
            }
        )
        fmt = {
            "अंतर (km)": "{:.1f}",
            "बाजारभाव (₹/qtl)": "₹{:,.0f}",
            "वाहतूक (₹)": "₹{:,.0f}",
            "शुल्क व हमाली (₹)": "₹{:,.0f}",
            "निव्वळ नफा (₹)": "₹{:,.0f}",
            "निव्वळ (₹/qtl)": "₹{:,.0f}",
            "स्थानिकपेक्षा (₹)": "₹{:+,.0f}",
        }
        best_col = "बाजार समिती"
        diff_col = "स्थानिकपेक्षा (₹)"
    else:
        display_df = pd.DataFrame(
            {
                "Rank": comp_df["rank"],
                "Mandi": [
                    f"{r.mandi}"
                    + (" ⭐ Best" if r.is_best else "")
                    + (" • Home" if r.is_home else "")
                    for r in comp_df.itertuples(index=False)
                ],
                "Distance (km)": comp_df["distance_km"],
                "Modal Rate (₹/qtl)": comp_df["modal_price"],
                "Transport (₹)": comp_df["transport_cost"],
                "Fees (₹)": comp_df["mandi_fees"],
                "Net Profit (₹)": comp_df["net_profit"],
                "Net (₹/qtl)": comp_df["net_per_qtl"],
                "vs Local (₹)": comp_df["extra_vs_local_inr"],
            }
        )
        fmt = {
            "Distance (km)": "{:.1f}",
            "Modal Rate (₹/qtl)": "₹{:,.0f}",
            "Transport (₹)": "₹{:,.0f}",
            "Fees (₹)": "₹{:,.0f}",
            "Net Profit (₹)": "₹{:,.0f}",
            "Net (₹/qtl)": "₹{:,.0f}",
            "vs Local (₹)": "₹{:+,.0f}",
        }
        best_col = "Mandi"
        diff_col = "vs Local (₹)"

    is_best_flags = comp_df["is_best"].tolist()

    def _highlight_row(row: pd.Series) -> list[str]:
        if is_best_flags[row.name]:
            return ["background-color: #DCFCE7; color: #14532D; font-weight: 700;"] * len(row)
        return [""] * len(row)

    def _color_diff(val: object) -> str:
        try:
            num = float(val)
        except Exception:
            return ""
        if num > 0:
            return "color: #15803D; font-weight: 700;"
        if num < 0:
            return "color: #B91C1C; font-weight: 700;"
        return "color: #475569;"

    _ = best_col
    return (
        display_df.style.apply(_highlight_row, axis=1)
        .map(_color_diff, subset=[diff_col])
        .format(fmt)
    )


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

hdr_left, hdr_right = st.columns([3.5, 1.5], vertical_alignment="center")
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
    animate_bg = st.toggle(
        "🌾 शेत अ‍ॅनिमेशन" if is_mr else "🌾 Farm Animation",
        value=True,
        key="farm_bg_anim_toggle",
        help=(
            "हलणारे केळी/कडुलिंबाचे झाड व ट्रॅक्टर अ‍ॅनिमेशन चालू किंवा बंद करा."
            if is_mr
            else "Turn the swaying trees, drifting clouds, and horizon tractor animation on or off."
        ),
    )

# Living rural Maharashtra farm backdrop (pure inline SVG + CSS, or local assets/farm_bg.mp4)
st.markdown(get_farm_background_html(animate=animate_bg), unsafe_allow_html=True)

with hdr_left:
    st.markdown(render_brand_header_html(is_mr), unsafe_allow_html=True)

st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Three Main Views: Field Mode, Analyst & Eval Dashboard, and Farmer Tools
# ---------------------------------------------------------------------------
tab_field_lbl = "🌾 शेतकरी मोड (Field Mode)" if is_mr else "🌾 Field Mode (शेतकरी मोड)"
tab_analyst_lbl = (
    "📊 विश्लेषक व मूल्यमापन डॅशबोर्ड" if is_mr else "📊 Analyst & Eval Dashboard"
)
tab_tools_lbl = (
    "🚜 शेतकरी साधने (Farmer Tools)" if is_mr else "🚜 Farmer Tools (शेतकरी साधने)"
)
tab_field, tab_analyst, tab_tools = st.tabs([tab_field_lbl, tab_analyst_lbl, tab_tools_lbl])

# ---------------------------------------------------------------------------
# TAB 1: FIELD MODE (Soil & Harvest, My Farm Memory & Tap-to-Select Crops)
# ---------------------------------------------------------------------------
with tab_field:
    # Hydrate "My Farm" (माझी शेती) from URL query params on first visit
    if "my_farm_initialized" not in st.session_state:
        st.session_state["my_farm_initialized"] = True
        qp_mandi = st.query_params.get("mandi")
        qp_crop = st.query_params.get("crop")
        if qp_mandi in mandis and qp_crop in commodities:
            st.session_state["my_farm"] = {"mandi": qp_mandi, "crop": qp_crop}
            st.session_state["selected_mandi"] = qp_mandi
            st.session_state["selected_commodity"] = qp_crop
        else:
            st.session_state.setdefault("my_farm", None)

    if "selected_commodity" not in st.session_state or st.session_state["selected_commodity"] not in commodities:
        st.session_state["selected_commodity"] = (
            "Banana" if "Banana" in commodities else commodities[0]
        )
    if "selected_mandi" not in st.session_state or st.session_state["selected_mandi"] not in mandis:
        st.session_state["selected_mandi"] = "Jalgaon" if "Jalgaon" in mandis else mandis[0]

    # My Farm (माझी शेती) one-tap memory bar
    saved_farm = st.session_state.get("my_farm")
    mf_l, mf_r = st.columns([3.0, 1.3], vertical_alignment="center")
    with mf_l:
        if saved_farm:
            sf_m = saved_farm["mandi"]
            sf_c = saved_farm["crop"]
            sf_m_disp = f"{MANDI_NAMES_MR.get(sf_m, sf_m)} ({sf_m})" if is_mr else f"{sf_m} ({MANDI_NAMES_MR.get(sf_m, sf_m)})"
            sf_c_disp = f"{COMMODITY_NAMES_MR.get(sf_c, sf_c)} ({sf_c})" if is_mr else f"{sf_c} ({COMMODITY_NAMES_MR.get(sf_c, sf_c)})"
            load_lbl = (
                f"⭐ माझी शेती: {sf_m_disp} • {sf_c_disp} (उघडा)"
                if is_mr
                else f"⭐ My Farm: {sf_m_disp} • {sf_c_disp} (1-Tap Open)"
            )
            if st.button(load_lbl, key="btn_myfarm_load", width="content"):
                st.session_state["selected_mandi"] = sf_m
                st.session_state["selected_commodity"] = sf_c
                st.session_state["mandi_select"] = sf_m
                st.rerun()
        else:
            st.markdown(
                _compact_html(
                    f'<span class="bb-myfarm-pill">⭐ {"माझी शेती जतन करा — तुमचा आवडता बाजार व पीक एक-टॅपमध्ये उघडा" if is_mr else "Save My Farm — open your favorite mandi & crop in one tap"}</span>'
                ),
                unsafe_allow_html=True,
            )
    with mf_r:
        mf_b1, mf_b2 = st.columns([1.8, 0.85]) if saved_farm else (st.container(), None)
        with mf_b1:
            save_clicked = st.button(
                "💾 माझी शेती जतन करा" if is_mr else "💾 Save as My Farm",
                key="btn_myfarm_save",
                width="stretch",
            )
        clear_clicked = False
        if saved_farm and mf_b2 is not None:
            with mf_b2:
                clear_clicked = st.button(
                    "✖ बदला" if is_mr else "✖ Clear",
                    key="btn_myfarm_clear",
                    width="stretch",
                )

    s_col, f1 = st.columns([1.6, 1.4])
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

    preferred_mandi = st.session_state["selected_mandi"]
    default_mandi = (
        preferred_mandi
        if preferred_mandi in filtered_mandis
        else ("Jalgaon" if "Jalgaon" in filtered_mandis else filtered_mandis[0])
    )
    if (
        "mandi_select" not in st.session_state
        or st.session_state["mandi_select"] not in filtered_mandis
    ):
        st.session_state["mandi_select"] = default_mandi
    with f1:
        mandi = st.selectbox(
            "📍 बाजार समिती (Mandi)" if is_mr else "📍 Mandi",
            options=filtered_mandis,
            format_func=lambda m: (
                f"{MANDI_NAMES_MR.get(m, m)} ({m})" if is_mr else f"{m} ({MANDI_NAMES_MR.get(m, m)})"
            ),
            key="mandi_select",
        )
    st.session_state["selected_mandi"] = mandi

    # Pre-fetch latest modal prices per crop for the selected mandi (for tap cards)
    mandi_latest_prices: Dict[str, float] = {}
    mandi_rows = df_all[df_all["mandi"] == mandi]
    if not mandi_rows.empty:
        latest_per_crop = mandi_rows.sort_values("date").groupby("commodity").tail(1)
        for r in latest_per_crop.itertuples(index=False):
            mandi_latest_prices[str(r.commodity)] = float(r.modal_price)

    # Visual Tap-to-Select Crop Cards
    st.markdown(
        f'<div class="bb-crop-section-lbl">🌱 {"पीक निवडा (टॅप करा)" if is_mr else "Tap to Select Crop"}</div>',
        unsafe_allow_html=True,
    )
    crop_cols = st.columns(len(commodities))
    current_crop = st.session_state["selected_commodity"]
    for idx, c_name in enumerate(commodities):
        c_mr = COMMODITY_NAMES_MR.get(c_name, c_name)
        is_selected = c_name == current_crop
        c_price = mandi_latest_prices.get(c_name)
        price_txt = f"₹{c_price:,.0f}/qtl" if c_price is not None else "—"
        svg_mini = get_crop_svg(c_name, size=50)
        tile_cls = "bb-crop-tile bb-crop-tile-active" if is_selected else "bb-crop-tile"
        badge_html = (
            f'<span class="bb-crop-tile-badge">✓ {"निवडले" if is_mr else "Selected"}</span>'
            if is_selected
            else f'<span class="bb-crop-tile-idle">{"पहा" if is_mr else "Tap"}</span>'
        )
        title_line = c_mr if is_mr else c_name
        sub_line = c_name if is_mr else c_mr
        with crop_cols[idx]:
            st.markdown(
                _compact_html(
                    f"""
                    <div class="{tile_cls}">
                      <div class="bb-crop-tile-svg">{svg_mini}</div>
                      <div class="bb-crop-tile-name">{html.escape(title_line)}</div>
                      <div class="bb-crop-tile-sub">{html.escape(sub_line)}</div>
                      <div class="bb-crop-tile-price">{html.escape(price_txt)}</div>
                      {badge_html}
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )
            btn_lbl = (f"✓ {title_line}" if is_selected else title_line)
            if st.button(
                btn_lbl,
                type="primary" if is_selected else "secondary",
                width="stretch",
                key=f"crop_card_btn_{c_name}",
            ):
                st.session_state["selected_commodity"] = c_name
                st.rerun()

    commodity = st.session_state["selected_commodity"]

    # Process My Farm Save / Clear actions with the active mandi + commodity
    if save_clicked:
        st.session_state["my_farm"] = {"mandi": mandi, "crop": commodity}
        st.query_params["mandi"] = mandi
        st.query_params["crop"] = commodity
        st.toast(
            f"माझी शेती जतन झाली: {MANDI_NAMES_MR.get(mandi, mandi)} • {COMMODITY_NAMES_MR.get(commodity, commodity)}"
            if is_mr
            else f"Saved My Farm: {mandi} • {commodity}",
            icon="⭐",
        )
        st.rerun()
    if clear_clicked:
        st.session_state["my_farm"] = None
        for qp_key in ("mandi", "crop"):
            if qp_key in st.query_params:
                del st.query_params[qp_key]
        st.rerun()

    series_raw = filter_series(df_all, mandi, commodity)
    series_df, summary = compute_analytics(series_raw, z_threshold=2.0)
    brief_result = get_cached_brief(summary, allow_llm=True)
    brief = brief_result.brief

    # Prominent Visual Crop Hero Card with inline SVG
    st.markdown(render_crop_hero_card_html(summary, is_mr), unsafe_allow_html=True)

    # Trust-Building Profit & Price Clarity Strip
    lot_qtl = float(st.session_state.get("ft_comp_qty", 20.0))
    est_lot_value = summary.latest_modal_price * lot_qtl
    base_gap_pct = summary.price_vs_baseline_pct
    base_dir_lbl = (
        ("७-दिवस सरासरीपेक्षा वर" if is_mr else "Above 7-day avg")
        if base_gap_pct >= 0
        else ("७-दिवस सरासरीपेक्षा खाली" if is_mr else "Below 7-day avg")
    )
    base_color = "#15803D" if base_gap_pct >= 0 else "#B91C1C"
    msp_quick = check_msp_status(commodity, summary.latest_modal_price)
    if msp_quick.is_msp_covered and msp_quick.msp_inr is not None:
        msp_val_str = f"MSP ₹{msp_quick.msp_inr:,.0f}/qtl"
        msp_sub_str = msp_quick.badge_mr if is_mr else msp_quick.badge_en
        msp_c = "#15803D" if msp_quick.is_above_msp else "#B91C1C"
    else:
        msp_val_str = "बाजारभाव आधारित" if is_mr else "Market-Driven"
        msp_sub_str = (
            "केंद्रीय MSP नाही • पीक विमा व साठवणूक पर्याय पहा"
            if is_mr
            else "Non-MSP crop • See insurance & storage in Farmer Tools"
        )
        msp_c = "#1D4ED8"

    st.markdown(
        _compact_html(
            f"""
            <div class="bb-trust-strip">
              <div class="bb-trust-card">
                <div class="bb-trust-lbl">{"किमान–कमाल भाव व सरासरी तुलना" if is_mr else "Price Band & 7-Day Fairness"}</div>
                <div class="bb-trust-val">₹{summary.latest_min_price:,.0f} – ₹{summary.latest_max_price:,.0f}</div>
                <div class="bb-trust-sub" style="color:{base_color};">
                  {base_gap_pct:+.1f}% {html.escape(base_dir_lbl)} (₹{summary.forecast_next_price:,.0f})
                </div>
              </div>
              <div class="bb-trust-card" style="border-left-color:#15803D;">
                <div class="bb-trust-lbl">{f"अंदाजित रक्कम ({lot_qtl:,.0f} क्विंटल)" if is_mr else f"Est. Gross Value ({lot_qtl:,.0f} qtl)"}</div>
                <div class="bb-trust-val">₹{est_lot_value:,.0f}</div>
                <div class="bb-trust-sub">
                  {"वाहतूक व हमाली वजा करण्यासाठी 'शेतकरी साधने' पहा" if is_mr else "Net profit after transport & fees in Farmer Tools"}
                </div>
              </div>
              <div class="bb-trust-card" style="border-left-color:{msp_c};">
                <div class="bb-trust-lbl">{"हमीभाव व माहिती विश्वासार्हता" if is_mr else "MSP Check & Data Trust"}</div>
                <div class="bb-trust-val" style="color:{msp_c};">{html.escape(msp_val_str)}</div>
                <div class="bb-trust-sub">{html.escape(msp_sub_str)} • {html.escape(summary.latest_date)}</div>
              </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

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

# ---------------------------------------------------------------------------
# TAB 3: FARMER TOOLS (Where to Sell, Farm Khata, Govt Schemes & MSP)
# ---------------------------------------------------------------------------
with tab_tools:
    crop_disp = (
        f"{summary.commodity_mr} ({summary.commodity})"
        if is_mr
        else f"{summary.commodity} ({summary.commodity_mr})"
    )
    mandi_disp = (
        f"{summary.mandi_mr} ({summary.mandi})"
        if is_mr
        else f"{summary.mandi} ({summary.mandi_mr})"
    )
    ctx_txt = (
        f"📍 निवडलेला बाजार: {mandi_disp} &nbsp;|&nbsp; 🌱 पीक: {crop_disp} &nbsp;|&nbsp; आजचा भाव: ₹{summary.latest_modal_price:,.0f}/क्विंटल"
        if is_mr
        else f"📍 Selected Mandi: {mandi_disp} &nbsp;|&nbsp; 🌱 Crop: {crop_disp} &nbsp;|&nbsp; Modal Rate: ₹{summary.latest_modal_price:,.0f}/qtl"
    )
    st.markdown(f'<div class="bb-context-strip">{ctx_txt}</div>', unsafe_allow_html=True)

    sub_lbl_1 = (
        "🚚 कोठे विक्री करावी?" if is_mr else "🚚 Where Should I Sell?"
    )
    sub_lbl_2 = (
        "📒 शेती खाते (खर्च व नफा)" if is_mr else "📒 Farm Khata (Break-Even)"
    )
    sub_lbl_3 = (
        "🏛️ सरकारी योजना व MSP" if is_mr else "🏛️ Govt Schemes & MSP"
    )
    sub_compare, sub_khata, sub_schemes = st.tabs([sub_lbl_1, sub_lbl_2, sub_lbl_3])

    # ---- SECTION 1: Net-Profit Mandi Comparator ----
    with sub_compare:
        st.caption(
            "स्थानिक व जवळच्या ४ प्रमुख महाराष्ट्र बाजार समित्यांमधील वाहतूक, हमाली आणि आडत वजा करून सर्वाधिक निव्वळ नफा देणारा बाजार शोधा."
            if is_mr
            else "Compare your home mandi against the 4 nearest Maharashtra mandis after deducting estimated road transport, hamali, and commission fees."
        )
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            qty_qtl = st.number_input(
                "प्रमाण (क्विंटल)" if is_mr else "Quantity (Quintals)",
                min_value=1.0,
                max_value=5000.0,
                value=20.0,
                step=1.0,
                key="ft_comp_qty",
            )
        with c2:
            transport_rate = st.number_input(
                "वाहतूक दर (₹/किमी)" if is_mr else "Transport Cost (₹/km)",
                min_value=0.0,
                max_value=500.0,
                value=25.0,
                step=5.0,
                key="ft_comp_transport",
            )
        with c3:
            hamali_rate = st.number_input(
                "हमाली / लोडिंग (₹/क्विंटल)" if is_mr else "Hamali / Loading (₹/qtl)",
                min_value=0.0,
                max_value=500.0,
                value=20.0,
                step=5.0,
                key="ft_comp_hamali",
            )
        with c4:
            comm_pct = st.number_input(
                "आडत / बाजार शुल्क (%)" if is_mr else "Commission / APMC Fee (%)",
                min_value=0.0,
                max_value=15.0,
                value=2.0,
                step=0.25,
                key="ft_comp_comm",
            )

        comp_df = compare_mandi_net_profit(
            df=df_all,
            home_mandi=mandi,
            crop=commodity,
            quantity_qtl=float(qty_qtl),
            transport_rate_per_km_trip=float(transport_rate),
            hamali_per_qtl=float(hamali_rate),
            commission_pct=float(comm_pct),
            top_n=5,
        )
        winner = comp_df.iloc[0]
        extra_gain = float(winner["extra_vs_local_inr"])
        win_net = float(winner["net_profit"])
        win_name_mr = str(winner["mandi_mr"])
        win_name_en = str(winner["mandi"])
        win_dist = float(winner["distance_km"])

        if bool(winner["is_home"]):
            winner_title = (
                f"सर्वोत्तम बाजार: {win_name_mr} ({win_name_en}) — स्थानिक बाजारच सर्वोत्तम!"
                if is_mr
                else f"Best Mandi: {win_name_en} ({win_name_mr}) — Selling Locally Wins!"
            )
            winner_sub = (
                f"निव्वळ नफा ₹{win_net:,.0f} (₹{float(winner['net_per_qtl']):,.0f}/क्विंटल) • अतिरिक्त वाहतूक खर्च वाचतो."
                if is_mr
                else f"Net take-home ₹{win_net:,.0f} (₹{float(winner['net_per_qtl']):,.0f}/qtl) • Saves extra transport cost."
            )
            chip_txt = "स्थानिक सर्वोत्तम" if is_mr else "Local Winner"
        else:
            winner_title = (
                f"सर्वोत्तम बाजार: {win_name_mr} — निव्वळ नफा ₹{win_net:,.0f} (स्थानिक बाजारापेक्षा ₹{extra_gain:,.0f} जास्त)"
                if is_mr
                else f"Best Mandi: {win_name_en} — Net Profit ₹{win_net:,.0f} (₹{extra_gain:,.0f} more than local)"
            )
            winner_sub = (
                f"अंदाजित रस्ता अंतर: {win_dist:.1f} किमी • बाजारभाव: ₹{float(winner['modal_price']):,.0f}/क्विंटल • वाहतूक खर्च: ₹{float(winner['transport_cost']):,.0f}"
                if is_mr
                else f"Est. road distance: {win_dist:.1f} km • Modal rate: ₹{float(winner['modal_price']):,.0f}/qtl • Transport: ₹{float(winner['transport_cost']):,.0f}"
            )
            chip_txt = f"+₹{extra_gain:,.0f}"

        st.markdown(
            _compact_html(
                f"""
                <div class="bb-winner-banner">
                  <div>
                    <div class="bb-winner-kicker">{"🏆 नफा तुलना निकाल" if is_mr else "🏆 Winner Recommendation"}</div>
                    <div class="bb-winner-title">{html.escape(winner_title)}</div>
                    <div class="bb-winner-sub">{html.escape(winner_sub)}</div>
                  </div>
                  <div class="bb-winner-chip">{html.escape(chip_txt)}</div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        st.plotly_chart(
            make_mandi_profit_chart(comp_df, is_mr=is_mr, crop_label=crop_disp),
            width="stretch",
        )
        st.dataframe(
            _style_mandi_compare_df(comp_df, is_mr=is_mr),
            width="stretch",
            hide_index=True,
        )
        st.caption(
            "टीप: अंतर Haversine सूत्र × 1.25 रोड फॅक्टर वापरून अंदाजे मोजले आहे. प्रत्यक्ष भाडे वाहनाच्या प्रकारानुसार बदलू शकते."
            if is_mr
            else "Note: Road distances are estimated via Haversine × 1.25 road factor; actual freight may vary by vehicle type and route."
        )

    # ---- SECTION 2: Farm Khata & Break-Even Calculator ----
    with sub_khata:
        st.caption(
            "हंगामातील एकूण खर्च टाका आणि आजच्या बाजारभावात तुम्ही नफ्यात आहात की तोट्यात ते त्वरित पहा."
            if is_mr
            else "Enter your season expenses to see your exact break-even ₹/quintal rate and whether today's mandi price puts you in profit."
        )
        kh1, kh2, kh3 = st.columns(3)
        with kh1:
            seed_cost = st.number_input(
                "बियाणे / रोपे (₹)" if is_mr else "Seeds / Plants (₹)",
                min_value=0.0,
                max_value=5000000.0,
                value=6000.0,
                step=500.0,
                key="ft_kh_seed",
            )
        with kh2:
            fert_cost = st.number_input(
                "खते व औषधे (₹)" if is_mr else "Fertilizer & Pesticides (₹)",
                min_value=0.0,
                max_value=5000000.0,
                value=8000.0,
                step=500.0,
                key="ft_kh_fert",
            )
        with kh3:
            labor_cost = st.number_input(
                "मजुरी (₹)" if is_mr else "Labor Cost (₹)",
                min_value=0.0,
                max_value=5000000.0,
                value=10000.0,
                step=500.0,
                key="ft_kh_labor",
            )

        kh4, kh5 = st.columns(2)
        with kh4:
            other_cost = st.number_input(
                "पाणी / वाहतूक / इतर खर्च (₹)" if is_mr else "Irrigation / Transport / Other (₹)",
                min_value=0.0,
                max_value=5000000.0,
                value=4000.0,
                step=500.0,
                key="ft_kh_other",
            )
        with kh5:
            exp_yield = st.number_input(
                "अंदाजित उत्पादन (क्विंटल)" if is_mr else "Expected Yield (Quintals)",
                min_value=1.0,
                max_value=5000.0,
                value=20.0,
                step=1.0,
                key="ft_kh_yield",
            )

        kh_res = calculate_farm_khata(
            quantity_qtl=float(exp_yield),
            current_modal_price=float(summary.latest_modal_price),
            seed_cost=float(seed_cost),
            fertilizer_cost=float(fert_cost),
            labor_cost=float(labor_cost),
            irrigation_other_cost=float(other_cost),
        )

        kp1, kp2, kp3 = st.columns(3)
        with kp1:
            st.markdown(
                render_kpi_card_html(
                    label="एकूण खर्च (Total Cost)" if is_mr else "Total Season Cost",
                    value=f"₹{kh_res.total_cost:,.0f}",
                    caption=(
                        f"{kh_res.quantity_qtl:,.1f} क्विंटलसाठी एकूण गुंतवणूक"
                        if is_mr
                        else f"Total investment for {kh_res.quantity_qtl:,.1f} qtl"
                    ),
                    accent="#1B4332",
                ),
                unsafe_allow_html=True,
            )
        with kp2:
            gap_sign = "+" if kh_res.price_gap_per_qtl >= 0 else ""
            gap_badge = f"{gap_sign}₹{kh_res.price_gap_per_qtl:,.0f}/qtl"
            st.markdown(
                render_kpi_card_html(
                    label="ना-नफा ना-तोटा दर" if is_mr else "Break-Even Rate (₹/qtl)",
                    value=f"₹{kh_res.breakeven_price_per_qtl:,.0f}/qtl",
                    caption=(
                        f"आजचा बाजारभाव: ₹{kh_res.current_modal_price:,.0f}/qtl"
                        if is_mr
                        else f"Today's mandi rate: ₹{kh_res.current_modal_price:,.0f}/qtl"
                    ),
                    accent="#15803D" if kh_res.is_profitable else "#DC2626",
                    badge_text=gap_badge,
                    badge_bg="#DCFCE7" if kh_res.is_profitable else "#FEE2E2",
                    badge_fg="#166534" if kh_res.is_profitable else "#B91C1C",
                ),
                unsafe_allow_html=True,
            )
        with kp3:
            net_sign = "+" if kh_res.net_profit_or_loss >= 0 else ""
            status_lbl = kh_res.status_label_mr if is_mr else kh_res.status_label_en
            st.markdown(
                render_kpi_card_html(
                    label="अंदाजित निव्वळ नफा / तोटा" if is_mr else "Estimated Net Profit / Loss",
                    value=f"{net_sign}₹{kh_res.net_profit_or_loss:,.0f}",
                    caption=(
                        f"अपेक्षित उत्पन्न: ₹{kh_res.expected_revenue:,.0f} • ROI: {kh_res.roi_pct:+.1f}%"
                        if is_mr
                        else f"Revenue: ₹{kh_res.expected_revenue:,.0f} • ROI: {kh_res.roi_pct:+.1f}%"
                    ),
                    accent="#15803D" if kh_res.is_profitable else "#DC2626",
                    badge_text=status_lbl,
                    badge_bg="#DCFCE7" if kh_res.is_profitable else "#FEE2E2",
                    badge_fg="#166534" if kh_res.is_profitable else "#B91C1C",
                ),
                unsafe_allow_html=True,
            )

        # Visual Break-Even Progress / Comparison Bar
        scale_max = max(kh_res.current_modal_price, kh_res.breakeven_price_per_qtl, 1.0) * 1.25
        price_pct = min(100.0, max(2.0, (kh_res.current_modal_price / scale_max) * 100.0))
        be_pct = min(96.0, max(4.0, (kh_res.breakeven_price_per_qtl / scale_max) * 100.0))
        bar_color = "#15803D" if kh_res.is_profitable else "#DC2626"
        pill_bg = "#DCFCE7" if kh_res.is_profitable else "#FEE2E2"
        pill_fg = "#166534" if kh_res.is_profitable else "#B91C1C"
        kh_msg = kh_res.message_mr if is_mr else kh_res.message_en
        be_marker_txt = (
            f"खर्च दर ₹{kh_res.breakeven_price_per_qtl:,.0f}"
            if is_mr
            else f"Break-Even ₹{kh_res.breakeven_price_per_qtl:,.0f}"
        )

        tot = kh_res.total_cost if kh_res.total_cost > 0 else 1.0
        s_pct = kh_res.seed_cost / tot * 100.0
        f_pct = kh_res.fertilizer_cost / tot * 100.0
        l_pct = kh_res.labor_cost / tot * 100.0
        o_pct = kh_res.irrigation_other_cost / tot * 100.0

        st.markdown(
            _compact_html(
                f"""
                <div class="bb-khata-card">
                  <div class="bb-khata-head">
                    <span style="font-weight:800;color:#1B4332;font-size:1rem;">
                      {"बाजारभाव विरुद्ध ना-नफा ना-तोटा तुलना" if is_mr else "Today's Mandi Rate vs. Break-Even Cost"}
                    </span>
                    <span class="bb-kpi-badge" style="background:{pill_bg};color:{pill_fg};font-size:0.82rem;padding:0.24rem 0.72rem;">
                      {html.escape(kh_res.status_label_mr if is_mr else kh_res.status_label_en)}
                    </span>
                  </div>
                  <div style="height:1.15rem;"></div>
                  <div class="bb-khata-track">
                    <div class="bb-khata-fill" style="width:{price_pct:.1f}%;background:{bar_color};"></div>
                    <div class="bb-khata-marker" style="left:{be_pct:.1f}%;"></div>
                    <div class="bb-khata-marker-lbl" style="left:{be_pct:.1f}%;">{html.escape(be_marker_txt)}</div>
                  </div>
                  <div class="bb-khata-legend">
                    <span>{"₹0/क्विंटल" if is_mr else "₹0/qtl"}</span>
                    <span style="color:{bar_color};">{"आजचा भाव" if is_mr else "Mandi Rate"}: ₹{kh_res.current_modal_price:,.0f}/qtl</span>
                    <span>₹{scale_max:,.0f}/qtl</span>
                  </div>
                  <p style="font-size:0.93rem;color:#334155;margin:0.55rem 0 0 0;font-weight:600;">
                    {html.escape(kh_msg)}
                  </p>
                  <div class="bb-expense-strip">
                    <div class="bb-w-chip"><div class="bb-w-val">₹{kh_res.seed_cost:,.0f}</div><div class="bb-w-lbl">{"बियाणे" if is_mr else "Seeds"} ({s_pct:.0f}%)</div></div>
                    <div class="bb-w-chip"><div class="bb-w-val">₹{kh_res.fertilizer_cost:,.0f}</div><div class="bb-w-lbl">{"खते/औषधे" if is_mr else "Fertilizer"} ({f_pct:.0f}%)</div></div>
                    <div class="bb-w-chip"><div class="bb-w-val">₹{kh_res.labor_cost:,.0f}</div><div class="bb-w-lbl">{"मजुरी" if is_mr else "Labor"} ({l_pct:.0f}%)</div></div>
                    <div class="bb-w-chip"><div class="bb-w-val">₹{kh_res.irrigation_other_cost:,.0f}</div><div class="bb-w-lbl">{"पाणी/इतर" if is_mr else "Other"} ({o_pct:.0f}%)</div></div>
                  </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

    # ---- SECTION 3: Government Schemes & MSP Quick-Checker (2026–27) ----
    with sub_schemes:
        msp_res = check_msp_status(commodity, summary.latest_modal_price)
        if msp_res.is_msp_covered and msp_res.msp_inr is not None:
            above = bool(msp_res.is_above_msp)
            accent_c = "#15803D" if above else "#DC2626"
            b_bg = "#DCFCE7" if above else "#FEE2E2"
            b_fg = "#166534" if above else "#B91C1C"
            badge_txt = msp_res.badge_mr if is_mr else msp_res.badge_en
            msp_val_txt = f"₹{msp_res.msp_inr:,.0f}/qtl"
            diff_val_txt = f"₹{float(msp_res.diff_inr):+,.0f}/qtl ({float(msp_res.diff_pct):+.1f}%)"
        else:
            accent_c = "#1D4ED8"
            b_bg = "#DBEAFE"
            b_fg = "#1E40AF"
            badge_txt = msp_res.badge_mr if is_mr else msp_res.badge_en
            msp_val_txt = "लागू नाही" if is_mr else "Not Covered (Market-Driven)"
            diff_val_txt = "बाजारभाव आधारित" if is_mr else "No Central MSP"

        msp_title = (
            f"हमीभाव (MSP) तपासणी — {msp_res.crop_mr} ({msp_res.crop}) • {msp_res.season_mr}"
            if is_mr
            else f"MSP Quick-Check — {msp_res.crop} ({msp_res.crop_mr}) • {msp_res.season}"
        )
        msp_variety = msp_res.variety_mr if is_mr else msp_res.variety_en
        msp_agency = msp_res.agency_mr if is_mr else msp_res.agency_en
        msp_note = msp_res.note_mr if is_mr else msp_res.note_en

        st.markdown(
            _compact_html(
                f"""
                <div class="bb-msp-card" style="border-left:6px solid {accent_c};">
                  <div class="bb-msp-top">
                    <div>
                      <div style="font-size:1.12rem;font-weight:800;color:#1B4332;">{html.escape(msp_title)}</div>
                      <div style="font-size:0.84rem;color:#475569;font-weight:600;margin-top:0.15rem;">{html.escape(msp_variety)}</div>
                    </div>
                    <span class="bb-kpi-badge" style="background:{b_bg};color:{b_fg};font-size:0.84rem;padding:0.28rem 0.8rem;">{html.escape(badge_txt)}</span>
                  </div>
                  <div class="bb-msp-grid">
                    <div class="bb-msp-box">
                      <div class="bb-w-lbl">{"आजचा मंडी भाव" if is_mr else "Today's Mandi Modal Rate"}</div>
                      <div class="bb-w-val" style="font-size:1.15rem;margin-top:0.15rem;">₹{msp_res.current_modal_price:,.0f}/qtl</div>
                    </div>
                    <div class="bb-msp-box">
                      <div class="bb-w-lbl">{"अधिकृत MSP २०२६–२७" if is_mr else "Official MSP (2026–27)"}</div>
                      <div class="bb-w-val" style="font-size:1.15rem;color:{accent_c};margin-top:0.15rem;">{html.escape(msp_val_txt)}</div>
                    </div>
                    <div class="bb-msp-box">
                      <div class="bb-w-lbl">{"फरक / स्थिती" if is_mr else "Spread / Status"}</div>
                      <div class="bb-w-val" style="font-size:1.06rem;color:{b_fg};margin-top:0.15rem;">{html.escape(diff_val_txt)}</div>
                    </div>
                  </div>
                  <p class="bb-scheme-text" style="margin-bottom:0.25rem;">{html.escape(msp_note)}</p>
                  <div style="font-size:0.82rem;font-weight:700;color:#475569;">
                    {"संबंधित संस्था / आधार:" if is_mr else "Procurement / Support Agency:"} {html.escape(msp_agency)}
                  </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        # Compact 5-crop MSP reference table
        with st.expander(
            "📋 सर्व ५ पिकांचा २०२६–२७ MSP संदर्भ तक्ता" if is_mr else "📋 All 5 Crops — 2026–27 MSP Reference",
            expanded=False,
        ):
            ref_rows = []
            for c_key, info in MSP_REFERENCE_2026_27.items():
                c_mr = COMMODITY_NAMES_MR.get(c_key, c_key)
                msp_str = (
                    f"₹{info['msp_inr']:,.0f}/qtl"
                    if info["is_msp_covered"] and info["msp_inr"] is not None
                    else ("हमीभाव नाही (बाजारभाव आधारित)" if is_mr else "Non-MSP (Market-Driven)")
                )
                ref_rows.append(
                    {
                        ("पीक" if is_mr else "Crop"): f"{c_mr} ({c_key})" if is_mr else f"{c_key} ({c_mr})",
                        ("हंगाम / प्रकार" if is_mr else "Season / Type"): info["season_mr"] if is_mr else info["season"],
                        ("अधिकृत MSP २०२६–२७" if is_mr else "MSP (2026–27)"): msp_str,
                        ("तपशील" if is_mr else "Details"): info["variety_mr"] if is_mr else info["variety_en"],
                    }
                )
            st.dataframe(pd.DataFrame(ref_rows), width="stretch", hide_index=True)

        st.markdown(
            f"#### {'प्रमुख महाराष्ट्र व केंद्र सरकारी योजना (२०२६–२७)' if is_mr else 'Key Maharashtra & Central Farmer Schemes (2026–27)'}"
        )
        schemes = get_maharashtra_schemes()
        for row_start in range(0, len(schemes), 2):
            sc_cols = st.columns(2)
            for idx, col in enumerate(sc_cols):
                pos = row_start + idx
                if pos >= len(schemes):
                    continue
                sch = schemes[pos]
                with col:
                    s_title = sch["title_mr"] if is_mr else sch["title_en"]
                    s_badge = sch["badge_mr"] if is_mr else sch["badge_en"]
                    s_ben = sch["benefit_mr"] if is_mr else sch["benefit_en"]
                    s_docs = sch["docs_mr"] if is_mr else sch["docs_en"]
                    s_act = sch["action_mr"] if is_mr else sch["action_en"]
                    s_docs_lbl = "आवश्यक कागदपत्रे:" if is_mr else "Required Docs:"
                    s_url_lbl = sch["url_label_mr"] if is_mr else sch["url_label_en"]
                    st.markdown(
                        _compact_html(
                            f"""
                            <div class="bb-scheme-card" style="border-top:4px solid {sch['accent']};">
                              <div class="bb-scheme-head">
                                <div class="bb-scheme-title">{html.escape(s_title)}</div>
                                <span class="bb-kpi-badge" style="background:{sch['accent']}1A;color:{sch['accent']};border:1px solid {sch['accent']}44;">{html.escape(s_badge)}</span>
                              </div>
                              <p class="bb-scheme-text">{html.escape(s_ben)}</p>
                              <div class="bb-scheme-meta"><b>{html.escape(s_docs_lbl)}</b> {html.escape(s_docs)}</div>
                              <div class="bb-scheme-foot">
                                <span>📞 {html.escape(s_act)}</span>
                                <a class="bb-scheme-link" href="{html.escape(sch['url'])}" target="_blank" rel="noopener noreferrer">{html.escape(s_url_lbl)} ↗</a>
                              </div>
                            </div>
                            """
                        ),
                        unsafe_allow_html=True,
                    )
