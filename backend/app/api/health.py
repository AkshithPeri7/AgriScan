from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db, is_postgres
from app.models.models import HAS_POSTGIS
from app.schemas.schemas import HealthResponse

router = APIRouter(tags=["Health"])

@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)):
    """
    Returns server status, database connection state, and PostGIS capability.
    """
    db_status = "connected"
    try:
        db.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    return HealthResponse(
        status="healthy" if "unhealthy" not in db_status else "degraded",
        service="AgriScan FastAPI Backend",
        version="1.0.0",
        database="PostgreSQL" if is_postgres() else "SQLite (Local/Fallback)",
        postgis_available=bool(HAS_POSTGIS and is_postgres())
    )
