"""In-memory audio brief generator using gTTS for BazarBhav (बाजारभाव).

Synthesizes concise Marathi (``lang='mr'``) or English (``lang='en'``) spoken
briefs into MP3 bytes so ground-level users can tap Listen / ऐका. Fails
gracefully with a friendly message in offline environments.
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from typing import Optional

from core.analytics import AnalyticsSummary, get_signal_metadata
from core.llm_brief import BazarBrief


@dataclass(frozen=True)
class AudioResult:
    """Result container for synthesized speech audio."""

    success: bool
    lang: str
    script: str
    audio_bytes: Optional[bytes]
    error_message: Optional[str]


def build_spoken_script(
    brief: BazarBrief,
    summary: AnalyticsSummary,
    lang: str = "mr",
) -> str:
    """Build a natural, concise voice script suitable for TTS read-aloud."""
    meta = get_signal_metadata(summary.action_signal)
    if lang == "mr":
        return (
            f"बाजारभाव दैनिक बाजार अहवाल. "
            f"{summary.mandi_mr} बाजार समिती, पीक {summary.commodity_mr}. "
            f"{brief.summary_mr} "
            f"{brief.weather_alert_mr} "
            f"आजचा सल्ला: {meta['label_mr']}."
        )
    return (
        f"BazarBhav daily market brief for {summary.mandi}, {summary.commodity}. "
        f"{brief.summary_en} "
        f"{brief.weather_alert_en} "
        f"Recommended action: {meta['label_en']}."
    )


def generate_audio_brief(text: str, lang: str = "mr") -> AudioResult:
    """Generate MP3 audio bytes in memory via gTTS without touching disk."""
    safe_lang = "mr" if lang == "mr" else "en"
    clean_text = (text or "").strip()
    if not clean_text:
        return AudioResult(
            success=False,
            lang=safe_lang,
            script="",
            audio_bytes=None,
            error_message=(
                "ऐकण्यासाठी मजकूर उपलब्ध नाही."
                if safe_lang == "mr"
                else "No text available to read aloud."
            ),
        )

    try:
        from gtts import gTTS

        buffer = io.BytesIO()
        tts = gTTS(text=clean_text, lang=safe_lang, slow=False)
        tts.write_to_fp(buffer)
        audio_bytes = buffer.getvalue()
        if not audio_bytes:
            raise RuntimeError("Empty audio buffer returned by gTTS.")
        return AudioResult(
            success=True,
            lang=safe_lang,
            script=clean_text,
            audio_bytes=audio_bytes,
            error_message=None,
        )
    except Exception as exc:
        friendly = (
            "ऑडिओ सध्या ऑफलाइनमुळे तयार होऊ शकला नाही. कृपया इंटरनेट कनेक्शन तपासा आणि वर दिलेला सारांश वाचा."
            if safe_lang == "mr"
            else (
                "Audio playback is unavailable offline right now. "
                "Please check your internet connection or read the brief above."
            )
        )
        return AudioResult(
            success=False,
            lang=safe_lang,
            script=clean_text,
            audio_bytes=None,
            error_message=f"{friendly} ({type(exc).__name__})",
        )
