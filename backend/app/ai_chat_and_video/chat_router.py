from typing import Optional
from fastapi import APIRouter, HTTPException, status, Request, Response, Depends
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.schemas import ChatRequest, ChatResponse
from app.ai_chat_and_video.chat_service import generate_chat_llm
from app.security import security_bearer, get_optional_user_id
from app.services.guest_quota_service import (
    get_or_create_guest_session_id,
    reserve_guest_scan,
    finalize_guest_scan,
    release_guest_scan
)

router = APIRouter(tags=["AI Agro-Doctor Chat"])


@router.post("/chat", response_model=ChatResponse)
def chat_with_agri_doctor(
    request: ChatRequest,
    http_request: Request,
    http_response: Response,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
    db: Session = Depends(get_db)
):
    """
    Accepts farmer text or voice-transcribed message, optional photo attachment (leaf/soil),
    active crop, language, conversation history, and diagnosis context.
    If a photo is attached for multimodal diagnosis and user is an unauthenticated guest,
    enforces the shared guest scan quota. Text-only and voice chat do NOT consume guest scans.
    """
    is_image_diagnosis = bool(request.image_base64 and len(request.image_base64.strip()) > 50)
    auth_user_id = get_optional_user_id(credentials)
    is_guest = (auth_user_id is None) and is_image_diagnosis
    guest_session_id = None
    reservation_id = None

    if is_guest:
        guest_session_id, _ = get_or_create_guest_session_id(http_request, http_response)
        idempotency_key = http_request.headers.get("X-Idempotency-Key") or http_request.headers.get("X-Request-ID")
        reservation_id = reserve_guest_scan(db, session_id=guest_session_id, idempotency_key=idempotency_key)

    try:
        response_data = generate_chat_llm(
            message=request.message,
            crop=request.crop or "Tomato",
            lang_code=request.lang_code or getattr(request, "lang", None) or "en",
            history=request.history or [],
            audio_base64=request.audio_base64,
            image_base64=request.image_base64,
            scan_target=request.scan_target or "leaf",
            diagnosis_context=request.diagnosis_context
        )

        if is_guest:
            # Check if image was rejected or unrecognized
            reply_text = response_data.get("reply", "").lower()
            if "no plant" in reply_text or "not configured" in reply_text or "could not be detected" in reply_text:
                release_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
            else:
                finalize_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)

        return ChatResponse(**response_data)
    except HTTPException:
        if is_guest:
            release_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
        raise
    except Exception as e:
        if is_guest:
            release_guest_scan(db, session_id=guest_session_id, reservation_id=reservation_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Chat generation error: {str(e)}"
        )
