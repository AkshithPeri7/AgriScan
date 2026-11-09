from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Scan
from app.schemas.schemas import ScanHistoryItem

router = APIRouter(tags=["Scan History"])

# Pre-seeded realistic history items for instant demonstration
DEFAULT_MOCK_HISTORY = [
    {
        "id": "scn_98231a",
        "crop_name": "Tomato",
        "disease_name": "Tomato Early Blight",
        "latin_name": "Alternaria solani",
        "confidence": 94.6,
        "severity": "Medium",
        "image_url": "https://images.unsplash.com/photo-1592417817098-8f3d69109853?w=300",
        "notes": "Targeted concentric rings on lower foliage. Prescribed 1500ppm Neem oil and Mancozeb 75% WP.",
        "created_at": "2026-10-04T10:15:30Z"
    },
    {
        "id": "scn_77412b",
        "crop_name": "Potato",
        "disease_name": "Potato Late Blight",
        "latin_name": "Phytophthora infestans",
        "confidence": 96.2,
        "severity": "High",
        "image_url": "https://images.unsplash.com/photo-1518977676601-b53f82aba655?w=300",
        "notes": "Water-soaked dark lesions spreading rapidly. Urgently recommended Ridomil MZ & Bordeaux 1%.",
        "created_at": "2026-10-03T16:42:10Z"
    },
    {
        "id": "scn_55219c",
        "crop_name": "Maize",
        "disease_name": "Maize Turcicum Leaf Blight",
        "latin_name": "Exserohilum turcicum",
        "confidence": 91.8,
        "severity": "Medium",
        "image_url": "https://images.unsplash.com/photo-1551754655-cd27e38d2076?w=300",
        "notes": "Long elliptical tan lesions along midrib. Recommended Panchagavya 3% spray & Propiconazole.",
        "created_at": "2026-10-01T09:20:00Z"
    },
    {
        "id": "scn_33102d",
        "crop_name": "Chilli",
        "disease_name": "Chilli Anthracnose / Fruit Rot",
        "latin_name": "Colletotrichum capsici",
        "confidence": 92.7,
        "severity": "Medium",
        "image_url": "https://images.unsplash.com/photo-1588252303782-cb80119abd6d?w=300",
        "notes": "Sunken circular dark spots on ripening pods. Suggested Trichoderma harzianum + Azoxystrobin.",
        "created_at": "2026-09-28T14:05:44Z"
    }
]

from app.services.treatment_localizer import (
    CROP_NAMES_TRANSLATION,
    HEALTHY_DISEASE_NAMES,
    HEALTHY_LATIN_NAMES,
    DISEASE_LOCALIZED_DATA
)

def localize_scan_item(item: ScanHistoryItem, lang: str) -> ScanHistoryItem:
    if not lang or lang.lower() == "en":
        return item
    code = lang.lower()
    crop = item.crop_name
    localized_crop = CROP_NAMES_TRANSLATION.get(crop, {}).get(code, crop)
    if item.severity == "Healthy":
        tmpl = HEALTHY_DISEASE_NAMES.get(code, HEALTHY_DISEASE_NAMES["en"])
        item.disease_name = tmpl.replace("{crop}", localized_crop)
        item.latin_name = HEALTHY_LATIN_NAMES.get(code, HEALTHY_LATIN_NAMES["en"])
    else:
        data_crop = DISEASE_LOCALIZED_DATA.get(crop, {})
        if "disease_name" in data_crop and code in data_crop["disease_name"]:
            item.disease_name = data_crop["disease_name"][code]
    return item

@router.get("/history", response_model=List[ScanHistoryItem])
def get_user_scan_history(
    user_id: Optional[int] = Query(None, description="Optional user ID"),
    lang: Optional[str] = Query("en", description="User language code"),
    db: Session = Depends(get_db)
):
    """
    Returns past crop scans for the History screen.
    Includes DB scans and demo historical scans, localized to the user's language.
    """
    items = []
    try:
        query = db.query(Scan).order_by(Scan.created_at.desc())
        if user_id:
            query = query.filter(Scan.user_id == user_id)
        db_scans = query.limit(20).all()

        for s in db_scans:
            items.append(
                ScanHistoryItem(
                    id=s.id,
                    crop_name=s.crop_name,
                    disease_name=s.disease_name,
                    latin_name=s.latin_name,
                    confidence=s.confidence,
                    severity=s.severity,
                    image_url=s.image_url,
                    notes=s.notes,
                    created_at=s.created_at.isoformat() if hasattr(s.created_at, "isoformat") else str(s.created_at)
                )
            )
    except Exception:
        pass

    # If DB has fewer than 2 items, blend in the realistic demonstration items
    if len(items) < 3:
        for m in DEFAULT_MOCK_HISTORY:
            if not any(it.id == m["id"] for it in items):
                items.append(ScanHistoryItem(**m))

    # Apply localization to all returned items
    return [localize_scan_item(it, lang or "en") for it in items]
