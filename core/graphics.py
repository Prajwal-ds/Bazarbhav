"""Inline SVG illustrations and safe HTML card renderers for BazarBhav (बाजारभाव).

All artwork is self-contained inline SVG (zero external image URLs) so the
app renders crisply offline, on mobile, and inside sandboxes.
"""

from __future__ import annotations

import base64
import html
from pathlib import Path
import re
from typing import Dict, Optional, Tuple

from core.analytics import AnalyticsSummary, get_signal_metadata

DEFAULT_FARM_VIDEO_PATH = (
    Path(__file__).resolve().parent.parent / "assets" / "farm_bg.mp4"
)
_FARM_VIDEO_CACHE: Dict[str, Tuple[float, str]] = {}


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


def _load_farm_video_b64(video_path: Path) -> Optional[str]:
    """Read and base64-encode a local MP4 background video, cached by mtime."""
    if not video_path.exists() or not video_path.is_file():
        return None
    try:
        mtime = video_path.stat().st_mtime
        key = str(video_path.resolve())
        cached = _FARM_VIDEO_CACHE.get(key)
        if cached and cached[0] == mtime:
            return cached[1]
        encoded = base64.b64encode(video_path.read_bytes()).decode("ascii")
        _FARM_VIDEO_CACHE[key] = (mtime, encoded)
        return encoded
    except Exception:
        return None


def get_farm_background_html(
    animate: bool = True,
    video_path: Optional[Path] = None,
) -> str:
    """Return a fixed, non-interactive animated rural Maharashtra farm backdrop.

    If ``assets/farm_bg.mp4`` exists locally, renders it as a muted looping
    video with a warm cream readability scrim. Otherwise renders a pure inline
    SVG golden-hour scene with swaying banana trees, a shady neem tree, rolling
    harvest fields, drifting clouds, and a moving tractor along the horizon.
    """
    target_video = Path(video_path) if video_path is not None else DEFAULT_FARM_VIDEO_PATH
    paused_cls = "" if animate else " bb-farm-paused"

    farm_styles = _compact_svg(
        """
        <style>
          .bb-farm-bg {
            position: fixed;
            inset: 0;
            width: 100vw;
            height: 100vh;
            z-index: 0;
            pointer-events: none;
            overflow: hidden;
            background: linear-gradient(180deg, #FFF8EB 0%, #F4EFE2 56%, #E6F2E8 100%);
          }
          .bb-farm-video {
            position: absolute;
            inset: 0;
            width: 100%;
            height: 100%;
            object-fit: cover;
            opacity: 0.28;
          }
          .bb-farm-svg {
            position: absolute;
            inset: 0;
            width: 100%;
            height: 100%;
            display: block;
          }
          .bb-farm-scrim {
            position: absolute;
            inset: 0;
            background: rgba(250, 247, 242, 0.52);
            pointer-events: none;
          }
          @keyframes sunPulse {
            0%, 100% { transform: scale(1); opacity: 0.92; }
            50% { transform: scale(1.06); opacity: 1; }
          }
          @keyframes driftCloud {
            0% { transform: translateX(-220px); }
            100% { transform: translateX(1660px); }
          }
          @keyframes gentleSway {
            0%, 100% { transform: rotate(-1.9deg); }
            50% { transform: rotate(2.1deg); }
          }
          @keyframes gentleSwaySlow {
            0%, 100% { transform: rotate(-1.3deg); }
            50% { transform: rotate(1.5deg); }
          }
          @keyframes stalkSway {
            0%, 100% { transform: translateX(-2px) rotate(-2deg); }
            50% { transform: translateX(2px) rotate(2deg); }
          }
          @keyframes driveTractor {
            0% { transform: translateX(-190px); }
            100% { transform: translateX(1620px); }
          }
          @keyframes tractorBounce {
            0%, 100% { transform: translateY(0px); }
            50% { transform: translateY(-2.4px); }
          }
          @keyframes puffRise {
            0% { transform: translate(0px, 0px) scale(0.7); opacity: 0.65; }
            100% { transform: translate(-18px, -22px) scale(1.55); opacity: 0; }
          }
          .bb-sun-pulse {
            transform-origin: 1120px 145px;
            animation: sunPulse 7s ease-in-out infinite;
          }
          .bb-cloud-1 { animation: driftCloud 48s linear infinite; animation-delay: -8s; }
          .bb-cloud-2 { animation: driftCloud 60s linear infinite; animation-delay: -32s; }
          .bb-cloud-3 { animation: driftCloud 68s linear infinite; animation-delay: -50s; }
          .bb-banana-sway {
            transform-origin: 110px 835px;
            animation: gentleSway 6s ease-in-out infinite;
          }
          .bb-banana-sway-2 {
            transform-origin: 185px 845px;
            animation: gentleSway 7s ease-in-out infinite;
            animation-delay: -2s;
          }
          .bb-neem-sway {
            transform-origin: 1320px 835px;
            animation: gentleSwaySlow 7.5s ease-in-out infinite;
          }
          .bb-stalk-sway-a {
            transform-origin: bottom center;
            animation: stalkSway 4.8s ease-in-out infinite;
          }
          .bb-stalk-sway-b {
            transform-origin: bottom center;
            animation: stalkSway 5.6s ease-in-out infinite;
            animation-delay: -1.7s;
          }
          .bb-tractor-drive {
            animation: driveTractor 28s linear infinite;
            animation-delay: -9s;
          }
          .bb-tractor-bounce {
            animation: tractorBounce 0.65s ease-in-out infinite;
          }
          .bb-puff-1 { animation: puffRise 1.6s ease-out infinite; }
          .bb-puff-2 { animation: puffRise 1.6s ease-out infinite; animation-delay: 0.8s; }
          .bb-farm-paused * {
            animation-play-state: paused !important;
          }
          @media (prefers-reduced-motion: reduce) {
            .bb-farm-bg * {
              animation: none !important;
            }
          }
        </style>
        """
    )

    video_b64 = _load_farm_video_b64(target_video)
    if video_b64:
        return _compact_svg(
            f"""
            {farm_styles}
            <div class="bb-farm-bg{paused_cls}" aria-hidden="true">
              <video class="bb-farm-video" autoplay loop muted playsinline>
                <source src="data:video/mp4;base64,{video_b64}" type="video/mp4" />
              </video>
              <div class="bb-farm-scrim"></div>
            </div>
            """
        )

    svg_scene = _compact_svg(
        """
        <svg class="bb-farm-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 900" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
          <defs>
            <linearGradient id="bbSkyGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#FFF8EB"/>
              <stop offset="58%" stop-color="#F4EFE2"/>
              <stop offset="100%" stop-color="#E6F2E8"/>
            </linearGradient>
            <radialGradient id="bbSunHalo" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stop-color="#FDE68A" stop-opacity="0.88"/>
              <stop offset="48%" stop-color="#FCD34D" stop-opacity="0.34"/>
              <stop offset="100%" stop-color="#FFF8EB" stop-opacity="0"/>
            </radialGradient>
            <linearGradient id="bbGoldField" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#E5C158"/>
              <stop offset="100%" stop-color="#D9A74A"/>
            </linearGradient>
            <linearGradient id="bbGreenField" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#40916C"/>
              <stop offset="100%" stop-color="#2D6A4F"/>
            </linearGradient>
            <linearGradient id="bbNeemCanopy" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#52B788"/>
              <stop offset="100%" stop-color="#1B4332"/>
            </linearGradient>
          </defs>

          <!-- Warm Golden-Hour Sky -->
          <rect x="0" y="0" width="1440" height="900" fill="url(#bbSkyGrad)"/>

          <!-- Pulsing Morning Sun -->
          <g class="bb-sun-pulse">
            <circle cx="1120" cy="145" r="155" fill="url(#bbSunHalo)"/>
            <circle cx="1120" cy="145" r="56" fill="#FBBF24" fill-opacity="0.86"/>
            <circle cx="1120" cy="145" r="42" fill="#FEF3C7" fill-opacity="0.9"/>
          </g>

          <!-- Drifting Soft Clouds -->
          <g class="bb-cloud-1" opacity="0.72">
            <path d="M0 135 C20 112, 58 106, 86 122 C108 98, 152 100, 168 124 C194 126, 206 146, 192 158 L12 158 C-6 154, -8 142, 0 135 Z" fill="#FFFFFF"/>
          </g>
          <g class="bb-cloud-2" opacity="0.62">
            <path d="M0 218 C16 200, 48 196, 70 208 C92 188, 128 192, 140 212 C164 214, 174 230, 162 239 L10 239 C-4 236, -6 226, 0 218 Z" fill="#FFFDF8"/>
          </g>
          <g class="bb-cloud-3" opacity="0.54">
            <path d="M0 95 C14 82, 42 78, 58 88 C74 74, 102 78, 112 92 C130 94, 138 106, 128 112 L8 112 C-4 110, -4 100, 0 95 Z" fill="#FFFFFF"/>
          </g>

          <!-- Distant Sahyadri Hills Silhouette -->
          <path d="M0 632 Q210 538 430 606 T880 572 T1440 598 L1440 900 L0 900 Z" fill="#CFE0C8" fill-opacity="0.78"/>
          <path d="M0 658 Q260 580 540 644 T1090 612 T1440 642 L1440 900 L0 900 Z" fill="#B7D1B2" fill-opacity="0.82"/>

          <!-- Moving Indian Farm Tractor Along the Horizon Ridge -->
          <g class="bb-tractor-drive" transform="translate(0, 622)">
            <g class="bb-tractor-bounce">
              <!-- Subtle exhaust puffs -->
              <circle class="bb-puff-1" cx="76" cy="-16" r="5" fill="#94A3B8"/>
              <circle class="bb-puff-2" cx="76" cy="-16" r="4" fill="#CBD5E1"/>
              <!-- Exhaust pipe -->
              <rect x="74" y="-8" width="5" height="22" rx="2" fill="#334155"/>
              <!-- Tractor hood & chassis (red/green agricultural palette) -->
              <path d="M36 12 L86 12 L94 26 L94 40 L26 40 L26 24 Z" fill="#DC2626" stroke="#7F1D1D" stroke-width="2"/>
              <rect x="44" y="16" width="38" height="8" rx="2" fill="#FEF2F2" fill-opacity="0.35"/>
              <!-- Rear mudguard & canopy -->
              <path d="M12 18 C12 2, 46 2, 48 18 L48 34 L12 34 Z" fill="#15803D" stroke="#14532D" stroke-width="2"/>
              <rect x="18" y="-12" width="30" height="5" rx="2" fill="#1B4332"/>
              <line x1="21" y1="-8" x2="21" y2="10" stroke="#1B4332" stroke-width="3"/>
              <line x1="44" y1="-8" x2="44" y2="10" stroke="#1B4332" stroke-width="3"/>
              <!-- Farmer silhouette -->
              <circle cx="34" cy="0" r="5.5" fill="#92400E"/>
              <path d="M29 -2 C31 -8, 37 -8, 39 -2 Z" fill="#FFFFFF"/>
              <rect x="30" y="6" width="9" height="12" rx="3" fill="#F8FAFC"/>
              <!-- Hitch & small trailer hint -->
              <line x1="0" y1="36" x2="14" y2="36" stroke="#475569" stroke-width="3"/>
              <!-- Big Rear Wheel -->
              <circle cx="28" cy="42" r="18" fill="#1F2937" stroke="#0F172A" stroke-width="3"/>
              <circle cx="28" cy="42" r="9.5" fill="#FBBF24" stroke="#92400E" stroke-width="2"/>
              <circle cx="28" cy="42" r="3" fill="#1F2937"/>
              <!-- Front Wheel -->
              <circle cx="84" cy="47" r="12" fill="#1F2937" stroke="#0F172A" stroke-width="2.5"/>
              <circle cx="84" cy="47" r="6" fill="#FBBF24" stroke="#92400E" stroke-width="1.5"/>
              <circle cx="84" cy="47" r="2" fill="#1F2937"/>
            </g>
          </g>

          <!-- Layered Golden Harvest Fields -->
          <path d="M0 680 Q320 638 690 682 T1440 668 L1440 900 L0 900 Z" fill="url(#bbGoldField)"/>
          <path d="M0 726 Q280 684 620 732 T1440 710 L1440 900 L0 900 Z" fill="#D9A74A" fill-opacity="0.92"/>
          <!-- Crop row furrow stripes -->
          <path d="M0 742 Q310 706 670 750 T1440 732" fill="none" stroke="#C88A2E" stroke-width="3" stroke-opacity="0.4"/>
          <path d="M0 762 Q340 728 710 772 T1440 756" fill="none" stroke="#B7791F" stroke-width="2.5" stroke-opacity="0.32"/>

          <!-- Lush Foreground Green Field -->
          <path d="M0 776 Q360 740 740 784 T1440 764 L1440 900 L0 900 Z" fill="url(#bbGreenField)"/>
          <path d="M0 822 Q390 792 780 830 T1440 812 L1440 900 L0 900 Z" fill="#1B4332"/>

          <!-- Subtle Swaying Harvest Crop-Stalk Silhouettes -->
          <g class="bb-stalk-sway-a" stroke="#C88A2E" stroke-width="3" stroke-linecap="round" opacity="0.65">
            <path d="M360 786 Q356 756 364 736"/>
            <path d="M382 788 Q386 758 378 738"/>
            <path d="M404 785 Q402 758 410 738"/>
            <path d="M740 798 Q736 768 746 746"/>
            <path d="M764 796 Q768 766 758 748"/>
          </g>
          <g class="bb-stalk-sway-b" stroke="#E5C158" stroke-width="3" stroke-linecap="round" opacity="0.6">
            <path d="M560 792 Q556 764 565 744"/>
            <path d="M582 794 Q586 766 577 746"/>
            <path d="M980 788 Q976 758 985 738"/>
            <path d="M1002 786 Q1006 756 997 738"/>
          </g>

          <!-- Left Edge: Swaying Banana Tree Cluster (Jalgaon Signature) -->
          <g class="bb-banana-sway-2" opacity="0.92">
            <path d="M174 845 C172 742, 178 660, 184 590 L196 592 C192 664, 194 745, 196 845 Z" fill="#52796F"/>
            <path d="M188 602 C142 548, 86 522, 24 536 C82 558, 134 576, 182 612 Z" fill="#2D6A4F"/>
            <path d="M190 598 C222 536, 272 502, 336 512 C282 538, 236 566, 194 612 Z" fill="#40916C"/>
            <path d="M186 600 C176 530, 184 472, 206 436 C214 486, 208 544, 194 602 Z" fill="#52B788"/>
          </g>
          <g class="bb-banana-sway">
            <!-- Pseudostem -->
            <path d="M92 840 C92 710, 98 610, 108 506 L128 508 C122 612, 126 710, 132 840 Z" fill="#3A6B4C"/>
            <path d="M102 840 C104 712, 108 614, 114 510" stroke="#74C69D" stroke-width="4" stroke-opacity="0.45"/>
            <!-- Broad arching banana leaves -->
            <path d="M114 520 C58 468, -12 456, -70 494 C-12 496, 46 512, 108 538 Z" fill="#2D6A4F"/>
            <path d="M118 514 C180 448, 260 426, 334 468 C264 474, 194 494, 122 530 Z" fill="#40916C"/>
            <path d="M112 518 C48 424, -18 394, -68 418 C-14 440, 48 476, 108 528 Z" fill="#52B788"/>
            <path d="M116 516 C162 406, 212 362, 272 372 C222 412, 174 464, 122 526 Z" fill="#2D6A4F"/>
            <path d="M114 514 C96 420, 92 346, 112 296 C132 348, 136 422, 120 514 Z" fill="#74C69D"/>
            <!-- Hanging golden banana bunch -->
            <path d="M124 534 C140 548, 146 574, 140 606" fill="none" stroke="#65A30D" stroke-width="6" stroke-linecap="round"/>
            <path d="M132 552 C148 548, 158 558, 152 574 C144 568, 136 562, 132 552 Z" fill="#FACC15" stroke="#A16207" stroke-width="1.5"/>
            <path d="M134 570 C152 566, 162 578, 156 594 C146 588, 138 582, 134 570 Z" fill="#FDE047" stroke="#A16207" stroke-width="1.5"/>
            <path d="M134 588 C150 584, 160 594, 154 610 C145 604, 138 598, 134 588 Z" fill="#EAB308" stroke="#A16207" stroke-width="1.5"/>
            <ellipse cx="140" cy="616" rx="5" ry="9" fill="#9D174D"/>
          </g>

          <!-- Right Edge: Shady Swaying Neem Tree -->
          <g class="bb-neem-sway">
            <!-- Trunk & branches -->
            <path d="M1292 840 C1304 740, 1308 625, 1302 510 L1342 508 C1344 622, 1346 738, 1366 840 Z" fill="#6B4423"/>
            <path d="M1314 552 C1280 510, 1244 486, 1206 472" fill="none" stroke="#6B4423" stroke-width="14" stroke-linecap="round"/>
            <path d="M1328 546 C1356 498, 1388 470, 1422 456" fill="none" stroke="#6B4423" stroke-width="12" stroke-linecap="round"/>
            <path d="M1320 518 C1314 466, 1306 426, 1308 386" fill="none" stroke="#6B4423" stroke-width="10" stroke-linecap="round"/>
            <!-- Layered leafy Neem canopy -->
            <circle cx="1220" cy="456" r="68" fill="#2D6A4F"/>
            <circle cx="1394" cy="452" r="72" fill="#2D6A4F"/>
            <circle cx="1312" cy="396" r="88" fill="url(#bbNeemCanopy)"/>
            <circle cx="1256" cy="410" r="64" fill="#40916C"/>
            <circle cx="1370" cy="404" r="62" fill="#40916C"/>
            <circle cx="1310" cy="348" r="62" fill="#52B788" fill-opacity="0.88"/>
            <circle cx="1196" cy="482" r="46" fill="#40916C" fill-opacity="0.86"/>
            <circle cx="1418" cy="486" r="48" fill="#1B4332" fill-opacity="0.85"/>
          </g>
        </svg>
        """
    )

    return _compact_svg(
        f"""
        {farm_styles}
        <div class="bb-farm-bg{paused_cls}" aria-hidden="true">
          {svg_scene}
          <div class="bb-farm-scrim"></div>
        </div>
        """
    )
