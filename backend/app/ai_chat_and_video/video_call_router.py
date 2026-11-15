from fastapi import APIRouter, HTTPException, status
from app.schemas.schemas import VideoChatRequest, VideoChatResponse
from app.ai_chat_and_video.video_call_service import analyze_video_frame_multimodal

router = APIRouter(tags=["AI Live Video Call"])


@router.post("/video-chat", response_model=VideoChatResponse)
def video_chat_tele_diagnosis(request: VideoChatRequest):
    """
    Gemini Live AI Video Call Mode:
    Accepts real-time video frame snapshot (base64) + farmer voice query + crop + language + scan_target.
    Analyzes visual plant foliage symptoms (or agricultural soil) while rejecting faces/non-plant objects,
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

