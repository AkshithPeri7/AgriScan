import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings

_BACKEND_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    ENVIRONMENT: str = "development"
    API_PREFIX: str = "/api"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DATABASE_URL: str = "sqlite:///./agriscan.db"
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000,http://localhost:8000,http://127.0.0.1:8000"
    SECRET_KEY: str = "agriscan_farmer_session_secret_vtu_2026"
    TFLITE_MODEL_PATH: str = "app/ml/models/crop_disease_model.tflite"
    VISION_PROVIDER: str = "local"
    LOCAL_VISION_URL: str = "http://127.0.0.1:11434/api/generate"
    LOCAL_VISION_MODEL: str = "gemma3:4b"
    GEMINI_API_KEY: str = ""
    LLM_MODEL: str = "gemini-2.5-flash"
    DEMO_MODE: bool = False

    @property
    def cors_origins_list(self) -> List[str]:
        # Filter out wildcard '*' to comply with browser CORS requirements when credentials are enabled
        return [
            origin.strip()
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip() and origin.strip() != "*"
        ]

    class Config:
        env_file = (
            str(_BACKEND_DIR / ".env"),
            str(_BACKEND_DIR.parent / ".env"),
            ".env"
        )
        extra = "ignore"

settings = Settings()
