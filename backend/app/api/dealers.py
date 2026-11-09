from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.schemas import DealerListResponse, DealerResponse
from app.services.geo_service import query_dealers_nearby

router = APIRouter(tags=["Dealer & KVK Locator"])

@router.get("/dealers", response_model=DealerListResponse)
def get_nearby_dealers(
    lat: float = Query(12.9716, description="User latitude (defaults to Bengaluru/Karnataka reference)"),
    lng: float = Query(77.5946, description="User longitude (defaults to Bengaluru/Karnataka reference)"),
    radius_km: float = Query(50.0, description="Search radius in kilometers"),
    dealer_type: str = Query("all", description="Filter by dealer type (RSK, KVK, Certified Agro-Dealer)"),
    db: Session = Depends(get_db)
):
    """
    PostGIS-powered spatial query returning nearby agro-input dealers,
    Raitha Samparka Kendras (RSK), and Krishi Vigyan Kendras (KVK)
    sorted by geographic distance.
    """
    dealers = query_dealers_nearby(
        db=db,
        user_lat=lat,
        user_lng=lng,
        radius_km=radius_km,
        dealer_type=dealer_type
    )

    return DealerListResponse(
        total=len(dealers),
        dealers=[DealerResponse(**d) for d in dealers],
        user_lat=lat,
        user_lng=lng,
        radius_km=radius_km
    )
