import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api import api_router
from app.seed_data import seed_database

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("agriscan.main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Ensure database schema is initialized and seeded with demo data
    logger.info("AgriScan API starting up...")
    try:
        seed_database()
        logger.info("Database schema checked and seeded.")
    except Exception as e:
        logger.warning(f"Could not auto-seed database on startup: {e}")
    yield
    # Shutdown
    logger.info("AgriScan API shutting down...")

app = FastAPI(
    title="AgriScan — AI Crop Disease Detection & Treatment Locator API",
    description="VTU 5th Semester CSE Mini Project REST API. Powers leaf image pathogen diagnosis, multi-language UI, PostGIS dealer locator, and agricultural tele-advisory.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS configuration for React frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:[0-9]+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include central API router under /api
app.include_router(api_router, prefix=settings.API_PREFIX)

@app.get("/")
def root():
    return {
        "service": "AgriScan API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": f"{settings.API_PREFIX}/health",
        "endpoints": [
            f"{settings.API_PREFIX}/diagnose",
            f"{settings.API_PREFIX}/diseases?crop=Tomato",
            f"{settings.API_PREFIX}/dealers?lat=12.9716&lng=77.5946&radius_km=30",
            f"{settings.API_PREFIX}/translations/kn",
            f"{settings.API_PREFIX}/chat",
            f"{settings.API_PREFIX}/history",
            f"{settings.API_PREFIX}/languages"
        ]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
