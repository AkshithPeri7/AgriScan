from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.schemas import DiseaseDetailResponse, TreatmentStep
from app.services.knowledge_service import get_disease_knowledge_base
from app.services.treatment_localizer import localize_diagnosis_result

router = APIRouter(tags=["Diseases Knowledge Base"])

@router.get("/diseases", response_model=DiseaseDetailResponse)
def get_crop_disease_info(
    crop: str = Query("Tomato", description="Crop name to fetch treatment knowledge for"),
    lang: str = Query("en", description="Language code for localization"),
    db: Session = Depends(get_db)
):
    """
    Returns the full treatment knowledge base entry for that crop
    (used by the Diagnose screen, offline cache, and AI chat).
    """
    entry = get_disease_knowledge_base(db, crop)
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Knowledge base entry not found for crop '{crop}'."
        )

    # Localize knowledge base entry
    localized_entry = localize_diagnosis_result(entry, lang)

    return DiseaseDetailResponse(
        id=localized_entry["id"],
        crop=localized_entry["crop"],
        disease_name=localized_entry["disease_name"],
        latin_name=localized_entry["latin_name"],
        severity_level=localized_entry["severity_level"],
        symptoms=localized_entry.get("symptoms"),
        prevention_tip=localized_entry.get("prevention_tip"),
        organic_cures=[TreatmentStep(**item) for item in localized_entry["organic_cures"]],
        chemical_cures=[TreatmentStep(**item) for item in localized_entry["chemical_cures"]]
    )
