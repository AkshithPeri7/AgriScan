"""
Test Suite: Visual Severity Scoring (0-4 Grading) and Complete Organic Care Plan.
Verifies explainable visual severity calculation, category detection robustness,
3-5 structured treatment steps with action_type, and history persistence.
"""

import json
import unittest
from unittest.mock import MagicMock
from app.schemas.schemas import (
    TreatmentStep,
    CropIdentification,
    DiagnosisDetail,
    CarePlan,
    VisionDiagnosisResult,
    DiagnoseResponse,
    VideoChatResponse,
    ScanHistoryItem
)
from app.services.llm_service import (
    calculate_visual_severity,
    parse_vision_json_response
)
from app.services.vision_diagnosis import result_to_diagnose_response


class TestVisualSeverityAndOrganicCare(unittest.TestCase):

    def test_visual_severity_healthy(self):
        """Healthy leaves receive grade 0/4 with 'No obvious visible damage'."""
        score, grade, label = calculate_visual_severity(
            severity_str="Healthy",
            symptoms=[],
            evidence="Healthy green leaf tissue",
            is_healthy=True,
            is_assessable=True,
            category="healthy"
        )
        self.assertEqual(score, 0)
        self.assertEqual(grade, "0/4")
        self.assertEqual(label, "No obvious visible damage")

    def test_visual_severity_low(self):
        """Low severity symptoms receive grade 1/4 with '<10% leaf area'."""
        score, grade, label = calculate_visual_severity(
            severity_str="Low",
            symptoms=["Isolated tiny chlorotic spots on margin"],
            evidence="Mild symptoms covering less than 5% of leaf",
            is_healthy=False,
            is_assessable=True,
            category="fungal"
        )
        self.assertEqual(score, 1)
        self.assertEqual(grade, "1/4")
        self.assertIn("<10% leaf area", label)

    def test_visual_severity_medium(self):
        """Medium severity symptoms receive grade 2/4 with '10-35% leaf area'."""
        score, grade, label = calculate_visual_severity(
            severity_str="Medium",
            symptoms=["Multiple circular lesions", "Early concentric rings"],
            evidence="Moderate foliar lesions occupying about 20% leaf area",
            is_healthy=False,
            is_assessable=True,
            category="fungal"
        )
        self.assertEqual(score, 2)
        self.assertEqual(grade, "2/4")
        self.assertIn("10–35% leaf area", label)

    def test_visual_severity_high(self):
        """High severity symptoms receive grade 3/4 with '35-65% leaf area'."""
        score, grade, label = calculate_visual_severity(
            severity_str="High",
            symptoms=["Coalescing water-soaked dark lesions", "Severe blight"],
            evidence="Large coalescing blighted patches spreading across blade",
            is_healthy=False,
            is_assessable=True,
            category="fungal"
        )
        self.assertEqual(score, 3)
        self.assertEqual(grade, "3/4")
        self.assertIn("35–65% leaf area", label)

    def test_visual_severity_very_extensive(self):
        """Critical necrosis / collapse receives grade 4/4 with '>65% leaf area'."""
        score, grade, label = calculate_visual_severity(
            severity_str="Critical",
            symptoms=["Tissue collapse", "Widespread necrosis", "Complete defoliation"],
            evidence="Severe tissue collapse with total necrosis across >65% canopy",
            is_healthy=False,
            is_assessable=True,
            category="fungal"
        )
        self.assertEqual(score, 4)
        self.assertEqual(grade, "4/4")
        self.assertIn(">65% leaf area", label)

    def test_visual_severity_unassessable(self):
        """Blurry or inconclusive photos return score=None and 'Not assessable'."""
        score, grade, label = calculate_visual_severity(
            severity_str="unknown",
            symptoms=["Blurry image"],
            evidence=None,
            is_healthy=False,
            is_assessable=False,
            category="unknown"
        )
        self.assertIsNone(score)
        self.assertEqual(grade, "Not assessable")
        self.assertIn("not assessable", label.lower())

    def test_category_disease_maps_to_fungal(self):
        """
        When Ollama returns category='Disease', it must NOT be classified as unknown.
        It should map to a valid foliar condition and generate 5 structured steps.
        """
        raw_json = json.dumps({
            "is_plant": True,
            "crop_name": "Potato",
            "crop_alternatives": ["Tomato"],
            "visible_symptoms": ["Dark water-soaked lesions", "Leaf discoloration"],
            "diagnosis_label": "Late Blight",
            "category": "Disease",
            "disease_alternatives": ["Early Blight"],
            "severity": "Medium",
            "severity_evidence": "Multiple necrotic patches on lower leaves",
            "confidence": None,
            "immediate_steps": [
                "Prune blighted leaves with clean shears.",
                "Switch to furrow irrigation to keep foliage dry."
            ],
            "prevention": ["Avoid overhead irrigation."],
            "questions": ["How long have these lesions been present?"],
            "expert_review_needed": True
        })

        result = parse_vision_json_response(raw_json, scan_target="leaf", crop_hint="Tomato", provider_name="TestProvider")

        self.assertEqual(result.status, "success")
        self.assertEqual(result.crop_identification.name, "Potato")
        self.assertEqual(result.diagnosis.category, "fungal")
        self.assertEqual(result.visual_severity_score, 2)
        self.assertEqual(result.visual_severity_grade, "2/4")
        self.assertIn("10–35%", result.visual_severity_label)

        # Must have at least 5 structured steps
        self.assertGreaterEqual(len(result.care.steps), 5)

        # Check action_type and absence of dummy dosages on cultural steps
        for step in result.care.steps:
            self.assertIn(step.action_type, ["curative", "preventative", "supportive"])
            self.assertIn(step.category, ["immediate", "cultural", "monitoring", "prevention", "professional"])
            self.assertIsNotNone(step.title)
            self.assertIsNotNone(step.description)
            self.assertIsNotNone(step.how_to_perform)
            self.assertIsNotNone(step.precaution)
            # Cultural and sanitation steps must NOT have fake chemical dosages
            self.assertIsNone(step.dosage)

    def test_result_to_diagnose_response_preserves_score_and_steps(self):
        """DiagnoseResponse carries visual_severity_score, grade, label, and full organic_cures."""
        raw_json = json.dumps({
            "is_plant": True,
            "crop_name": "Potato",
            "visible_symptoms": ["Extensive foliar blight"],
            "diagnosis_label": "Potato Late Blight",
            "category": "fungal",
            "severity": "High",
            "confidence": None,
            "immediate_steps": ["Prune severely infected leaves."],
            "prevention": ["Crop rotation with non-solanaceous crops."],
            "expert_review_needed": True
        })

        res = parse_vision_json_response(raw_json, scan_target="leaf", crop_hint="Tomato", provider_name="TestProvider")
        diagnose_resp = result_to_diagnose_response(res, scan_id="scn_test_1")

        self.assertEqual(diagnose_resp.visual_severity_score, 3)
        self.assertEqual(diagnose_resp.visual_severity_grade, "3/4")
        self.assertIn("35–65%", diagnose_resp.visual_severity_label)
        self.assertIsNone(diagnose_resp.confidence)
        self.assertGreaterEqual(len(diagnose_resp.organic_cures), 5)
        self.assertEqual(diagnose_resp.crop, "Potato")
        self.assertEqual(diagnose_resp.selected_crop, "Tomato")
        self.assertEqual(diagnose_resp.detected_crop, "Potato")

    def test_video_chat_response_schema_compatibility(self):
        """VideoChatResponse accepts visual_severity_score, grade, label, and treatment_steps."""
        step = TreatmentStep(
            step=1,
            title="Sanitation",
            action="Prune affected leaves",
            description="Removes pathogen source",
            how_to_perform="Use sterilized shears",
            precaution="Bury cuttings outside field",
            category="immediate",
            action_type="curative"
        )
        resp = VideoChatResponse(
            spoken_response="Visible symptoms suggest Potato Late Blight.",
            detected_pathogen="Potato: Late Blight",
            detected_crop="Potato",
            selected_crop="Tomato",
            severity="Medium",
            visual_severity_score=2,
            visual_severity_grade="2/4",
            visual_severity_label="Moderate visible damage (10–35% leaf area)",
            treatment_steps=[step]
        )
        self.assertEqual(resp.visual_severity_score, 2)
        self.assertEqual(resp.visual_severity_grade, "2/4")
        self.assertEqual(len(resp.treatment_steps), 1)
        self.assertEqual(resp.treatment_steps[0].action_type, "curative")


if __name__ == "__main__":
    unittest.main()
