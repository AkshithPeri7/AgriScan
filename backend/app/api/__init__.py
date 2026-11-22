from fastapi import APIRouter
from app.api.diagnose import router as diagnose_router
from app.api.diseases import router as diseases_router
from app.api.dealers import router as dealers_router
from app.api.translations import router as translations_router
from app.ai_chat_and_video import chat_router, video_call_router
from app.api.history import router as history_router
from app.api.health import router as health_router
from app.api.audio import router as audio_router
from app.api.users import router as users_router
from app.api.weather import router as weather_router
from app.api.schemes import router as schemes_router
from app.api.calendar import router as calendar_router
from app.api.tankmix import router as tankmix_router
from app.api.guest import router as guest_router

api_router = APIRouter()

api_router.include_router(diagnose_router)
api_router.include_router(diseases_router)
api_router.include_router(dealers_router)
api_router.include_router(translations_router)
api_router.include_router(chat_router)
api_router.include_router(video_call_router)
api_router.include_router(history_router)
api_router.include_router(health_router)
api_router.include_router(audio_router)
api_router.include_router(users_router)
api_router.include_router(weather_router)
api_router.include_router(schemes_router)
api_router.include_router(calendar_router)
api_router.include_router(tankmix_router)
api_router.include_router(guest_router)

__all__ = ["api_router"]
