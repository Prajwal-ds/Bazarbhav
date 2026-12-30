"""Structured bilingual mandi brief generator for BazarBhav (बाजारभाव).

Uses Google GenAI (``gemini-2.5-flash``) with strict Pydantic validation
(``BazarBrief``). Seamlessly falls back to a deterministic Marathi + English
template generator when ``GEMINI_API_KEY`` is missing or an API call fails.
"""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal, Optional
from urllib.parse import quote

from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError

from core.analytics import AnalyticsSummary, SIGNAL_SELL, SIGNAL_WATCH

load_dotenv()

logger = logging.getLogger("bazarbhav.llm_brief")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    )
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

ActionSignal = Literal["SELL", "HOLD", "WATCH / SPOILAGE RISK"]

MODEL_NAME = "gemini-2.5-flash"


class BazarBrief(BaseModel):
    """Strict Pydantic schema for a bilingual daily mandi & weather brief."""

    headline_en: str = Field(..., min_length=5, max_length=180)
    headline_mr: str = Field(..., min_length=5, max_length=240)
    action_signal: ActionSignal
    summary_en: str = Field(..., min_length=20, max_length=800)
    summary_mr: str = Field(..., min_length=20, max_length=1000)
    weather_alert_en: str = Field(..., min_length=5, max_length=350)
    weather_alert_mr: str = Field(..., min_length=5, max_length=450)
    whatsapp_message: str = Field(..., min_length=20, max_length=1200)


@dataclass(frozen=True)
class BriefResult:
    """Execution metadata and validated brief returned by the generator."""

    brief: BazarBrief
    latency_ms: float
    schema_valid: bool
    source: Literal["gemini-2.5-flash", "deterministic-fallback"]
    fallback_reason: Optional[str]
    raw_json: str
    timestamp_iso: str


def has_valid_api_key() -> bool:
    """Return True when a non-placeholder GEMINI_API_KEY is available."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    return bool(key) and key.lower() not in {"your_key_here", "replace_me", "none"}


def build_whatsapp_url(message: str) -> str:
    """Encode a WhatsApp share URL using ``wa.me``."""
    return f"https://wa.me/?text={quote(message, safe='')}"


def _build_prompt(summary: AnalyticsSummary) -> str:
    return (
        "You are BazarBhav (बाजारभाव), a concise, practical bilingual (Marathi + English) "
        "agri-market intelligence assistant for Maharashtra farmers and mandi traders.\n"
        "Use ONLY the verified metrics below. Do not invent numbers.\n\n"
        f"Date: {summary.latest_date}\n"
        f"Mandi: {summary.mandi} ({summary.mandi_mr})\n"
        f"Commodity: {summary.commodity} ({summary.commodity_mr})\n"
        f"Modal Price: ₹{summary.latest_modal_price:,.0f}/quintal "
        f"(Range: ₹{summary.latest_min_price:,.0f}–₹{summary.latest_max_price:,.0f})\n"
        f"7-Day Change: ₹{summary.change_7d_abs:+,.0f} ({summary.change_7d_pct:+.1f}%)\n"
        f"7-Day Rolling Forecast (next day): ₹{summary.forecast_next_price:,.0f}/quintal\n"
        f"14-Day Trend Slope: {summary.trend_14d_slope_pct:+.1f}%\n"
        f"Arrival Volume: {summary.latest_arrival_tonnes:,.1f} tonnes\n"
        f"Weather Today: Rainfall {summary.latest_rainfall_mm:.1f} mm, Temp {summary.latest_temp_c:.1f}°C\n"
        f"Recent 3-Day Rainfall: {summary.recent_3d_rainfall_mm:.1f} mm "
        f"(Crop alert threshold: {summary.rain_threshold_mm:.1f} mm/day)\n"
        f"Temp Spoilage Limit: {summary.temp_threshold_c:.1f}°C\n"
        f"Anomaly Flag Today: {summary.latest_is_anomaly} "
        f"(Price Z={summary.latest_price_zscore:+.2f}, Arrival Z={summary.latest_arrival_zscore:+.2f})\n"
        f"Recommended Action Signal (must match exactly): {summary.action_signal}\n"
        f"Reason (EN): {summary.signal_reason_en}\n"
        f"Reason (MR): {summary.signal_reason_mr}\n\n"
        "Write simple, respectful, ground-level Marathi in Devanagari script and clear English. "
        "Keep whatsapp_message compact (<500 chars), bilingual (Marathi first, short English line), "
        "with key price, 7-day move, weather alert, and action signal."
    )


def _build_deterministic_brief(summary: AnalyticsSummary) -> BazarBrief:
    """Deterministic bilingual Marathi + English brief template."""
    price_int = int(round(summary.latest_modal_price))
    min_int = int(round(summary.latest_min_price))
    max_int = int(round(summary.latest_max_price))
    diff_int = int(round(summary.change_7d_abs))
    forecast_int = int(round(summary.forecast_next_price))
    arrow = "▲" if summary.change_7d_abs >= 0 else "▼"
    trend_word_en = "up" if summary.change_7d_abs >= 0 else "down"
    trend_word_mr = "वाढ" if summary.change_7d_abs >= 0 else "घसरण"

    if summary.action_signal == SIGNAL_SELL:
        headline_en = (
            f"{summary.mandi} {summary.commodity}: Sell Window at ₹{price_int:,}/q ({arrow} {summary.change_7d_pct:+.1f}%)"
        )
        headline_mr = (
            f"{summary.mandi_mr} {summary.commodity_mr}: विक्रीची चांगली संधी — ₹{price_int:,}/क्विंटल"
        )
        action_tip_en = "Consider selling graded stock today to lock in stronger rates."
        action_tip_mr = "चांगला भाव साधण्यासाठी आज प्रतवारी केलेला माल विकण्याचा विचार करा."
        badge_line_mr = "🟢 सल्ला: विक्री करा (SELL)"
    elif summary.action_signal == SIGNAL_WATCH:
        headline_en = (
            f"{summary.mandi} {summary.commodity}: Risk Alert at ₹{price_int:,}/q — Protect Quality"
        )
        headline_mr = (
            f"{summary.mandi_mr} {summary.commodity_mr}: काळजी घ्या! हवामान/दर धोका — ₹{price_int:,}/क्विंटल"
        )
        action_tip_en = (
            "Protect produce from moisture or heat, prioritize perishable lots, and check buyer demand before dispatch."
        )
        action_tip_mr = (
            "माल ओलावा किंवा उष्णतेपासून सुरक्षित ठेवा आणि विक्रीसाठी बाजारातील मागणी तपासून निर्णय घ्या."
        )
        badge_line_mr = "🔴 सल्ला: हवामान धोका / काळजी घ्या (WATCH)"
    else:
        headline_en = (
            f"{summary.mandi} {summary.commodity}: Hold & Monitor at ₹{price_int:,}/q"
        )
        headline_mr = (
            f"{summary.mandi_mr} {summary.commodity_mr}: बाजार स्थिर — थांबा आणि लक्ष ठेवा"
        )
        action_tip_en = "Rates are moving sideways; hold dry stock if storage is safe and review tomorrow's arrival volume."
        action_tip_mr = "भाव सध्या स्थिर आहेत; सुरक्षित साठवणूक असल्यास थांबा व उद्याची आवक पहा."
        badge_line_mr = "🟡 सल्ला: थांबा (HOLD)"

    anomaly_note_en = ""
    anomaly_note_mr = ""
    if summary.latest_is_anomaly:
        anomaly_note_en = (
            f" Unusual market activity detected today "
            f"(Price Z={summary.latest_price_zscore:+.2f}, Arrival Z={summary.latest_arrival_zscore:+.2f})."
        )
        anomaly_note_mr = (
            f" आज बाजारात असामान्य हालचाल आढळली आहे (दर Z={summary.latest_price_zscore:+.2f})."
        )

    summary_en = (
        f"Modal price is ₹{price_int:,}/quintal (range ₹{min_int:,}–₹{max_int:,}), "
        f"{trend_word_en} ₹{abs(diff_int):,} ({summary.change_7d_pct:+.1f}%) over 7 days. "
        f"Next-day 7-day average baseline is ₹{forecast_int:,}/quintal with "
        f"{summary.latest_arrival_tonnes:.0f} tonnes arrived.{anomaly_note_en} {action_tip_en}"
    )
    summary_mr = (
        f"आजचा सरासरी भाव ₹{price_int:,}/क्विंटल (किमान ₹{min_int:,} ते कमाल ₹{max_int:,}) असून "
        f"मागील ७ दिवसांत ₹{abs(diff_int):,} ({summary.change_7d_pct:+.1f}%) {trend_word_mr} झाली आहे. "
        f"बाजारातील आवक {summary.latest_arrival_tonnes:.0f} टन असून पुढील दिवसाचा अंदाज ₹{forecast_int:,}/क्विंटल आहे."
        f"{anomaly_note_mr} {action_tip_mr}"
    )

    if summary.latest_rainfall_mm >= summary.rain_threshold_mm or (
        summary.recent_3d_rainfall_mm >= summary.rain_threshold_mm * 1.8
    ):
        weather_alert_en = (
            f"Heavy rain alert: {summary.latest_rainfall_mm:.1f} mm today "
            f"({summary.recent_3d_rainfall_mm:.1f} mm over 3 days). Keep {summary.commodity.lower()} covered and dry."
        )
        weather_alert_mr = (
            f"पावसाचा इशारा: आज {summary.latest_rainfall_mm:.1f} मिमी "
            f"(३ दिवसांत {summary.recent_3d_rainfall_mm:.1f} मिमी). {summary.commodity_mr} झाकून व कोरडा ठेवा."
        )
    elif summary.latest_temp_c >= summary.temp_threshold_c:
        weather_alert_en = (
            f"Heat alert: {summary.latest_temp_c:.1f}°C (limit {summary.temp_threshold_c:.1f}°C). "
            f"Transport {summary.commodity.lower()} in early morning or evening hours."
        )
        weather_alert_mr = (
            f"उष्णतेचा इशारा: तापमान {summary.latest_temp_c:.1f}°C आहे. "
            f"{summary.commodity_mr} वाहतूक सकाळी लवकर किंवा संध्याकाळी करा."
        )
    else:
        weather_alert_en = (
            f"Weather favorable: {summary.latest_temp_c:.1f}°C and {summary.latest_rainfall_mm:.1f} mm rain. "
            "No immediate spoilage threat."
        )
        weather_alert_mr = (
            f"हवामान अनुकूल: तापमान {summary.latest_temp_c:.1f}°C, पाऊस {summary.latest_rainfall_mm:.1f} मिमी. "
            "सध्या नासधूस धोका नाही."
        )

    whatsapp_message = (
        f"🌾 *बाजारभाव (BazarBhav) | {summary.mandi_mr} ({summary.mandi})*\n"
        f"पीक: {summary.commodity_mr} ({summary.commodity})\n"
        f"दिनांक: {summary.latest_date}\n"
        f"💰 आजचा भाव: ₹{price_int:,}/क्विंटल\n"
        f"📊 ७ दिवसांचा बदल: {arrow} ₹{diff_int:+,} ({summary.change_7d_pct:+.1f}%)\n"
        f"🌦 हवामान: {summary.latest_temp_c:.1f}°C | पाऊस {summary.latest_rainfall_mm:.1f} मिमी\n"
        f"{badge_line_mr}\n"
        f"EN: {summary.commodity} ₹{price_int:,}/q ({summary.change_7d_pct:+.1f}% 7d) — {summary.action_signal}"
    )

    return BazarBrief.model_validate(
        {
            "headline_en": headline_en,
            "headline_mr": headline_mr,
            "action_signal": summary.action_signal,
            "summary_en": summary_en,
            "summary_mr": summary_mr,
            "weather_alert_en": weather_alert_en,
            "weather_alert_mr": weather_alert_mr,
            "whatsapp_message": whatsapp_message,
        }
    )


def generate_bazar_brief(
    summary: AnalyticsSummary,
    allow_llm: bool = True,
) -> BriefResult:
    """Generate a Pydantic-validated bilingual brief with latency logging.

    Falls back automatically to the deterministic generator when:
    - ``allow_llm=False``
    - ``GEMINI_API_KEY`` is missing or placeholder
    - Any Gemini API or Pydantic validation error occurs
    """
    timestamp_iso = datetime.now(timezone.utc).isoformat()
    start = time.perf_counter()

    if allow_llm and has_valid_api_key():
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=os.getenv("GEMINI_API_KEY", "").strip())
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=_build_prompt(summary),
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=BazarBrief,
                    temperature=0.2,
                ),
            )
            raw_text = (response.text or "").strip()
            validated = BazarBrief.model_validate_json(raw_text)
            if validated.action_signal != summary.action_signal:
                validated = validated.model_copy(
                    update={"action_signal": summary.action_signal}
                )
            latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
            raw_json = validated.model_dump_json(indent=2)
            logger.info(
                "brief_generated | source=%s | mandi=%s | crop=%s | schema_valid=True | latency_ms=%.2f",
                MODEL_NAME,
                summary.mandi,
                summary.commodity,
                latency_ms,
            )
            return BriefResult(
                brief=validated,
                latency_ms=latency_ms,
                schema_valid=True,
                source="gemini-2.5-flash",
                fallback_reason=None,
                raw_json=raw_json,
                timestamp_iso=timestamp_iso,
            )
        except ValidationError as exc:
            reason = f"Pydantic validation failed: {exc.error_count()} error(s)"
            logger.warning("llm_fallback | reason=%s", reason)
        except Exception as exc:  # pragma: no cover - defensive runtime guard
            reason = f"{type(exc).__name__}: {str(exc)[:140]}"
            logger.warning("llm_fallback | reason=%s", reason)
    else:
        reason = (
            "LLM disabled by caller"
            if not allow_llm
            else "GEMINI_API_KEY not configured"
        )

    fallback_brief = _build_deterministic_brief(summary)
    raw_json = fallback_brief.model_dump_json(indent=2)
    try:
        BazarBrief.model_validate_json(raw_json)
        schema_valid = True
    except ValidationError:
        schema_valid = False

    latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
    logger.info(
        "brief_generated | source=deterministic-fallback | mandi=%s | crop=%s | schema_valid=%s | latency_ms=%.2f | reason=%s",
        summary.mandi,
        summary.commodity,
        schema_valid,
        latency_ms,
        reason,
    )
    return BriefResult(
        brief=fallback_brief,
        latency_ms=latency_ms,
        schema_valid=schema_valid,
        source="deterministic-fallback",
        fallback_reason=reason,
        raw_json=raw_json,
        timestamp_iso=timestamp_iso,
    )
