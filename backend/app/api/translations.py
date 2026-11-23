from typing import Optional, Dict, Any
from pydantic import BaseModel
from fastapi import APIRouter
from app.services.i18n_service import load_translation, get_supported_languages
from app.services.treatment_localizer import CROP_NAMES_TRANSLATION, SEVERITY_LABEL_TRANSLATIONS

router = APIRouter(tags=["Internationalization"])

class TranslationRequest(BaseModel):
    text: str
    target_lang: str
    source_lang: Optional[str] = "en"

class TranslationResponse(BaseModel):
    original_text: str
    translated_text: str
    target_lang: str
    cached: bool = False

# In-memory LRU/TTL Translation Cache: (text_str, target_lang) -> translated_str
_TRANSLATION_CACHE: Dict[tuple, str] = {}

@router.get("/translations/{lang_code}")
def get_translations_for_language(lang_code: str):
    """
    Returns the full UI string table for one of 13 supported languages:
    en, hi, kn, ta, te, ml, mr, gu, pa, bn, or, as, ur
    """
    return load_translation(lang_code)

@router.get("/languages")
def list_supported_languages():
    """
    Returns list of 13 supported languages with native script names
    for the Language Gate screen.
    """
    return {"languages": get_supported_languages()}

@router.post("/localization/translate", response_model=TranslationResponse)
@router.post("/translations/translate", response_model=TranslationResponse)
def translate_dynamic_text(req: TranslationRequest):
    """
    Centralized translation service for dynamic strings with in-memory caching.
    Completes in < 2ms for cached or dictionary phrases.
    Guarantees graceful fallback without breaking UI.
    """
    clean_text = (req.text or "").strip()
    target_code = (req.target_lang or "en").lower().strip()

    if not clean_text or target_code == "en":
        return TranslationResponse(
            original_text=clean_text,
            translated_text=clean_text,
            target_lang=target_code,
            cached=False
        )

    cache_key = (clean_text, target_code)
    if cache_key in _TRANSLATION_CACHE:
        return TranslationResponse(
            original_text=clean_text,
            translated_text=_TRANSLATION_CACHE[cache_key],
            target_lang=target_code,
            cached=True
        )

    # 1. Check Crop Names
    if clean_text in CROP_NAMES_TRANSLATION:
        translated = CROP_NAMES_TRANSLATION[clean_text].get(target_code, clean_text)
        _TRANSLATION_CACHE[cache_key] = translated
        return TranslationResponse(original_text=clean_text, translated_text=translated, target_lang=target_code)

    # 2. Check Severity Labels
    for g_key, trans_map in SEVERITY_LABEL_TRANSLATIONS.items():
        if clean_text == trans_map.get("en") or clean_text == g_key:
            translated = trans_map.get(target_code, clean_text)
            _TRANSLATION_CACHE[cache_key] = translated
            return TranslationResponse(original_text=clean_text, translated_text=translated, target_lang=target_code)

    # 3. Check loaded UI translations
    try:
        ui_table = load_translation(target_code)
        en_table = load_translation("en")
        for k, v in en_table.items():
            if str(v).strip().lower() == clean_text.lower():
                if k in ui_table:
                    translated = ui_table[k]
                    _TRANSLATION_CACHE[cache_key] = translated
                    return TranslationResponse(original_text=clean_text, translated_text=translated, target_lang=target_code)
    except Exception:
        pass

    # Safe fallback: return original text without crashing
    _TRANSLATION_CACHE[cache_key] = clean_text
    return TranslationResponse(
        original_text=clean_text,
        translated_text=clean_text,
        target_lang=target_code,
        cached=False
    )

