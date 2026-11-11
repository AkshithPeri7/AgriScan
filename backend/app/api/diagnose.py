import io
import uuid
from datetime import datetime
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException, status
from sqlalchemy.orm import Session
from PIL import Image
from app.database import get_db
from app.schemas.schemas import DiagnoseResponse, TreatmentStep
from app.ml.inference import model_runner
from app.models.models import Scan
from app.services.leaf_detector import detect_leaf_foliage, get_no_plant_spoken_message
from app.services.treatment_localizer import localize_diagnosis_result

router = APIRouter(tags=["Diagnosis"])

@router.post("/diagnose", response_model=DiagnoseResponse)
async def diagnose_crop_disease(
    image: UploadFile = File(..., description="Uploaded leaf photograph"),
    crop: str = Form("Tomato", description="Selected crop name"),
    lang: str = Form("en", description="Language code for response messages"),
    db: Session = Depends(get_db)
):
    """
    Accepts an uploaded leaf image + crop type.
    Runs AI inference to detect plant pathogen and returns disease details,
    confidence score, severity level, organic treatments, chemical controls,
    and preventative cultural practices.
    """
    if not image.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must be a valid image (JPEG, PNG, WEBP)."
        )

    image_bytes = await image.read()
    if len(image_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty."
        )

    # ── PLANT PRESENCE CHECK ─────────────────────────────────────────────
    # Reject photos that show a face, room, or non-plant object.
    try:
        pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not decode uploaded image. Please upload a valid JPEG, PNG, or WEBP photo."
        )

    plant_check = detect_leaf_foliage(pil_img, scan_target="leaf")
    if not plant_check.get("is_plant", False):
        no_plant_msg = get_no_plant_spoken_message(plant_check.get("reason", "non_plant_object"), lang)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=no_plant_msg
        )
    # ─────────────────────────────────────────────────────────────────────

    # ML Inference execution (calls stubbed/swappable model)
    raw_prediction = model_runner.predict(image_bytes, crop_hint=crop)
    prediction = localize_diagnosis_result(raw_prediction, lang)

    scan_id = f"scn_{uuid.uuid4().hex[:8]}"
    now_iso = datetime.utcnow().isoformat() + "Z"

    # Save to history log in database
    try:
        scan_record = Scan(
            id=scan_id,
            crop_name=prediction["crop"],
            disease_name=prediction["disease_name"],
            latin_name=prediction["latin_name"],
            confidence=prediction["confidence"],
            severity=prediction["severity"],
            image_url=f"/uploads/{image.filename}",
            notes=f"Identified with {prediction['confidence']}% confidence. Recommended {len(prediction['organic_cures'])} organic and {len(prediction['chemical_cures'])} chemical controls."
        )
        db.add(scan_record)
        db.commit()
    except Exception as e:
        db.rollback()
        # Even if DB history write fails, still return diagnosis to the user
        pass

    return DiagnoseResponse(
        scan_id=scan_id,
        crop=prediction["crop"],
        disease_name=prediction["disease_name"],
        latin_name=prediction["latin_name"],
        confidence=prediction["confidence"],
        severity=prediction["severity"],
        organic_cures=[TreatmentStep(**item) for item in prediction["organic_cures"]],
        chemical_cures=[TreatmentStep(**item) for item in prediction["chemical_cures"]],
        prevention_tip=prediction["prevention_tip"],
        timestamp=now_iso
    )
