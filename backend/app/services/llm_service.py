"""
AgriScan Multimodal Vision Intelligence Engine.
Provides real visual leaf disease assessment, crop species identification,
abnormality symptom detection, and cultural care recommendations.
Supports Google Gemini Vision and permitted local multimodal vision providers.
"""

import os
import json
import re
import io
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List, Callable
from PIL import Image, ImageOps

from app.config import settings
from app.services.leaf_detector import get_target_guidance_message
from app.services.crop_registry import (
    get_condition_reference_metadata,
    get_crop_differential_reference,
    get_crop_entry,
    get_crop_morphology_group,
    get_curated_care_steps,
    resolve_crop_name,
)
from app.schemas.schemas import (
    TreatmentStep,
    CropIdentification,
    DiagnosisDetail,
    CarePlan,
    SoilAnalysis,
    VisionDiagnosisResult,
    CropRecommendationResult
)

logger = logging.getLogger("agriscan.llm_service")

MAX_LOCAL_VISION_DIM = int(getattr(settings, "OLLAMA_VISION_MAX_DIM", 512) or 512)

_ABNORMALITY_KEYWORDS = (
    "curl", "deform", "crinkl", "pucker", "blister", "distort", "hole", "chew",
    "insect", "aphid", "larva", "caterpillar", "borer", "roller", "webbing",
    "spot", "lesion", "blight", "rust", "pustule", "yellow", "chloros", "mosaic",
    "dry", "wilt", "necrot", "rot", "mold", "mildew", "tear", "damage", "burn",
    "scorch", "streaks", "frass", "tunnel", "halo", "ring", "bronzing", "cupping"
)

# Normal plant/photo traits that should not trigger Stage-2 escalation on their own
_BENIGN_OBSERVATION_PATTERNS = (
    r"\b(?:ripe|mature|golden|yellow)\s+(?:rice\s+|paddy\s+|wheat\s+|grain\s+|seed\s+)?(?:grains?|panicles?|ears?|husks?|silks?|flowers?|petals?|blossoms?)\b",
    r"\bsome\s+grains\s+are\s+(?:yellow|golden|ripe)\b",
    r"\b(?:yellow|golden)\s+(?:flowers?|petals?|anthers?|stamens?)\b",
    r"\b(?:natural|normal|mild|slight|gentle)\s+(?:leaf\s+)?(?:curvature|curve|wave|waving|folding|droop|curl|rolling|margin|venation|veins|pigmentation|tint)\b",
    r"\b(?:sunlight|shadow|shadows|glare|lighting|shading|highlight|backlit)\b",
    r"\b(?:reddish|purple|anthocyanin)\s+(?:stem|petiole|midrib|vein)\s*(?:tint|color|pigmentation)?\b",
)

_GENUINE_PATHOLOGY_KEYWORDS = (
    "spot", "lesion", "pustule", "blight", "necrot", "rot", "mold", "mildew",
    "frogeye", "mosaic", "aphid", "insect", "beetle", "whitefl", "caterpillar",
    "thrip", "mite", "larva", "worm", "borer", "tunnel",
    "frass", "roller", "webbing", "pucker", "blister", "distort", "deform",
    "chew", "hole", "scorch", "yellow halo", "chlorosis", "chlorotic", "wilt",
    "severe curl", "upward curl", "downward curl", "cupping", "blotch", "powdery",
    "discolor", "perforat", "leaf miner", "leafminer", "skeletoniz", "grayish-brown", "brown patch"
)


def _strip_benign_clauses(text: str) -> str:
    txt = str(text or "").lower().strip()
    if not txt or txt in ("none", "no abnormalities", "healthy"):
        return ""
    # Strip explicitly negated clauses ("no lesions", "without chlorosis", etc.)
    txt = re.sub(
        r"\b(?:no|without|free of|absence of|zero)\s+(?:visible\s+|obvious\s+|clear\s+)?[a-z0-9\s,/&-]{1,45}",
        " ",
        txt,
    )
    # Strip benign botanical/lighting/maturity phrases
    for pat in _BENIGN_OBSERVATION_PATTERNS:
        txt = re.sub(pat, " ", txt)
    return txt.strip()


def _flatten_observations(items: Any) -> List[str]:
    """Converts string or structured dict observations into clean human-readable strings."""
    out: List[str] = []
    if not items:
        return out
    if isinstance(items, str):
        return [items.strip()] if items.strip() else []
    for item in items:
        if isinstance(item, str) and item.strip():
            out.append(item.strip())
        elif isinstance(item, dict):
            desc = item.get("description") or item.get("summary")
            if isinstance(desc, str) and desc.strip():
                out.append(desc.strip())
            else:
                parts = [str(v).strip() for k, v in item.items() if v not in (None, False, "", []) and k != "location"]
                loc = item.get("location")
                phrase = " ".join(parts).strip()
                if loc:
                    phrase = f"{phrase} on {loc}".strip()
                if phrase:
                    out.append(phrase)
    return out


def _has_abnormality_signal(items: List[str], abnormality_types: Optional[List[str]] = None) -> bool:
    raw_items = list(items or []) + list(abnormality_types or [])
    filtered = [cleaned for entry in raw_items if (cleaned := _strip_benign_clauses(str(entry)))]
    combined = " ".join(filtered)
    if not combined.strip():
        return False
    return any(kw in combined for kw in _ABNORMALITY_KEYWORDS)


def _has_genuine_pathological_signal(items: List[str], abnormality_types: Optional[List[str]] = None) -> bool:
    raw_items = list(items or []) + list(abnormality_types or [])
    filtered = [cleaned for entry in raw_items if (cleaned := _strip_benign_clauses(str(entry)))]
    combined = " ".join(filtered)
    if not combined.strip():
        return False
    return any(kw in combined for kw in _GENUINE_PATHOLOGY_KEYWORDS)


def reconcile_crop_identification(
    raw_detected_crop: Optional[str],
    crop_alternatives: Optional[List[str]],
    crop_hint: Optional[str],
    observed_characteristics: Optional[List[str]] = None,
    plant_part: Optional[str] = None,
    multiple_plants_detected: bool = False,
) -> Dict[str, Any]:
    """
    Logically separates visual crop identification from the user's UI dropdown hint.
    Never lets the UI hint overwrite clear visual evidence; asks for farmer confirmation
    whenever visual identity is ambiguous or disagrees with the hint.
    """
    alts_clean: List[str] = []
    for alt in (crop_alternatives or []):
        if not isinstance(alt, str) or not alt.strip():
            continue
        norm_alt = resolve_crop_name(alt) or alt.strip()
        if norm_alt not in alts_clean:
            alts_clean.append(norm_alt)

    resolved_hint = resolve_crop_name(crop_hint) if crop_hint else None
    hint_label = resolved_hint or (crop_hint.strip() if isinstance(crop_hint, str) and crop_hint.strip() else None)

    raw_clean = (raw_detected_crop or "").strip()
    generic_tokens = {
        "", "unknown", "other", "unidentified", "unknown plant", "unidentified plant",
        "plant", "crop", "leaf", "none", "null", "other/unknown", "other|unknown",
    }
    raw_lower = raw_clean.lower()
    is_generic = (
        raw_lower in generic_tokens
        or "|" in raw_clean
        or "<" in raw_clean
        or ">" in raw_clean
        or "unknown" in raw_lower
        or raw_lower.startswith("other ")
        or raw_lower.startswith("unidentified")
    )
    resolved_detected = None if is_generic else resolve_crop_name(raw_clean)
    visual_crop = resolved_detected or (None if is_generic else raw_clean)

    characteristics = [c for c in (observed_characteristics or []) if isinstance(c, str) and c.strip()]

    # Case 1: Vision clearly identified a specific crop or named plant species
    if visual_crop:
        if not hint_label:
            return {
                "detected_crop": visual_crop,
                "crop_alternatives": alts_clean,
                "selected_crop_hint": None,
                "crop_identification_status": "ambiguous_needs_confirmation" if multiple_plants_detected else "confirmed",
                "observed_crop_characteristics": characteristics,
                "crop_mismatch": False,
                "requires_crop_confirmation": bool(multiple_plants_detected),
                "crop_mismatch_explanation": None,
                "reference_crop": resolved_detected or visual_crop,
                "plant_part": plant_part or "leaf",
            }

        if visual_crop.lower() == hint_label.lower():
            return {
                "detected_crop": visual_crop,
                "crop_alternatives": alts_clean,
                "selected_crop_hint": hint_label,
                "crop_identification_status": "ambiguous_needs_confirmation" if multiple_plants_detected else "confirmed",
                "observed_crop_characteristics": characteristics,
                "crop_mismatch": False,
                "requires_crop_confirmation": bool(multiple_plants_detected),
                "crop_mismatch_explanation": None,
                "reference_crop": resolved_detected or visual_crop,
                "plant_part": plant_part or "leaf",
            }

        # Disagreement between visual crop and user UI hint: trust visual morphology!
        merged_alts = list(alts_clean)
        if hint_label not in merged_alts:
            merged_alts.append(hint_label)
        vis_grp = get_crop_morphology_group(visual_crop)
        hint_grp = get_crop_morphology_group(hint_label)
        trait_snippet = f" ({'; '.join(characteristics[:2])})" if characteristics else ""
        if vis_grp and hint_grp and vis_grp == hint_grp:
            explanation = (
                f"Visual features resemble {visual_crop}{trait_snippet}, whereas the selected crop hint was '{hint_label}' "
                f"(closely related foliage morphology). Please confirm the crop identity."
            )
        else:
            explanation = (
                f"Visual plant morphology indicates {visual_crop}{trait_snippet}, which differs from your selected crop hint '{hint_label}'. "
                f"The assessment uses visual evidence for {visual_crop}; please confirm if the plant is {visual_crop}."
            )
        return {
            "detected_crop": visual_crop,
            "crop_alternatives": merged_alts,
            "selected_crop_hint": hint_label,
            "crop_identification_status": "mismatch_visual_override",
            "observed_crop_characteristics": characteristics,
            "crop_mismatch": True,
            "requires_crop_confirmation": True,
            "crop_mismatch_explanation": explanation,
            "reference_crop": resolved_detected or visual_crop,
            "plant_part": plant_part or "leaf",
        }

    # Case 2: Visual crop identification was Unknown / Other / Generic
    # Keep selected crop strictly as a hint — NEVER force an unconfirmed crop name into detected_crop!
    hint_supported_by_visual = bool(
        hint_label and any(a.lower() == hint_label.lower() for a in alts_clean)
    )
    if hint_supported_by_visual:
        return {
            "detected_crop": "Unknown Plant",
            "crop_alternatives": alts_clean,
            "selected_crop_hint": hint_label,
            "crop_identification_status": "ambiguous_hint_supported",
            "observed_crop_characteristics": characteristics,
            "crop_mismatch": False,
            "requires_crop_confirmation": True,
            "crop_mismatch_explanation": (
                f"Close-up visual features are plausible across {', '.join(alts_clean[:3])} and compatible with your hint '{hint_label}', but visual evidence alone is not conclusive. Please confirm the crop manually."
            ),
            "reference_crop": None,
            "plant_part": plant_part or "leaf",
        }

    # Visually unidentified and hint not corroborated visually — do NOT assume hint is correct!
    explanation = (
        f"Plant species could not be visually confirmed as '{hint_label}' from this close-up. "
        f"Please confirm the crop or capture a wider view showing whole leaf attachment."
        if hint_label
        else "Plant species could not be visually identified with certainty from this photograph."
    )
    return {
        "detected_crop": "Unknown Plant",
        "crop_alternatives": alts_clean,
        "selected_crop_hint": hint_label,
        "crop_identification_status": "unidentified",
        "observed_crop_characteristics": characteristics,
        "crop_mismatch": False,
        "requires_crop_confirmation": True,
        "crop_mismatch_explanation": explanation,
        "reference_crop": None,
        "plant_part": plant_part or "leaf",
    }

# Vision system instruction for strict agronomic realism
VISION_SYSTEM_INSTRUCTION = """You are AgriScan's expert agricultural vision pathologist.
Your goal is to inspect photographs of farm crops and provide truthful, calibrated visual assessments for Indian farmers.

CRITICAL ASSESSMENT RULES:
1. INDEPENDENT SPECIES RECOGNITION:
   - The user's preselected crop in the UI is only a HINT, not ground truth.
   - Identify the actual plant species from visual leaf morphology (shape, venation, leaf margin, leaflets).
   - Prioritize accurate identification across AgriScan core crops (Tomato, Potato, Maize, Rice, Cotton, Chilli, Wheat, Sugarcane) as well as Chickpea, Finger Millet, Groundnut, Mustard, Soybean, Pearl Millet, Pigeonpea, Onion, Watermelon, or other species.
   - If the image depicts Potato when Tomato was selected (or Chilli, Rice, Cotton, Maize, Wheat, Sugarcane, or a weed), report the true plant accurately.
   - If two or more distinct plant species overlap clearly in frame, identify the primary centered leaf in "crop_name", list the other species in "crop_alternatives", set "multiple_plants_detected": true, and ask the farmer to confirm the target.
   - If you cannot identify the plant species with visual certainty, report "Unknown Plant" with plausible alternatives. Never force the plant to match the hint.

2. AUTHENTIC PLANT/LEAF VERIFICATION:
   - If the photo shows a human face, room, desk, computer screen, pen, pet, or green non-plant object (e.g. green painted wall, green cloth), set "is_plant": false and describe what is visible in "visible_symptoms".
   - If the photo is too blurry, out-of-focus, or low-resolution to identify plant species or leaf symptoms, set "category": "unknown", "diagnosis_label": "Blurry or Unclear Photograph", and request a steady close-up photo in "immediate_steps".

3. HEALTHY LEAVES VS ABNORMALITIES:
   - If the leaf shows healthy green tissue, good turgor, and no visible lesions, chlorosis, curling, or pests, classify as "category": "healthy", "diagnosis_label": "Healthy Leaf (No Pathogen Detected)", and "severity": "Healthy". Do NOT invent a disease or prescribe fungicides for healthy crops.

4. REAL PATHOLOGY OBSERVATIONS:
   - When abnormalities are present, describe visible symptoms: lesions, concentric target rings, water-soaked spots, foliar chlorosis, leaf curl, mosaic patterns, fungal powdery mildew, or insect feeding scars.
   - Classify condition under: "healthy", "fungal", "bacterial", "viral", "pest", "nutrient", "water_stress", "physical", or "unknown".
   - Include plausible alternative conditions.

5. PRUDENT CARE RECOMMENDATIONS:
   - Prioritize low-risk cultural and sanitation steps (e.g. prune infected leaves, clean shears, improve furrow drainage, avoid overhead watering, check neighboring plants).
   - Do NOT invent specific chemical doses or off-label pesticide cocktails. State that chemical applications require local RSK/KVK label verification.

6. CONFIDENCE CALIBRATION:
   - Visual inspection alone is provisional. Always set "confidence": null unless you have a calibrated model confidence score. Never fabricate percentages.

7. JSON OUTPUT FORMAT:
   - You MUST output ONLY valid JSON matching this exact structure:
{
  "is_plant": true,
  "crop_name": "Crop or Plant name",
  "crop_alternatives": ["Alternative 1"],
  "visible_symptoms": ["Symptom 1", "Symptom 2"],
  "diagnosis_label": "Identified condition name",
  "category": "healthy | fungal | bacterial | viral | pest | nutrient | water_stress | physical | unknown",
  "disease_alternatives": ["Alternative condition"],
  "severity": "Healthy | Low | Medium | High | unknown",
  "confidence": null,
  "immediate_steps": ["Care step 1", "Care step 2"],
  "prevention": ["Prevention tip 1", "Prevention tip 2"],
  "questions": ["Follow-up question for farmer"],
  "expert_review_needed": true,
  "evidence_explanation": "Brief explanation of visible evidence"
}
"""


def extract_json_from_text(text: str) -> Optional[Dict[str, Any]]:
    """Defensively extracts and parses JSON from model output."""
    if not text:
        return None

    cleaned = text.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned, re.IGNORECASE)
    if match:
        cleaned = match.group(1).strip()

    try:
        return json.loads(cleaned)
    except Exception:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(cleaned[start:end+1])
            except Exception as e:
                logger.warning(f"Failed to parse bounded JSON: {e}")
    return None


def get_gemini_client():
    """
    Returns an initialized Gemini client using either google-genai or google-generativeai.
    """
    api_key = (settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY") or "").strip()
    if not api_key or api_key.startswith("your_"):
        return None, "unconfigured"

    # 1. Try modern google-genai SDK
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        return client, "google-genai"
    except ImportError:
        pass
    except Exception as e:
        logger.warning(f"Error initializing modern google-genai client: {e}")

    # 2. Try legacy google-generativeai SDK
    try:
        import google.generativeai as legacy_genai
        legacy_genai.configure(api_key=api_key)
        return legacy_genai, "google-generativeai"
    except Exception as e:
        logger.warning(f"Error initializing legacy google-generativeai client: {e}")

    return None, "error"


def verify_account_model_access(client, sdk_type: str, requested_model: str) -> str:
    """
    Verifies that the requested model exists and is accessible in the user's project/account.
    Does not assume Gemini 2.5 Flash exists for new accounts, and does not blindly fall back
    to retired models like gemini-1.5-flash or gemini-2.0-flash.
    """
    clean_requested = (requested_model or "gemini-2.5-flash").replace("models/", "").strip()

    if sdk_type == "google-generativeai" and hasattr(client, "list_models"):
        try:
            available_models = [
                m.name.replace("models/", "")
                for m in client.list_models()
                if "generateContent" in getattr(m, "supported_generation_methods", [])
            ]
            if clean_requested in available_models:
                return clean_requested

            # If requested model is not in accessible list, find an accessible multimodal candidate
            if available_models:
                for candidate in available_models:
                    # Filter for vision/flash models (excluding retired 1.5 or 2.0 unless listed)
                    if "flash" in candidate or "gemini" in candidate:
                        logger.info(f"Using accessible account model: {candidate} (requested: {clean_requested})")
                        return candidate
                return available_models[0]
            raise RuntimeError(f"No models supporting generateContent are accessible in this Google Cloud project.")
        except Exception as e:
            logger.info(f"Model list inspection skipped ({e}); using configured model '{clean_requested}'")
            return clean_requested

    return clean_requested


def check_ai_provider_configuration() -> Dict[str, Any]:
    """
    Safely inspects the configured AI vision provider readiness without exposing keys or secrets.
    Reports provider name, selected model, readiness, and sanitized error category.
    """
    provider = getattr(settings, "VISION_PROVIDER", "gemini").lower().strip()
    if provider == "local":
        url = getattr(settings, "LOCAL_VISION_URL", "http://127.0.0.1:11434/api/generate")
        model = getattr(settings, "LOCAL_VISION_MODEL", "gemma3:4b")
        tags_url = url.replace("/api/generate", "/api/tags")
        is_online = False
        model_found = False
        error_cat = None
        try:
            import urllib.request
            req = urllib.request.Request(tags_url, headers={"User-Agent": "AgriScan-HealthCheck/1.0"})
            with urllib.request.urlopen(req, timeout=3) as resp:
                if resp.status == 200:
                    is_online = True
                    tags_data = json.loads(resp.read().decode("utf-8"))
                    models = [m.get("name", "").split(":")[0] for m in tags_data.get("models", [])]
                    full_models = [m.get("name", "") for m in tags_data.get("models", [])]
                    if model in full_models or model in models or model.split(":")[0] in models:
                        model_found = True
                    else:
                        error_cat = "model_not_found"
        except Exception:
            error_cat = "server_unreachable"

        if is_online and model_found:
            return {
                "provider": "local",
                "selected_model": model,
                "is_configured": True,
                "readiness": "ready",
                "endpoint": url,
                "sanitized_error": None,
                "message": f"Local Ollama vision provider active with model '{model}' at {url}."
            }
        elif is_online and not model_found:
            return {
                "provider": "local",
                "selected_model": model,
                "is_configured": False,
                "readiness": "unconfigured",
                "endpoint": url,
                "sanitized_error": "model_not_found",
                "message": f"Ollama is online at {url}, but model '{model}' was not found. Please run 'ollama pull {model}'."
            }
        else:
            return {
                "provider": "local",
                "selected_model": model,
                "is_configured": False,
                "readiness": "unavailable",
                "endpoint": url,
                "sanitized_error": error_cat or "server_unreachable",
                "message": f"Local Ollama server is unreachable at {url}. Please ensure Ollama is running."
            }

    # Gemini Cloud Provider
    api_key = (settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY") or "").strip()
    is_key_set = bool(api_key and not api_key.startswith("your_"))
    model = settings.LLM_MODEL or "gemini-2.5-flash"

    if not is_key_set:
        return {
            "provider": "gemini",
            "selected_model": model,
            "is_configured": False,
            "readiness": "unconfigured",
            "sanitized_error": "missing_api_key",
            "message": "AI Diagnosis Not Configured: Missing GEMINI_API_KEY in backend/.env."
        }

    client, sdk = get_gemini_client()
    if not client:
        return {
            "provider": "gemini",
            "selected_model": model,
            "is_configured": False,
            "readiness": "error",
            "sanitized_error": "client_initialization_failed",
            "message": "AI Diagnosis Not Configured: Gemini client failed to initialize with provided credentials."
        }

    return {
        "provider": "gemini",
        "selected_model": model,
        "is_configured": True,
        "readiness": "ready",
        "sanitized_error": None,
        "message": f"Gemini provider configured with model '{model}' using {sdk}."
    }


def _as_bool(value: Any, default: bool = True) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("false", "0", "no", "none", "off"):
            return False
        if v in ("true", "1", "yes", "on"):
            return True
    if isinstance(value, (int, float)):
        return bool(value)
    return default


def calculate_visual_severity(
    severity_str: str,
    symptoms: List[str],
    evidence: Optional[str] = None,
    is_healthy: bool = False,
    is_assessable: bool = True,
    category: str = "unknown"
) -> tuple[Optional[int], Optional[str], Optional[str]]:
    """
    Computes an explainable 0–4 visual severity grading rubric:
    - 0/4: No obvious visible damage (Healthy foliage)
    - 1/4: Limited visible symptoms (<10% leaf area, isolated minor spots)
    - 2/4: Moderate visible damage (10–35% leaf area, multiple lesions)
    - 3/4: Extensive visible damage (35–65% leaf area, coalescing lesions)
    - 4/4: Very extensive visible damage (>65% leaf area, tissue collapse / necrosis)
    - None, "Not assessable": Blurry, unassessable, non-plant, or inconclusive photos.
    """
    if not is_assessable:
        return None, "Not assessable", "Visual damage grading not assessable from this photograph"

    if is_healthy or (severity_str or "").lower() in ("healthy", "none", "0"):
        return 0, "0/4", "No obvious visible damage"

    sev_clean = (severity_str or "").lower().strip()
    has_symptom_evidence = bool([s for s in (symptoms or []) if str(s).strip()]) or bool((evidence or "").strip())
    if category == "unknown" and not has_symptom_evidence and sev_clean not in (
        "low", "mild", "medium", "moderate", "high", "severe", "critical", "1/4", "2/4", "3/4", "4/4"
    ):
        return None, "Not assessable", "Visual damage grading not assessable from this photograph"

    combined_context = f"{sev_clean} {' '.join(symptoms or [])} {evidence or ''}".lower()

    # Grade 4/4: Very extensive visible damage (>65% leaf area, tissue collapse)
    if any(k in combined_context for k in [
        "collapse", "defoliation", "widespread necrosis", "critical",
        ">65%", "complete blight", "wilting collapse", "4/4"
    ]):
        return 4, "4/4", "Very extensive visible damage (>65% leaf area, tissue collapse)"

    # Respect explicit severity levels from vision model:
    if "high" in sev_clean or "severe" in sev_clean or "3/4" in sev_clean:
        return 3, "3/4", "Extensive visible damage (35–65% leaf area, coalescing lesions)"
    if "medium" in sev_clean or "moderate" in sev_clean or "2/4" in sev_clean:
        return 2, "2/4", "Moderate visible damage (10–35% leaf area, multiple lesions)"
    if "low" in sev_clean or "mild" in sev_clean or "1/4" in sev_clean:
        return 1, "1/4", "Limited visible symptoms (<10% leaf area, isolated spots)"

    # If severity_str is unknown/unspecified, deduce from symptom and evidence text:
    if any(k in combined_context for k in [
        "extensive", "coalescing", "heavy blight", "35-65%"
    ]):
        return 3, "3/4", "Extensive visible damage (35–65% leaf area, coalescing lesions)"

    if any(k in combined_context for k in [
        "minor", "few spots", "isolated spot", "<10%"
    ]):
        return 1, "1/4", "Limited visible symptoms (<10% leaf area, isolated spots)"

    # Grade 2/4 default for foliar abnormalities
    return 2, "2/4", "Moderate visible damage (10–35% leaf area, multiple lesions)"


def parse_vision_json_response(
    raw_response_text: str,
    scan_target: str,
    crop_hint: Optional[str],
    provider_name: str,
    lang: str = "en"
) -> VisionDiagnosisResult:
    """
    Parses and maps model JSON output defensively into the shared VisionDiagnosisResult schema.
    """
    if isinstance(raw_response_text, dict):
        parsed = raw_response_text
    else:
        parsed = extract_json_from_text(raw_response_text)
    effective_target = "soil" if (scan_target or "").lower().strip() == "soil" else "leaf"

    if not parsed:
        logger.warning(f"Model returned unparseable output: {raw_response_text[:200]}")
        return VisionDiagnosisResult(
            status="uncertain",
            scan_target=effective_target,
            image_observations=[
                "AI vision assessment completed, but symptoms require manual review.",
                raw_response_text[:250] if raw_response_text else "Visual patterns inconclusive."
            ],
            crop_identification=CropIdentification(
                name=crop_hint if crop_hint else None,
                alternatives=[],
                confidence=None
            ),
            diagnosis=DiagnosisDetail(
                label="Uncertain Visual Assessment",
                category="unknown",
                alternatives=[],
                severity="unknown",
                severity_score=None,
                severity_grade="Not assessable",
                severity_label="Visual damage grading not assessable from this photograph",
                confidence=None
            ),
            care=CarePlan(
                immediate_steps=[
                    "Please retake a well-lit, close-up photograph of the affected leaf.",
                    "Inspect the underside of leaves for microscopic pests or fungal spores."
                ],
                prevention=["Maintain clean irrigation and monitor plants daily."],
                expert_review_needed=True
            ),
            questions=["Can you capture a clearer photo showing the leaf margin and stem attachment?"],
            provider=provider_name,
            warning="Visual diagnosis uncertain. Please retake photo or consult local agronomist.",
            visual_severity_score=None,
            visual_severity_grade="Not assessable",
            visual_severity_label="Visual damage grading not assessable from this photograph"
        )

    # 1. Soil target analysis
    if effective_target == "soil" or parsed.get("is_soil", False):
        if not parsed.get("is_soil", True) and not parsed.get("is_plant", False):
            observations = parsed.get("visible_symptoms") or ["Non-soil object or non-farm scene detected."]
            return VisionDiagnosisResult(
                status="no_target",
                scan_target="soil",
                image_observations=observations,
                crop_identification=CropIdentification(name=None, alternatives=[], confidence=None),
                diagnosis=DiagnosisDetail(
                    label="No Soil Detected",
                    category="unknown",
                    alternatives=[],
                    severity="unknown",
                    severity_score=None,
                    severity_grade="Not assessable",
                    severity_label="No agricultural soil detected",
                    confidence=None
                ),
                care=CarePlan(
                    immediate_steps=[
                        "Point the camera directly at the field soil or cultivated earth.",
                        "Avoid capturing faces, room walls, or desk objects."
                    ],
                    prevention=[],
                    expert_review_needed=False
                ),
                questions=["Could you retake the photo showing the soil surface clearly?"],
                soil=None,
                provider=provider_name,
                warning=get_target_guidance_message("no_soil_surface", lang or "en", scan_target="soil"),
                visual_severity_score=None,
                visual_severity_grade="Not assessable",
                visual_severity_label="No agricultural soil detected"
            )

        visible_condition = parsed.get("evidence_explanation") or "Visual soil surface examination completed."
        soil_issues = parsed.get("visible_symptoms") or []
        immediate_steps = parsed.get("immediate_steps") or [
            "Incorporate organic compost or well-rotted farmyard manure (FYM) to improve soil structure.",
            "Send a representative core sample to your district soil testing lab for accurate NPK/pH measurement."
        ]
        prevention = parsed.get("prevention") or [
            "Avoid over-tilling wet soil to prevent subsoil compaction.",
            "Use organic mulch to conserve soil moisture and prevent surface crusting."
        ]

        soil_steps = [
            TreatmentStep(
                step=1,
                title="Organic Matter Enrichment",
                action="Incorporate well-decomposed farmyard manure (FYM) or vermicompost into topsoil.",
                dosage=None,
                precaution="Ensure compost is fully cured to avoid introducing weed seeds or pathogen spores.",
                description="Improves soil humus, enhances beneficial microbial activity, and stabilizes soil aggregates.",
                how_to_perform="Spread 4-5 tonnes/acre evenly across the top 10-15 cm before bed preparation or furrow irrigation.",
                category="organic",
                action_type="curative"
            ),
            TreatmentStep(
                step=2,
                title="Surface Mulching & Moisture Conservation",
                action="Apply 5-8 cm layer of dry crop residues, straw, or leaves across beds.",
                dosage=None,
                precaution="Keep mulch 2-3 cm away from the immediate crown/collar of young stems.",
                description="Prevents surface crusting, moderates topsoil temperature, and minimizes evaporation.",
                how_to_perform="Distribute dry residue uniformly after irrigation or weeding.",
                category="cultural",
                action_type="preventative"
            ),
            TreatmentStep(
                step=3,
                title="Soil Aeration & Compaction Relief",
                action="Gently aerate compacted inter-row paths using a hand cultivator or shallow tine.",
                dosage=None,
                precaution="Do not till or cultivate while soil is saturated or waterlogged to avoid clodding.",
                description="Restores oxygen diffusion to the rhizosphere and promotes deep root penetration.",
                how_to_perform="Work the top layer lightly when soil is at field capacity (crumbly, not sticky).",
                category="cultural",
                action_type="supportive"
            ),
            TreatmentStep(
                step=4,
                title="District Lab Soil Testing (Mandatory for Nutrients)",
                action="Collect representative 'V-cut' core samples (0-15 cm) across the field and submit to KVK / District Lab.",
                dosage=None,
                precaution="Visual inspection cannot determine exact pH or NPK. Never apply unmeasured chemical fertilizers.",
                description="Provides definitive laboratory measurement of pH, electrical conductivity (EC), and available N-P-K.",
                how_to_perform="Mix 8-10 zig-zag sample spots, air-dry in shade, pack 500g in clean bag, and submit for Soil Health Card.",
                category="professional",
                action_type="supportive"
            ),
            TreatmentStep(
                step=5,
                title="Cover Cropping & Green Manuring",
                action="Sow green manure legumes (e.g. Dhaincha or Sunn hemp) during fallow intervals.",
                dosage=None,
                precaution="Incorporate before flowering to achieve maximum biomass and nitrogen fixation.",
                description="Fixes atmospheric nitrogen naturally and prevents topsoil erosion during monsoon rains.",
                how_to_perform="Broadcast seeds before pre-monsoon showers and incorporate biomass at 45-50 days.",
                category="organic",
                action_type="preventative"
            )
        ]

        surface_color = parsed.get("surface_color") or "Brown / Dark earth tone"
        visible_particles = parsed.get("visible_particles") or "Granular crumbs and soil aggregates"
        visible_clumps = parsed.get("visible_clumps") or "Loose crumb structure"
        surface_cracking = parsed.get("surface_cracking") or "None apparent on surface"
        crusting_status = parsed.get("crusting_status") or "Loose friable topsoil"
        stones_and_gravel = parsed.get("stones_and_gravel") or "Minor scattered surface pebbles or stones"
        apparent_moisture = parsed.get("apparent_moisture") or "Apparent moderate surface moisture"
        surface_residues = parsed.get("surface_residues") or "Fallen leaf and organic debris on surface"
        erosion_signs = parsed.get("erosion_signs") or "No severe rill or sheet erosion visible"
        provisional_texture = parsed.get("provisional_texture") or parsed.get("texture") or "Loamy"
        drainage_observation = parsed.get("drainage_observation") or "Moderate surface permeability"

        # Generate evidence-based crop recommendations for this soil
        from app.services.crop_recommendation_service import recommend_crops
        rec_data = recommend_crops(
            soil_texture=provisional_texture,
            state="Karnataka",
            district="Bengaluru Rural",
            planting_month=datetime.now().month,
            water_availability="limited",
            lang=lang or "en"
        )
        recommendations_obj = CropRecommendationResult(**rec_data)

        soil_obj = SoilAnalysis(
            visible_condition=visible_condition,
            surface_color=surface_color,
            visible_particles=visible_particles,
            visible_clumps=visible_clumps,
            surface_cracking=surface_cracking,
            crusting_status=crusting_status,
            stones_and_gravel=stones_and_gravel,
            apparent_moisture=apparent_moisture,
            surface_residues=surface_residues,
            erosion_signs=erosion_signs,
            provisional_texture=provisional_texture,
            texture_verification_method="Visual observation from photograph (provisional)",
            drainage_observation=drainage_observation,
            possible_issues=soil_issues,
            ph=None,  # Strictly None — never fabricated from photographs!
            nitrogen=None,
            phosphorus=None,
            potassium=None,
            lab_test_recommended=True,
            chemical_disclaimer="Soil pH, NPK nutrients, and EC cannot be measured from a photograph. Laboratory soil testing required.",
            recommendations=recommendations_obj
        )

        return VisionDiagnosisResult(
            status="success",
            scan_target="soil",
            image_observations=soil_issues if soil_issues else [visible_condition],
            crop_identification=CropIdentification(
                name=crop_hint or "Agricultural Soil",
                alternatives=[],
                confidence=None
            ),
            diagnosis=DiagnosisDetail(
                label=parsed.get("diagnosis_label") or "Soil Surface Assessment",
                category="soil_assessment",
                alternatives=parsed.get("disease_alternatives") or [],
                severity="Visual Check",
                severity_score=None,
                severity_grade="Not assessable",
                severity_label="Soil surface check — nutrient values require lab testing",
                confidence=None
            ),
            care=CarePlan(
                immediate_steps=immediate_steps,
                prevention=prevention,
                steps=soil_steps,
                expert_review_needed=True
            ),
            questions=parsed.get("questions") or ["When was this soil last tested at an authorized agricultural lab?"],
            soil=soil_obj,
            provider=provider_name,
            warning="Visual soil surface assessment. Laboratory testing required for chemical nutrient values.",
            visual_severity_score=None,
            visual_severity_grade="Not assessable",
            visual_severity_label="Soil surface check — nutrient values require lab testing"
        )

    # 2. Non-plant rejection check for leaf scan
    if not parsed.get("is_plant", True):
        guidance_msg = get_target_guidance_message("non_plant_object", lang or "en", scan_target="leaf")
        raw_obs = _flatten_observations(parsed.get("visible_symptoms"))
        observations = [guidance_msg]
        if raw_obs:
            observations.append(raw_obs[0])
        return VisionDiagnosisResult(
            status="no_target",
            scan_target="leaf",
            image_observations=observations,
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
                    guidance_msg,
                    "Point the camera directly at a genuine crop leaf or plant foliage.",
                    "Avoid photographing desks, computer monitors, walls, or human faces."
                ],
                prevention=[],
                expert_review_needed=False
            ),
            questions=["Could you retake the photo with a genuine crop leaf centered in natural light?"],
            provider=provider_name,
            warning=guidance_msg,
            visual_severity_score=None,
            visual_severity_grade="Not assessable",
            visual_severity_label="No plant or leaf visible"
        )

    # 3. Reconcile visual plant identity vs UI crop hint without overriding image evidence
    raw_identified_crop = parsed.get("crop_name") or parsed.get("detected_crop")
    raw_alts = parsed.get("crop_alternatives") or []
    observed_chars = _flatten_observations(parsed.get("observed_crop_characteristics"))
    plant_part = parsed.get("plant_part") or ("soil" if effective_target == "soil" else "leaf")
    multiple_plants_flag = bool(parsed.get("multiple_plants_detected") or parsed.get("multiple_plants"))

    crop_recon = reconcile_crop_identification(
        raw_detected_crop=raw_identified_crop,
        crop_alternatives=raw_alts,
        crop_hint=crop_hint,
        observed_characteristics=observed_chars,
        plant_part=plant_part,
        multiple_plants_detected=multiple_plants_flag,
    )
    identified_crop = crop_recon["detected_crop"]
    crop_alternatives = crop_recon["crop_alternatives"]
    diagnosis_label = parsed.get("diagnosis_label") or "Visible abnormality detected — cause uncertain"

    cat_raw = str(parsed.get("category") or "unknown").lower().strip()
    if "fung" in cat_raw:
        category = "fungal"
    elif "bact" in cat_raw:
        category = "bacterial"
    elif "vir" in cat_raw:
        category = "viral"
    elif "pest" in cat_raw or "insect" in cat_raw:
        category = "pest"
    elif "nutr" in cat_raw:
        category = "nutrient"
    elif "water" in cat_raw or "drought" in cat_raw or "stress" in cat_raw:
        category = "water_stress"
    elif "phys" in cat_raw or "mech" in cat_raw:
        category = "physical"
    elif "health" in cat_raw or "morphology" in cat_raw:
        category = "healthy"
    elif any(k in cat_raw for k in ["disease", "infection", "foliar", "blight", "spot", "mildew", "rot", "canker", "rust", "lesion"]):
        category = "fungal"
    else:
        diag_lbl = str(parsed.get("diagnosis_label") or "").lower()
        if any(k in diag_lbl for k in ["blight", "spot", "rust", "mildew", "rot", "canker", "scab", "fung", "blast"]):
            category = "fungal"
        elif any(k in diag_lbl for k in ["bacteri", "wilt"]):
            category = "bacterial"
        elif any(k in diag_lbl for k in ["mosaic", "curl", "virus"]):
            category = "viral"
        elif any(k in diag_lbl for k in ["worm", "borer", "aphid", "mite", "thrip", "pest", "hopper", "roller"]):
            category = "pest"
        elif any(k in diag_lbl for k in ["nutrient", "deficien", "chlorosis"]):
            category = "nutrient"
        elif any(k in diag_lbl for k in ["water", "drought", "moisture"]):
            category = "water_stress"
        elif any(k in diag_lbl for k in ["physical", "hail", "wind", "tear", "mechanical"]):
            category = "physical"
        else:
            category = "unknown"

    severity_str = parsed.get("severity") or "unknown"
    disease_alternatives = parsed.get("disease_alternatives") or []
    symptoms = _flatten_observations(parsed.get("visible_symptoms") or parsed.get("visible_abnormalities"))
    questions = _flatten_observations(parsed.get("questions"))
    expert_review = bool(parsed.get("expert_review_needed", False))
    evidence = parsed.get("severity_evidence") or parsed.get("evidence_explanation")
    if evidence and evidence not in symptoms:
        symptoms.append(evidence)

    # Check for blurry, insufficient evidence, uncertain, or healthy conditions
    diag_lower = diagnosis_label.lower()
    is_blurry = any(term in diag_lower for term in ("blurry", "unclear", "blur", "out of focus"))
    is_insufficient = (
        str(parsed.get("visual_health_status") or "").lower().strip() == "insufficient_evidence"
        or "insufficient evidence" in diag_lower
    )
    has_abnormality = bool(parsed.get("abnormality_present")) or _has_genuine_pathological_signal(
        symptoms, parsed.get("abnormality_types")
    )
    if not has_abnormality and not is_insufficient:
        has_abnormality = _has_abnormality_signal(symptoms, parsed.get("abnormality_types"))
    is_healthy_claim = category == "healthy" or "healthy" in diag_lower or severity_str.lower() in ("healthy", "none")
    # If non-healthy category explicitly declared, respect it unless insufficient evidence was explicitly flagged
    if is_insufficient:
        is_healthy = False
        category = "unknown"
        if "insufficient evidence" not in diag_lower:
            diagnosis_label = "Insufficient evidence to determine visible health status"
        severity_str = "Not assessable"
        expert_review = True
    elif category in ("fungal", "bacterial", "viral", "pest", "nutrient", "water_stress", "physical"):
        is_healthy = False
    elif is_healthy_claim and has_abnormality and not any(
        ok in diag_lower for ok in ("no pathogen detected", "no obvious visible abnormalities")
    ) and not any(
        ok in " ".join(symptoms).lower() for ok in ("no lesions", "no disease", "uniform chlorophyll", "no visible")
    ):
        # False-healthy guardrail: abnormalities exist but model still wrote healthy
        is_healthy = False
        category = "pest" if any(k in " ".join(symptoms).lower() for k in ("curl", "deform", "hole", "insect", "aphid", "roller", "chew", "blister", "pucker")) else "unknown"
        diagnosis_label = "Visible abnormality detected — cause uncertain"
        severity_str = "Medium"
        expert_review = True
    else:
        is_healthy = is_healthy_claim

    if is_blurry or is_insufficient:
        diag_status = "uncertain"
        unclear_msg = get_target_guidance_message("unclear_target", lang or "en", scan_target=scan_target)
        warning_msg = (
            f"Blurry or out-of-focus target. {unclear_msg}"
            if is_blurry
            else unclear_msg
        )
        # Clear "Unknown Plant" on unclear/blurry frames unless plausible botanical crop alternatives exist
        if (
            not crop_alternatives
            and identified_crop
            and identified_crop.lower() in ("unknown plant", "unidentified plant", "unknown", "other")
        ):
            identified_crop = None
    elif is_healthy:
        diag_status = "success"
        severity_str = "Healthy"
        category = "healthy"
        if "healthy leaf" in diagnosis_label.lower() or "no obvious" in diagnosis_label.lower():
            pass
        else:
            diagnosis_label = "Healthy Foliage (No Obvious Visible Abnormalities)"
        warning_msg = "Foliage appears visually healthy — no obvious visible abnormalities in this photograph. Visual screening does not guarantee the entire plant is disease-free."
    elif category == "unknown" or "cause uncertain" in diagnosis_label.lower() or crop_recon["crop_identification_status"] in ("unidentified", "ambiguous_hint_supported"):
        combined_diag_text = f"{diagnosis_label} {' '.join(symptoms)} {evidence or ''}".lower()
        has_blight_or_rot = any(
            k in combined_diag_text for k in ("water-soaked", "water soaked", "late blight", "dark blotch", "necrot", "downy")
        )
        if (
            scan_target != "soil"
            and not has_blight_or_rot
            and (
                "powdery mildew" in combined_diag_text
                or "powdery" in combined_diag_text
                or ("white" in combined_diag_text and any(k in combined_diag_text for k in ("powder", "talcum", "flour", "coating")))
            )
            and (category == "unknown" or "uncertain" in diag_lower or "abnormal" in diag_lower)
        ):
            diagnosis_label = "Provisional Powdery Mildew (Foliar Fungal Coating)"
            category = "fungal"
            for alt in ("Surface Dust / Chemical Spray Residue", "Whitefly Wax / Mite Webbing"):
                if alt not in disease_alternatives:
                    disease_alternatives.append(alt)
            expert_review = True
        diag_status = "uncertain"
        warning_msg = "Visual evidence is provisional or overlaps across differential causes. Confirm crop identity and inspect field symptoms before any treatment."
    else:
        diag_status = "success"
        warning_msg = None

    # Assessability depends on optical image clarity & plant visibility, NOT pathogen certainty:
    # A sharp plant photo with visible spots/powdery coating receives 1/4-4/4 even when species or pathogen is provisional.
    is_assessable = (
        bool(parsed.get("is_plant", True))
        and not is_blurry
        and not is_insufficient
        and scan_target != "soil"
    )
    vis_score, vis_grade, vis_label = calculate_visual_severity(
        severity_str=severity_str,
        symptoms=symptoms,
        evidence=evidence,
        is_healthy=is_healthy,
        is_assessable=is_assessable,
        category=category
    )
    # Prevent contradictory outputs such as "Not assessable • Medium"
    if vis_score is None:
        severity_str = "Not assessable"
    elif vis_score == 0:
        severity_str = "Healthy"
    elif vis_score == 1:
        severity_str = "Low"
    elif vis_score == 2:
        severity_str = "Medium"
    else:
        severity_str = "High"

    # Parse and guarantee structured 3-5 step practical care plan
    raw_steps = parsed.get("treatment_steps") or parsed.get("immediate_steps") or []
    parsed_steps: List[TreatmentStep] = []

    for idx, s in enumerate(raw_steps):
        if isinstance(s, dict):
            step_cat = s.get("category") or ("immediate" if idx == 0 else "cultural")
            step_act_type = s.get("action_type") or ("curative" if (idx == 0 and not is_healthy) else ("supportive" if is_healthy or step_cat == "professional" else "preventative"))
            parsed_steps.append(TreatmentStep(
                step=s.get("step") or (idx + 1),
                title=s.get("title") or f"Step {idx + 1}",
                action=s.get("action") or s.get("title") or "Recommended agronomic practice",
                dosage=s.get("dosage") if s.get("dosage") and "none" not in str(s.get("dosage")).lower() and "cultural" not in str(s.get("category", "")).lower() else None,
                precaution=s.get("precaution") or "Observe crop response and handle materials with care.",
                description=s.get("description") or s.get("why_it_helps") or "Promotes crop recovery and limits disease spread.",
                how_to_perform=s.get("how_to_perform") or "Apply in early morning or late afternoon during cool hours.",
                category=step_cat,
                action_type=step_act_type
            ))
        elif isinstance(s, str) and s.strip():
            step_cat = "immediate" if idx == 0 else "cultural"
            step_act_type = "curative" if (idx == 0 and not is_healthy) else ("supportive" if is_healthy else "preventative")
            parsed_steps.append(TreatmentStep(
                step=idx + 1,
                title=f"Action {idx + 1}",
                action=s.strip(),
                dosage=None,
                precaution="Avoid overhead wetting and observe crop response.",
                description="Low-risk botanical or cultural management recommendation.",
                how_to_perform="Execute carefully using clean farm equipment.",
                category=step_cat,
                action_type=step_act_type
            ))

    # Guarantee 3 to 5 distinct agronomic steps for diseased/abnormal leaves, prioritizing curated ICAR/SAU steps
    import time as _time_mod
    _t_care_start = _time_mod.perf_counter()
    if diag_status in ("success", "uncertain") and not is_healthy and scan_target != "soil":
        if not parsed_steps:
            curated = get_curated_care_steps(identified_crop, diagnosis_label, category)
            for idx_c, c_step in enumerate(curated):
                parsed_steps.append(TreatmentStep(
                    step=idx_c + 1,
                    title=c_step.get("title") or f"Care Step {idx_c + 1}",
                    action=c_step.get("action") or "Monitor field carefully.",
                    dosage=None,
                    precaution="Follow local RSK / KVK agronomic safety precautions.",
                    description="Curated crop-specific low-risk cultural guidance.",
                    how_to_perform="Apply calmly during cool morning or late afternoon hours.",
                    category=c_step.get("category") or "cultural",
                    action_type=c_step.get("action_type") or "preventative",
                ))
        crop_entry_for_scouting = get_crop_entry(identified_crop)
        scouting_action = (
            crop_entry_for_scouting["field_inspection_step"]
            if crop_entry_for_scouting and crop_entry_for_scouting.get("field_inspection_step")
            else f"Inspect neighboring {identified_crop} plants across field rows every 24 to 48 hours."
        )
        standard_fallback_steps = [
            TreatmentStep(
                step=1,
                title="Sanitation & Leaf Pruning",
                action="Prune and safely bag severely blighted lower leaves with disinfected shears.",
                description="Removing primary pathogen inoculum prevents airborne and splash dispersal to healthy canopy.",
                precaution="Burn or bury infected trimmings away from crop fields; do not add to active compost piles.",
                how_to_perform="Cut stems 1 cm above healthy nodes; disinfect shears in 5% bleach between plants.",
                dosage=None,
                category="immediate",
                action_type="curative"
            ),
            TreatmentStep(
                step=2,
                title="Canopy Aeration & Watering Control",
                action="Switch immediately from overhead sprinkling to furrow or drip irrigation to keep leaves dry.",
                description="Pathogen spores require free moisture film on foliage for 4-6 hours to germinate and penetrate.",
                precaution="Irrigate only in the morning so the topsoil surface dries before evening drops in temperature.",
                how_to_perform="Run water strictly along furrow bases without wetting the stem base or foliage.",
                dosage=None,
                category="cultural",
                action_type="preventative"
            ),
            TreatmentStep(
                step=3,
                title="Field Scouting & Perimeter Monitoring",
                action=scouting_action,
                description="Early detection of spreading lesions, pustules, or pest clusters enables localized spot control.",
                precaution="Inspect both upper and lower leaf surfaces in calm morning daylight.",
                how_to_perform="Walk in a zigzag pattern across the field, inspecting 10 plants per quadrant.",
                dosage=None,
                category="monitoring",
                action_type="preventative"
            ),
            TreatmentStep(
                step=4,
                title="Drainage & Furrow Maintenance",
                action="Clear drainage channels and elevate planting ridges to eliminate stagnant root-zone water.",
                description="Saturated soils create humid microclimates that trigger explosive foliar epidemics.",
                precaution="Avoid working in wet fields to prevent mechanically spreading sticky pathogen spores on boots.",
                how_to_perform="Deepen furrow drains by 15 cm at field exits to ensure continuous runoff during rain.",
                dosage=None,
                category="prevention",
                action_type="preventative"
            ),
            TreatmentStep(
                step=5,
                title="Professional Extension Verification",
                action="Carry a fresh bagged leaf sample to your nearest Raitha Samparka Kendra (RSK) or KVK.",
                description="Lab or agronomist confirmation verifies whether targeted bio-fungicides or copper sprays are required.",
                precaution="Do not apply unverified chemical mixtures or cocktail pesticides without RSK written advice.",
                how_to_perform="Place symptomatic leaf in a clean paper bag and deliver to agricultural officer within 24 hours.",
                dosage=None,
                category="professional",
                action_type="supportive"
            )
        ]
        existing_actions_lower = " ".join([s.action.lower() for s in parsed_steps])
        for fb in standard_fallback_steps:
            if len(parsed_steps) >= 5:
                break
            if fb.title.lower() not in existing_actions_lower and len(parsed_steps) < 5:
                fb_copy = fb.model_copy()
                fb_copy.step = len(parsed_steps) + 1
                parsed_steps.append(fb_copy)
    elif is_healthy:
        if len(parsed_steps) < 3:
            parsed_steps = [
                TreatmentStep(
                    step=1,
                    title="Balanced Crop Nutrition",
                    action="Maintain recommended schedule of organic compost and balanced micronutrient spray.",
                    description="Strong vegetative vigor and cellular wall thickness naturally resist opportunistic spores.",
                    precaution="Avoid excessive nitrogen fertilization, which creates soft succulent tissues vulnerable to pests.",
                    how_to_perform="Apply well-decomposed farmyard manure along the furrow line during weeding.",
                    dosage=None,
                    category="cultural",
                    action_type="supportive"
                ),
                TreatmentStep(
                    step=2,
                    title="Routine Canopy Scouting",
                    action="Conduct weekly visual surveys of lower leaf canopies and new flush growth.",
                    description="Catching occasional isolated leaf spots before field-wide dissemination preserves yield.",
                    precaution="Inspect underleaf surfaces for sucking pests (aphids, whiteflies, thrips).",
                    how_to_perform="Inspect 20 random plants across each acre once a week in bright morning light.",
                    dosage=None,
                    category="monitoring",
                    action_type="preventative"
                ),
                TreatmentStep(
                    step=3,
                    title="Sanitary Irrigation Practice",
                    action="Ensure clean irrigation sources and avoid letting stagnant water collect along ridge bases.",
                    description="Healthy root zones require adequate soil oxygen and good aeration to maintain plant immunity.",
                    precaution="Do not allow runoff from infected adjacent plots to enter clean crop furrows.",
                    how_to_perform="Maintain clean furrow beds free of weed hosts and plant debris.",
                    dosage=None,
                    category="prevention",
                    action_type="preventative"
                )
            ]
    elif diag_status == "uncertain" and len(parsed_steps) < 3:
        uncertain_steps = [
            TreatmentStep(
                step=1,
                title="Capture Clear Single-Leaf Close-Up" if is_insufficient else "Inspect Both Leaf Surfaces",
                action=(
                    "Hold the camera 15–25 cm from a single representative leaf in diffused daylight and confirm crop species."
                    if is_insufficient
                    else "Check leaf undersides, petiole junctions, and neighboring plants for insects, mildew, or spreading lesions."
                ),
                description="Close-up upper and lower blade views distinguish normal venation/shading from fungal spots or sucking pests.",
                precaution="Do not spray chemical fungicides or pesticides based on an inconclusive image.",
                how_to_perform="Place one leaf against a plain surface in shade without harsh sunlight glare and retake if needed.",
                dosage=None,
                category="monitoring",
                action_type="supportive",
            ),
            TreatmentStep(
                step=2,
                title="Cultural Water & Canopy Hygiene",
                action="Water at the root zone in morning hours and prune clearly decaying basal leaves without wetting foliage.",
                description="Low-risk cultural hygiene slows secondary spread regardless of whether stress is biotic or abiotic.",
                precaution="Disinfect pruning tools after removing dead leaves and dispose of clippings away from clean furrows.",
                how_to_perform="Irrigate furrows lightly in early morning and verify soil moisture at 8–10 cm depth.",
                dosage=None,
                category="cultural",
                action_type="preventative",
            ),
            TreatmentStep(
                step=3,
                title="Professional RSK / KVK Consultation",
                action="Share a fresh specimen or close-up photos with your nearest Raitha Samparka Kendra (RSK) or KVK agronomist.",
                description="Verified local inspection avoids costly mistreatment when differential possibilities overlap.",
                precaution="Avoid unverified chemical mixtures until disease or pest identity is confirmed.",
                how_to_perform="Carry 2–3 representative leaves in a clean paper bag to the local agricultural extension center.",
                dosage=None,
                category="professional",
                action_type="supportive",
            ),
        ]
        for st in uncertain_steps:
            if len(parsed_steps) >= 4:
                break
            st.step = len(parsed_steps) + 1
            parsed_steps.append(st)

    prevention_list = parsed.get("prevention") or [
        "Avoid overhead irrigation to keep foliage dry.",
        "Maintain adequate crop spacing for good sunlight penetration and ventilation."
    ]

    symptoms_out = list(symptoms)
    questions_out = list(questions)
    if parsed.get("multiple_plants_detected") or parsed.get("multiple_plants"):
        alt_hint = f" ({identified_crop} vs {crop_alternatives[0]})" if crop_alternatives else f" ({identified_crop})"
        multi_note = f"Multiple distinct plants detected in frame{alt_hint} — isolate a single leaf and confirm target species."
        if not any("multiple" in s.lower() for s in symptoms_out):
            symptoms_out.insert(0, multi_note)
        multi_q = f"Multiple plants appear in this photo — confirm whether the primary target crop is {identified_crop}?"
        if not any("multiple" in q.lower() for q in questions_out):
            questions_out.insert(0, multi_q)

    if crop_recon["requires_crop_confirmation"] and crop_recon["crop_mismatch_explanation"]:
        confirm_q = f"Please confirm whether this crop is {identified_crop} (selected hint was '{crop_recon['selected_crop_hint']}')." if crop_recon["selected_crop_hint"] else f"Please confirm the identity of this crop ({identified_crop})."
        if confirm_q not in questions_out:
            questions_out.insert(0, confirm_q)

    ref_meta = get_condition_reference_metadata(crop_recon.get("reference_crop"))
    abnormality_assessment = {
        "differential_possibilities": disease_alternatives,
        "differential_comparison": parsed.get("differential_comparison") or parsed.get("evidence_explanation"),
        "single_image_sufficient": parsed.get("single_image_sufficient", False if not is_healthy else True),
        "additional_observations_needed": _flatten_observations(parsed.get("additional_observations_needed")),
        "plant_part_observed": crop_recon.get("plant_part") or "leaf",
        "reference_sources": ref_meta.get("reference_sources", []),
    }

    return VisionDiagnosisResult(
        status=diag_status,
        scan_target="leaf",
        image_observations=symptoms_out,
        crop_identification=CropIdentification(
            name=identified_crop,
            alternatives=crop_alternatives,
            confidence=None,  # Strictly uncalibrated/None for LLM output
            observed_characteristics=crop_recon["observed_crop_characteristics"],
            plant_part=crop_recon.get("plant_part") or "leaf",
        ),
        diagnosis=DiagnosisDetail(
            label=diagnosis_label,
            category=category,
            alternatives=disease_alternatives,
            severity="Healthy" if is_healthy else severity_str,
            severity_score=vis_score,
            severity_grade=vis_grade,
            severity_label=vis_label,
            severity_evidence=evidence or (f"Observed visual patterns: {', '.join(symptoms[:2])}" if symptoms else None),
            confidence=None
        ),
        care=CarePlan(
            immediate_steps=[s.action for s in parsed_steps] if parsed_steps else ["Monitor crop canopy."],
            prevention=prevention_list,
            steps=parsed_steps,
            expert_review_needed=expert_review if not is_healthy else False
        ),
        questions=questions_out,
        soil=None,
        provider=provider_name,
        warning=warning_msg,
        is_provisional=True,
        visual_severity_score=vis_score,
        visual_severity_grade=vis_grade,
        visual_severity_label=vis_label,
        selected_crop_hint=crop_hint,
        crop_identification_status=crop_recon["crop_identification_status"],
        observed_crop_characteristics=crop_recon["observed_crop_characteristics"],
        crop_mismatch=crop_recon["crop_mismatch"],
        requires_crop_confirmation=crop_recon["requires_crop_confirmation"],
        crop_mismatch_explanation=crop_recon["crop_mismatch_explanation"],
        abnormality_assessment=abnormality_assessment,
        performance_metrics={"care_retrieval_duration_s": round(_time_mod.perf_counter() - _t_care_start, 5)},
    )


def analyze_image_with_gemini(
    pil_img: Image.Image,
    crop_hint: Optional[str] = None,
    scan_target: str = "leaf",
    lang: str = "en"
) -> VisionDiagnosisResult:
    """
    Executes real multimodal vision diagnosis with Google Gemini.
    Passes genuine image bytes and parses structured response.
    """
    client, sdk_type = get_gemini_client()
    if not client:
        raise RuntimeError("Gemini API client is not configured or failed to initialize.")

    configured_model = settings.LLM_MODEL or "gemini-2.5-flash"
    verified_model = verify_account_model_access(client, sdk_type, configured_model)

    crop_context = f"The user has preselected '{crop_hint}' in the UI as a hint." if crop_hint else "No crop was preselected."

    user_prompt = f"""Analyze this uploaded photograph for agricultural diagnosis.
Scan Target: {scan_target}
UI Crop Hint: {crop_context}
Language for response: {lang}

Please examine the leaf structure, plant species, and visible abnormalities.
Return strictly the required JSON object.
"""

    raw_response_text = ""

    try:
        if sdk_type == "google-genai":
            response = client.models.generate_content(
                model=verified_model,
                contents=[user_prompt, pil_img],
                config={"system_instruction": VISION_SYSTEM_INSTRUCTION}
            )
            raw_response_text = response.text or ""
        else:
            model = client.GenerativeModel(
                model_name=verified_model,
                system_instruction=VISION_SYSTEM_INSTRUCTION
            )
            response = model.generate_content([user_prompt, pil_img])
            raw_response_text = response.text or ""

    except Exception as err:
        err_msg = str(err).lower()
        if "429" in err_msg or "quota" in err_msg or "rate limit" in err_msg:
            logger.warning(f"Gemini API rate limit encountered: {err}")
            raise RuntimeError("Gemini API rate limit or quota exceeded. Please retry in a few moments.")
        if "401" in err_msg or "403" in err_msg or "api_key" in err_msg:
            logger.warning(f"Gemini API authentication failed: {err}")
            raise RuntimeError("Gemini API key is invalid or unauthorized.")
        if "timeout" in err_msg or "deadline" in err_msg:
            logger.warning(f"Gemini API call timed out: {err}")
            raise RuntimeError("Gemini API request timed out. Please check network connection.")
        if "404" in err_msg or "not found" in err_msg:
            raise RuntimeError(f"Configured model '{verified_model}' is not available for this account.")
        raise err

    return parse_vision_json_response(
        raw_response_text=raw_response_text,
        scan_target=scan_target,
        crop_hint=crop_hint,
        provider_name=f"Google Gemini Vision ({verified_model})"
    )


def _post_ollama_generate(local_url: str, payload_dict: Dict[str, Any], timeout: int = 180) -> Dict[str, Any]:
    """Executes an HTTP POST against Ollama /api/generate and returns decoded JSON + timing metadata."""
    import urllib.request

    payload_bytes = json.dumps(payload_dict).encode("utf-8")
    req = urllib.request.Request(
        local_url,
        data=payload_bytes,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    total_s = round(data.get("total_duration", 0) / 1e9, 3)
    load_s = round(data.get("load_duration", 0) / 1e9, 3)
    prompt_eval_s = round(data.get("prompt_eval_duration", 0) / 1e9, 3)
    eval_s = round(data.get("eval_duration", 0) / 1e9, 3)
    prompt_tok = int(data.get("prompt_eval_count", 0) or 0)
    eval_tok = int(data.get("eval_count", 0) or 0)
    raw_text = data.get("response") or data.get("message", {}).get("content", "")
    return {
        "raw_text": raw_text,
        "total_duration_s": total_s,
        "load_duration_s": load_s,
        "prompt_eval_duration_s": prompt_eval_s,
        "eval_duration_s": eval_s,
        "prompt_eval_count": prompt_tok,
        "eval_count": eval_tok,
    }


def _attach_local_perf_metrics(
    result: VisionDiagnosisResult,
    prep_duration_s: float,
    image_bytes_sent: int,
    image_dims_sent: str,
    s1_out: Dict[str, Any],
    s2_out: Optional[Dict[str, Any]] = None,
    stages_executed: int = 1,
    model_name: str = "gemma3:4b",
    fast_video: bool = False,
    fast_path_used: bool = False,
    fast_path_reason: Optional[str] = None,
) -> VisionDiagnosisResult:
    """Attach unified Ollama vision timing & token telemetry while preserving care lookup timings."""
    existing = dict(result.performance_metrics or {})
    s2 = s2_out or {}
    s1_tot = float(s1_out.get("total_duration_s", 0.0) or 0.0)
    s2_tot = float(s2.get("total_duration_s", 0.0) or 0.0)
    eval_s = round(float(s1_out.get("eval_duration_s", 0.0) or 0.0) + float(s2.get("eval_duration_s", 0.0) or 0.0), 3)
    eval_tok = int(s1_out.get("eval_count", 0) or 0) + int(s2.get("eval_count", 0) or 0)
    prompt_tok = int(s1_out.get("prompt_eval_count", 0) or 0) + int(s2.get("prompt_eval_count", 0) or 0)
    metrics: Dict[str, Any] = {
        **existing,
        "prep_duration_s": prep_duration_s,
        "image_bytes_sent": image_bytes_sent,
        "image_dims_sent": image_dims_sent,
        "stage1_duration_s": s1_tot,
        "stage2_duration_s": s2_tot,
        "total_duration_s": round(s1_tot + s2_tot, 3),
        "load_duration_s": round(float(s1_out.get("load_duration_s", 0.0) or 0.0) + float(s2.get("load_duration_s", 0.0) or 0.0), 3),
        "prompt_eval_duration_s": round(
            float(s1_out.get("prompt_eval_duration_s", 0.0) or 0.0) + float(s2.get("prompt_eval_duration_s", 0.0) or 0.0), 3
        ),
        "eval_duration_s": eval_s,
        "prompt_eval_count": prompt_tok,
        "eval_count": eval_tok,
        "eval_tokens_per_sec": round(eval_tok / eval_s, 2) if eval_s > 0 else 0.0,
        "stages_executed": stages_executed,
        "fast_path_used": fast_path_used,
        "provider": "ollama",
        "model": model_name,
    }
    if fast_video:
        metrics["fast_video"] = True
    if fast_path_reason:
        metrics["fast_path_reason"] = fast_path_reason
    result.performance_metrics = metrics
    return result


def _should_run_stage2(
    crop_recon: Dict[str, Any],
    visible_abns: List[str],
    abn_types: List[str],
    severity_s1: str,
    fast_diff: Optional[Dict[str, Any]],
) -> tuple[bool, str]:
    """
    Decide whether Stage-2 differential reasoning is needed for Normal Crop Scan.
    Uses single-pass curated care ONLY when the crop matches our curated registry
    without mismatch, symptoms are clear/unconflicting, and registry guidance matches.
    """
    ref_crop = crop_recon.get("reference_crop")
    ident_status = crop_recon.get("crop_identification_status")
    if not ref_crop:
        return True, "unidentified_crop"
    if crop_recon.get("crop_mismatch"):
        return True, "crop_mismatch"
    if ident_status in ("unidentified", "ambiguous_hint_supported"):
        return True, f"crop_status_{ident_status}"

    clean_types = [t.lower().strip() for t in (abn_types or []) if t and t.lower().strip() != "none"]
    if not visible_abns and not clean_types:
        return True, "missing_symptom_signal"
    if "uncertain" in (severity_s1 or "").lower() and not clean_types:
        return True, "uncertain_severity_no_type"
    if len(clean_types) > 2:
        return True, "multiple_conflicting_abnormality_types"
    if len(clean_types) == 2:
        allowed_pairs = (
            {"spot", "blight"}, {"curl", "pest"}, {"yellowing", "spot"},
            {"yellowing", "powdery"}, {"rust_scattered", "yellowing"}, {"rust_striped", "yellowing"},
        )
        if set(clean_types) not in allowed_pairs:
            return True, "mixed_abnormality_signals"

    if not fast_diff or "cause uncertain" in str(fast_diff.get("diagnosis_label") or "").lower():
        return True, "uncertain_differential"

    curated = get_curated_care_steps(
        ref_crop,
        fast_diff.get("diagnosis_label") or "",
        fast_diff.get("category") or "unknown",
    )
    if not curated:
        return True, "no_curated_registry_care"

    return False, "confirmed_crop_unambiguous_symptom"


def _resolve_fast_differential(
    crop_recon: Dict[str, Any],
    visible_abns: List[str],
    abn_types: List[str],
    severity_s1: str,
) -> Dict[str, Any]:
    """Deterministic Stage-2 synthesizer for real-time Video Call or Conditional Fast Path."""
    text = f"{' '.join(visible_abns)} {' '.join(abn_types)}".lower()
    crop_name = crop_recon.get("reference_crop") or crop_recon.get("detected_crop") or "Crop"
    sev_l = (severity_s1 or "").lower()
    if "high" in sev_l or "severe" in sev_l:
        sev_norm = "High"
    elif "low" in sev_l or "mild" in sev_l:
        sev_norm = "Low"
    elif "medium" in sev_l or "moderate" in sev_l:
        sev_norm = "Medium"
    else:
        abn_l = " ".join(abn_types or []).lower()
        sev_norm = "Medium" if any(k in abn_l for k in ("blight", "rot", "wilt", "powdery", "rust")) else "Low"

    if "powdery" in text or "mildew" in text or ("white" in text and any(k in text for k in ("powder", "coating", "patch", "flour"))):
        return {
            "diagnosis_label": f"Provisional {crop_name} Powdery Mildew" if crop_name != "Unknown Plant" else "Provisional Powdery Mildew",
            "category": "fungal",
            "disease_alternatives": ["Surface Dust / Spray Residue", "Downy Mildew"],
            "severity": sev_norm,
            "differential_comparison": "White superficial powdery patches match powdery mildew more closely than necrotic blight lesions.",
            "additional_observations_needed": ["Rub gently to confirm fungal mycelium vs loose dust; inspect leaf undersides."],
            "single_image_sufficient": False,
        }
    if any(k in text for k in ("water-soaked", "late blight", "dark blotch")):
        return {
            "diagnosis_label": f"Provisional {crop_name} Late Blight" if crop_name != "Unknown Plant" else "Provisional Blight",
            "category": "fungal",
            "disease_alternatives": ["Early Blight", "Bacterial Spot"],
            "severity": sev_norm,
            "differential_comparison": "Dark expanding water-soaked blotches suggest aggressive oomycete blight.",
            "additional_observations_needed": ["Check leaf undersides in morning dew for whitish margin."],
            "single_image_sufficient": False,
        }
    if any(k in text for k in ("rust", "pustule")):
        is_stripe = "stripe" in text or "linear" in text
        return {
            "diagnosis_label": (
                f"Provisional {crop_name} Stripe (Yellow) Rust" if (is_stripe and crop_name != "Unknown Plant")
                else (f"Provisional {crop_name} Leaf Rust" if crop_name != "Unknown Plant" else "Provisional Rust Pustule Infection")
            ),
            "category": "fungal",
            "disease_alternatives": ["Leaf Spot", "Mineral Scorch"],
            "severity": sev_norm,
            "differential_comparison": "Raised orange/yellow pustules along leaf tissue distinguish foliar rust from flat spots.",
            "additional_observations_needed": ["Inspect stripe vs scattered pattern along leaf veins."],
            "single_image_sufficient": False,
        }
    if any(k in text for k in ("beetle", "caterpillar", "borer", "chew", "hole", "tunnel", "leafminer", "leaf miner")):
        return {
            "diagnosis_label": f"Provisional {crop_name} Chewing Pest / Insect Activity" if crop_name != "Unknown Plant" else "Provisional Chewing Pest / Insect Activity",
            "category": "pest",
            "disease_alternatives": ["Beneficial Field Insect (Monitor Damage)", "Mechanical Tear"],
            "severity": sev_norm,
            "differential_comparison": "Visible insect presence or feeding notches point toward localized pest scouting.",
            "additional_observations_needed": ["Check whether feeding holes match active chewing damage and count affected plants per row."],
            "single_image_sufficient": False,
        }
    if any(k in text for k in ("curl", "pucker", "aphid", "whitefl", "insect", "thrip", "mite")):
        has_curl = any(k in text for k in ("curl", "pucker"))
        return {
            "diagnosis_label": (
                f"Provisional {crop_name} Leaf Curl Complex" if (has_curl and crop_name != "Unknown Plant")
                else "Sucking Pest / Insect Infestation"
            ),
            "category": "pest",
            "disease_alternatives": ["Viral Leaf Curl", "Mite / Herbicide Drift"],
            "severity": sev_norm,
            "differential_comparison": "Foliar curling or insect feeding points toward sucking-pest pressure.",
            "additional_observations_needed": ["Check shoot tips and undersides for insects or mites."],
            "single_image_sufficient": False,
        }
    if crop_name == "Rice" and any(k in text for k in ("blast", "diamond", "spindle", "grey-green", "gray-green")):
        return {
            "diagnosis_label": "Provisional Rice Blast (Pyricularia oryzae)",
            "category": "fungal",
            "disease_alternatives": ["Brown Spot", "Sheath Blight"],
            "severity": sev_norm,
            "differential_comparison": "Spindle/diamond-shaped lesions with greyish centers distinguish rice blast from uniform oval brown spots.",
            "additional_observations_needed": ["Inspect panicle neck and collar nodes for dark rotting lesions."],
            "single_image_sufficient": False,
        }
    if any(k in text for k in ("concentric", "target")):
        return {
            "diagnosis_label": f"Provisional {crop_name} Early Blight" if crop_name != "Unknown Plant" else "Provisional Early Blight",
            "category": "fungal",
            "disease_alternatives": ["Septoria Leaf Spot", "Target Spot"],
            "severity": sev_norm,
            "differential_comparison": "Dark spots with concentric rings on lower leaves match Early Blight.",
            "additional_observations_needed": ["Check older lower leaves and leaf undersides for diffuse yellow halos."],
            "single_image_sufficient": False,
        }
    if any(k in text for k in ("spot", "lesion", "blight", "necrot")):
        cereal_alts = ["Foliar Leaf Rust", "Fungal / Bacterial Leaf Spot"]
        solanaceous_alts = ["Early Blight", "Bacterial Leaf Spot"]
        return {
            "diagnosis_label": f"Provisional {crop_name} Leaf Spot / Blight" if crop_name != "Unknown Plant" else "Provisional Foliar Leaf Spot",
            "category": "fungal",
            "disease_alternatives": cereal_alts if crop_name in ("Wheat", "Rice", "Maize", "Sugarcane") else solanaceous_alts,
            "severity": sev_norm,
            "differential_comparison": "Discrete foliar lesions suggest fungal or bacterial foliar infection.",
            "additional_observations_needed": ["Inspect lesion shape, margins, and older vs younger leaf spread."],
            "single_image_sufficient": False,
        }
    return {
        "diagnosis_label": "Visible abnormality detected — cause uncertain",
        "category": "unknown",
        "disease_alternatives": ["Abiotic Stress", "Early Foliar Infection"],
        "severity": sev_norm,
        "differential_comparison": "Visible foliar abnormalities present; single frame cannot distinguish biotic vs abiotic cause.",
        "additional_observations_needed": ["Capture close-up leaf front and back in diffused daylight."],
        "single_image_sufficient": False,
    }


def analyze_image_with_local_provider(
    pil_img: Image.Image,
    crop_hint: Optional[str] = None,
    scan_target: str = "leaf",
    lang: str = "en",
    fast_video: bool = False,
    progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
) -> VisionDiagnosisResult:
    """
    Two-stage multimodal vision diagnosis using local Ollama model (default: gemma3:4b):
    - Stage 0: Fast EXIF-safe decode/resize (default 512px JPEG q85) & timing.
    - Stage 1 (Hint-FREE Vision): Inspects ONLY the photograph without anchoring to the UI dropdown hint.
    - Stage 1.5 (Deterministic Crop Comparator + Optional Stream Progress Event).
    - Stage 2 (Text-Only Differential Reasoner, skipped via Conditional Fast Path when curated crop+symptom match unambiguously or on healthy/non-plant/insufficient/fast_video).
    """
    import base64
    import time

    t_prep_start = time.perf_counter()
    img_to_send = ImageOps.exif_transpose(pil_img).convert("RGB")
    max_dim = int(getattr(settings, "OLLAMA_VISION_MAX_DIM", MAX_LOCAL_VISION_DIM) or MAX_LOCAL_VISION_DIM)
    if img_to_send.width > max_dim or img_to_send.height > max_dim:
        img_to_send.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

    buf = io.BytesIO()
    img_to_send.save(buf, format="JPEG", quality=85, optimize=True)
    img_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    img_bytes_sent = len(buf.getvalue())
    img_dims_sent = f"{img_to_send.width}x{img_to_send.height}"
    prep_duration_s = round(time.perf_counter() - t_prep_start, 4)

    model_name = getattr(settings, "LOCAL_VISION_MODEL", "gemma3:4b")
    local_url = getattr(settings, "LOCAL_VISION_URL", "http://127.0.0.1:11434/api/generate")
    keep_alive = getattr(settings, "OLLAMA_KEEP_ALIVE", "30m")
    effective_target = "soil" if (scan_target or "").lower().strip() == "soil" else "leaf"
    provider_label = f"Local Ollama Vision ({model_name})"

    if effective_target == "soil":
        prompt = f"""Inspect ONLY what is clearly visible in this photo ({crop_hint or 'Farm field'} soil mode).
Set "is_soil": false if the photo shows a wooden desk, table, floor, tiles, carpet, laptop/keyboard, computer monitor/screen, cloth, wall, human skin, animal, blurry dark indoor room, or anything other than genuine agricultural field soil. Keep every value short (under 8 words) in valid JSON:
{{
  "is_plant": false,
  "is_soil": true,
  "surface_color": "<color>",
  "apparent_moisture": "<dry|moist|wet>",
  "provisional_texture": "<Loamy|Sandy|Clayey|Silty|Sandy loam|Clay loam>",
  "drainage_observation": "<short drainage note>",
  "visible_symptoms": ["<short surface texture note>", "NPK/pH require Soil Health Card lab test"]
}}"""
        try:
            s_out = _post_ollama_generate(
                local_url,
                {
                    "model": model_name,
                    "prompt": prompt,
                    "images": [img_b64],
                    "stream": False,
                    "format": "json",
                    "options": {"num_predict": 260, "temperature": 0.1, "num_ctx": 2048},
                    "keep_alive": keep_alive,
                },
                timeout=180,
            )
            s_soil_json = extract_json_from_text(s_out["raw_text"]) or {}
            soil_text_blob = " ".join(
                [str(s_soil_json.get("surface_color") or ""), str(s_soil_json.get("provisional_texture") or ""), str(s_soil_json.get("drainage_observation") or "")]
                + _flatten_observations(s_soil_json.get("visible_symptoms"))
            ).lower()
            if s_soil_json.get("is_soil", True) and re.search(
                r"\b(desk|wooden table|wood grain|floor|tile|tiles|carpet|laptop|keyboard|computer|monitor|screen|terminal|wall|furniture|chair|cloth|fabric|human|face|hand|plastic)\b",
                soil_text_blob,
            ):
                s_soil_json["is_soil"] = False
                raw_to_parse = s_soil_json
            else:
                raw_to_parse = s_out["raw_text"]
            result = parse_vision_json_response(
                raw_response_text=raw_to_parse,
                scan_target="soil",
                crop_hint=crop_hint,
                provider_name=provider_label,
                lang=lang,
            )
            return _attach_local_perf_metrics(
                result=result,
                prep_duration_s=prep_duration_s,
                image_bytes_sent=img_bytes_sent,
                image_dims_sent=img_dims_sent,
                s1_out=s_out,
                stages_executed=1,
                model_name=model_name,
            )
        except Exception as e:
            logger.warning(f"Local vision provider request failed: {e}")
            raise RuntimeError(f"Local vision provider unreachable at {local_url}: {str(e)}")

    # ── STAGE 1: Balanced Hint-FREE Visual Crop Identification & 3-State Health Assessment ──
    stage1_prompt = """Examine ONLY what is clearly visible in this photo. Never guess from external text.
1. Non-plant rejection FIRST: Set "is_plant_or_part": false and "plant_part": "non_plant" UNLESS a real botanical crop leaf, plant stem, stalk, flower, or crop canopy is genuinely visible. REJECT (set is_plant_or_part=false): computer monitor/screen (even showing code, terminal, green text, or app UI), smartphone/tablet screen, laptop, keyboard, mouse, wooden desk/table, chair, wall, door, book, cloth, empty room, animal/cat/dog, human face/person without a plant, or artificial plastic foliage. Exception: a real botanical leaf or stalk held in a farmer's hand or a crisp close-up plant photograph IS a plant.
2. visual_health_status:
   - "abnormalities_detected": ANY dark/brown water-soaked blotch or discoloration, leaf spots, yellow halos, white/grey powdery mildew mold, rust pustules, tan/white leaf-miner trails or holes, severe curling, mosaic, rot, or beetles, caterpillars, aphids, or whiteflies resting anywhere on foliage (even on intact green leaves).
   - "no_obvious_abnormalities": leaves uniformly green and clean without blotches, discoloration, powdery patches, spots, holes, or pests. Natural leaf curve, veins, purple stem tint, cast shadows, normal yellow flowers, or ripe golden grains -> keep "visible_abnormalities": [].
   - "insufficient_evidence": too dark, severe motion blur, heavy glare, or distant landscape hiding leaf surface detail.
3. detected_crop: ONE crop name (Tomato, Potato, Maize, Rice, Wheat, Cotton, Chilli, Sugarcane, Groundnut, Soybean, Chickpea, Mustard, Onion, Watermelon, or Unknown; only output Unknown if a real plant leaf/stem is genuinely visible).
Return strict compact JSON (max 2 crop_alternatives):
{
  "is_plant_or_part": true,
  "multiple_plants": false,
  "plant_part": "leaf",
  "detected_crop": "<one crop name or Unknown>",
  "crop_alternatives": ["<up to 2 alternatives>"],
  "observed_crop_characteristics": ["<1-2 visual traits>"],
  "visual_health_status": "<abnormalities_detected|no_obvious_abnormalities|insufficient_evidence>",
  "abnormality_present": true,
  "visible_abnormalities": ["<empty [] only if healthy/unclear; concise symptom phrases>"],
  "abnormality_types": ["<spot|powdery|rust_scattered|rust_striped|blight|curl|pest|yellowing|wilt|rot|none>"],
  "severity_extent": "<low|medium|high|healthy|uncertain>"
}"""

    try:
        s1_out = _post_ollama_generate(
            local_url,
            {
                "model": model_name,
                "prompt": stage1_prompt,
                "images": [img_b64],
                "stream": False,
                "format": "json",
                "options": {"num_predict": 180, "temperature": 0.1, "num_ctx": 2048},
                "keep_alive": keep_alive,
            },
            timeout=180,
        )
    except Exception as e:
        logger.warning(f"Local vision provider request failed: {e}")
        raise RuntimeError(f"Local vision provider unreachable at {local_url}: {str(e)}")

    s1_json = extract_json_from_text(s1_out["raw_text"]) or {}
    # Support legacy test-mock payload shape if a test mocks urlopen with single-pass schema
    if "is_plant_or_part" not in s1_json and "is_plant" in s1_json and "diagnosis_label" in s1_json:
        legacy_res = parse_vision_json_response(
            raw_response_text=s1_json,
            scan_target=effective_target,
            crop_hint=crop_hint,
            provider_name=provider_label,
            lang=lang,
        )
        return _attach_local_perf_metrics(
            result=legacy_res,
            prep_duration_s=prep_duration_s,
            image_bytes_sent=img_bytes_sent,
            image_dims_sent=img_dims_sent,
            s1_out=s1_out,
            stages_executed=1,
            model_name=model_name,
            fast_path_used=True,
            fast_path_reason="legacy_single_pass",
        )

    is_plant_flag = _as_bool(s1_json.get("is_plant_or_part", s1_json.get("is_plant", True)), default=True)
    plant_part = str(s1_json.get("plant_part") or "leaf").lower().strip()
    obs_combined_low = " ".join(
        _flatten_observations(s1_json.get("observed_crop_characteristics"))
        + _flatten_observations(s1_json.get("visible_abnormalities"))
    ).lower()
    raw_crop_check = str(s1_json.get("detected_crop") or s1_json.get("crop_name") or "").lower().strip()
    has_explicit_non_plant_scene = bool(
        re.search(
            r"\b(laptop|keyboard|computer|monitor|screen|terminal|code editor|ide|website|webpage|desk|table|wooden|wood|furniture|chair|door|book|phone|smartphone|animal|cat|dog|indoor|room|wall|floor|carpet|cloth|fabric|plastic|artificial|bottle|cup|pen|pencil|no plant)\b",
            obs_combined_low,
        )
    )
    if is_plant_flag and has_explicit_non_plant_scene and (
        raw_crop_check in ("", "unknown", "unknown plant", "none", "other")
        or any(tok in obs_combined_low for tok in ("no plant", "computer screen", "computer monitor", "code editor", "wooden desk", "keyboard"))
    ):
        is_plant_flag = False
    if not is_plant_flag or plant_part in ("non_plant", "non-plant", "none", "object", "animal", "screen", "desk"):
        s1_payload = {
            "is_plant": False,
            "visible_symptoms": _flatten_observations(s1_json.get("visible_abnormalities"))
            or _flatten_observations(s1_json.get("observed_crop_characteristics"))
            or [get_target_guidance_message("non_plant_object", lang or "en", scan_target=effective_target)],
        }
        res_nt = parse_vision_json_response(s1_payload, effective_target, crop_hint, provider_label, lang)
        return _attach_local_perf_metrics(
            result=res_nt,
            prep_duration_s=prep_duration_s,
            image_bytes_sent=img_bytes_sent,
            image_dims_sent=img_dims_sent,
            s1_out=s1_out,
            stages_executed=1,
            model_name=model_name,
            fast_path_used=True,
            fast_path_reason="non_plant",
        )

    observed_chars = _flatten_observations(s1_json.get("observed_crop_characteristics"))
    visible_abns = _flatten_observations(s1_json.get("visible_abnormalities"))
    abn_types = [str(x).strip() for x in (s1_json.get("abnormality_types") or []) if str(x).strip()]
    severity_s1 = str(s1_json.get("severity_extent") or "uncertain").strip()
    v_health_status = str(s1_json.get("visual_health_status") or "").lower().strip()

    has_genuine_path = _has_genuine_pathological_signal(visible_abns, abn_types)
    abn_flag_raw = _as_bool(s1_json.get("abnormality_present"), default=False) if "abnormality_present" in s1_json else None

    # Classify Stage-1 output cleanly into the 3 health states:
    # 1) insufficient_evidence -> uncertain (skip Stage 2)
    # 2) no_obvious_abnormalities -> healthy (skip Stage 2)
    # 3) abnormalities_detected -> run Stage 2 symptom-first differential
    is_landscape_or_unclear = any(
        tok in " ".join(observed_chars + visible_abns).lower()
        for tok in ("too far", "distant", "landscape", "out of focus", "blurry", "cannot inspect individual", "insufficient evidence")
    )
    if v_health_status == "insufficient_evidence" or (is_landscape_or_unclear and not has_genuine_path):
        resolved_s1_state = "insufficient_evidence"
        abnormality_present = False
    elif v_health_status == "no_obvious_abnormalities" or abn_flag_raw is False:
        # Escalate only if genuine pathological damage words appear in observations
        if has_genuine_path or (
            abn_flag_raw is True and _has_abnormality_signal(visible_abns, abn_types)
        ):
            resolved_s1_state = "abnormalities_detected"
            abnormality_present = True
        else:
            resolved_s1_state = "no_obvious_abnormalities"
            abnormality_present = False
    else:
        # Legacy Stage-1 mock payload without visual_health_status or abnormalities_detected
        if bool(abn_flag_raw) or has_genuine_path or (
            severity_s1.lower() not in ("healthy", "none", "0", "") and _has_abnormality_signal(visible_abns + observed_chars, abn_types)
        ):
            resolved_s1_state = "abnormalities_detected"
            abnormality_present = True
        else:
            resolved_s1_state = "no_obvious_abnormalities"
            abnormality_present = False

    raw_detected = s1_json.get("detected_crop") or s1_json.get("crop_name")
    crop_alts = s1_json.get("crop_alternatives") or []
    multiple_plants = bool(s1_json.get("multiple_plants") or s1_json.get("multiple_plants_detected"))

    # Stage 1.5: Deterministic crop reconciliation (used to fetch reference for Stage 2)
    crop_recon = reconcile_crop_identification(
        raw_detected_crop=raw_detected,
        crop_alternatives=crop_alts,
        crop_hint=crop_hint,
        observed_characteristics=observed_chars,
        plant_part=plant_part,
        multiple_plants_detected=multiple_plants,
    )
    ref_crop = crop_recon.get("reference_crop")

    # Fast State-3 exit: insufficient close-up visual evidence -> skip Stage 2 LLM call cleanly
    if resolved_s1_state == "insufficient_evidence":
        insuff_payload = {
            "is_plant": True,
            "multiple_plants_detected": multiple_plants,
            "plant_part": plant_part,
            "crop_name": raw_detected,
            "crop_alternatives": crop_alts,
            "observed_crop_characteristics": observed_chars,
            "visual_health_status": "insufficient_evidence",
            "visible_symptoms": visible_abns or observed_chars or ["Close-up foliar detail is insufficient to confirm healthy vs abnormal tissue."],
            "diagnosis_label": "Insufficient evidence to determine visible health status",
            "category": "unknown",
            "disease_alternatives": [],
            "severity": "Not assessable",
            "confidence": None,
            "abnormality_present": False,
            "expert_review_needed": True,
            "single_image_sufficient": False,
            "additional_observations_needed": [
                "Capture a close-up photo (15–25 cm) of an individual leaf in diffused daylight.",
                "Inspect both upper and lower leaf surfaces directly in the field."
            ],
            "evidence_explanation": "Close-up surface evidence is insufficient in this photograph to determine plant health status reliably.",
        }
        res_ins = parse_vision_json_response(insuff_payload, effective_target, crop_hint, provider_label, lang)
        return _attach_local_perf_metrics(
            result=res_ins,
            prep_duration_s=prep_duration_s,
            image_bytes_sent=img_bytes_sent,
            image_dims_sent=img_dims_sent,
            s1_out=s1_out,
            stages_executed=1,
            model_name=model_name,
            fast_path_used=True,
            fast_path_reason="insufficient_evidence",
        )

    # Fast State-1 healthy exit: no abnormalities visible -> skip Stage 2 LLM call cleanly
    if not abnormality_present:
        healthy_payload = {
            "is_plant": True,
            "multiple_plants_detected": multiple_plants,
            "plant_part": plant_part,
            "crop_name": raw_detected,
            "crop_alternatives": crop_alts,
            "observed_crop_characteristics": observed_chars,
            "visual_health_status": "no_obvious_abnormalities",
            "visible_symptoms": ["Uniform green tissue with no obvious visible lesions, curling, or pests"],
            "diagnosis_label": "Healthy Foliage (No Obvious Visible Abnormalities)",
            "category": "healthy",
            "disease_alternatives": [],
            "severity": "Healthy",
            "confidence": None,
            "abnormality_present": False,
            "expert_review_needed": False,
            "single_image_sufficient": True,
            "evidence_explanation": "No obvious visible abnormalities detected on the photographed plant surface.",
        }
        res_h = parse_vision_json_response(healthy_payload, effective_target, crop_hint, provider_label, lang)
        return _attach_local_perf_metrics(
            result=res_h,
            prep_duration_s=prep_duration_s,
            image_bytes_sent=img_bytes_sent,
            image_dims_sent=img_dims_sent,
            s1_out=s1_out,
            stages_executed=1,
            model_name=model_name,
            fast_path_used=True,
            fast_path_reason="healthy_foliage",
        )

    # Emit early Stage-1 streaming progress before slow Stage-2 differential call (if abnormalities exist)
    if progress_callback and abnormality_present and not fast_video:
        try:
            s1_score, s1_grade, s1_vis_lbl = calculate_visual_severity(
                severity_str=severity_s1,
                symptoms=visible_abns,
                evidence=" ".join(visible_abns[:2]),
                is_healthy=False,
                is_assessable=True,
                category="fungal",
            )
            progress_callback({
                "stage": "stage1",
                "detected_crop": crop_recon.get("detected_crop"),
                "selected_crop_hint": crop_hint,
                "crop_mismatch": bool(crop_recon.get("crop_mismatch")),
                "crop_mismatch_explanation": crop_recon.get("crop_mismatch_explanation"),
                "observed_crop_characteristics": observed_chars,
                "visible_symptoms": visible_abns,
                "visual_severity_score": s1_score,
                "visual_severity_grade": s1_grade,
                "visual_severity_label": s1_vis_lbl,
                "severity": "High" if (s1_score or 0) >= 3 else ("Low" if s1_score == 1 else "Medium"),
                "stage1_duration_s": s1_out["total_duration_s"],
            })
        except Exception:
            pass

    # Fast Video Call single-pass OR Conditional Fast Path for clear confirmed-crop Normal Scan
    fv_diff = _resolve_fast_differential(crop_recon, visible_abns, abn_types, severity_s1)
    need_stage2, stage2_reason = _should_run_stage2(crop_recon, visible_abns, abn_types, severity_s1, fv_diff)
    if fast_video or not need_stage2:
        fv_payload = {
            "is_plant": True,
            "multiple_plants_detected": multiple_plants,
            "plant_part": plant_part,
            "crop_name": raw_detected,
            "crop_alternatives": crop_alts,
            "observed_crop_characteristics": observed_chars,
            "visual_health_status": "abnormalities_detected",
            "abnormality_present": True,
            "abnormality_types": abn_types,
            "visible_symptoms": visible_abns or ["Visible abnormality observed on crop specimen."],
            "diagnosis_label": fv_diff["diagnosis_label"],
            "category": fv_diff["category"],
            "disease_alternatives": fv_diff["disease_alternatives"],
            "severity": fv_diff["severity"],
            "confidence": None,
            "differential_comparison": fv_diff["differential_comparison"],
            "evidence_explanation": fv_diff["differential_comparison"],
            "additional_observations_needed": fv_diff["additional_observations_needed"],
            "single_image_sufficient": False,
            "expert_review_needed": True,
        }
        res_fv = parse_vision_json_response(fv_payload, effective_target, crop_hint, provider_label, lang)
        res_fv = _attach_local_perf_metrics(
            result=res_fv,
            prep_duration_s=prep_duration_s,
            image_bytes_sent=img_bytes_sent,
            image_dims_sent=img_dims_sent,
            s1_out=s1_out,
            stages_executed=1,
            model_name=model_name,
            fast_video=fast_video,
            fast_path_used=True,
            fast_path_reason="fast_video" if fast_video else stage2_reason,
        )
        logger.info(
            f"[OllamaVision-FastPath] reason={res_fv.performance_metrics.get('fast_path_reason')} "
            f"s1={s1_out['total_duration_s']}s crop={res_fv.crop_identification.name} label={res_fv.diagnosis.label}"
        )
        return res_fv

    # ── STAGE 2: Compact Symptom-First Text-Only Differential Assessment ──
    diff_ref = get_crop_differential_reference(ref_crop, plant_part)
    # If visual crop was unidentified ("Unknown Plant") yet visual crop_alternatives exist (e.g. ["Rice", "Wheat"]),
    # include differential references ONLY for visual alternatives — never force unconfirmed UI hint alone.
    if ref_crop is None and crop_recon.get("crop_alternatives"):
        alt_refs = [
            get_crop_differential_reference(alt_name, plant_part)
            for alt_name in crop_recon["crop_alternatives"][:2]
            if resolve_crop_name(alt_name)
        ]
        if alt_refs:
            diff_ref = "\n".join(alt_refs)
    # If visual detection and UI hint belong to same ambiguous close-up morphology family (e.g. Rice vs Wheat blades),
    # include both crop differential references so Stage 2 does not miss Wheat Rust when a close-up looks like Rice.
    resolved_hint_for_ref = resolve_crop_name(crop_hint) if crop_hint else None
    if (
        resolved_hint_for_ref
        and ref_crop
        and resolved_hint_for_ref.lower() != ref_crop.lower()
        and get_crop_morphology_group(ref_crop)
        and get_crop_morphology_group(ref_crop) == get_crop_morphology_group(resolved_hint_for_ref)
    ):
        diff_ref = f"{diff_ref}\n{get_crop_differential_reference(resolved_hint_for_ref, plant_part)}"

    stage2_prompt = f"""AgriScan differential reasoner.
Crop: {crop_recon['detected_crop']} (hint: {crop_hint or 'none'}, part: {plant_part})
Symptoms: {visible_abns} (types: {abn_types}, extent: {severity_s1})
{diff_ref}
Rules: Match ONLY symptoms listed above (dark/water-soaked blotch->Late Blight; superficial white powdery coating->Powdery Mildew fungal + dust alt; leaf-miner holes/insects->Pest). If only normal flowers/veins/lighting, set category=healthy. Return compact JSON:
{{
  "diagnosis_label": "<specific provisional condition or 'Visible abnormality detected — cause uncertain'>",
  "category": "healthy|fungal|bacterial|viral|pest|nutrient|water_stress|physical|unknown",
  "disease_alternatives": ["<alt 1>", "<alt 2>"],
  "severity": "Healthy|Low|Medium|High|Not assessable",
  "differential_comparison": "<1 concise sentence>",
  "additional_observations_needed": ["<1-2 field checks>"]
}}"""

    s2_out = {"total_duration_s": 0.0, "load_duration_s": 0.0, "prompt_eval_duration_s": 0.0, "eval_duration_s": 0.0, "prompt_eval_count": 0, "eval_count": 0}
    s2_json: Dict[str, Any] = {}
    stages_run = 1
    try:
        s2_out = _post_ollama_generate(
            local_url,
            {
                "model": model_name,
                "prompt": stage2_prompt,
                "stream": False,
                "format": "json",
                "options": {"num_predict": 100, "temperature": 0.1, "num_ctx": 2048},
                "keep_alive": keep_alive,
            },
            timeout=120,
        )
        s2_json = extract_json_from_text(s2_out["raw_text"]) or {}
        stages_run = 2
    except Exception as e:
        logger.warning(f"Stage-2 differential call skipped/failed ({e}); synthesizing conservative symptom-first result")

    raw_s2_label = str(s2_json.get("diagnosis_label") or "").strip()
    raw_s2_cat = str(s2_json.get("category") or "").lower().strip()
    if raw_s2_label.lower() in ("", "pest", "fungal", "bacterial", "viral", "nutrient", "water_stress", "physical", "unknown"):
        s2_diffs = s2_json.get("disease_alternatives") or []
        if raw_s2_cat == "pest" and any(k in " ".join(visible_abns).lower() for k in ("aphid", "insect", "whitefl", "jassid", "thrip", "mite")):
            raw_s2_label = "Sucking Pest / Insect Infestation"
        elif s2_diffs and isinstance(s2_diffs[0], str) and s2_diffs[0].strip():
            raw_s2_label = s2_diffs[0].strip()
        else:
            raw_s2_label = "Visible abnormality detected — cause uncertain"

    s2_is_healthy = (raw_s2_cat == "healthy" or "no obvious visible abnormalities" in raw_s2_label.lower()) and not has_genuine_path
    s2_is_insuff = "insufficient evidence" in raw_s2_label.lower()

    combined_payload = {
        "is_plant": True,
        "multiple_plants_detected": multiple_plants,
        "plant_part": plant_part,
        "crop_name": raw_detected,
        "crop_alternatives": crop_alts,
        "observed_crop_characteristics": observed_chars,
        "visual_health_status": (
            "no_obvious_abnormalities" if s2_is_healthy else ("insufficient_evidence" if s2_is_insuff else "abnormalities_detected")
        ),
        "abnormality_present": not s2_is_healthy and not s2_is_insuff,
        "abnormality_types": abn_types,
        "visible_symptoms": visible_abns or ["Visible abnormality observed on crop specimen."],
        "diagnosis_label": (
            "Healthy Foliage (No Obvious Visible Abnormalities)" if s2_is_healthy else raw_s2_label
        ),
        "category": (
            "healthy"
            if s2_is_healthy
            else (s2_json.get("category") or ("pest" if any(t in ("curl", "deformation", "pest", "hole") for t in abn_types) else "unknown"))
        ),
        "disease_alternatives": [] if s2_is_healthy else (s2_json.get("disease_alternatives") or []),
        "severity": (
            "Healthy"
            if s2_is_healthy
            else (s2_json.get("severity") or ("High" if "high" in severity_s1.lower() else ("Low" if "low" in severity_s1.lower() else "Medium")))
        ),
        "confidence": None,
        "differential_comparison": s2_json.get("differential_comparison"),
        "evidence_explanation": s2_json.get("differential_comparison")
        or f"Observed visible abnormalities ({', '.join(visible_abns[:2])}) on {plant_part}.",
        "additional_observations_needed": s2_json.get("additional_observations_needed")
        or ["Inspect leaf undersides and neighboring plants across field rows for confirmation."],
        "single_image_sufficient": bool(s2_json.get("single_image_sufficient", False)),
        "questions": s2_json.get("questions") or [],
        "expert_review_needed": not s2_is_healthy,
    }

    result = parse_vision_json_response(
        raw_response_text=combined_payload,
        scan_target=effective_target,
        crop_hint=crop_hint,
        provider_name=provider_label,
        lang=lang,
    )

    result = _attach_local_perf_metrics(
        result=result,
        prep_duration_s=prep_duration_s,
        image_bytes_sent=img_bytes_sent,
        image_dims_sent=img_dims_sent,
        s1_out=s1_out,
        s2_out=s2_out,
        stages_executed=stages_run,
        model_name=model_name,
        fast_path_used=False,
        fast_path_reason=stage2_reason,
    )
    logger.info(
        f"[OllamaVision-2Stage] total={result.performance_metrics['total_duration_s']}s "
        f"(s1={s1_out['total_duration_s']}s, s2={s2_out['total_duration_s']}s, reason={stage2_reason}, "
        f"prep={prep_duration_s}s, crop={result.crop_identification.name}, mismatch={result.crop_mismatch}, label={result.diagnosis.label})"
    )
    return result
