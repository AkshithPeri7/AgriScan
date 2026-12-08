"""
Shared Truthful Vision Diagnosis Service for AgriScan.
Provides a single validated Pydantic diagnosis contract for Leaf and Soil analysis,
shared across Scan, AI Chat, and AI Video Call.
"""

import io
import uuid
import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Callable, Any
from PIL import Image, ImageOps

from app.config import settings
from app.schemas.schemas import (
    CropIdentification,
    DiagnosisDetail,
    CarePlan,
    SoilAnalysis,
    VisionDiagnosisResult,
    DiagnoseResponse,
    TreatmentStep
)
from app.services.leaf_detector import detect_leaf_foliage, get_no_plant_spoken_message

logger = logging.getLogger("agriscan.vision_diagnosis")
import copy
_DIAGNOSIS_CACHE: Dict[str, VisionDiagnosisResult] = {}
_CACHE_VERSION = "v3_target_gate"

def clear_diagnosis_cache():
    """Clears the in-memory diagnosis cache."""
    _DIAGNOSIS_CACHE.clear()

MAX_IMAGE_BYTES = 15 * 1024 * 1024  # 15 MB
MAX_IMAGE_DIMENSION = 8192

def validate_and_decode_image(image_bytes: bytes) -> Image.Image:
    """
    Validates image bytes for length, decompression bomb safety, and format.
    Raises ValueError on invalid or corrupted data.
    """
    if not image_bytes or len(image_bytes) == 0:
        raise ValueError("Image bytes are empty.")

    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise ValueError(f"Image exceeds maximum allowable size of {MAX_IMAGE_BYTES // (1024*1024)}MB.")

    try:
        pil_img = Image.open(io.BytesIO(image_bytes))
        pil_img.verify()  # Verify headers
        # Reopen because verify() closes the file/stream in Pillow; normalize EXIF rotation
        pil_img = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes))).convert("RGB")
    except Exception as e:
        raise ValueError(f"Could not decode image: {e}")

    width, height = pil_img.size
    if width <= 0 or height <= 0:
        raise ValueError("Image dimensions must be positive.")
    if width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION:
        raise ValueError(f"Image dimension ({width}x{height}) exceeds safe maximum of {MAX_IMAGE_DIMENSION}px.")

    return pil_img


def build_no_target_result(
    reason: str,
    scan_target: str = "leaf",
    lang: str = "en"
) -> VisionDiagnosisResult:
    """
    Constructs a truthful response when the image does not contain plant foliage or soil.
    No disease, pathogen, or chemical treatment is invented.
    """
    friendly_msg = get_no_plant_spoken_message(reason, lang, scan_target=scan_target)
    obs = [
        f"Non-target scene detected ({reason}).",
        friendly_msg
    ]

    return VisionDiagnosisResult(
        status="no_target",
        scan_target=scan_target,
        image_observations=obs,
        crop_identification=CropIdentification(name=None, alternatives=[], confidence=None),
        diagnosis=DiagnosisDetail(
            label="No Plant or Soil Detected",
            category="unknown",
            alternatives=[],
            severity="unknown",
            severity_score=None,
            severity_grade="Not assessable",
            severity_label="No plant or leaf visible",
            confidence=None
        ),
        care=CarePlan(
            immediate_steps=[
                "Point the camera directly at the crop leaf, plant stem, or farm soil.",
                "Ensure sufficient natural lighting and hold the camera steady 15-30 cm from the subject.",
                "Avoid capturing faces, room interiors, or desk objects."
            ],
            prevention=[],
            expert_review_needed=False
        ),
        questions=["Could you retake the photo showing the crop foliage or field soil clearly?"],
        soil=None,
        provider="LeafDetector (Pre-screening CV)",
        warning=friendly_msg,
        visual_severity_score=None,
        visual_severity_grade="Not assessable",
        visual_severity_label="No plant or leaf visible"
    )


def build_unavailable_result(
    reason: str,
    crop_hint: Optional[str] = None,
    scan_target: str = "leaf"
) -> VisionDiagnosisResult:
    """
    Constructs an honest 'unavailable' result when AI models or keys are unconfigured.
    Clearly marks 'AI Diagnosis Not Configured' instead of implying a leaf was analyzed.
    """
    crop_name = (crop_hint or "Selected Crop").strip().capitalize() if crop_hint else "Selected Crop"
    return VisionDiagnosisResult(
        status="unavailable",
        scan_target=scan_target,
        image_observations=[
            f"AI Diagnosis Not Configured: {reason}",
            "No automated leaf pathology or crop disease analysis was performed."
        ],
        crop_identification=CropIdentification(
            name=crop_name,
            alternatives=[],
            confidence=None
        ),
        diagnosis=DiagnosisDetail(
            label="AI Diagnosis Not Configured",
            category="unknown",
            alternatives=[],
            severity="Not assessed",
            severity_score=None,
            severity_grade="Not assessable",
            severity_label="AI Diagnosis Not Configured",
            confidence=None
        ),
        care=CarePlan(
            immediate_steps=[
                "AI vision inference is currently not configured on this server.",
                "To configure an AI provider, set GEMINI_API_KEY or VISION_PROVIDER=local in backend/.env.",
                "For urgent crop health issues, take a physical leaf sample to your nearest Raitha Samparka Kendra (RSK) or KVK."
            ],
            prevention=[
                "Inspect neighboring plants for similar visible signs.",
                "Avoid applying unverified chemical sprays without professional confirmation."
            ],
            expert_review_needed=True
        ),
        questions=["Would you like to consult nearby agricultural extension dealers via the Remedy Dealers tab?"],
        soil=SoilAnalysis(
            visible_condition="Observation unavailable without active vision backend",
            possible_issues=[],
            ph=None,
            nitrogen=None,
            phosphorus=None,
            potassium=None,
            lab_test_recommended=True
        ) if scan_target == "soil" else None,
        provider="unavailable",
        warning="AI Diagnosis Not Configured. No plant disease or treatment was analyzed.",
        visual_severity_score=None,
        visual_severity_grade="Not assessable",
        visual_severity_label="AI Diagnosis Not Configured"
    )


def build_demo_result(
    crop_hint: str = "Tomato",
    scan_target: str = "leaf"
) -> VisionDiagnosisResult:
    """
    Returns clearly labeled simulation data ONLY when DEMO_MODE=true is explicitly enabled.
    Does NOT use fake random jitter numbers.
    """
    normalized = (crop_hint or "Tomato").strip().capitalize()
    return VisionDiagnosisResult(
        status="success",
        scan_target=scan_target,
        image_observations=[
            "DEMO MODE ACTIVE: This observation is simulated for demonstration testing only.",
            f"Simulated sample features typical of {normalized} foliage."
        ],
        crop_identification=CropIdentification(
            name=normalized,
            alternatives=[],
            confidence=None  # Explicitly None to avoid fake precision
        ),
        diagnosis=DiagnosisDetail(
            label=f"{normalized} Foliar Spot (Demo Sample)",
            category="fungal",
            alternatives=["Early Blight (Demo Alternative)"],
            severity="Medium",
            confidence=None
        ),
        care=CarePlan(
            immediate_steps=[
                "Demo Notice: Do not apply treatments based on demo mode.",
                "Ensure proper plant spacing and drip irrigation."
            ],
            prevention=["Rotate crops every 2-3 seasons."],
            expert_review_needed=False
        ),
        questions=["Is this a demo session or a field scan?"],
        soil=None,
        provider="Demo Engine (Simulated — not a real diagnosis)",
        warning="DEMO MODE: Simulated output for development only. Not a real pathology finding."
    )


def analyze_vision(
    image_bytes: bytes,
    crop_hint: Optional[str] = None,
    scan_target: str = "leaf",
    lang: str = "en",
    state: Optional[str] = "Karnataka",
    district: Optional[str] = "Bengaluru Rural",
    planting_month: Optional[int] = None,
    water_availability: Optional[str] = "limited",
    fast_video: bool = False,
    progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
) -> VisionDiagnosisResult:
    """
    Single unified vision analysis entry point for Scan, Chat, and VideoCall.
    Defensively validates input, pre-screens presence, checks AI provider availability,
    and returns a strictly validated VisionDiagnosisResult.
    """
    import hashlib
    target = (scan_target or "leaf").lower().strip()
    effective_target = "soil" if target == "soil" else "leaf"
    from app.services.crop_registry import resolve_crop_name
    crop_str = (resolve_crop_name(crop_hint) or crop_hint.strip()) if crop_hint else None

    # 1. Defensively validate and decode image bytes
    try:
        pil_img = validate_and_decode_image(image_bytes)
    except ValueError as ve:
        raise ve
    except Exception as e:
        raise ValueError(f"Corrupted or unsupported image file: {e}")

    safe_hash = hashlib.sha256(image_bytes).hexdigest()[:12]
    logger.info(
        f"[VisionDiagnosis] Input received: dims={pil_img.size}, scan_target={effective_target}, "
        f"crop_hint={crop_str}, img_hash={safe_hash}, bytes={len(image_bytes)}"
    )

    # 2. Pre-screening Computer Vision Presence Check (CV)
    plant_check = detect_leaf_foliage(pil_img, scan_target=effective_target)

    # 3. Handle non-target scenes (faces, walls, desks, pens)
    if not plant_check.get("is_plant", False) and not plant_check.get("is_soil", False):
        reason = plant_check.get("reason", "non_plant_object")
        return build_no_target_result(reason=reason, scan_target=effective_target, lang=lang)

    # 4. Check Vision Backend Provider Availability
    provider_type = getattr(settings, "VISION_PROVIDER", "gemini").lower().strip()

    # Fast-path In-Memory Diagnosis Cache to eliminate redundant Ollama/Gemini vision inferences
    cache_key = f"{_CACHE_VERSION}_{safe_hash}_{effective_target}_{crop_str or 'none'}_{provider_type}{'_fv' if fast_video else ''}_{lang or 'en'}"
    if cache_key in _DIAGNOSIS_CACHE:
        cached = copy.deepcopy(_DIAGNOSIS_CACHE[cache_key])
        if cached.status != "success" or cached.visual_severity_grade == "Not assessable" and effective_target != "soil":
            _DIAGNOSIS_CACHE.pop(cache_key, None)
        else:
            logger.info(f"[VisionDiagnosis] Cache HIT for key {cache_key} — skipping vision inference!")
            if progress_callback:
                try:
                    progress_callback({
                        "stage": "stage1",
                        "detected_crop": cached.crop_identification.name,
                        "selected_crop_hint": cached.selected_crop_hint,
                        "crop_mismatch": cached.crop_mismatch,
                        "visual_severity_score": cached.visual_severity_score,
                        "visual_severity_grade": cached.visual_severity_grade,
                        "severity": cached.diagnosis.severity,
                        "visible_symptoms": cached.image_observations[:4],
                    })
                except Exception:
                    pass
            return cached

    if provider_type == "local":
        try:
            from app.services.llm_service import analyze_image_with_local_provider
            res = analyze_image_with_local_provider(
                pil_img=pil_img,
                crop_hint=crop_str,
                scan_target=effective_target,
                lang=lang,
                fast_video=fast_video,
                progress_callback=progress_callback,
            )
            if not res.selected_crop_hint:
                res.selected_crop_hint = crop_str

            # If soil scan and recommendations need location or seasonal tailoring
            if effective_target == "soil" and res.soil:
                from app.services.crop_recommendation_service import recommend_crops
                from app.schemas.schemas import CropRecommendationResult
                provisional_texture = res.soil.provisional_texture or "loamy"
                rec_dict = recommend_crops(
                    soil_texture=provisional_texture,
                    state=state or "Karnataka",
                    district=district or "Bengaluru Rural",
                    planting_month=planting_month,
                    water_availability=water_availability or "limited",
                    lang=lang or "en"
                )
                res.soil.recommendations = CropRecommendationResult(**rec_dict)

            if res.status == "success":
                _DIAGNOSIS_CACHE[cache_key] = copy.deepcopy(res)
            return res
        except Exception as err:
            logger.warning(f"Local vision provider failed: {err}")
            return build_unavailable_result(
                reason=f"Local vision provider error: {str(err)}",
                crop_hint=crop_str,
                scan_target=effective_target
            )

    # Default: Gemini Cloud Provider
    api_key = (settings.GEMINI_API_KEY or "").strip()
    is_gemini_configured = bool(api_key and not api_key.startswith("your_"))

    if not is_gemini_configured:
        if settings.DEMO_MODE:
            return build_demo_result(crop_hint=crop_str or "Tomato", scan_target=effective_target)
        return build_unavailable_result(
            reason="Missing GEMINI_API_KEY in backend/.env configuration",
            crop_hint=crop_str,
            scan_target=effective_target
        )

    # Multimodal AI Execution with Google Gemini
    try:
        from app.services.llm_service import analyze_image_with_gemini
        res = analyze_image_with_gemini(
            pil_img=pil_img,
            crop_hint=crop_str,
            scan_target=effective_target,
            lang=lang
        )
        if not res.selected_crop_hint:
            res.selected_crop_hint = crop_str
        if res.status == "success":
            _DIAGNOSIS_CACHE[cache_key] = copy.deepcopy(res)
        return res
    except Exception as err:
        logger.warning(f"Live Gemini Vision call failed, returning honest unavailable: {err}")
        return build_unavailable_result(
            reason=f"AI Vision provider error: {str(err)}",
            crop_hint=crop_str,
            scan_target=effective_target
        )


def result_to_diagnose_response(
    result: VisionDiagnosisResult,
    scan_id: Optional[str] = None,
    lang: str = "en"
) -> DiagnoseResponse:
    """
    Serializes a VisionDiagnosisResult into a DiagnoseResponse with backwards-compatibility
    for existing frontend screens, correctly maintaining detected vs selected crop.
    """
    sid = scan_id or f"scn_{uuid.uuid4().hex[:8]}"
    now_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    detected_crop = result.crop_identification.name if result.crop_identification else None
    selected_crop = result.selected_crop_hint

    is_healthy = result.diagnosis.category == "healthy" or "healthy" in (result.diagnosis.label or "").lower()

    if result.status == "success":
        crop_name = detected_crop or (
            "Agricultural Soil" if result.scan_target == "soil" else (selected_crop or "Unidentified Plant")
        )
        base_label = result.diagnosis.label or "Foliar Anomaly"
        if not is_healthy and result.scan_target != "soil" and not base_label.lower().startswith("suspected"):
            disease_label = f"Suspected {base_label}"
        else:
            disease_label = base_label
        severity_val = result.diagnosis.severity if result.diagnosis.severity != "unknown" else "Provisional"
    elif result.status == "unavailable":
        raw_crop = selected_crop or detected_crop or "Selected Crop"
        crop_name = raw_crop if "(Not Yet Verified)" in raw_crop else f"{raw_crop} (Not Yet Verified)"
        disease_label = "AI Diagnosis Not Configured"
        severity_val = "Not assessed"
    elif result.status == "no_target":
        crop_name = "No Plant or Soil Detected"
        disease_label = "No Plant or Soil Detected"
        severity_val = "Not assessed"
    else:
        raw_crop = detected_crop or selected_crop or "Selected Crop"
        crop_name = f"{raw_crop} (Unverified)"
        disease_label = result.diagnosis.label or "Uncertain Assessment"
        severity_val = result.diagnosis.severity if result.diagnosis.severity != "unknown" else "Provisional"

    # Use structured 3-5 care steps if available
    if result.care and result.care.steps:
        organic_steps = result.care.steps
    else:
        organic_steps = [
            TreatmentStep(
                step=idx + 1,
                action=action,
                dosage=None,
                precaution="Inspect plant response and avoid midday application.",
                description="Low-risk botanical or cultural management recommendation.",
                how_to_perform="Apply carefully using clean farm equipment.",
                category="immediate" if idx == 0 else "cultural"
            )
            for idx, action in enumerate(result.care.immediate_steps if result.care else [])
        ]

    # Chemical controls: visual screening alone should NOT prescribe uncontrolled chemicals.
    # If expert review is needed for disease, provide an official RSK verification advisory step.
    chemical_steps = [
        TreatmentStep(
            step=1,
            title="RSK Agronomist Verification",
            action="Consult Certified Agronomist or RSK before chemical application",
            dosage=None,
            precaution="Do not apply chemical controls without verified in-person diagnosis and local advisory.",
            description="Regulated chemical fungicides and pesticides require confirmed in-person pathogen identification.",
            how_to_perform="Take sample leaf to nearest Raitha Samparka Kendra for official label recommendation.",
            category="professional"
        )
    ] if (
        result.care
        and result.care.expert_review_needed
        and result.status == "success"
        and not is_healthy
        and result.scan_target != "soil"
    ) else []

    prevention_summary = " ".join(result.care.prevention) if (result.care and result.care.prevention) else (
        "Maintain clean irrigation, monitor plants in morning hours, and ensure good field aeration."
    )

    observations_out = list(result.image_observations or [])
    if (
        result.status == "success"
        and result.scan_target != "soil"
        and detected_crop
        and selected_crop
        and detected_crop.lower() != selected_crop.lower()
        and detected_crop.lower() not in ("unknown plant", "unidentified plant")
    ):
        mismatch_note = f"Selected crop hint was '{selected_crop}', but visual morphology indicates '{detected_crop}'."
        if not any(detected_crop.lower() in obs.lower() and selected_crop.lower() in obs.lower() for obs in observations_out):
            observations_out.insert(0, mismatch_note)

    response = DiagnoseResponse(
        scan_id=sid,
        status=result.status,
        scan_target=result.scan_target,
        image_observations=observations_out,
        crop_identification=result.crop_identification,
        diagnosis=result.diagnosis,
        care=result.care,
        questions=result.questions,
        soil=result.soil,
        provider=result.provider,
        warning=result.warning,
        crop=crop_name,
        selected_crop=selected_crop,
        selected_crop_hint=selected_crop,
        detected_crop=detected_crop,
        crop_identification_status=result.crop_identification_status,
        observed_crop_characteristics=result.observed_crop_characteristics,
        crop_mismatch=result.crop_mismatch,
        requires_crop_confirmation=result.requires_crop_confirmation,
        crop_mismatch_explanation=result.crop_mismatch_explanation,
        abnormality_assessment=result.abnormality_assessment,
        is_provisional=result.is_provisional,
        visual_severity_score=result.visual_severity_score,
        visual_severity_grade=result.visual_severity_grade,
        visual_severity_label=result.visual_severity_label,
        provisional_notes="Visual AI assessment is provisional. In-person RSK/KVK confirmation recommended before applying chemical sprays.",
        disease_name=disease_label,
        latin_name="Visual AI Assessment",
        confidence=result.diagnosis.confidence,  # None when uncalibrated!
        severity=severity_val,
        severity_evidence=result.diagnosis.severity_evidence,
        organic_cures=organic_steps,
        chemical_cures=chemical_steps,
        prevention_tip=prevention_summary,
        timestamp=now_iso,
        performance_metrics=result.performance_metrics
    )

    if lang and lang.lower().strip() != "en":
        import time as _time_loc
        from app.services.treatment_localizer import localize_diagnosis_result
        try:
            _t_loc_start = _time_loc.perf_counter()
            localized_dict = localize_diagnosis_result(response.model_dump(), lang=lang.lower().strip())
            loc_dur_s = round(_time_loc.perf_counter() - _t_loc_start, 5)
            pm = dict(localized_dict.get("performance_metrics") or response.performance_metrics or {})
            pm["translation_duration_s"] = loc_dur_s
            localized_dict["performance_metrics"] = pm
            return DiagnoseResponse(**localized_dict)
        except Exception as e:
            logger.warning(f"Diagnosis localization failed for {lang}: {e}")

    if isinstance(response.performance_metrics, dict) and "translation_duration_s" not in response.performance_metrics:
        response.performance_metrics["translation_duration_s"] = 0.0
    return response
