from fastapi import APIRouter
from app.api.diagnose import router as diagnose_router
from app.api.diseases import router as diseases_router
from app.api.dealers import router as dealers_router
from app.api.translations import router as translations_router
from app.api.chat import router as chat_router
from app.api.history import router as history_router
from app.api.health import router as health_router
from app.api.audio import router as audio_router
from app.api.users import router as users_router

api_router = APIRouter()

api_router.include_router(diagnose_router)
api_router.include_router(diseases_router)
api_router.include_router(dealers_router)
api_router.include_router(translations_router)
api_router.include_router(chat_router)
api_router.include_router(history_router)
api_router.include_router(health_router)
api_router.include_router(audio_router)
api_router.include_router(users_router)

__all__ = ["api_router"]
