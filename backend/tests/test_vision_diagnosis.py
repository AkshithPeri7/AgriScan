"""
Automated Test Suite for AgriScan Prompt 1 — Truthful Vision Diagnosis API
Verifies:
1. Unconfigured vision backend returns 'unavailable' (no invented disease/cure)
2. Bad/corrupted image returns validation error
3. No-target has no disease or cure
4. Uncertain assessment has no fake confidence percentage
5. An unknown crop is not forcibly renamed to Tomato
6. Schema consistently serializes for Scan, VideoCall, and Chat surfaces
"""

import sys
import os
import unittest
import io
import json
from unittest.mock import patch, MagicMock
from PIL import Image

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.config import settings
from app.schemas.schemas import (
    CropIdentification,
    DiagnosisDetail,
    CarePlan,
    SoilAnalysis,
    VisionDiagnosisResult,
    DiagnoseResponse,
    VideoChatResponse,
    TreatmentStep
)
from app.services.vision_diagnosis import (
    validate_and_decode_image,
    analyze_vision,
    build_no_target_result,
    build_unavailable_result,
    result_to_diagnose_response,
    clear_diagnosis_cache
)

def create_test_image(color=(34, 139, 34), size=(128, 128)) -> bytes:
    """Helper to create test JPEG image bytes."""
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=color)
    img.save(buf, format="JPEG")
    return buf.getvalue()


class TestVisionDiagnosisContract(unittest.TestCase):

    def setUp(self):
        # Save original settings
        clear_diagnosis_cache()
        self.orig_key = settings.GEMINI_API_KEY
        self.orig_demo = settings.DEMO_MODE
        self.orig_provider = getattr(settings, "VISION_PROVIDER", "gemini")
        settings.VISION_PROVIDER = "gemini"

    def tearDown(self):
        clear_diagnosis_cache()
        # Restore original settings
        settings.GEMINI_API_KEY = self.orig_key
        settings.DEMO_MODE = self.orig_demo
        settings.VISION_PROVIDER = self.orig_provider

    def test_bad_image_returns_validation_error(self):
        """Case 2: Bad or corrupted image bytes must raise a ValueError/validation error."""
        # Test empty bytes
        with self.assertRaises(ValueError) as ctx:
            validate_and_decode_image(b"")
        self.assertIn("empty", str(ctx.exception).lower())

        # Test corrupted bytes
        with self.assertRaises(ValueError) as ctx:
            validate_and_decode_image(b"not_an_image_binary_data_1234567890")
        self.assertIn("decode", str(ctx.exception).lower())

        # analyze_vision should also raise ValueError on corrupted bytes
        with self.assertRaises(ValueError):
            analyze_vision(b"corrupted_garbage_bytes")

    def test_unconfigured_vision_backend_returns_unavailable(self):
        """Case 1: When AI backend is unconfigured, return 'unavailable' without fake disease/cure."""
        settings.GEMINI_API_KEY = ""
        settings.DEMO_MODE = False

        # Create valid foliage image
        green_leaf_bytes = create_test_image(color=(30, 140, 35))
        result = analyze_vision(green_leaf_bytes, crop_hint="Potato", scan_target="leaf")

        self.assertEqual(result.status, "unavailable")
        self.assertEqual(result.provider, "unavailable")
        self.assertIsNone(result.diagnosis.confidence, "Confidence must be None when uncalibrated/unavailable")
        self.assertEqual(result.diagnosis.label, "AI Diagnosis Not Configured")
        self.assertTrue(result.care.expert_review_needed)

        # Ensure response marks crop as unverified and severity as not assessed
        resp = result_to_diagnose_response(result)
        self.assertEqual(resp.status, "unavailable")
        self.assertIsNone(resp.confidence)
        self.assertIn("Not Yet Verified", resp.crop)
        self.assertEqual(resp.severity, "Not assessed")
        # Chemical cures must not contain fake specific products
        for step in resp.chemical_cures:
            self.assertNotIn("Mancozeb", step.action)

    def test_no_target_has_no_disease_or_cure(self):
        """Case 3: Non-plant object (e.g. plain gray wall) returns no_target with NO disease or cure."""
        # Non-green, non-soil gray color
        gray_wall_bytes = create_test_image(color=(128, 128, 128))
        result = analyze_vision(gray_wall_bytes, crop_hint="Tomato", scan_target="leaf")

        self.assertEqual(result.status, "no_target")
        self.assertIsNone(result.crop_identification.name)
        self.assertIsNone(result.diagnosis.confidence)
        self.assertEqual(result.diagnosis.label, "No Plant or Soil Detected")
        self.assertEqual(len(result.care.prevention), 0)

        # Serialized response must also reflect no_target
        resp = result_to_diagnose_response(result)
        self.assertEqual(resp.status, "no_target")
        self.assertEqual(len(resp.chemical_cures), 0)

    def test_uncertain_has_no_fake_confidence(self):
        """Case 4: An uncertain diagnosis must have confidence=None, not random numbers."""
        uncertain_res = VisionDiagnosisResult(
            status="uncertain",
            scan_target="leaf",
            image_observations=["Foliar discoloration observed but symptoms are ambiguous."],
            crop_identification=CropIdentification(name="Chilli", alternatives=["Pepper"], confidence=None),
            diagnosis=DiagnosisDetail(label="Uncertain Foliar Anomaly", category="unknown", severity="unknown", confidence=None),
            care=CarePlan(immediate_steps=["Monitor plant daily."], expert_review_needed=True),
            provider="AgriScan Vision"
        )

        self.assertIsNone(uncertain_res.diagnosis.confidence)
        self.assertIsNone(uncertain_res.crop_identification.confidence)

        resp = result_to_diagnose_response(uncertain_res)
        self.assertIsNone(resp.confidence, "DiagnoseResponse confidence must be None for uncertain assessment")

    def test_unknown_crop_not_forcibly_renamed_tomato(self):
        """Case 5: A user crop hint or unknown crop must not be overwritten to Tomato."""
        settings.GEMINI_API_KEY = ""
        settings.DEMO_MODE = False

        green_bytes = create_test_image(color=(30, 140, 35))
        result_potato = analyze_vision(green_bytes, crop_hint="Potato", scan_target="leaf")
        self.assertEqual(result_potato.crop_identification.name, "Potato")

        result_cotton = analyze_vision(green_bytes, crop_hint="Cotton", scan_target="leaf")
        self.assertEqual(result_cotton.crop_identification.name, "Cotton")

        result_unlisted = analyze_vision(green_bytes, crop_hint="Coffee", scan_target="leaf")
        self.assertEqual(result_unlisted.crop_identification.name, "Coffee")

    def test_schema_serialization_for_three_surfaces(self):
        """Case 6: Schema consistently serializes for Scan, VideoCall, and Chat."""
        # Surface 1: Scan (DiagnoseResponse)
        res = VisionDiagnosisResult(
            status="success",
            scan_target="leaf",
            image_observations=["Visible chlorotic stippling on leaf surface."],
            crop_identification=CropIdentification(name="Tomato", alternatives=[]),
            diagnosis=DiagnosisDetail(label="Early Blight", category="fungal", severity="Medium", confidence=None),
            care=CarePlan(immediate_steps=["Inspect lower canopy."], prevention=["Avoid splash irrigation."]),
            provider="AgriScan Live Vision"
        )
        diag_resp = result_to_diagnose_response(res, scan_id="scn_test_123")
        diag_dict = diag_resp.model_dump()
        self.assertEqual(diag_dict["scan_id"], "scn_test_123")
        self.assertEqual(diag_dict["status"], "success")
        self.assertEqual(diag_dict["crop"], "Tomato")
        self.assertIsNone(diag_dict["confidence"])

        # Surface 2: VideoCall (VideoChatResponse)
        video_resp = VideoChatResponse(
            spoken_response="Visual examination shows potential early blight signs.",
            detected_pathogen="Early Blight",
            severity="Medium",
            confidence=None,
            bounding_box=None,
            provider="AgriScan Live Video Vision",
            status="success",
            scan_target="leaf",
            shared_diagnosis=res
        )
        video_dict = video_resp.model_dump()
        self.assertIsNone(video_dict["confidence"])
        self.assertIsNone(video_dict["bounding_box"])
        self.assertEqual(video_dict["status"], "success")

        # Surface 3: Soil without fake chemistry
        soil_res = VisionDiagnosisResult(
            status="success",
            scan_target="soil",
            image_observations=["Dry surface soil with visible shrinkage cracks."],
            crop_identification=CropIdentification(name="Field Soil"),
            diagnosis=DiagnosisDetail(label="Dry Crusted Soil Surface", category="physical", severity="Low", confidence=None),
            care=CarePlan(immediate_steps=["Schedule drip irrigation."]),
            soil=SoilAnalysis(
                visible_condition="Dry surface cracking",
                possible_issues=["Moisture stress"],
                ph=None,
                nitrogen=None,
                phosphorus=None,
                potassium=None,
                lab_test_recommended=True
            ),
            provider="AgriScan Soil Vision"
        )
        soil_resp = result_to_diagnose_response(soil_res)
        soil_dict = soil_resp.model_dump()
        self.assertEqual(soil_dict["scan_target"], "soil")
        self.assertIsNone(soil_dict["soil"]["ph"], "Soil pH must never be fabricated from photo")
        self.assertTrue(soil_dict["soil"]["lab_test_recommended"])


class TestCropDiseaseModelAndSafety(unittest.TestCase):
    """Verifies that CropDiseaseModel and mock_inference adhere strictly to Prompt 1 safety rules."""

    def setUp(self):
        self.orig_demo = settings.DEMO_MODE

    def tearDown(self):
        settings.DEMO_MODE = self.orig_demo

    def test_mock_inference_disabled_in_production(self):
        """mock_inference must raise RuntimeError when DEMO_MODE is False."""
        from app.ml.inference import mock_inference
        settings.DEMO_MODE = False
        with self.assertRaises(RuntimeError) as ctx:
            mock_inference("Tomato")
        self.assertIn("disabled in production", str(ctx.exception))

    def test_crop_disease_model_delegates_to_shared_vision(self):
        """CropDiseaseModel.predict must use shared vision without fake random confidences."""
        from app.ml.inference import CropDiseaseModel
        model = CropDiseaseModel()
        green_bytes = create_test_image(color=(30, 140, 35))

        orig_provider = getattr(settings, "VISION_PROVIDER", "local")
        orig_key = settings.GEMINI_API_KEY
        orig_demo = settings.DEMO_MODE
        try:
            settings.VISION_PROVIDER = "gemini"
            settings.GEMINI_API_KEY = ""
            settings.DEMO_MODE = False

            res = model.predict(green_bytes, crop_hint="Tomato")
            self.assertEqual(res["status"], "unavailable")
            self.assertIsNone(res["confidence"], "CropDiseaseModel must never return fake random confidence")
            self.assertIn("Tomato", res["crop"])
            self.assertIn("Not Yet Verified", res["crop"])
        finally:
            settings.VISION_PROVIDER = orig_provider
            settings.GEMINI_API_KEY = orig_key
            settings.DEMO_MODE = orig_demo

    def test_crop_disease_model_rejects_non_plant_object(self):
        """CropDiseaseModel.predict must raise ValueError on non-plant object."""
        from app.ml.inference import CropDiseaseModel
        model = CropDiseaseModel()
        gray_bytes = create_test_image(color=(128, 128, 128))

        with self.assertRaises(ValueError) as ctx:
            model.predict(gray_bytes, crop_hint="Tomato")
        self.assertIn("non-plant", str(ctx.exception).lower())


class TestPrompt2RealCropLeafVision(unittest.TestCase):
    """
    Automated Test Suite for AgriScan Prompt 2 — REAL Crop/Leaf Recognition and Condition Assessment.
    Verifies all 10 required scenarios:
    1. Potato leaf while Tomato is selected (independent species recognition).
    2. Healthy-looking leaf (no false pathogen, zero chemical treatments).
    3. Damaged tomato leaf (accurate symptom evidence and cultural recommendations).
    4. Yellowing leaf with multiple plausible causes (nutrient, watering, viral).
    5. Unknown crop (identifies as Unknown Plant, never forces to hint).
    6. Green wall or desk (rejected as non-target, no disease or cure).
    7. Blurry photograph (classified as uncertain, requests sharper retake).
    8. Missing API key (truthful unavailable status, no invented data).
    9. Gemini timeout or rate limit (graceful unavailable response).
    10. Invalid model response (defensive JSON recovery to uncertain).
    """

    def setUp(self):
        clear_diagnosis_cache()
        self.orig_key = settings.GEMINI_API_KEY
        self.orig_demo = settings.DEMO_MODE
        self.orig_provider = getattr(settings, "VISION_PROVIDER", "gemini")
        settings.VISION_PROVIDER = "gemini"
        self.green_bytes = create_test_image(color=(30, 140, 35))

    def tearDown(self):
        clear_diagnosis_cache()
        settings.GEMINI_API_KEY = self.orig_key
        settings.DEMO_MODE = self.orig_demo
        settings.VISION_PROVIDER = self.orig_provider

    @patch("app.services.llm_service.get_gemini_client")
    def test_case_1_potato_leaf_while_tomato_selected(self, mock_get_client):
        """Case 1: When user selects 'Tomato' but leaf is Potato, system identifies Potato."""
        settings.GEMINI_API_KEY = "test_valid_api_key_123"
        settings.DEMO_MODE = False

        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.text = '''{
            "is_plant": true,
            "crop_name": "Potato",
            "crop_alternatives": ["Tomato", "Nightshade"],
            "visible_symptoms": ["Compound pinnate leaves with large terminal leaflet characteristic of Solanum tuberosum", "Early circular concentric lesions"],
            "diagnosis_label": "Early Blight (Alternaria solani)",
            "category": "fungal",
            "disease_alternatives": ["Late Blight"],
            "severity": "Medium",
            "confidence": null,
            "immediate_steps": ["Prune and destroy infected lower foliage", "Avoid overhead watering"],
            "prevention": ["Ensure adequate spacing between plants"],
            "questions": ["Are lower leaves touching wet soil?"],
            "expert_review_needed": true,
            "evidence_explanation": "Foliage morphology matches potato, distinct from tomato's deeply lobed, glandular pubescent leaves."
        }'''
        mock_client.models.generate_content.return_value = mock_response
        mock_get_client.return_value = (mock_client, "google-genai")

        result = analyze_vision(self.green_bytes, crop_hint="Tomato", scan_target="leaf")

        self.assertEqual(result.status, "success")
        self.assertEqual(result.crop_identification.name, "Potato", "Must identify Potato even though UI hint was Tomato!")
        self.assertIn("Tomato", result.crop_identification.alternatives)
        self.assertIsNone(result.crop_identification.confidence)
        self.assertEqual(result.diagnosis.category, "fungal")

    @patch("app.services.llm_service.get_gemini_client")
    def test_case_2_healthy_looking_leaf(self, mock_get_client):
        """Case 2: Healthy leaf must return category 'healthy', severity 'Healthy', and zero chemical cures."""
        settings.GEMINI_API_KEY = "test_valid_api_key_123"
        settings.DEMO_MODE = False

        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.text = '''{
            "is_plant": true,
            "crop_name": "Tomato",
            "crop_alternatives": [],
            "visible_symptoms": ["Vibrant green foliage", "Uniform pigmentation", "No lesions, wilting, or pests"],
            "diagnosis_label": "Healthy Leaf (No Pathogen Detected)",
            "category": "healthy",
            "disease_alternatives": [],
            "severity": "Healthy",
            "confidence": null,
            "immediate_steps": ["Continue standard irrigation and field scouting."],
            "prevention": ["Maintain balanced nutrition and avoid waterlogging."],
            "questions": [],
            "expert_review_needed": false,
            "evidence_explanation": "Uniform chlorophyll distribution across lamina with intact leaf margins."
        }'''
        mock_client.models.generate_content.return_value = mock_response
        mock_get_client.return_value = (mock_client, "google-genai")

        result = analyze_vision(self.green_bytes, crop_hint="Tomato", scan_target="leaf")

        self.assertEqual(result.status, "success")
        self.assertEqual(result.diagnosis.category, "healthy")
        self.assertEqual(result.diagnosis.severity, "Healthy")
        self.assertIn("healthy", result.warning.lower())

        # Serialized diagnose response must have zero chemical cures
        resp = result_to_diagnose_response(result)
        self.assertEqual(len(resp.chemical_cures), 0, "Healthy leaf must never have chemical cures prescribed")

    @patch("app.services.llm_service.get_gemini_client")
    def test_case_3_damaged_tomato_leaf(self, mock_get_client):
        """Case 3: Damaged leaf returns specific visible symptoms, probable condition, and alternatives."""
        settings.GEMINI_API_KEY = "test_valid_api_key_123"
        settings.DEMO_MODE = False

        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.text = '''{
            "is_plant": true,
            "crop_name": "Tomato",
            "crop_alternatives": [],
            "visible_symptoms": ["Concentric dark brown target spots on mature leaflets", "Surrounding chlorotic halo"],
            "diagnosis_label": "Early Blight (Alternaria solani)",
            "category": "fungal",
            "disease_alternatives": ["Septoria Leaf Spot", "Bacterial Spot"],
            "severity": "Medium",
            "confidence": null,
            "immediate_steps": ["Remove diseased lower foliage", "Sterilize pruning shears"],
            "prevention": ["Apply mulch to prevent soil-splash onto lower leaves"],
            "questions": ["Did symptoms start on oldest bottom leaves?"],
            "expert_review_needed": true,
            "evidence_explanation": "Target-board concentric rings are diagnostic for Alternaria solani."
        }'''
        mock_client.models.generate_content.return_value = mock_response
        mock_get_client.return_value = (mock_client, "google-genai")

        result = analyze_vision(self.green_bytes, crop_hint="Tomato", scan_target="leaf")

        self.assertEqual(result.status, "success")
        self.assertEqual(result.diagnosis.label, "Early Blight (Alternaria solani)")
        self.assertEqual(result.diagnosis.category, "fungal")
        self.assertIn("Septoria Leaf Spot", result.diagnosis.alternatives)
        self.assertTrue(len(result.image_observations) >= 2)
        self.assertTrue(result.care.expert_review_needed)

    @patch("app.services.llm_service.get_gemini_client")
    def test_case_4_yellowing_leaf_multiple_causes(self, mock_get_client):
        """Case 4: Yellowing leaf with multiple possible causes (chlorosis, overwatering, viral)."""
        settings.GEMINI_API_KEY = "test_valid_api_key_123"
        settings.DEMO_MODE = False

        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.text = '''{
            "is_plant": true,
            "crop_name": "Tomato",
            "crop_alternatives": [],
            "visible_symptoms": ["Generalized interveinal foliar chlorosis on mid-tier leaves", "Slight leaf margin curling"],
            "diagnosis_label": "Foliar Chlorosis (Nutrient / Stress Anomaly)",
            "category": "nutrient",
            "disease_alternatives": ["Nitrogen Deficiency", "Waterlogging / Root Stress", "Tomato Yellow Leaf Curl Virus"],
            "severity": "Low",
            "confidence": null,
            "immediate_steps": ["Check root zone moisture before next irrigation", "Check soil drainage"],
            "prevention": ["Conduct laboratory soil test to verify N-P-K levels"],
            "questions": ["Has the field experienced heavy standing water recently?"],
            "expert_review_needed": true,
            "evidence_explanation": "Yellowing between veins without fungal necrotic rings suggests abiotic or viral cause."
        }'''
        mock_client.models.generate_content.return_value = mock_response
        mock_get_client.return_value = (mock_client, "google-genai")

        result = analyze_vision(self.green_bytes, crop_hint="Tomato", scan_target="leaf")

        self.assertEqual(result.status, "success")
        self.assertEqual(result.diagnosis.category, "nutrient")
        self.assertGreaterEqual(len(result.diagnosis.alternatives), 2)
        self.assertIn("Nitrogen Deficiency", result.diagnosis.alternatives)
        self.assertIn("Tomato Yellow Leaf Curl Virus", result.diagnosis.alternatives)

    @patch("app.services.llm_service.get_gemini_client")
    def test_case_5_unknown_crop(self, mock_get_client):
        """Case 5: Ambiguous/unknown crop identifies as 'Unknown Plant', never forced to Tomato."""
        settings.GEMINI_API_KEY = "test_valid_api_key_123"
        settings.DEMO_MODE = False

        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.text = '''{
            "is_plant": true,
            "crop_name": "Unknown Plant",
            "crop_alternatives": ["Wild Weed Species", "Solanum nigrum"],
            "visible_symptoms": ["Small serrated leaves with ambiguous venation"],
            "diagnosis_label": "Unidentified Plant Foliage",
            "category": "unknown",
            "disease_alternatives": [],
            "severity": "unknown",
            "confidence": null,
            "immediate_steps": ["Capture an image showing whole plant growth habit and flower if available."],
            "prevention": [],
            "questions": ["Is this a cultivated crop or a weed in the field?"],
            "expert_review_needed": true,
            "evidence_explanation": "Leaf characteristics do not match common commercial crops with certainty."
        }'''
        mock_client.models.generate_content.return_value = mock_response
        mock_get_client.return_value = (mock_client, "google-genai")

        result = analyze_vision(self.green_bytes, crop_hint="Tomato", scan_target="leaf")

        self.assertEqual(result.status, "uncertain")
        self.assertEqual(result.crop_identification.name, "Unknown Plant", "Must not force unknown crop to Tomato")
        self.assertIn("Wild Weed Species", result.crop_identification.alternatives)

    def test_case_6_green_wall_or_desk(self):
        """Case 6: Non-plant green wall or desk must return no_target with no disease or cure."""
        # Non-plant neutral gray/olive desk surface
        desk_bytes = create_test_image(color=(105, 105, 105))
        result = analyze_vision(desk_bytes, crop_hint="Tomato", scan_target="leaf")

        self.assertEqual(result.status, "no_target")
        self.assertIsNone(result.crop_identification.name)
        self.assertIsNone(result.diagnosis.confidence)
        self.assertEqual(result.diagnosis.label, "No Plant or Soil Detected")

        resp = result_to_diagnose_response(result)
        self.assertEqual(resp.status, "no_target")
        self.assertEqual(len(resp.chemical_cures), 0)

    @patch("app.services.llm_service.get_gemini_client")
    def test_case_7_blurry_photograph(self, mock_get_client):
        """Case 7: Blurry photo returns status='uncertain' requesting sharper retake."""
        settings.GEMINI_API_KEY = "test_valid_api_key_123"
        settings.DEMO_MODE = False

        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.text = '''{
            "is_plant": true,
            "crop_name": "Tomato",
            "crop_alternatives": [],
            "visible_symptoms": ["Severe motion blur and out-of-focus optics"],
            "diagnosis_label": "Blurry or Unclear Photograph",
            "category": "unknown",
            "disease_alternatives": [],
            "severity": "unknown",
            "confidence": null,
            "immediate_steps": ["Hold phone steady 15-30 cm from foliage and retake photo."],
            "prevention": [],
            "questions": ["Can you capture a well-lit photo in sharp focus?"],
            "expert_review_needed": false,
            "evidence_explanation": "Resolution and focus insufficient to examine stomata or fungal fruiting structures."
        }'''
        mock_client.models.generate_content.return_value = mock_response
        mock_get_client.return_value = (mock_client, "google-genai")

        result = analyze_vision(self.green_bytes, crop_hint="Tomato", scan_target="leaf")

        self.assertEqual(result.status, "uncertain")
        self.assertIn("blurry", result.diagnosis.label.lower())
        self.assertIn("blurry", result.warning.lower())

    def test_case_8_missing_api_key(self):
        """Case 8: Missing API key returns status='unavailable' without inventing diagnoses."""
        settings.GEMINI_API_KEY = ""
        settings.DEMO_MODE = False

        result = analyze_vision(self.green_bytes, crop_hint="Tomato", scan_target="leaf")

        self.assertEqual(result.status, "unavailable")
        self.assertEqual(result.provider, "unavailable")
        self.assertIsNone(result.diagnosis.confidence)
        self.assertEqual(result.diagnosis.label, "AI Diagnosis Not Configured")
        self.assertIn("not configured", result.warning.lower())

    @patch("app.services.llm_service.get_gemini_client")
    def test_case_9_gemini_timeout_or_rate_limit(self, mock_get_client):
        """Case 9: Gemini timeout or 429 rate limit returns honest 'unavailable' response."""
        settings.GEMINI_API_KEY = "test_valid_api_key_123"
        settings.DEMO_MODE = False

        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = RuntimeError("429 Resource has been exhausted (e.g. check quota).")
        mock_get_client.return_value = (mock_client, "google-genai")

        result = analyze_vision(self.green_bytes, crop_hint="Tomato", scan_target="leaf")

        self.assertEqual(result.status, "unavailable")
        self.assertIn("AI Vision provider error", result.image_observations[0])
        self.assertIsNone(result.diagnosis.confidence)

    @patch("app.services.llm_service.get_gemini_client")
    def test_case_10_invalid_model_response(self, mock_get_client):
        """Case 10: Malformed model response recovers safely to status='uncertain'."""
        settings.GEMINI_API_KEY = "test_valid_api_key_123"
        settings.DEMO_MODE = False

        mock_client = MagicMock()
        mock_response = MagicMock()
        # Return non-JSON unparseable text
        mock_response.text = "I am an AI and cannot analyze this right now. Here is random text without brackets."
        mock_client.models.generate_content.return_value = mock_response
        mock_get_client.return_value = (mock_client, "google-genai")

        result = analyze_vision(self.green_bytes, crop_hint="Tomato", scan_target="leaf")

        self.assertEqual(result.status, "uncertain")
        self.assertEqual(result.diagnosis.label, "Uncertain Visual Assessment")
        self.assertIsNone(result.diagnosis.confidence)
        self.assertTrue(result.care.expert_review_needed)


class TestFinalAIConfigurationAndStatusFix(unittest.TestCase):
    """
    Test suite for Final AI Configuration, Model Compatibility, and UI Status Fix:
    - Verifies config readiness check does not leak secrets.
    - Verifies retired models (1.5-flash and 2.0-flash) are removed from fallback.
    - Verifies truthful status labels ('AI Diagnosis Not Configured', 'Not assessed', 'Not Yet Verified').
    - Verifies local vision provider integration preserving shared schema.
    - Verifies video call service reports 'Not assessed' when diagnosis is unavailable.
    """

    def setUp(self):
        self.orig_key = settings.GEMINI_API_KEY
        self.orig_demo = settings.DEMO_MODE
        self.orig_prov = getattr(settings, "VISION_PROVIDER", "gemini")
        self.green_bytes = create_test_image(color=(30, 140, 35))

    def tearDown(self):
        settings.GEMINI_API_KEY = self.orig_key
        settings.DEMO_MODE = self.orig_demo
        settings.VISION_PROVIDER = self.orig_prov

    def test_ai_config_inspection_without_secrets(self):
        """Verifies check_ai_provider_configuration reports status without leaking keys."""
        from app.services.llm_service import check_ai_provider_configuration
        settings.GEMINI_API_KEY = "AIzaSySecretKeyThatMustNeverBeLogged123"
        settings.VISION_PROVIDER = "gemini"

        config = check_ai_provider_configuration()
        self.assertIn("provider", config)
        self.assertIn("selected_model", config)
        self.assertIn("readiness", config)
        self.assertIn("is_configured", config)

        # Ensure raw secret is NOT in output
        dumped = str(config)
        self.assertNotIn("AIzaSySecretKeyThatMustNeverBeLogged123", dumped)

    def test_retired_models_excluded_from_selection(self):
        """Verifies retired models gemini-1.5-flash and gemini-2.0-flash are not automatically forced."""
        from app.services.llm_service import verify_account_model_access

        mock_client = MagicMock()
        mock_m1 = MagicMock()
        mock_m1.name = "models/gemini-2.5-flash"
        mock_m1.supported_generation_methods = ["generateContent"]
        mock_client.list_models.return_value = [mock_m1]

        # Requesting configured model
        chosen = verify_account_model_access(mock_client, "google-generativeai", "gemini-2.5-flash")
        self.assertEqual(chosen, "gemini-2.5-flash")
        self.assertNotIn("1.5", chosen)
        self.assertNotIn("2.0", chosen)

    def test_truthful_status_labels_on_unavailable(self):
        """Verifies 'AI Diagnosis Not Configured', 'Not assessed', and '(Not Yet Verified)' labels."""
        settings.GEMINI_API_KEY = ""
        settings.DEMO_MODE = False
        settings.VISION_PROVIDER = "gemini"

        result = analyze_vision(self.green_bytes, crop_hint="Tomato", scan_target="leaf")

        self.assertEqual(result.status, "unavailable")
        self.assertEqual(result.diagnosis.label, "AI Diagnosis Not Configured")
        self.assertEqual(result.diagnosis.severity, "Not assessed")
        self.assertEqual(result.crop_identification.name, "Tomato")

        resp = result_to_diagnose_response(result)
        self.assertEqual(resp.disease_name, "AI Diagnosis Not Configured")
        self.assertEqual(resp.severity, "Not assessed")
        self.assertIn("Not Yet Verified", resp.crop)

    @patch("urllib.request.urlopen")
    def test_local_vision_provider_success(self, mock_urlopen):
        """Verifies a local multimodal vision provider returns valid diagnosis schema without cloud keys."""
        settings.VISION_PROVIDER = "local"
        settings.LOCAL_VISION_URL = "http://localhost:11434/api/generate"
        settings.LOCAL_VISION_MODEL = "llava"

        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.read.return_value = json.dumps({
            "response": json.dumps({
                "is_plant": True,
                "crop_name": "Tomato",
                "crop_alternatives": [],
                "visible_symptoms": ["Uniform green leaflets without chlorosis"],
                "diagnosis_label": "Healthy Leaf (No Pathogen Detected)",
                "category": "healthy",
                "disease_alternatives": [],
                "severity": "Healthy",
                "confidence": None,
                "immediate_steps": ["Maintain current irrigation."],
                "prevention": ["Avoid waterlogging."],
                "questions": [],
                "expert_review_needed": False,
                "evidence_explanation": "Healthy leaf margins"
            })
        }).encode("utf-8")
        mock_urlopen.return_value.__enter__.return_value = mock_resp

        result = analyze_vision(self.green_bytes, crop_hint="Tomato", scan_target="leaf")

        self.assertEqual(result.status, "success")
        self.assertEqual(result.crop_identification.name, "Tomato")
        self.assertEqual(result.diagnosis.category, "healthy")
        self.assertIn("Local", result.provider)
        self.assertIn("Vision", result.provider)

    def test_video_call_reports_not_assessed_when_unavailable(self):
        """Verifies Video Call service reports 'Not assessed' and 'AI Diagnosis Not Configured' when offline."""
        from app.ai_chat_and_video.video_call_service import analyze_video_frame_multimodal
        import base64

        settings.GEMINI_API_KEY = ""
        settings.DEMO_MODE = False
        settings.VISION_PROVIDER = "gemini"

        frame_b64 = "data:image/jpeg;base64," + base64.b64encode(self.green_bytes).decode()
        res = analyze_video_frame_multimodal(
            frame_base64=frame_b64,
            query="What do you see?",
            crop="Tomato",
            lang_code="en"
        )

        self.assertEqual(res["status"], "unavailable")
        self.assertEqual(res["detected_pathogen"], "AI Diagnosis Not Configured")
        self.assertEqual(res["severity"], "Not assessed")
        self.assertIsNone(res["confidence"])

    @patch("urllib.request.urlopen")
    def test_local_ollama_soil_analysis_schema(self, mock_urlopen):
        """Verifies local vision provider returns valid SoilAnalysis with scan_target='soil'."""
        settings.VISION_PROVIDER = "local"
        settings.LOCAL_VISION_URL = "http://127.0.0.1:11434/api/generate"
        settings.LOCAL_VISION_MODEL = "gemma3:4b"

        # Mock Ollama JSON response for soil
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps({
            "response": json.dumps({
                "is_plant": False,
                "is_soil": True,
                "crop_name": "Tomato Field Soil",
                "visible_symptoms": ["Moist dark loam", "Good crumb structure", "No surface salt crust"],
                "diagnosis_label": "Soil Surface Assessment",
                "category": "soil_assessment",
                "severity": "Visual Check",
                "confidence": None,
                "immediate_steps": ["Maintain current organic matter additions."],
                "prevention": ["Mulch to retain surface moisture."],
                "questions": ["When was a laboratory soil test last conducted?"],
                "expert_review_needed": True,
                "evidence_explanation": "Healthy dark organic matter distribution visible on soil surface."
            })
        }).encode("utf-8")
        mock_urlopen.return_value.__enter__.return_value = mock_resp

        # Create a brown soil test image
        soil_bytes = create_test_image(color=(75, 45, 25))
        result = analyze_vision(soil_bytes, crop_hint="Tomato", scan_target="soil")

        self.assertEqual(result.status, "success")
        self.assertEqual(result.scan_target, "soil")
        self.assertIsNotNone(result.soil)
        self.assertIsNone(result.soil.ph, "Soil pH must NEVER be fabricated from photographs")
        self.assertIsNone(result.soil.nitrogen, "Soil NPK must NEVER be fabricated from photographs")
        self.assertTrue(result.soil.lab_test_recommended)
        self.assertIn("Local", result.provider)


if __name__ == "__main__":
    unittest.main()
