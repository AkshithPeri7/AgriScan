import math
import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.models import Dealer, HAS_POSTGIS
from app.database import is_postgres

logger = logging.getLogger("agriscan.geo")

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Computes great-circle distance between two GPS coordinates in kilometers.
    """
    R = 6371.0  # Earth's radius in kilometers
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(R * c, 2)

def query_dealers_nearby(
    db: Session,
    user_lat: float,
    user_lng: float,
    radius_km: float = 30.0,
    dealer_type: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Finds agro-dealers, Raitha Samparka Kendras, and KVKs within radius_km.
    Uses PostGIS ST_DWithin and ST_Distance on PostgreSQL when available,
    with Haversine distance fallback for SQLite / offline dev mode.
    """
    results = []

    # Attempt PostGIS native query if PostgreSQL with PostGIS is active
    if is_postgres() and HAS_POSTGIS:
        try:
            # Create user point in WGS84: SRID 4326
            # In PostGIS, ST_DWithin on geography uses meters
            user_geom = func.ST_SetSRID(func.ST_MakePoint(user_lng, user_lat), 4326)
            # Cast to geography for accurate meter-based calculations
            radius_meters = radius_km * 1000.0

            query = db.query(
                Dealer,
                (func.ST_Distance(
                    func.cast(Dealer.geom, func.geography),
                    func.cast(user_geom, func.geography)
                ) / 1000.0).label("distance_km")
            ).filter(
                func.ST_DWithin(
                    func.cast(Dealer.geom, func.geography),
                    func.cast(user_geom, func.geography),
                    radius_meters
                )
            )

            if dealer_type and dealer_type.lower() != "all":
                query = query.filter(Dealer.dealer_type.ilike(f"%{dealer_type}%"))

            rows = query.order_by("distance_km").all()
            for dealer, dist in rows:
                results.append({
                    "id": dealer.id,
                    "name": dealer.name,
                    "dealer_type": dealer.dealer_type,
                    "address": dealer.address,
                    "district": dealer.district,
                    "state": dealer.state,
                    "phone": dealer.phone,
                    "lat": dealer.lat,
                    "lng": dealer.lng,
                    "distance_km": round(float(dist), 1)
                })
            if results:
                return results
        except Exception as e:
            logger.warning(f"PostGIS query failed or extension missing ({e}); using Haversine calculation")

    # Fallback: Query all or district dealers and calculate Haversine distance
    query = db.query(Dealer)
    if dealer_type and dealer_type.lower() != "all":
        query = query.filter(Dealer.dealer_type.ilike(f"%{dealer_type}%"))

    dealers = query.all()
    for dealer in dealers:
        dist = haversine_distance(user_lat, user_lng, dealer.lat, dealer.lng)
        if dist <= radius_km or radius_km <= 0:
            results.append({
                "id": dealer.id,
                "name": dealer.name,
                "dealer_type": dealer.dealer_type,
                "address": dealer.address,
                "district": dealer.district,
                "state": dealer.state,
                "phone": dealer.phone,
                "lat": dealer.lat,
                "lng": dealer.lng,
                "distance_km": dist
            })

    # Sort ascending by distance
    results.sort(key=lambda x: x["distance_km"])
    return results
