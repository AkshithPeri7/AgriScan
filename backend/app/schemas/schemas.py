from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

# Treatment details schema
class TreatmentStep(BaseModel):
    step: int
    action: str
    dosage: str
    precaution: Optional[str] = None
    description: Optional[str] = None

# Diagnose response schema
class DiagnoseResponse(BaseModel):
    scan_id: str
    crop: str
    disease_name: str
    latin_name: str
    confidence: float
    severity: str
    organic_cures: List[TreatmentStep]
    chemical_cures: List[TreatmentStep]
    prevention_tip: str
    timestamp: str

# Disease Knowledge Base response schema
class DiseaseDetailResponse(BaseModel):
    id: int
    crop: str
    disease_name: str
    latin_name: str
    severity_level: str
    symptoms: Optional[str] = None
    prevention_tip: Optional[str] = None
    organic_cures: List[TreatmentStep] = []
    chemical_cures: List[TreatmentStep] = []

# Dealer / RSK / KVK locator schema
class DealerResponse(BaseModel):
    id: int
    name: str
    dealer_type: str
    address: str
    district: str
    state: str
    phone: str
    lat: float
    lng: float
    distance_km: Optional[float] = None

class DealerListResponse(BaseModel):
    total: int
    dealers: List[DealerResponse]
    user_lat: Optional[float] = None
    user_lng: Optional[float] = None
    radius_km: Optional[float] = None

# Chat schema
class ChatMessageHistoryItem(BaseModel):
    sender: str
    text: str
    timestamp: Optional[str] = None

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="Farmer query message or transcribed voice audio")
    crop: Optional[str] = "Tomato"
    lang_code: Optional[str] = "en"
    history: Optional[List[Dict[str, Any]]] = []
    audio_base64: Optional[str] = None

class ChatResponse(BaseModel):
    reply: str
    crop: str
    language: str
    suggestions: List[str] = []
    source: str = "AgriScan Intelligent Agronomist"
    provider: Optional[str] = "AgriScan Engine"
    switch_language: Optional[str] = None

# Multimodal Video Chat schema (Gemini Live Video Mode)
class VideoChatRequest(BaseModel):
    frame_base64: str = Field(..., description="Base64 encoded video frame snapshot")
    query: Optional[str] = "What visual symptoms do you see on this plant leaf?"
    crop: Optional[str] = "Tomato"
    lang_code: Optional[str] = "en"
    lang: Optional[str] = None
    language: Optional[str] = None
    scan_target: Optional[str] = "leaf"
    history: Optional[List[Dict[str, Any]]] = []

class VideoChatResponse(BaseModel):
    spoken_response: str
    detected_pathogen: str
    latin_name: Optional[str] = None
    severity: str
    confidence: float
    bounding_box: Optional[List[float]] = None
    cure_recommendation: Optional[str] = None
    provider: str = "AgriScan Real-time Vision"
    language: Optional[str] = "en"
    lesion_percentage: Optional[float] = None

# Scan History schema
class ScanHistoryItem(BaseModel):
    id: str
    crop_name: str
    disease_name: str
    latin_name: str
    confidence: float
    severity: str
    image_url: Optional[str] = None
    notes: Optional[str] = None
    created_at: str

# Health check schema
class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    database: str
    postgis_available: bool
