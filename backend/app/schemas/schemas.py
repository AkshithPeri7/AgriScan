from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

# Treatment details schema
class TreatmentStep(BaseModel):
    step: int
    title: str = ""
    action: str
    dosage: Optional[str] = None
    precaution: Optional[str] = None
    description: Optional[str] = None  # Why it helps / rationale
    how_to_perform: Optional[str] = None
    category: str = "cultural"  # immediate | cultural | monitoring | prevention | professional
    action_type: str = "curative"  # curative | preventative | supportive

# =====================================================================
# SHARED TRUTHFUL VISION DIAGNOSIS CONTRACT (LEAF & SOIL)
# =====================================================================
class CropIdentification(BaseModel):
    name: Optional[str] = None
    alternatives: List[str] = Field(default_factory=list)
    confidence: Optional[float] = None
    observed_characteristics: List[str] = Field(default_factory=list)
    plant_part: Optional[str] = None

class DiagnosisDetail(BaseModel):
    label: Optional[str] = None
    category: str = "unknown"  # healthy | fungal | bacterial | viral | pest | nutrient | water_stress | physical | unknown
    alternatives: List[str] = Field(default_factory=list)
    severity: str = "unknown"  # healthy | low | medium | high | unknown
    severity_score: Optional[int] = None  # 0 to 4 explainable visual score
    severity_grade: Optional[str] = None  # "0/4", "1/4", "2/4", "3/4", "4/4"
    severity_label: Optional[str] = None  # "No obvious visible damage", "Moderate visible damage", etc.
    severity_evidence: Optional[str] = None  # Specific evidence justifying severity
    confidence: Optional[float] = None

class CarePlan(BaseModel):
    immediate_steps: List[str] = Field(default_factory=list)
    prevention: List[str] = Field(default_factory=list)
    steps: List[TreatmentStep] = Field(default_factory=list)  # Structured 3-5 distinct steps
    expert_review_needed: bool = False

class CropRecommendationItem(BaseModel):
    crop_name: str
    localized_name: str
    scientific_name: Optional[str] = None
    suitability_status: str = "suitable"  # suitable | conditionally_suitable | insufficient_information
    suitability_score: int = 90
    why_suits_soil: str
    why_suits_season: str
    suitable_season: str
    sowing_window: str
    growing_duration_days: Optional[str] = None
    water_requirement: str
    drainage_requirement: str
    soil_prep_advice: str
    limitations: str
    source: str

class CropRecommendationResult(BaseModel):
    location_state: Optional[str] = "Karnataka"
    location_district: Optional[str] = "Bengaluru Rural"
    planting_month: Optional[int] = None
    season_name: Optional[str] = None
    water_availability: Optional[str] = "limited"
    provisional_texture: Optional[str] = "Soil texture not yet confirmed"
    suitable_for_soil: List[CropRecommendationItem] = Field(default_factory=list)
    suitable_for_season: List[CropRecommendationItem] = Field(default_factory=list)
    best_matches: List[CropRecommendationItem] = Field(default_factory=list)
    data_sources: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)

class SoilAnalysis(BaseModel):
    visible_condition: Optional[str] = None
    surface_color: Optional[str] = None
    visible_particles: Optional[str] = None
    visible_clumps: Optional[str] = None
    surface_cracking: Optional[str] = None
    crusting_status: Optional[str] = None
    stones_and_gravel: Optional[str] = None
    apparent_moisture: Optional[str] = None
    surface_residues: Optional[str] = None
    erosion_signs: Optional[str] = None
    provisional_texture: Optional[str] = "Soil texture not yet confirmed"
    texture_verification_method: Optional[str] = "Visual observation (provisional)"
    drainage_observation: Optional[str] = None
    possible_issues: List[str] = Field(default_factory=list)
    ph: Optional[float] = None
    nitrogen: Optional[float] = None
    phosphorus: Optional[float] = None
    potassium: Optional[float] = None
    lab_test_recommended: bool = True
    chemical_disclaimer: str = "Soil pH, NPK nutrients, and EC cannot be measured from a photograph. Laboratory soil testing required."
    recommendations: Optional[CropRecommendationResult] = None

class CropRecommendationRequest(BaseModel):
    soil_texture: Optional[str] = "loamy"
    state: Optional[str] = "Karnataka"
    district: Optional[str] = "Bengaluru Rural"
    planting_month: Optional[int] = None
    water_availability: Optional[str] = "limited"  # rainfed | limited | assured
    lang: Optional[str] = "en"
    previous_crop: Optional[str] = None

class VisionDiagnosisResult(BaseModel):
    status: str = "success"  # success | uncertain | no_target | unavailable
    scan_target: str = "leaf"  # leaf | soil
    image_observations: List[str] = Field(default_factory=list)
    crop_identification: CropIdentification = Field(default_factory=CropIdentification)
    diagnosis: DiagnosisDetail = Field(default_factory=DiagnosisDetail)
    care: CarePlan = Field(default_factory=CarePlan)
    questions: List[str] = Field(default_factory=list)
    soil: Optional[SoilAnalysis] = None
    provider: str = "unavailable"
    warning: Optional[str] = None
    is_provisional: bool = True
    visual_severity_score: Optional[int] = None
    visual_severity_grade: Optional[str] = None
    visual_severity_label: Optional[str] = None
    selected_crop_hint: Optional[str] = None
    crop_identification_status: str = "unverified"  # confirmed | mismatch_visual_override | ambiguous_hint_supported | ambiguous_needs_confirmation | unidentified | non_target | unverified
    observed_crop_characteristics: List[str] = Field(default_factory=list)
    crop_mismatch: bool = False
    requires_crop_confirmation: bool = False
    crop_mismatch_explanation: Optional[str] = None
    abnormality_assessment: Optional[Dict[str, Any]] = None
    performance_metrics: Optional[Dict[str, Any]] = None

class GuestQuotaInfo(BaseModel):
    is_guest: bool = True
    scan_limit: Optional[int] = 2
    scans_used: int = 0
    scans_remaining: Optional[int] = 2
    can_scan: bool = True
    session_id: Optional[str] = None

class GuestQuotaResponse(BaseModel):
    is_guest: bool
    scan_limit: Optional[int] = 2
    scans_used: int = 0
    scans_remaining: Optional[int] = 2
    can_scan: bool = True
    session_id: Optional[str] = None

class GuestClaimRequest(BaseModel):
    confirm_consent: bool = Field(True, description="Explicit farmer consent to transfer guest diagnosis reports to their authenticated account")
    guest_session_id: Optional[str] = Field(None, description="Optional active session verification token")

class GuestClaimResponse(BaseModel):
    claimed_scans: int
    message: str

# Diagnose response schema (Unified with VisionDiagnosisResult + backwards compatibility)
class DiagnoseResponse(BaseModel):
    scan_id: str = ""
    status: str = "success"
    scan_target: str = "leaf"
    image_observations: List[str] = Field(default_factory=list)
    crop_identification: Optional[CropIdentification] = None
    diagnosis: Optional[DiagnosisDetail] = None
    care: Optional[CarePlan] = None
    questions: List[str] = Field(default_factory=list)
    soil: Optional[SoilAnalysis] = None
    provider: str = "AgriScan Vision"
    warning: Optional[str] = None
    # Crop & Disease identification
    crop: str = "Unknown"                     # Primary AI detected crop or fallback
    selected_crop: Optional[str] = None      # UI preselected crop (e.g. Tomato)
    selected_crop_hint: Optional[str] = None # Explicit alias for UI hint
    detected_crop: Optional[str] = None      # AI recognized crop (e.g. Potato)
    crop_identification_status: str = "unverified"
    observed_crop_characteristics: List[str] = Field(default_factory=list)
    crop_mismatch: bool = False
    requires_crop_confirmation: bool = False
    crop_mismatch_explanation: Optional[str] = None
    abnormality_assessment: Optional[Dict[str, Any]] = None
    is_provisional: bool = True               # Flag indicating visual assessment is provisional
    visual_severity_score: Optional[int] = None  # 0 to 4
    visual_severity_grade: Optional[str] = None  # "0/4", "1/4", "2/4", "3/4", "4/4"
    visual_severity_label: Optional[str] = None  # "No obvious visible damage", etc.
    provisional_notes: Optional[str] = None   # Explanation of provisional uncertainty
    disease_name: str = "Unknown"
    latin_name: str = "Unknown"
    confidence: Optional[float] = None
    severity: str = "Unknown"
    severity_evidence: Optional[str] = None  # Observation explaining severity
    organic_cures: List[TreatmentStep] = Field(default_factory=list)
    chemical_cures: List[TreatmentStep] = Field(default_factory=list)
    prevention_tip: str = ""
    timestamp: str = ""
    performance_metrics: Optional[Dict[str, Any]] = None
    guest_quota: Optional[GuestQuotaInfo] = None
    history_saved: Optional[bool] = None

class DiagnoseRelocalizeRequest(BaseModel):
    diagnosis: Dict[str, Any]
    lang: str = "en"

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
    image_base64: Optional[str] = None
    scan_target: Optional[str] = "leaf"
    diagnosis_context: Optional[Dict[str, Any]] = None

class ChatResponse(BaseModel):
    reply: str
    crop: str
    language: str
    suggestions: List[str] = []
    source: str = "AgriScan Intelligent Agronomist"
    provider: Optional[str] = "AgriScan Engine"
    switch_language: Optional[str] = None
    diagnosis_result: Optional[VisionDiagnosisResult] = None
    scan_target: Optional[str] = "leaf"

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
    detected_crop: Optional[str] = None
    selected_crop: Optional[str] = None
    latin_name: Optional[str] = None
    severity: str = "unknown"
    visual_severity_score: Optional[int] = None
    visual_severity_grade: Optional[str] = None
    visual_severity_label: Optional[str] = None
    severity_evidence: Optional[str] = None
    confidence: Optional[float] = None
    is_provisional: bool = True
    treatment_steps: List[TreatmentStep] = Field(default_factory=list)
    bounding_box: Optional[List[float]] = None
    cure_recommendation: Optional[str] = None
    provider: str = "AgriScan Real-time Vision"
    language: Optional[str] = "en"
    lesion_percentage: Optional[float] = None
    status: str = "success"
    scan_target: str = "leaf"
    shared_diagnosis: Optional[VisionDiagnosisResult] = None

# Scan History schema
class ScanHistoryItem(BaseModel):
    id: str
    crop_name: str
    canonical_crop: Optional[str] = None
    disease_name: str
    latin_name: str
    confidence: Optional[float] = None
    severity: str
    visual_severity_score: Optional[int] = None
    visual_severity_grade: Optional[str] = None
    visual_severity_label: Optional[str] = None
    image_url: Optional[str] = None
    notes: Optional[str] = None
    created_at: str
    diagnosis_data: Optional[Dict[str, Any]] = None
    scan_target: str = "leaf"
    source_type: str = "scan"
    summary_observation: Optional[str] = None
    status: str = "success"
    user_id: Optional[int] = None


class SaveHistoryReportRequest(BaseModel):
    assessment_id: Optional[str] = Field(None, description="Client assessment key for idempotent save")
    crop_name: str = Field("Unknown", max_length=80)
    disease_name: str = Field("Visual AI Assessment", max_length=150)
    latin_name: Optional[str] = Field("Provisional Visual Screening", max_length=150)
    severity: Optional[str] = Field("Provisional", max_length=50)
    scan_target: Optional[str] = Field("leaf", max_length=20)
    source_type: Optional[str] = Field("video_call", max_length=32)
    image_data_url: Optional[str] = None
    diagnosis_data: Dict[str, Any] = Field(default_factory=dict)
    lang: Optional[str] = "en"

# Health check schema
class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    database: str
    postgis_available: bool
