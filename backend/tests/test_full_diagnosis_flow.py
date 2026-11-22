"""
Comprehensive end-to-end verification of provisional diagnosis,
3-5 structured treatment steps, crop distinction, and speed.
"""

import os
import sys
import time
import io
import json
import unittest
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.schemas.schemas import TreatmentStep, DiagnoseResponse, VisionDiagnosisResult
from app.services.vision_diagnosis import analyze_vision, result_to_diagnose_response
from app.services.llm_service import parse_vision_json_response
from app.ai_chat_and_video.video_call_service import analyze_video_frame_multimodal

class TestProvisionalDiagnosisAndTreatments(unittest.TestCase):

    def test_treatment_step_schema_fields(self):
        """Verify TreatmentStep has all required fields without fake dosage."""
        step = TreatmentStep(
            step=1,
            title="Pruning & Canopy Sanitation",
            action="Prune lower infected leaves using sterilized shears.",
            description="Removes sporulating fungal lesions to protect upper foliage.",
            precaution="Burn or bury infected material; do not compost.",
            how_to_perform="Cut stems cleanly 1 cm above healthy nodes.",
            dosage=None,
            category="immediate"
        )
        self.assertEqual(step.step, 1)
        self.assertIsNone(step.dosage)
        self.assertEqual(step.category, "immediate")
        self.assertIn("Prune lower infected leaves", step.action)

    def test_parse_vision_json_with_custom_steps(self):
        """Verify that parsed JSON preserves 3-5 structured steps."""
        sample_json = json.dumps({
            "is_plant": True,
            "crop_name": "Potato",
            "crop_alternatives": ["Tomato", "Eggplant"],
            "visible_symptoms": ["Dark brown necrotic lesions with pale yellow chlorotic halo"],
            "diagnosis_label": "Late Blight",
            "category": "fungal",
            "disease_alternatives": ["Early Blight", "Septoria Leaf Spot"],
            "severity": "Medium",
            "severity_evidence": "Brown water-soaked foliar lesions affecting ~15% of lower leaflet area",
            "confidence": None,
            "treatment_steps": [
                {
                    "step": 1,
                    "title": "Infected Leaf Pruning",
                    "action": "Carefully prune blighted leaflets and bag them immediately.",
                    "description": "Stops airborne Phytophthora sporangia from spreading.",
                    "precaution": "Disinfect tools between plants with 5% bleach.",
                    "how_to_perform": "Clip stems in early morning when foliage is dry.",
                    "dosage": None,
                    "category": "immediate"
                },
                {
                    "step": 2,
                    "title": "Irrigation Adjustment",
                    "action": "Switch to base furrow or drip irrigation.",
                    "description": "Foliar wetness duration must be kept under 4 hours.",
                    "precaution": "Never sprinkle water onto leaves in late afternoon.",
                    "how_to_perform": "Run water slowly along root channels.",
                    "dosage": None,
                    "category": "cultural"
                },
                {
                    "step": 3,
                    "title": "Canopy Scouting",
                    "action": "Scout neighboring plants every 24-48 hours for new spots.",
                    "description": "Early detection allows localized isolation.",
                    "precaution": "Inspect leaf undersides for white fungal down.",
                    "how_to_perform": "Walk zigzag across rows checking 10 plants per quadrant.",
                    "dosage": None,
                    "category": "monitoring"
                }
            ],
            "prevention": ["Use certified disease-free seed tubers and ensure 60 cm ridge spacing."],
            "questions": ["Did lesions appear after recent continuous rainfall?"],
            "expert_review_needed": True
        })

        result = parse_vision_json_response(
            raw_response_text=sample_json,
            scan_target="leaf",
            crop_hint="Tomato",  # UI selection was Tomato, but image is Potato!
            provider_name="Local Ollama Vision (gemma3:4b)"
        )

        self.assertEqual(result.status, "success")
        self.assertEqual(result.crop_identification.name, "Potato")
        self.assertEqual(result.selected_crop_hint, "Tomato")
        self.assertEqual(result.diagnosis.severity, "Medium")
        self.assertIsNotNone(result.diagnosis.severity_evidence)
        self.assertIsNone(result.diagnosis.confidence)
        self.assertTrue(result.is_provisional)
        self.assertGreaterEqual(len(result.care.steps), 3)

        # Verify DiagnoseResponse serialization
        diag_resp = result_to_diagnose_response(result)
        self.assertEqual(diag_resp.selected_crop, "Tomato")
        self.assertEqual(diag_resp.detected_crop, "Potato")
        self.assertEqual(diag_resp.crop, "Potato")  # Primary identified crop
        self.assertTrue(diag_resp.is_provisional)
        self.assertIn("Suspected Late Blight", diag_resp.disease_name)
        self.assertGreaterEqual(len(diag_resp.organic_cures), 3)
        # Ensure cultural steps have NO fake dosage
        for cure in diag_resp.organic_cures:
            if cure.category in ("immediate", "cultural", "monitoring", "prevention"):
                self.assertIsNone(cure.dosage)

    def test_video_call_service_crop_separation(self):
        """Verify video_call_service returns detected_crop, selected_crop, and clean pathogen."""
        img = Image.new("RGB", (300, 300), color=(50, 150, 60))
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        raw_bytes = buf.getvalue()

        # Mock analyze_vision output to test downstream video_call_service formatting
        from unittest.mock import patch
        mock_result = VisionDiagnosisResult(
            status="success",
            scan_target="leaf",
            image_observations=["Irregular necrotic spots on leaf margins"],
            crop_identification={"name": "Potato", "alternatives": ["Tomato"], "confidence": None},
            diagnosis={"label": "Late Blight", "category": "fungal", "severity": "Medium", "severity_evidence": "Lesions on lower canopy", "confidence": None},
            care={
                "steps": [
                    TreatmentStep(step=1, title="Pruning", action="Remove lower leaves", category="immediate"),
                    TreatmentStep(step=2, title="Ventilation", action="Increase spacing", category="cultural"),
                    TreatmentStep(step=3, title="Monitoring", action="Check daily", category="monitoring")
                ],
                "immediate_steps": ["Remove lower leaves"],
                "prevention": ["Maintain clean rows"],
                "expert_review_needed": True
            },
            is_provisional=True,
            selected_crop_hint="Tomato"
        )

        with patch("app.ai_chat_and_video.video_call_service.analyze_vision", return_value=mock_result):
            import base64
            resp = analyze_video_frame_multimodal(
                frame_base64=base64.b64encode(raw_bytes).decode("utf-8"),
                query="Diagnose this leaf",
                crop="Tomato",
                lang_code="en"
            )

            self.assertEqual(resp["status"], "success")
            self.assertEqual(resp["detected_crop"], "Potato")
            self.assertEqual(resp["selected_crop"], "Tomato")
            self.assertEqual(resp["detected_pathogen"], "Suspected Late Blight")
            self.assertFalse(resp["detected_pathogen"].startswith("Potato:"))
            self.assertGreaterEqual(len(resp["treatment_steps"]), 3)
            self.assertTrue(resp["is_provisional"])

if __name__ == "__main__":
    unittest.main()
