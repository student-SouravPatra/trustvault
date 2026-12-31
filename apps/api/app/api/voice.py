"""Voice adapter router (Whisper STT / Piper TTS interfaces with browser Web Speech API fallback)."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from apps.api.app.core.config import get_settings

router = APIRouter(prefix="/voice", tags=["voice"])


class TTSIn(BaseModel):
    text: str
    locale: str = "en"


@router.get("/status")
def voice_status():
    s = get_settings()
    return {
        "stt_provider": s.VOICE_STT_PROVIDER,
        "tts_provider": s.VOICE_TTS_PROVIDER,
        "browser_web_speech_fallback": True,
        "supported_locales": ["en-IN", "hi-IN", "ta-IN", "te-IN", "bn-IN", "mr-IN"],
    }


@router.post("/stt")
def stt_endpoint():
    return {
        "provider": "browser_fallback",
        "message": "Local Whisper model not attached; use browser Web Speech API microphone input.",
    }


@router.post("/tts")
def tts_endpoint(body: TTSIn):
    return {
        "provider": "browser_fallback",
        "text": body.text[:500],
        "locale": body.locale,
        "message": "Use browser SpeechSynthesis fallback (Piper/Coqui adapter ready via VOICE_TTS_PROVIDER).",
    }
