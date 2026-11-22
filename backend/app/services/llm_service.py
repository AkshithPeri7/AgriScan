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
from typing import Optional, Dict, Any, List
from PIL import Image

from app.config import settings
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

# Vision system instruction for strict agronomic realism
VISION_SYSTEM_INSTRUCTION = """You are AgriScan's expert agricultural vision pathologist.
Your goal is to inspect photographs of farm crops and provide truthful, calibrated visual assessments for Indian farmers.

CRITICAL ASSESSMENT RULES:
1. INDEPENDENT SPECIES RECOGNITION:
   - The user's preselected crop in the UI is only a HINT, not ground truth.
   - Identify the actual plant species from visual leaf morphology (shape, venation, leaf margin, leaflets).
   - If the image depicts Potato when Tomato was selected (or Chilli, Rice, Cotton, Maize, Wheat, Sugarcane, or a weed), report the true plant accurately.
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
    if not is_assessable or category == "unknown":
        return None, "Not assessable", "Visual damage grading not assessable from this photograph"

    if is_healthy or (severity_str or "").lower() in ("healthy", "none", "0"):
        return 0, "0/4", "No obvious visible damage"

    sev_clean = (severity_str or "").lower().strip()
    combined_context = f"{sev_clean} {' '.join(symptoms)} {evidence or ''}".lower()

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
                warning="No agricultural soil detected in the photo.",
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
        observations = parsed.get("visible_symptoms") or [
            "Non-plant object or non-foliar scene detected in image."
        ]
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
                    "Point the camera directly at the crop leaf or plant canopy.",
                    "Avoid photographing room furniture, walls, or human faces."
                ],
                prevention=[],
                expert_review_needed=False
            ),
            questions=["Would you like to retake the photo with the crop leaf clearly centered?"],
            provider=provider_name,
            warning="No plant leaf detected in the photo.",
            visual_severity_score=None,
            visual_severity_grade="Not assessable",
            visual_severity_label="No plant or leaf visible"
        )

    # 3. Extract verified plant identity
    identified_crop = parsed.get("crop_name") or crop_hint or "Unidentified Plant"
    crop_alternatives = parsed.get("crop_alternatives") or []
    diagnosis_label = parsed.get("diagnosis_label") or "Visual Anomaly"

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
    elif "water" in cat_raw:
        category = "water_stress"
    elif "phys" in cat_raw:
        category = "physical"
    elif "health" in cat_raw or "morphology" in cat_raw:
        category = "healthy"
    elif any(k in cat_raw for k in ["disease", "infection", "foliar", "blight", "spot", "mildew", "rot", "canker", "rust", "lesion"]):
        category = "fungal"
    else:
        diag_lbl = str(parsed.get("diagnosis_label") or "").lower()
        if any(k in diag_lbl for k in ["blight", "spot", "rust", "mildew", "rot", "canker", "scab", "fung"]):
            category = "fungal"
        elif any(k in diag_lbl for k in ["bacteri", "wilt"]):
            category = "bacterial"
        elif any(k in diag_lbl for k in ["mosaic", "curl", "virus"]):
            category = "viral"
        elif any(k in diag_lbl for k in ["worm", "borer", "aphid", "mite", "thrip", "pest", "hopper"]):
            category = "pest"
        else:
            category = "unknown"

    severity_str = parsed.get("severity") or "unknown"
    disease_alternatives = parsed.get("disease_alternatives") or []
    symptoms = parsed.get("visible_symptoms") or []
    questions = parsed.get("questions") or []
    expert_review = bool(parsed.get("expert_review_needed", False))
    evidence = parsed.get("severity_evidence") or parsed.get("evidence_explanation")
    if evidence and evidence not in symptoms:
        symptoms.append(evidence)

    # Check for blurry, unclear, or healthy conditions
    is_blurry = any(term in diagnosis_label.lower() for term in ("blurry", "unclear", "blur", "out of focus"))
    is_healthy = category == "healthy" or "healthy" in diagnosis_label.lower() or severity_str.lower() in ("healthy", "none")

    if is_blurry:
        diag_status = "uncertain"
        warning_msg = "Photo appears blurry or out of focus. Please retake a sharper picture for reliable assessment."
    elif is_healthy:
        diag_status = "success"
        severity_str = "Healthy"
        category = "healthy"
        warning_msg = "Foliage appears visually healthy. No chemical treatment required."
    elif category == "unknown":
        diag_status = "uncertain"
        warning_msg = "Visual symptoms inconclusive or plant species unknown. Further observation recommended."
    else:
        diag_status = "success"
        warning_msg = None

    # Calculate explainable 0–4 visual severity grading
    is_assessable = (diag_status != "uncertain") and parsed.get("is_plant", True) and not is_blurry and (category != "unknown")
    vis_score, vis_grade, vis_label = calculate_visual_severity(
        severity_str=severity_str,
        symptoms=symptoms,
        evidence=evidence,
        is_healthy=is_healthy,
        is_assessable=is_assessable,
        category=category
    )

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

    # Guarantee 3 to 5 distinct agronomic steps for diseased/abnormal leaves
    if diag_status == "success" and not is_healthy:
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
                action="Inspect neighboring Solanaceous crops (potato, tomato, chilli) every 24 to 48 hours.",
                description="Early detection of water-soaked lesions or concentric rings enables localized spot treatment.",
                precaution="Check undersides of leaves during early morning hours when white sporulation rings are visible.",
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

    prevention_list = parsed.get("prevention") or [
        "Avoid overhead irrigation to keep foliage dry.",
        "Maintain adequate crop spacing for good sunlight penetration and ventilation."
    ]

    return VisionDiagnosisResult(
        status=diag_status,
        scan_target="leaf",
        image_observations=symptoms,
        crop_identification=CropIdentification(
            name=identified_crop,
            alternatives=crop_alternatives,
            confidence=None  # Strictly uncalibrated/None for LLM output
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
        questions=questions,
        soil=None,
        provider=provider_name,
        warning=warning_msg,
        is_provisional=True,
        visual_severity_score=vis_score,
        visual_severity_grade=vis_grade,
        visual_severity_label=vis_label,
        selected_crop_hint=crop_hint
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


def analyze_image_with_local_provider(
    pil_img: Image.Image,
    crop_hint: Optional[str] = None,
    scan_target: str = "leaf",
    lang: str = "en"
) -> VisionDiagnosisResult:
    """
    Multimodal vision diagnosis using local Ollama model (e.g. gemma3:4b).
    """
    import urllib.request
    import base64

    # Optimize image resolution for local CPU vision inference (max 512x512, quality 85)
    img_to_send = pil_img.copy()
    if img_to_send.width > 512 or img_to_send.height > 512:
        img_to_send.thumbnail((512, 512), Image.Resampling.LANCZOS)

    buf = io.BytesIO()
    img_to_send.save(buf, format="JPEG", quality=85)
    img_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")

    model_name = getattr(settings, "LOCAL_VISION_MODEL", "gemma3:4b")
    local_url = getattr(settings, "LOCAL_VISION_URL", "http://127.0.0.1:11434/api/generate")
    effective_target = "soil" if (scan_target or "").lower().strip() == "soil" else "leaf"

    if effective_target == "soil":
        crop_context = f"The intended/cultivated crop is '{crop_hint}'." if crop_hint else "General agricultural farm field."
        prompt = f"""You are AgriScan's expert agricultural soil and agronomy vision pathologist.
Inspect this photograph of farm soil.
Crop Context: {crop_context}
Language for response: {lang}

CRITICAL RULES:
1. Verify if the image depicts farm soil, earth, or cultivated land. If it shows a face, room, wall, or non-soil object, set "is_plant": false, "is_soil": false.
2. If agricultural soil is shown, set "is_plant": false, "is_soil": true.
3. Observe visible surface characteristics:
   - surface_color: (e.g. Brown, Dark brown, Reddish-brown, Greyish-black, or Light yellowish-tan)
   - visible_particles: (e.g. Coarse sand grains, fine aggregates, or powdery tilth)
   - visible_clumps: (e.g. Loose crumbs, distinct aggregate clods, or compact surface)
   - surface_cracking: (e.g. Deep shrinkage cracks, fine superficial fissures, or None visible)
   - crusting_status: (e.g. Surface crusting after drying, or Loose friable tilth)
   - stones_and_gravel: (e.g. Scattered surface stones and pebbles, or Stone-free fine soil)
   - apparent_moisture: (e.g. Darkened moist soil, dry dusty surface, or standing water)
   - surface_residues: (e.g. Fallen green leaves, crop stubble, organic mulch, or Clean surface)
   - provisional_texture: (e.g. Loamy, Sandy loam, Clayey, Clay loam, Sandy, or Soil texture not yet confirmed)
   - drainage_observation: (e.g. Well-drained, moderate drainage, or signs of water stagnation)
4. State clearly in visible_symptoms that chemical nutrients (NPK, pH, EC) cannot be measured from photos and require laboratory soil testing.
5. Return strictly valid JSON:
{{
  "is_plant": false,
  "is_soil": true,
  "crop_name": "{crop_hint or 'Agricultural Soil'}",
  "surface_color": "Brown / Dark earth tone",
  "visible_particles": "Fine crumbs and aggregates",
  "visible_clumps": "Loose granular clumps",
  "surface_cracking": "None visible",
  "crusting_status": "Loose friable topsoil",
  "stones_and_gravel": "Minor small stones visible",
  "apparent_moisture": "Moist darkened topsoil",
  "surface_residues": "Fallen leaf and organic residues visible",
  "provisional_texture": "Loamy",
  "drainage_observation": "Well-drained surface",
  "visible_symptoms": ["Visible soil surface observation 1", "Visible soil observation 2"],
  "diagnosis_label": "Soil Surface Assessment",
  "category": "soil_assessment",
  "severity": "Visual Check",
  "confidence": null,
  "immediate_steps": ["Incorporate well-decomposed organic compost", "Submit sample for Soil Health Card lab test"],
  "prevention": ["Mulch topsoil with crop residues to conserve moisture"],
  "questions": ["When was this soil last tested for NPK in a laboratory?"],
  "expert_review_needed": true,
  "evidence_explanation": "Visual assessment of soil surface, texture crumbs, and organic residues."
}}
"""
    else:
        crop_context = (
            f"User UI hint: '{crop_hint}'. Identify true species independently from leaf morphology."
            if crop_hint else "No crop preselected."
        )
        prompt = f"""AgriScan plant pathologist. Target: leaf. {crop_context} Language: {lang}.
Examine leaf shape, venation, lesions, chlorosis, and spots.
Return strictly JSON:
{{
  "is_plant": true,
  "crop_name": "identified crop species (e.g. Potato, Tomato, Rice, Maize)",
  "crop_alternatives": ["alternative species"],
  "visible_symptoms": ["lesions / spots / chlorosis observed"],
  "diagnosis_label": "Suspected condition (or Healthy Leaf)",
  "category": "healthy"|"fungal"|"bacterial"|"viral"|"pest"|"nutrient"|"water_stress"|"unknown",
  "disease_alternatives": ["alternative condition"],
  "severity": "Healthy"|"Low"|"Medium"|"High",
  "severity_evidence": "visible evidence justifying severity",
  "confidence": null,
  "immediate_steps": ["immediate action step 1", "cultural action step 2", "monitoring step 3"],
  "prevention": ["field prevention guideline"],
  "questions": ["agronomic question for farmer"],
  "expert_review_needed": true
}}
"""

    payload = json.dumps({
        "model": model_name,
        "prompt": prompt,
        "images": [img_b64],
        "stream": False,
        "format": "json",
        "options": {
            "num_predict": 384,
            "temperature": 0.1,
            "num_ctx": 2048
        },
        "keep_alive": "15m"
    }).encode("utf-8")

    req = urllib.request.Request(
        local_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            raw_text = data.get("response") or data.get("message", {}).get("content", "")

            # Extract official Ollama performance metrics
            total_duration_s = round(data.get("total_duration", 0) / 1e9, 3)
            load_duration_s = round(data.get("load_duration", 0) / 1e9, 3)
            prompt_eval_duration_s = round(data.get("prompt_eval_duration", 0) / 1e9, 3)
            eval_duration_s = round(data.get("eval_duration", 0) / 1e9, 3)
            prompt_eval_count = data.get("prompt_eval_count", 0)
            eval_count = data.get("eval_count", 0)
            eval_tok_per_s = round(eval_count / eval_duration_s, 2) if eval_duration_s > 0 else 0.0

            perf_metrics = {
                "total_duration_s": total_duration_s,
                "load_duration_s": load_duration_s,
                "prompt_eval_duration_s": prompt_eval_duration_s,
                "eval_duration_s": eval_duration_s,
                "prompt_eval_count": prompt_eval_count,
                "eval_count": eval_count,
                "eval_tokens_per_sec": eval_tok_per_s,
                "provider": "ollama",
                "model": model_name
            }
            logger.info(
                f"[OllamaVision] Metrics: total={total_duration_s}s, load={load_duration_s}s, "
                f"prompt_eval={prompt_eval_duration_s}s ({prompt_eval_count} tok), "
                f"eval={eval_duration_s}s ({eval_count} tok, {eval_tok_per_s} tok/s)"
            )

            result = parse_vision_json_response(
                raw_response_text=raw_text,
                scan_target=effective_target,
                crop_hint=crop_hint,
                provider_name=f"Local Ollama Vision ({model_name})",
                lang=lang
            )
            result.performance_metrics = perf_metrics
            return result
    except Exception as e:
        logger.warning(f"Local vision provider request failed: {e}")
        raise RuntimeError(f"Local vision provider unreachable at {local_url}: {str(e)}")
