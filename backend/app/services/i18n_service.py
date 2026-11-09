import os
import json
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger("agriscan.i18n")

I18N_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "i18n")
_translations_cache: Dict[str, Dict[str, Any]] = {}

SUPPORTED_LANGUAGES = [
    {"code": "en", "name": "English", "nativeName": "English"},
    {"code": "kn", "name": "Kannada", "nativeName": "ಕನ್ನಡ"},
    {"code": "hi", "name": "Hindi", "nativeName": "हिन्दी"},
    {"code": "ta", "name": "Tamil", "nativeName": "தமிழ்"},
    {"code": "te", "name": "Telugu", "nativeName": "తెలుగు"},
    {"code": "ml", "name": "Malayalam", "nativeName": "മലയാളം"},
    {"code": "mr", "name": "Marathi", "nativeName": "मराठी"},
    {"code": "gu", "name": "Gujarati", "nativeName": "ગુજરાતી"},
    {"code": "pa", "name": "Punjabi", "nativeName": "ਪੰਜਾਬੀ"},
    {"code": "bn", "name": "Bengali", "nativeName": "বাংলা"},
    {"code": "or", "name": "Odia", "nativeName": "ଓଡ଼ିଆ"},
    {"code": "as", "name": "Assamese", "nativeName": "অসমীয়া"},
    {"code": "ur", "name": "Urdu", "nativeName": "اردو"}
]

def load_translation(lang_code: str) -> Dict[str, Any]:
    """
    Loads translation dictionary for the given language code from JSON files.
    Falls back to 'en' if code is unknown or file missing.
    """
    code = (lang_code or "en").lower().strip()
    if code in _translations_cache:
        return _translations_cache[code]

    file_path = os.path.join(I18N_DIR, f"{code}.json")
    if not os.path.exists(file_path):
        logger.warning(f"Translation file not found for code '{code}', falling back to 'en'")
        file_path = os.path.join(I18N_DIR, "en.json")
        code = "en"

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            _translations_cache[code] = data
            return data
    except Exception as e:
        logger.error(f"Error reading translation file {file_path}: {e}")
        # Return fallback English dictionary
        return {"code": code, "app_title": "AgriScan", "app_tagline": "AI-Powered Crop Disease Detection"}

def get_supported_languages():
    return SUPPORTED_LANGUAGES
