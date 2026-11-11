from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.schemas import ChatRequest, ChatResponse, VideoChatRequest, VideoChatResponse
from app.services.llm_service import generate_chat_llm, analyze_video_frame_multimodal

router = APIRouter(tags=["AI Agro-Doctor & Multimodal Video Chat"])

@router.post("/chat", response_model=ChatResponse)
def chat_with_agri_doctor(request: ChatRequest):
    """
    Accepts farmer text or voice-transcribed message + active crop + language + conversation history.
    Uses Google Gemini API if GEMINI_API_KEY is configured on the server,
    otherwise uses the local high-fidelity agronomist conversational engine.
    """
    try:
        response_data = generate_chat_llm(
            message=request.message,
            crop=request.crop or "Tomato",
            lang_code=request.lang_code or getattr(request, "lang", None) or "en",
            history=request.history or []
        )
        return ChatResponse(**response_data)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Chat generation error: {str(e)}"
        )


@router.post("/video-chat", response_model=VideoChatResponse)
def video_chat_tele_diagnosis(request: VideoChatRequest):
    """
    Gemini Live AI Video Call Mode:
    Accepts real-time video frame snapshot (base64) + farmer voice query + crop + language.
    Analyzes visual plant foliage symptoms (lesions, chlorosis, curling)
    and returns real-time spoken guidance and pathogen detection details.
    """
    try:
        result = analyze_video_frame_multimodal(
            frame_base64=request.frame_base64,
            query=request.query,
            crop=request.crop or "Tomato",
            lang_code=request.lang_code or request.lang or getattr(request, "language", None) or "en",
            history=request.history or [],
            scan_target=request.scan_target or "leaf"
        )
        return VideoChatResponse(**result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Video frame analysis failed: {str(e)}"
        )
