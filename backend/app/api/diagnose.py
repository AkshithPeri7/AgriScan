import json
import queue
import threading
import uuid
from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException, status, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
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

    return _finalize_and_persist_diagnosis(
        db=db,
        vision_result=vision_result,
        image_filename=image.filename,
        lang=lang,
        effective_user_id=effective_user_id,
        is_guest=is_guest,
        guest_session_id=guest_session_id,
        reservation_id=reservation_id,
    )


def _finalize_and_persist_diagnosis(
    db: Session,
    vision_result,
    image_filename: Optional[str],
    lang: str,
    effective_user_id: Optional[int],
    is_guest: bool,
    guest_session_id: Optional[str],
    reservation_id: Optional[str],
) -> DiagnoseResponse:
    """Shared atomic quota finalization & Scan History persistence for standard and streaming diagnosis."""
    scan_id = f"scn_{uuid.uuid4().hex[:8]}"
    diagnose_response = result_to_diagnose_response(vision_result, scan_id=scan_id, lang=lang)
    history_saved = False

    is_unclear_unassessable = (
        vision_result.status == "uncertain"
        and vision_result.scan_target != "soil"
        and (vision_result.visual_severity_score is None or vision_result.visual_severity_grade == "Not assessable")
    )
    should_persist_and_charge = (
        vision_result.status == "success"
        or (vision_result.status == "uncertain" and not is_unclear_unassessable)
    )

    if should_persist_and_charge:
        if is_guest:
            quota_dict = finalize_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
        else:
            quota_dict = get_guest_quota_dict(db, session_id="", is_authenticated=True)

        try:
            import time as _time_db
            _t_db_start = _time_db.perf_counter()
            scan_record = Scan(
                id=scan_id,
                user_id=effective_user_id,
                guest_session_id=guest_session_id if is_guest else None,
                crop_name=diagnose_response.crop,
                disease_name=diagnose_response.disease_name,
                latin_name=diagnose_response.latin_name,
                confidence=diagnose_response.confidence or 0.0,
                severity=diagnose_response.severity,
                image_url=f"/uploads/{image_filename or 'scan.jpg'}",
                notes=diagnose_response.model_dump_json()
            )
            db.add(scan_record)
            if effective_user_id is not None:
                from app.models.models import User
                farmer_row = db.query(User).filter(User.id == effective_user_id).first()
                if farmer_row is not None:
                    prior_saved = db.query(Scan).filter(Scan.user_id == effective_user_id).count()
                    prior_total = int(getattr(farmer_row, "total_scans_completed", 0) or 0)
                    farmer_row.total_scans_completed = max(prior_total, prior_saved) + 1
            db.commit()
            history_saved = True
            if isinstance(diagnose_response.performance_metrics, dict):
                diagnose_response.performance_metrics["db_persistence_duration_s"] = round(
                    _time_db.perf_counter() - _t_db_start, 5
                )
        except Exception as persist_err:
            import logging
            logging.getLogger("agriscan.diagnose").error(f"Failed to persist scan {scan_id} to SQLite: {persist_err}")
            db.rollback()
            history_saved = False
            if not diagnose_response.warning:
                diagnose_response.warning = "Assessment completed, but saving this report to History failed. Please retry or save manually."
    else:
        if is_guest:
            release_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
            quota_dict = get_guest_quota_dict(db, session_id=guest_session_id, is_authenticated=False)
        else:
            quota_dict = get_guest_quota_dict(db, session_id="", is_authenticated=True)

    diagnose_response.history_saved = history_saved
    diagnose_response.guest_quota = GuestQuotaInfo(**quota_dict)
    return diagnose_response


@router.post("/diagnose/stream")
async def diagnose_crop_disease_stream(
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
    Progressive NDJSON streaming diagnosis endpoint:
    Emits {"event": "stage1", "data": {...}} as soon as hint-free crop/severity screening finishes,
    and {"event": "complete", "data": <DiagnoseResponse>} once differential reasoning & History save finish.
    """
    auth_user_id = get_optional_user_id(credentials)
    effective_user_id = auth_user_id if auth_user_id is not None else user_id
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
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file must be a valid image (JPEG, PNG, WEBP).")

    image_bytes = await image.read()
    if len(image_bytes) == 0:
        if is_guest:
            release_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded image file is empty.")

    ev_queue: queue.SimpleQueue = queue.SimpleQueue()

    def _on_stage1(payload: dict):
        ev_queue.put({"event": "stage1", "data": payload})

    def _worker():
        try:
            vision_res = analyze_vision(
                image_bytes=image_bytes,
                crop_hint=crop,
                scan_target=scan_target,
                lang=lang,
                state=state,
                district=district,
                planting_month=planting_month,
                water_availability=water_availability,
                progress_callback=_on_stage1,
            )
            ev_queue.put({"event": "_vision_done", "result": vision_res})
        except ValueError as ve:
            ev_queue.put({"event": "error", "status_code": 400, "detail": str(ve)})
        except Exception as exc:
            ev_queue.put({"event": "error", "status_code": 500, "detail": f"Vision diagnosis service error: {str(exc)}"})

    threading.Thread(target=_worker, daemon=True).start()

    async def _ndjson_generator():
        import asyncio
        loop = asyncio.get_running_loop()
        while True:
            item = await loop.run_in_executor(None, ev_queue.get)
            if await request.is_disconnected():
                if is_guest:
                    release_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
                break
            ev_type = item.get("event")
            if ev_type == "stage1":
                yield json.dumps({"event": "stage1", "data": item.get("data", {})}) + "\n"
            elif ev_type == "error":
                if is_guest:
                    release_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
                yield json.dumps({"event": "error", "detail": item.get("detail", "Diagnosis error")}) + "\n"
                break
            elif ev_type == "_vision_done":
                vision_result = item["result"]
                final_resp = _finalize_and_persist_diagnosis(
                    db=db,
                    vision_result=vision_result,
                    image_filename=image.filename,
                    lang=lang,
                    effective_user_id=effective_user_id,
                    is_guest=is_guest,
                    guest_session_id=guest_session_id,
                    reservation_id=reservation_id,
                )
                yield json.dumps({"event": "complete", "data": final_resp.model_dump(mode="json")}) + "\n"
                break

    stream_headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    return StreamingResponse(_ndjson_generator(), media_type="application/x-ndjson", headers=stream_headers)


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
