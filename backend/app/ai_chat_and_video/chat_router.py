from fastapi import APIRouter, HTTPException, status
from app.schemas.schemas import ChatRequest, ChatResponse
from app.ai_chat_and_video.chat_service import generate_chat_llm

router = APIRouter(tags=["AI Agro-Doctor Chat"])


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
