from fastapi import APIRouter
from app.services.i18n_service import load_translation, get_supported_languages

router = APIRouter(tags=["Internationalization"])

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
