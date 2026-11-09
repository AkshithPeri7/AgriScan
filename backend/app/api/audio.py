import io
import re
import hashlib
import logging
from typing import Dict
from fastapi import APIRouter, Query, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

logger = logging.getLogger("agriscan.audio")

router = APIRouter(prefix="/audio", tags=["Audio & Multilingual TTS"])

# In-memory audio cache: md5(text + lang) -> bytes
AUDIO_CACHE: Dict[str, bytes] = {}
MAX_CACHE_ENTRIES = 300

# High-fidelity Microsoft Edge Neural Human Voice mappings for Indian languages
EDGE_NEURAL_VOICES = {
    "te": "te-IN-MohanNeural",         # Telugu Natural Male
    "kn": "kn-IN-GaganNeural",         # Kannada Natural Male
    "hi": "hi-IN-MadhurNeural",        # Hindi Natural Male
    "ta": "ta-IN-ValluvarNeural",      # Tamil Natural Male
    "ml": "ml-IN-MidhunNeural",        # Malayalam Natural Male
    "mr": "mr-IN-ManoharNeural",       # Marathi Natural Male
    "gu": "gu-IN-NiranjanNeural",      # Gujarati Natural Male
    "bn": "bn-IN-BashkarNeural",       # Bengali Natural Male
    "ur": "ur-IN-SalmanNeural",        # Urdu Natural Male
    "en": "en-IN-PrabhatNeural",       # Indian English Warm Male
    "pa": "hi-IN-MadhurNeural",        # Punjabi phonetics via Hindi neural
    "or": "hi-IN-MadhurNeural",        # Odia phonetics via Hindi neural
    "as": "bn-IN-BashkarNeural"        # Assamese phonetics via Bengali neural
}

# Fallback mapping for gTTS
GTTS_LANG_MAP = {
    "en": "en",
    "hi": "hi",
    "kn": "kn",
    "ta": "ta",
    "te": "te",
    "ml": "ml",
    "mr": "mr",
    "gu": "gu",
    "pa": "pa",
    "bn": "bn",
    "ur": "ur",
    "or": "hi",
    "as": "bn",
}

class TTSRequest(BaseModel):
    text: str
    lang: str = "en"

def clean_text_for_speech(raw_text: str) -> str:
    """Removes markdown markers, asterisks, bullet points, brackets, and excess whitespace."""
    if not raw_text:
        return ""
    # Remove markdown bold/italic asterisks, hash tags, bullets, brackets
    cleaned = re.sub(r"[\*#_•~`\[\]\(\)]", " ", raw_text)
    # Remove URL links
    cleaned = re.sub(r"https?://\S+", "", cleaned)
    # Collapse multiple whitespaces
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned

def prepare_text_for_voice(text: str, lang: str) -> str:
    """Adapts regional scripts so the neural speech model can synthesize authentic, natural phonetics."""
    if lang == "as":
        # Map Assamese-specific characters to Bengali neural phonetics
        return text.replace("\u09F0", "\u09B0").replace("\u09F1", "\u09AC")
    if lang == "or":
        # Map Odia Unicode block (0x0B00-0x0B7F) to Devanagari (0x0900-0x097F) for 100% phonetic fidelity
        out = []
        for ch in text:
            c = ord(ch)
            if 0x0B00 <= c <= 0x0B7F:
                out.append(chr(c - 0x0B00 + 0x0900))
            else:
                out.append(ch)
        return "".join(out)
    return text

async def generate_neural_mp3_bytes(text: str, lang_code: str) -> bytes:
    clean = clean_text_for_speech(text)
    if not clean:
        clean = "AgriScan"

    lang = (lang_code or "en").lower().strip()
    cache_key = hashlib.md5(f"neural:{lang}:{clean}".encode("utf-8")).hexdigest()
    if cache_key in AUDIO_CACHE:
        return AUDIO_CACHE[cache_key]

    audio_data = None

    # Special handling for Punjabi: Native Punjabi via gTTS first for genuine Gurmukhi speech
    if lang == "pa":
        try:
            import gtts
            tts = gtts.gTTS(text=clean, lang="pa", slow=False)
            buf = io.BytesIO()
            tts.write_to_fp(buf)
            buf.seek(0)
            audio_data = buf.getvalue()
            logger.info(f"Synthesized native Punjabi speech via gTTS ({len(audio_data)} bytes)")
        except Exception as e:
            logger.warning(f"Native Punjabi gTTS failed, falling back to neural adapter: {e}")

    # Priority 1: High-fidelity Neural Human Voice via edge-tts
    if not audio_data:
        voice = EDGE_NEURAL_VOICES.get(lang, "en-IN-PrabhatNeural")
        script_adapted_text = prepare_text_for_voice(clean, lang)
        try:
            import edge_tts
            communicate = edge_tts.Communicate(script_adapted_text, voice, rate="+0%", pitch="+0Hz")
            buf = bytearray()
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    buf.extend(chunk["data"])
            if buf:
                audio_data = bytes(buf)
                logger.info(f"Synthesized neural speech for '{lang}' using voice '{voice}' ({len(audio_data)} bytes)")
        except Exception as e:
            logger.warning(f"Edge Neural TTS failed for '{voice}', trying gTTS fallback: {e}")

    # Priority 2: Fallback to gTTS if Edge TTS is unavailable
    if not audio_data:
        try:
            import gtts
            tts_lang = GTTS_LANG_MAP.get(lang, "en")
            tts = gtts.gTTS(text=clean, lang=tts_lang, slow=False)
            buf = io.BytesIO()
            tts.write_to_fp(buf)
            buf.seek(0)
            audio_data = buf.getvalue()
            logger.info(f"Synthesized fallback speech for '{lang}' using gTTS ({len(audio_data)} bytes)")
        except Exception as e:
            logger.error(f"Both Neural TTS and gTTS failed: {e}")
            raise e

    # Evict oldest entry if cache exceeds limit
    if len(AUDIO_CACHE) >= MAX_CACHE_ENTRIES:
        first_key = next(iter(AUDIO_CACHE))
        del AUDIO_CACHE[first_key]

    AUDIO_CACHE[cache_key] = audio_data
    return audio_data


@router.get("/tts")
async def get_tts_audio(
    text: str = Query(..., description="Text string to synthesize"),
    lang: str = Query("en", description="AgriScan 2-letter language code (te, kn, hi, etc.)")
):
    """
    Synthesizes and streams natural, human-quality neural speech in the requested Indian language.
    """
    try:
        audio_bytes = await generate_neural_mp3_bytes(text, lang)
        return StreamingResponse(
            io.BytesIO(audio_bytes),
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": f'inline; filename="agriscan_{lang}.mp3"',
                "Cache-Control": "public, max-age=86400",
                "Accept-Ranges": "bytes"
            }
        )
    except Exception as e:
        logger.error(f"TTS generation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Speech synthesis error: {str(e)}"
        )


@router.post("/tts")
async def post_tts_audio(req: TTSRequest):
    """
    POST variant for synthesizing longer texts or JSON payloads with natural neural human voice.
    """
    try:
        audio_bytes = await generate_neural_mp3_bytes(req.text, req.lang)
        return StreamingResponse(
            io.BytesIO(audio_bytes),
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": f'inline; filename="agriscan_{req.lang}.mp3"',
                "Cache-Control": "public, max-age=86400",
                "Accept-Ranges": "bytes"
            }
        )
    except Exception as e:
        logger.error(f"TTS generation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Speech synthesis error: {str(e)}"
        )
