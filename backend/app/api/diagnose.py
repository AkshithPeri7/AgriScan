import uuid
from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException, status, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.schemas import (
    DiagnoseResponse,
    CropRecommendationRequest,
    CropRecommendationResult,
    DiagnoseRelocalizeRequest,
    GuestQuotaInfo
)
from app.models.models import Scan
from app.services.vision_diagnosis import analyze_vision, result_to_diagnose_response
from app.security import security_bearer, get_optional_user_id
from app.services.guest_quota_service import (
    get_or_create_guest_session_id,
    reserve_guest_scan,
    finalize_guest_scan,
    release_guest_scan,
    get_guest_quota_dict
)

router = APIRouter(tags=["Diagnosis"])

@router.post("/diagnose", response_model=DiagnoseResponse)
async def diagnose_crop_disease(
    request: Request,
    response: Response,
    image: UploadFile = File(..., description="Uploaded leaf or soil photograph"),
    crop: str = Form("Tomato", description="Selected crop name"),
    lang: str = Form("en", description="Language code for response messages"),
    scan_target: str = Form("leaf", description="Scan target: leaf or soil"),
    state: Optional[str] = Form("Karnataka", description="Farmer state location"),
    district: Optional[str] = Form("Bengaluru Rural", description="Farmer district location"),
    planting_month: Optional[int] = Form(None, description="Planned planting month (1-12)"),
    water_availability: Optional[str] = Form("limited", description="Water access: rainfed, limited, assured"),
    user_id: Optional[int] = Form(None, description="Optional authenticated farmer ID"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
    db: Session = Depends(get_db)
):
    """
    Accepts an uploaded leaf or soil image.
    Enforces a strict 2-free-scan quota on unauthenticated guests with atomic concurrency reservation.
    Runs shared vision diagnosis to assess crop pathology or soil conditions truthfully without
    fake random confidences, hardcoded diseases, or ungrounded cures.
    """
    # Derive authenticated farmer identity: verified Bearer token has highest authority
    auth_user_id = get_optional_user_id(credentials)
    effective_user_id = auth_user_id if auth_user_id is not None else user_id

    # Enforce atomic guest quota reservation before executing expensive vision inference
    is_guest = effective_user_id is None
    guest_session_id = None
    reservation_id = None

    if is_guest:
        guest_session_id, _ = get_or_create_guest_session_id(request, response)
        idempotency_key = request.headers.get("X-Idempotency-Key") or request.headers.get("X-Request-ID")
        reservation_id = reserve_guest_scan(db, session_id=guest_session_id, idempotency_key=idempotency_key)

    if not image.content_type or not image.content_type.startswith("image/"):
        if is_guest:
            release_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must be a valid image (JPEG, PNG, WEBP)."
        )

    image_bytes = await image.read()
    if len(image_bytes) == 0:
        if is_guest:
            release_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty."
        )

    try:
        vision_result = await run_in_threadpool(
            analyze_vision,
            image_bytes=image_bytes,
            crop_hint=crop,
            scan_target=scan_target,
            lang=lang,
            state=state,
            district=district,
            planting_month=planting_month,
            water_availability=water_availability
        )
    except ValueError as ve:
        if is_guest:
            release_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve)
        )
    except Exception as e:
        if is_guest:
            release_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Vision diagnosis service error: {str(e)}"
        )

    # If client cancelled/aborted while AI inference was running, release quota without charging
    if await request.is_disconnected():
        if is_guest:
            release_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
        raise HTTPException(status_code=499, detail="Scan cancelled by user.")

    scan_id = f"scn_{uuid.uuid4().hex[:8]}"
    diagnose_response = result_to_diagnose_response(vision_result, scan_id=scan_id, lang=lang)

    # Finalize or release reservation based on genuine diagnostic outcome
    if vision_result.status in ("success", "uncertain"):
        if is_guest:
            quota_dict = finalize_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
        else:
            quota_dict = get_guest_quota_dict(db, session_id="", is_authenticated=True)

        # Save to history log in database if a real target was diagnosed
        try:
            scan_record = Scan(
                id=scan_id,
                user_id=effective_user_id,
                guest_session_id=guest_session_id if is_guest else None,
                crop_name=diagnose_response.crop,
                disease_name=diagnose_response.disease_name,
                latin_name=diagnose_response.latin_name,
                confidence=diagnose_response.confidence or 0.0,
                severity=diagnose_response.severity,
                image_url=f"/uploads/{image.filename}",
                notes=diagnose_response.model_dump_json()
            )
            db.add(scan_record)
            db.commit()
        except Exception:
            db.rollback()
    else:
        # Non-plant rejection or failed assessment: do not consume guest scan
        if is_guest:
            release_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
            quota_dict = get_guest_quota_dict(db, session_id=guest_session_id, is_authenticated=False)
        else:
            quota_dict = get_guest_quota_dict(db, session_id="", is_authenticated=True)

    diagnose_response.guest_quota = GuestQuotaInfo(**quota_dict)
    return diagnose_response


@router.get("/ai-config")
def get_ai_config_status():
    """
    Returns AI provider configuration readiness and sanitized status without exposing secrets.
    """
    from app.services.llm_service import check_ai_provider_configuration
    return check_ai_provider_configuration()


@router.post("/recommend-crops", response_model=CropRecommendationResult)
def get_crop_recommendations(req: CropRecommendationRequest):
    """
    Returns soil-based and seasonal crop recommendations without re-running vision inference.
    Enables rapid UI recalculation when farmer changes planting month, location, or water availability.
    """
    from app.services.crop_recommendation_service import recommend_crops
    res = recommend_crops(
        soil_texture=req.soil_texture,
        state=req.state,
        district=req.district,
        planting_month=req.planting_month,
        water_availability=req.water_availability,
        lang=req.lang or "en",
        previous_crop=req.previous_crop
    )
    return CropRecommendationResult(**res)


@router.post("/diagnose/relocalize", response_model=DiagnoseResponse)
def relocalize_diagnosis_endpoint(req: DiagnoseRelocalizeRequest):
    """
    Instantly re-localizes an existing diagnosis result without re-running vision inference.
    Completes in < 5ms.
    """
    from app.services.treatment_localizer import localize_diagnosis_result
    raw_diag = dict(req.diagnosis)
    if "disease_name" not in raw_diag and "disease" in raw_diag:
        raw_diag["disease_name"] = raw_diag["disease"]
    localized_dict = localize_diagnosis_result(raw_diag, lang=req.lang)
    if not localized_dict.get("scan_id"):
        localized_dict["scan_id"] = raw_diag.get("scan_id") or "scan_relocalized"
    return DiagnoseResponse(**localized_dict)
