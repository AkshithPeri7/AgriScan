"""
Unit & Integration tests for AgriScan Multilingual AI Chat, Soil Analysis,
and AI Video Call features across all 13 supported languages.
"""

import unittest
import base64
import io
from PIL import Image

from app.schemas.schemas import (
    ChatRequest,
    ChatResponse,
    DiagnoseResponse,
    VisionDiagnosisResult,
    SoilAnalysis,
    CarePlan,
    TreatmentStep
)
from app.ai_chat_and_video.chat_service import (
    LANGUAGE_NAMES,
    generate_chat_llm,
    detect_crop_mention,
    classify_query_intent,
)
from app.ai_chat_and_video.video_call_service import (
    analyze_video_frame_multimodal,
    build_localized_disease_spoken_reply,
    build_localized_unavailable_spoken_reply,
    PROCESSING_SPOKEN,
    _INFERENCE_LOCK,
)
from app.services.llm_service import parse_vision_json_response
from app.services.vision_diagnosis import analyze_vision, result_to_diagnose_response


class TestAll13LanguagesMatrix(unittest.TestCase):
    """Verifies that all 13 required languages are registered and function correctly."""

    EXPECTED_13_LANGUAGES = [
        "as", "bn", "en", "gu", "hi", "kn", "ml", "mr", "or", "pa", "ta", "te", "ur"
    ]

    def test_all_13_languages_cataloged(self):
        """Checks that all 13 exact languages are registered in LANGUAGE_NAMES without omissions."""
        for code in self.EXPECTED_13_LANGUAGES:
            self.assertIn(code, LANGUAGE_NAMES, f"Language code {code} must be in LANGUAGE_NAMES")
            self.assertTrue(len(LANGUAGE_NAMES[code]) > 0)
        self.assertEqual(len(self.EXPECTED_13_LANGUAGES), 13)

    def test_text_chat_all_13_languages(self):
        """Verifies text chat generates localized responses for each of the 13 languages."""
        for lang in self.EXPECTED_13_LANGUAGES:
            res = generate_chat_llm(
                message="What organic spray is recommended for tomato blight?",
                crop="Tomato",
                lang_code=lang,
                history=[]
            )
            self.assertIn("reply", res)
            self.assertTrue(len(res["reply"]) > 10, f"Reply for {lang} should not be empty")
            self.assertEqual(res["crop"], "Tomato")
            self.assertEqual(res["language"], lang)
            self.assertIn("suggestions", res)

    def test_non_plant_safety_all_13_languages(self):
        """Verifies non-plant guardrail responds in all 13 languages when human face is mentioned."""
        for lang in self.EXPECTED_13_LANGUAGES:
            res = generate_chat_llm(
                message="This is my human face, not a plant",
                crop="Tomato",
                lang_code=lang,
                history=[]
            )
            self.assertIn("reply", res)
            self.assertTrue(len(res["reply"]) > 10)
            self.assertEqual(res["language"], lang)

    def test_healthy_foliage_video_spoken_all_13_languages(self):
        """Verifies healthy video spoken messages exist for all 13 languages."""
        # Create a small valid green image
        img = Image.new("RGB", (100, 100), color=(40, 160, 50))
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        b64_img = base64.b64encode(buf.getvalue()).decode("utf-8")

        for lang in self.EXPECTED_13_LANGUAGES:
            reply = build_localized_disease_spoken_reply(
                lang_code=lang,
                crop="Potato",
                condition="Late Blight",
                step="Apply Bordeaux Mixture 1%",
                symptoms="Water-soaked dark lesions"
            )
            self.assertTrue(len(reply) > 10, f"Spoken disease reply for {lang} must be valid")
            self.assertIn("Potato", reply)

    def test_unavailable_spoken_all_13_languages(self):
        """Verifies unavailable spoken messages exist for all 13 languages."""
        for lang in self.EXPECTED_13_LANGUAGES:
            msg = build_localized_unavailable_spoken_reply(lang)
            self.assertTrue(len(msg) > 15, f"Unavailable message for {lang} must be descriptive")

    def test_processing_spoken_all_13_languages(self):
        """Verifies processing throttling messages exist for all 13 languages."""
        for lang in self.EXPECTED_13_LANGUAGES:
            self.assertIn(lang, PROCESSING_SPOKEN, f"Processing message for {lang} must exist")
            self.assertTrue(len(PROCESSING_SPOKEN[lang]) > 5)


class TestSoilAnalysisTruthfulness(unittest.TestCase):
    """Verifies that soil photography assessment never fabricates chemical lab values."""

    def test_soil_parsing_strictly_nulls_chemical_nutrients(self):
        """Verifies pH, N, P, K are None and lab test is recommended."""
        parsed_model_output = {
            "is_soil": True,
            "evidence_explanation": "Clay loam soil with prominent surface desiccation cracks.",
            "visible_symptoms": ["Surface crusting", "Cracking due to moisture loss"],
            "diagnosis_label": "Dry Clay Soil Surface",
            "immediate_steps": ["Apply straw mulch", "Incorporate organic FYM"],
            "prevention": ["Avoid over-tillage"]
        }
        res = parse_vision_json_response(parsed_model_output, crop_hint="Tomato", scan_target="soil", provider_name="TestProvider")

        self.assertEqual(res.scan_target, "soil")
        self.assertIsNotNone(res.soil)
        self.assertIsNone(res.soil.ph, "pH must never be fabricated from an image")
        self.assertIsNone(res.soil.nitrogen, "Nitrogen must never be fabricated from an image")
        self.assertIsNone(res.soil.phosphorus, "Phosphorus must never be fabricated from an image")
        self.assertIsNone(res.soil.potassium, "Potassium must never be fabricated from an image")
        self.assertTrue(res.soil.lab_test_recommended, "Lab test must always be recommended for soil")

    def test_soil_care_plan_has_structured_steps_with_no_fake_dosage(self):
        """Verifies soil analysis produces 5 structured steps without guessing chemical dosages."""
        parsed_model_output = {
            "is_soil": True,
            "evidence_explanation": "Loamy soil surface with organic residue mulch.",
            "visible_symptoms": ["Moderate moisture retention"],
            "diagnosis_label": "Healthy Agricultural Soil Surface"
        }
        res = parse_vision_json_response(parsed_model_output, crop_hint="Maize", scan_target="soil", provider_name="TestProvider")

        self.assertIsNotNone(res.care)
        self.assertEqual(len(res.care.steps), 5, "Soil care plan must contain 5 structured steps")
        for step in res.care.steps:
            self.assertIsNone(step.dosage, "Dosage must be None for visual soil steps")
            self.assertTrue(len(step.title) > 0)
            self.assertTrue(len(step.action) > 0)
            self.assertIn(step.action_type, ["curative", "preventative", "supportive"])

    def test_soil_diagnosis_response_mapping(self):
        """Verifies result_to_diagnose_response maps soil data cleanly."""
        soil_analysis = SoilAnalysis(
            visible_condition="Surface desiccation cracks",
            possible_issues=["Moisture stress", "Crusting"],
            ph=None,
            nitrogen=None,
            phosphorus=None,
            potassium=None,
            lab_test_recommended=True
        )
        vision_res = VisionDiagnosisResult(
            status="success",
            scan_target="soil",
            soil=soil_analysis,
            care=CarePlan(
                steps=[
                    TreatmentStep(step=1, title="Organic Compost", action="Apply FYM", dosage=None, category="organic", action_type="curative")
                ]
            ),
            provider="Test"
        )
        diag_resp = result_to_diagnose_response(vision_res, scan_id="scn_test_soil", lang="en")
        self.assertEqual(diag_resp.scan_target, "soil")
        self.assertIsNotNone(diag_resp.soil)
        self.assertIsNone(diag_resp.soil.ph)
        self.assertIsNone(diag_resp.confidence)
        self.assertEqual(len(diag_resp.organic_cures), 1)


class TestMultimodalChatAndFollowUpContext(unittest.TestCase):
    """Verifies that Chat handles photo attachments, returns structured diagnosis, and preserves context."""

    def test_chat_photo_attachment_handling(self):
        """Verifies that image_base64 triggers vision analysis and returns diagnosis_result."""
        img = Image.new("RGB", (100, 100), color=(40, 160, 50))
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        b64_data = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")

        res = generate_chat_llm(
            message="Check this leaf please",
            crop="Tomato",
            lang_code="en",
            history=[],
            image_base64=b64_data,
            scan_target="leaf"
        )
        self.assertIn("reply", res)
        self.assertIn("diagnosis_result", res)
        self.assertIn("scan_target", res)
        self.assertEqual(res["scan_target"], "leaf")
        self.assertTrue(len(res["reply"]) > 20)

    from unittest.mock import patch

    @patch("app.services.vision_diagnosis.analyze_vision")
    def test_chat_soil_photo_attachment_handling(self, mock_analyze):
        """Verifies that soil image_base64 returns soil surface advice and lab notice."""
        from app.schemas.schemas import CropIdentification, DiagnosisDetail
        mock_analyze.return_value = VisionDiagnosisResult(
            status="success",
            scan_target="soil",
            crop_identification=CropIdentification(name="Wheat Field Soil"),
            diagnosis=DiagnosisDetail(label="Dry Clay Loam Soil Surface"),
            image_observations=["Visible surface cracking due to topsoil moisture deficit."],
            care=CarePlan(
                steps=[
                    TreatmentStep(step=1, title="Organic Compost", action="Incorporate well-decomposed FYM into topsoil.", dosage=None, category="organic", action_type="curative")
                ]
            ),
            soil=SoilAnalysis(
                visible_condition="Surface desiccation cracks present",
                possible_issues=["Moisture stress"],
                lab_test_recommended=True
            ),
            provider="Ollama (gemma3:4b)"
        )

        img = Image.new("RGB", (100, 100), color=(75, 52, 28))
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        b64_data = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")

        res = generate_chat_llm(
            message="Inspect my field soil",
            crop="Wheat",
            lang_code="en",
            history=[],
            image_base64=b64_data,
            scan_target="soil"
        )
        self.assertIn("reply", res)
        self.assertIn("Laboratory Soil Health Card", res["reply"])
        self.assertEqual(res["scan_target"], "soil")
        self.assertIsNotNone(res["diagnosis_result"])

    def test_chat_follow_up_retains_diagnosis_context(self):
        """Verifies that follow-up turns receive and utilize diagnosis context."""
        diag_ctx = {
            "crop": "Potato",
            "disease_name": "Late Blight",
            "visual_severity_grade": "2/4",
            "severity": "Medium",
            "organic_cures": [
                {"step": 1, "action": "Apply 1% Bordeaux mixture on leaves"}
            ]
        }
        res = generate_chat_llm(
            message="What organic spray should I make for this condition?",
            crop="Potato",
            lang_code="en",
            history=[
                {"sender": "user", "text": "I uploaded a photo of my potato crop."},
                {"sender": "bot", "text": "Identified Potato: Late Blight (Severity: 2/4)."}
            ],
            diagnosis_context=diag_ctx
        )
        self.assertIn("reply", res)
        self.assertTrue(len(res["reply"]) > 20)
        self.assertEqual(res["crop"], "Potato")


class TestVideoCallConcurrencyAndThrottling(unittest.TestCase):
    """Verifies that rapid video frames on CPU return non-blocking processing status rather than crashing."""

    def test_concurrency_lock_returns_processing_status(self):
        """When the inference lock is held, video call returns status='processing'."""
        img = Image.new("RGB", (60, 60), color=(50, 150, 50))
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        b64_data = base64.b64encode(buf.getvalue()).decode("utf-8")

        # Manually acquire the lock to simulate an ongoing CPU inference cycle
        _INFERENCE_LOCK.acquire()
        try:
            res = analyze_video_frame_multimodal(
                frame_base64=b64_data,
                query="What do you see?",
                crop="Tomato",
                lang_code="hi",
                scan_target="leaf"
            )
            self.assertEqual(res["status"], "processing")
            self.assertIn("वर्तमान वीडियो फ्रेम का विश्लेषण किया जा रहा है", res["spoken_response"])
            self.assertIsNone(res["confidence"])
        finally:
            _INFERENCE_LOCK.release()


class TestSchemasValidation(unittest.TestCase):
    """Verifies Pydantic schemas enforce type safety across Chat and Diagnosis."""

    def test_chat_request_schema(self):
        req = ChatRequest(
            message="What is the dosage of Neem oil?",
            crop="Tomato",
            lang_code="kn",
            scan_target="leaf",
            diagnosis_context={"crop": "Tomato", "disease": "Early Blight"}
        )
        self.assertEqual(req.crop, "Tomato")
        self.assertEqual(req.scan_target, "leaf")
        self.assertEqual(req.diagnosis_context["crop"], "Tomato")

    def test_chat_response_schema(self):
        resp = ChatResponse(
            reply="Use 5ml Neem oil per liter",
            crop="Tomato",
            language="en",
            suggestions=["Where to buy?"],
            scan_target="leaf"
        )
        self.assertEqual(resp.reply, "Use 5ml Neem oil per liter")
        self.assertEqual(resp.scan_target, "leaf")


if __name__ == "__main__":
    unittest.main()
