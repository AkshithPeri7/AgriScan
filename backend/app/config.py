from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parent.parent
_CANONICAL_DB_PATH = (_BACKEND_DIR / "agriscan.db").resolve()


class Settings(BaseSettings):
    ENVIRONMENT: str = "development"
    API_PREFIX: str = "/api"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DATABASE_URL: str = f"sqlite:///{_CANONICAL_DB_PATH.as_posix()}"
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000,http://localhost:8000,http://127.0.0.1:8000"
    SECRET_KEY: str = "agriscan_farmer_session_secret_vtu_2026"
    TFLITE_MODEL_PATH: str = "app/ml/models/crop_disease_model.tflite"
    VISION_PROVIDER: str = "local"
    LOCAL_VISION_URL: str = "http://127.0.0.1:11434/api/generate"
    LOCAL_VISION_MODEL: str = "gemma3:4b"
    OLLAMA_KEEP_ALIVE: str = "30m"
    OLLAMA_VISION_MAX_DIM: int = 512
    OLLAMA_WARMUP_ON_STARTUP: bool = False
    GEMINI_API_KEY: str = ""
    LLM_MODEL: str = "gemini-2.5-flash"
    DEMO_MODE: bool = False

    @property
    def resolved_database_url(self) -> str:
        raw = (self.DATABASE_URL or "").strip()
        if not raw:
            return f"sqlite:///{_CANONICAL_DB_PATH.as_posix()}"
        # Normalize default relative SQLite URLs so starting from repo root or backend/ hits backend/agriscan.db
        if raw in ("sqlite:///./agriscan.db", "sqlite:///agriscan.db"):
            return f"sqlite:///{_CANONICAL_DB_PATH.as_posix()}"
        return raw

    @property
    def cors_origins_list(self) -> List[str]:
        # Filter out wildcard '*' to comply with browser CORS requirements when credentials are enabled
        return [
            origin.strip()
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip() and origin.strip() != "*"
        ]

    model_config = SettingsConfigDict(
        env_file=(
            str(_BACKEND_DIR / ".env"),
            str(_BACKEND_DIR.parent / ".env"),
            ".env",
        ),
        extra="ignore",
    )

settings = Settings()
