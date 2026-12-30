"""Inline SVG illustrations and safe HTML card renderers for BazarBhav (बाजारभाव).

All artwork is self-contained inline SVG (zero external image URLs) so the
app renders crisply offline, on mobile, and inside sandboxes.
"""

from __future__ import annotations

import html
import re
from typing import Dict

from core.analytics import AnalyticsSummary, get_signal_metadata


def _compact_svg(svg: str) -> str:
    """Collapse newlines/extra indentation so Markdown never treats SVG as code."""
    return re.sub(r"\s+", " ", svg).strip()


def get_logo_svg(size: int = 44) -> str:
    """Return the BazarBhav leaf + rising market chart emblem."""
    return _compact_svg(
        f"""
        <svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 64 64" role="img" aria-label="BazarBhav logo">
          <defs>
            <linearGradient id="bb-logo-bg" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#1B4332"/>
              <stop offset="100%" stop-color="#15803D"/>
            </linearGradient>
          </defs>
          <rect x="2" y="2" width="60" height="60" rx="16" fill="url(#bb-logo-bg)"/>
          <path d="M18 44 C18 28, 30 16, 47 16 C47 32, 36 44, 18 44 Z" fill="#86EFAC" fill-opacity="0.28"/>
          <path d="M17 44 L28 34 L36 39 L48 22" fill="none" stroke="#FBBF24" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
          <polyline points="41,22 48,22 48,29" fill="none" stroke="#FBBF24" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
          <rect x="16" y="45" width="6" height="8" rx="2" fill="#DCFCE7"/>
          <rect x="26" y="41" width="6" height="12" rx="2" fill="#86EFAC"/>
          <rect x="36" y="43" width="6" height="10" rx="2" fill="#4ADE80"/>
        </svg>
        """
    )


def get_crop_svg(commodity: str, size: int = 104) -> str:
    """Return a colorful, self-contained inline SVG illustration for a crop."""
    svgs: Dict[str, str] = {
        "Banana": f"""
        <svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 120 120" role="img" aria-label="Banana illustration">
          <circle cx="60" cy="60" r="54" fill="#FEF9C3" stroke="#FACC15" stroke-width="3"/>
          <ellipse cx="60" cy="96" rx="30" ry="6" fill="#EAB308" fill-opacity="0.22"/>
          <path d="M35 28 C25 56, 38 87, 74 88 C62 76, 51 58, 53 31 Z" fill="#FDE047" stroke="#CA8A04" stroke-width="3" stroke-linejoin="round"/>
          <path d="M49 24 C45 55, 58 86, 92 80 C76 70, 64 52, 62 24 Z" fill="#FACC15" stroke="#A16207" stroke-width="3" stroke-linejoin="round"/>
          <path d="M60 22 C61 48, 72 71, 95 66 C81 58, 72 42, 70 21 Z" fill="#FEF08A" stroke="#CA8A04" stroke-width="2.5" stroke-linejoin="round"/>
          <path d="M34 26 L68 18 L70 24 L37 32 Z" fill="#65A30D" stroke="#3F6212" stroke-width="2" stroke-linejoin="round"/>
          <path d="M44 43 C43 57, 49 70, 62 78" fill="none" stroke="#FEF9C3" stroke-width="3" stroke-linecap="round" opacity="0.75"/>
        </svg>
        """,
        "Turmeric": f"""
        <svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 120 120" role="img" aria-label="Turmeric illustration">
          <circle cx="60" cy="60" r="54" fill="#FFEDD5" stroke="#FB923C" stroke-width="3"/>
          <ellipse cx="60" cy="94" rx="34" ry="7" fill="#C2410C" fill-opacity="0.16"/>
          <path d="M22 66 C26 50, 52 46, 74 58 C88 65, 98 64, 96 76 C93 88, 72 86, 54 81 C34 76, 19 80, 22 66 Z" fill="#D97706" stroke="#92400E" stroke-width="3" stroke-linejoin="round"/>
          <path d="M42 54 C42 40, 56 32, 72 40 C81 45, 81 58, 69 62 C55 66, 42 64, 42 54 Z" fill="#F59E0B" stroke="#92400E" stroke-width="2.8"/>
          <path d="M35 62 C44 65, 53 64, 61 60" fill="none" stroke="#92400E" stroke-width="2.2" stroke-linecap="round"/>
          <path d="M52 72 C62 75, 72 74, 80 70" fill="none" stroke="#92400E" stroke-width="2.2" stroke-linecap="round"/>
          <circle cx="80" cy="79" r="14" fill="#EA580C" stroke="#9A3412" stroke-width="2.5"/>
          <circle cx="80" cy="79" r="8" fill="#FDBA74"/>
          <circle cx="80" cy="79" r="4" fill="#F59E0B"/>
          <path d="M58 34 C54 24, 42 20, 32 24 C36 34, 48 39, 58 34 Z" fill="#16A34A" stroke="#14532D" stroke-width="2"/>
          <path d="M64 34 C69 22, 81 18, 92 22 C87 33, 74 39, 64 34 Z" fill="#22C55E" stroke="#14532D" stroke-width="2"/>
        </svg>
        """,
        "Onion": f"""
        <svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 120 120" role="img" aria-label="Onion illustration">
          <circle cx="60" cy="60" r="54" fill="#FCE7F3" stroke="#EC4899" stroke-width="3"/>
          <ellipse cx="60" cy="96" rx="28" ry="6" fill="#9D174D" fill-opacity="0.16"/>
          <path d="M55 28 C53 18, 49 14, 45 11" fill="none" stroke="#65A30D" stroke-width="4" stroke-linecap="round"/>
          <path d="M60 28 C60 17, 61 12, 62 9" fill="none" stroke="#16A34A" stroke-width="4.5" stroke-linecap="round"/>
          <path d="M65 28 C68 18, 72 15, 76 12" fill="none" stroke="#4D7C0F" stroke-width="4" stroke-linecap="round"/>
          <path d="M60 25 C54 37, 25 46, 26 70 C27 89, 43 96, 60 96 C77 96, 93 89, 94 70 C95 46, 66 37, 60 25 Z" fill="#BE185D" stroke="#831843" stroke-width="3" stroke-linejoin="round"/>
          <path d="M60 28 C48 44, 40 60, 42 79 C43 88, 50 94, 60 95" fill="none" stroke="#F9A8D4" stroke-width="3" opacity="0.8"/>
          <path d="M60 28 C72 44, 80 60, 78 79 C77 88, 70 94, 60 95" fill="none" stroke="#F472B6" stroke-width="3" opacity="0.7"/>
          <path d="M60 28 L60 95" fill="none" stroke="#FBCFE8" stroke-width="2.5" opacity="0.65"/>
          <path d="M40 58 C36 65, 36 74, 40 80" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round" opacity="0.55"/>
        </svg>
        """,
        "Cotton": f"""
        <svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 120 120" role="img" aria-label="Cotton illustration">
          <circle cx="60" cy="60" r="54" fill="#ECFDF5" stroke="#34D399" stroke-width="3"/>
          <path d="M60 100 L60 72" stroke="#57534E" stroke-width="6" stroke-linecap="round"/>
          <path d="M60 80 L40 90 L46 74 Z" fill="#15803D" stroke="#14532D" stroke-width="2" stroke-linejoin="round"/>
          <path d="M60 80 L80 90 L74 74 Z" fill="#16A34A" stroke="#14532D" stroke-width="2" stroke-linejoin="round"/>
          <path d="M60 76 L32 62 L44 58 L60 70 Z" fill="#78350F" stroke="#451A03" stroke-width="2" stroke-linejoin="round"/>
          <path d="M60 76 L88 62 L76 58 L60 70 Z" fill="#78350F" stroke="#451A03" stroke-width="2" stroke-linejoin="round"/>
          <circle cx="42" cy="52" r="18" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2.5"/>
          <circle cx="78" cy="52" r="18" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2.5"/>
          <circle cx="60" cy="36" r="20" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2.5"/>
          <circle cx="60" cy="56" r="19" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="2"/>
          <path d="M46 47 C52 51, 56 58, 60 66 C64 58, 68 51, 74 47" fill="none" stroke="#94A3B8" stroke-width="2.2" stroke-linecap="round"/>
          <path d="M45 30 C49 23, 55 20, 62 21" fill="none" stroke="#E2E8F0" stroke-width="3" stroke-linecap="round"/>
        </svg>
        """,
        "Soybean": f"""
        <svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 120 120" role="img" aria-label="Soybean illustration">
          <circle cx="60" cy="60" r="54" fill="#F0FDF4" stroke="#4ADE80" stroke-width="3"/>
          <path d="M24 84 C34 48, 58 26, 94 24 C88 58, 66 86, 24 84 Z" fill="#22C55E" stroke="#15803D" stroke-width="3.5" stroke-linejoin="round"/>
          <path d="M27 81 C48 63, 70 43, 91 27" fill="none" stroke="#86EFAC" stroke-width="2.5" stroke-linecap="round" opacity="0.65"/>
          <circle cx="44" cy="69" r="11" fill="#FDE047" stroke="#A16207" stroke-width="2.5"/>
          <circle cx="61" cy="53" r="11.5" fill="#FACC15" stroke="#A16207" stroke-width="2.5"/>
          <circle cx="77" cy="39" r="10.5" fill="#FEF08A" stroke="#A16207" stroke-width="2.5"/>
          <ellipse cx="40" cy="65" rx="3" ry="1.8" transform="rotate(-35 40 65)" fill="#FFFFFF" opacity="0.75"/>
          <ellipse cx="57" cy="49" rx="3" ry="1.8" transform="rotate(-35 57 49)" fill="#FFFFFF" opacity="0.75"/>
          <ellipse cx="73" cy="35" rx="2.8" ry="1.6" transform="rotate(-35 73 35)" fill="#FFFFFF" opacity="0.75"/>
          <path d="M24 84 C18 92, 16 96, 15 99" fill="none" stroke="#15803D" stroke-width="4" stroke-linecap="round"/>
        </svg>
        """,
    }
    default_svg = svgs["Soybean"]
    return _compact_svg(svgs.get(commodity, default_svg))


def get_weather_icon_svg(kind: str, size: int = 28) -> str:
    """Return compact inline SVG icons for weather and trend states."""
    icons: Dict[str, str] = {
        "sun": f"""
        <svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 32 32" aria-label="Sun">
          <circle cx="16" cy="16" r="6.5" fill="#F59E0B" stroke="#B45309" stroke-width="1.8"/>
          <path d="M16 3v3M16 26v3M3 16h3M26 16h3M6.8 6.8l2.2 2.2M23 23l2.2 2.2M25.2 6.8L23 9M9 23l-2.2 2.2" stroke="#D97706" stroke-width="2.2" stroke-linecap="round"/>
        </svg>
        """,
        "rain": f"""
        <svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 32 32" aria-label="Rain">
          <path d="M8 20h15a5 5 0 0 0 .8-9.9A6.5 6.5 0 0 0 11 9.5a5.5 5.5 0 0 0-3 10.5Z" fill="#93C5FD" stroke="#1D4ED8" stroke-width="1.8" stroke-linejoin="round"/>
          <path d="M11 23l-1.5 4M16.5 23l-1.5 4M22 23l-1.5 4" stroke="#2563EB" stroke-width="2.2" stroke-linecap="round"/>
        </svg>
        """,
        "heat": f"""
        <svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 32 32" aria-label="Heat Alert">
          <rect x="13" y="4" width="6" height="16" rx="3" fill="#FEE2E2" stroke="#DC2626" stroke-width="1.8"/>
          <circle cx="16" cy="23" r="5" fill="#DC2626"/>
          <rect x="14.7" y="10" width="2.6" height="12" rx="1.3" fill="#DC2626"/>
          <path d="M23 8h4M23 13h3M23 18h4" stroke="#EF4444" stroke-width="2" stroke-linecap="round"/>
        </svg>
        """,
        "up": f"""
        <svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" aria-label="Up trend">
          <path d="M3 17l6-6 4 4 8-8" fill="none" stroke="#15803D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
          <polyline points="15,7 21,7 21,13" fill="none" stroke="#15803D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        """,
        "down": f"""
        <svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" aria-label="Down trend">
          <path d="M3 7l6 6 4-4 8 8" fill="none" stroke="#DC2626" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
          <polyline points="15,17 21,17 21,11" fill="none" stroke="#DC2626" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        """,
    }
    return _compact_svg(icons.get(kind, icons["sun"]))


def render_brand_header_html(is_mr: bool) -> str:
    """Return safe HTML for the top BazarBhav brand header with inline SVG logo."""
    logo = get_logo_svg(size=48)
    title = "BazarBhav" if not is_mr else "BazarBhav (बाजारभाव)"
    badge = "बाजारभाव" if not is_mr else "महाराष्ट्र मंडी इंटेलिजन्स"
    subtitle = (
        "महाराष्ट्र मंडी दर, हवामान धोका आणि दैनंदिन विक्री सल्ला"
        if is_mr
        else "Bilingual Agri-Price, Weather Risk & Daily Advisory for Maharashtra Mandis"
    )
    return _compact_svg(
        f"""
        <div class="bb-header-wrap">
          <div class="bb-logo-box">{logo}</div>
          <div>
            <div class="bb-title-row">
              <span class="bb-brand-title">{html.escape(title)}</span>
              <span class="bb-brand-tag">{html.escape(badge)}</span>
            </div>
            <div class="bb-brand-sub">{html.escape(subtitle)}</div>
          </div>
        </div>
        """
    )


def render_crop_hero_card_html(summary: AnalyticsSummary, is_mr: bool) -> str:
    """Render the prominent visual crop hero card with large SVG artwork."""
    crop_svg = get_crop_svg(summary.commodity, size=106)
    sig_meta = get_signal_metadata(summary.action_signal)

    is_up = summary.change_7d_abs >= 0
    trend_icon = get_weather_icon_svg("up" if is_up else "down", size=18)
    trend_bg = "#DCFCE7" if is_up else "#FEE2E2"
    trend_fg = "#166534" if is_up else "#B91C1C"
    trend_border = "#86EFAC" if is_up else "#FCA5A5"

    crop_title = (
        f"{summary.commodity_mr} · {summary.commodity}"
        if is_mr
        else f"{summary.commodity} · {summary.commodity_mr}"
    )
    mandi_line = (
        f"📍 {summary.mandi_mr} बाजार समिती ({summary.mandi}) • {summary.latest_date}"
        if is_mr
        else f"📍 {summary.mandi} Mandi ({summary.mandi_mr}) • {summary.latest_date}"
    )
    price_label = "आजचा सरासरी भाव" if is_mr else "Today's Modal Price"
    unit_label = "₹ / क्विंटल" if is_mr else "₹ / Quintal"
    range_label = (
        f"श्रेणी: ₹{summary.latest_min_price:,.0f} – ₹{summary.latest_max_price:,.0f}"
        if is_mr
        else f"Range: ₹{summary.latest_min_price:,.0f} – ₹{summary.latest_max_price:,.0f}"
    )
    trend_text = (
        f"७ दिवस: {summary.change_7d_pct:+.1f}% (₹{summary.change_7d_abs:+,.0f})"
        if is_mr
        else f"7-Day: {summary.change_7d_pct:+.1f}% (₹{summary.change_7d_abs:+,.0f})"
    )
    action_label = sig_meta["label_mr"] if is_mr else sig_meta["label_en"]
    action_sub = summary.signal_reason_mr if is_mr else summary.signal_reason_en

    return _compact_svg(
        f"""
        <div class="bb-hero-card">
          <div class="bb-hero-left">
            <div class="bb-crop-art bb-crop-float">{crop_svg}</div>
            <div class="bb-hero-identity">
              <div class="bb-hero-crop">{html.escape(crop_title)}</div>
              <div class="bb-hero-mandi">{html.escape(mandi_line)}</div>
              <div class="bb-trend-pill" style="background:{trend_bg};color:{trend_fg};border-color:{trend_border};">
                {trend_icon}<span>{html.escape(trend_text)}</span>
              </div>
            </div>
          </div>
          <div class="bb-hero-center">
            <div class="bb-hero-kpi-lbl">{html.escape(price_label)}</div>
            <div class="bb-hero-price">₹{summary.latest_modal_price:,.0f}</div>
            <div class="bb-hero-unit">{html.escape(unit_label)} &nbsp;|&nbsp; {html.escape(range_label)}</div>
          </div>
          <div class="bb-hero-right">
            <div class="bb-action-badge" style="background:{sig_meta['bg']};border-color:{sig_meta['border']};color:{sig_meta['color']};">
              <div class="bb-action-title"><span class="bb-pulse-dot" style="background:{sig_meta['color']};color:{sig_meta['color']};"></span>{html.escape(action_label)}</div>
              <div class="bb-action-reason">{html.escape(action_sub)}</div>
            </div>
          </div>
        </div>
        """
    )


def render_kpi_card_html(
    label: str,
    value: str,
    caption: str,
    accent: str = "#1B4332",
    badge_text: str = "",
    badge_bg: str = "#DCFCE7",
    badge_fg: str = "#166534",
) -> str:
    """Return a clean white Agri-Fintech KPI card with optional status badge."""
    badge_html = ""
    if badge_text:
        badge_html = (
            f'<span class="bb-kpi-badge" style="background:{badge_bg};color:{badge_fg};">'
            f"{html.escape(badge_text)}</span>"
        )
    return _compact_svg(
        f"""
        <div class="bb-kpi-card" style="border-top:4px solid {accent};">
          <div class="bb-kpi-top">
            <span class="bb-kpi-lbl">{html.escape(label)}</span>
            {badge_html}
          </div>
          <div class="bb-kpi-val">{html.escape(value)}</div>
          <div class="bb-kpi-cap">{html.escape(caption)}</div>
        </div>
        """
    )
