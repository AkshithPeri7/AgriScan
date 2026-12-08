from typing import Optional
from fastapi import APIRouter, HTTPException, status, Request, Response, Depends
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.schemas import VideoChatRequest, VideoChatResponse
from app.ai_chat_and_video.video_call_service import analyze_video_frame_multimodal
from app.ai_chat_and_video.chat_service import classify_query_intent
from app.security import security_bearer, get_optional_user_id
from app.services.guest_quota_service import (
    get_or_create_guest_session_id,
    reserve_guest_scan,
    finalize_guest_scan,
    release_guest_scan
)

router = APIRouter(tags=["AI Live Video Call"])


@router.post("/video-chat", response_model=VideoChatResponse)
def video_chat_tele_diagnosis(
    request: VideoChatRequest,
    http_request: Request,
    http_response: Response,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
    db: Session = Depends(get_db)
):
    """
    Gemini Live AI Video Call Mode:
    Accepts real-time video frame snapshot (base64) + farmer voice query + crop + language + scan_target.
    Enforces shared guest scan quota when an explicit image tele-diagnosis is requested.
    Conversational greetings and camera previews do NOT consume guest scans.
    """
    user_query = (request.query or "").strip().lower()
    intent = classify_query_intent(user_query) if user_query else "conversational"
    is_diagnostic_request = (intent != "conversational") and bool(request.frame_base64 and len(request.frame_base64.strip()) > 50)

    auth_user_id = get_optional_user_id(credentials)
    is_guest = (auth_user_id is None) and is_diagnostic_request
    guest_session_id = None
    reservation_id = None

    if is_guest:
        guest_session_id, _ = get_or_create_guest_session_id(http_request, http_response)
        idempotency_key = http_request.headers.get("X-Idempotency-Key") or http_request.headers.get("X-Request-ID")
        reservation_id = reserve_guest_scan(db, session_id=guest_session_id, idempotency_key=idempotency_key)

    try:
        result = analyze_video_frame_multimodal(
            frame_base64=request.frame_base64,
            query=request.query,
            crop=request.crop or "Tomato",
            lang_code=request.lang_code or request.lang or getattr(request, "language", None) or "en",
            history=request.history or [],
            scan_target=request.scan_target or "leaf"
        )

        if is_guest:
            res_status = result.get("status")
            pathogen = result.get("detected_pathogen", "")
            vis_score = result.get("visual_severity_score")
            scan_tgt = result.get("scan_target")
            is_unclear_unassessable = (
                res_status == "uncertain"
                and scan_tgt != "soil"
                and (vis_score is None or result.get("visual_severity_grade") == "Not assessable")
            )
            is_valid_assessment = (
                (res_status == "success" or (res_status == "uncertain" and not is_unclear_unassessable))
                and pathogen not in (
                    "", "None", "No Plant or Soil Detected", "Target Unclear",
                    "AI Diagnosis Not Configured", "Invalid Image",
                    "No Frame Received", "Ready for Consultation", "Analyzing Frame..."
                )
            )
            if is_valid_assessment:
                finalize_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
            else:
                release_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)

        return VideoChatResponse(**result)
    except HTTPException:
        if is_guest:
            release_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
        raise
    except Exception as e:
        if is_guest:
            release_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Video frame analysis failed: {str(e)}"
        )

