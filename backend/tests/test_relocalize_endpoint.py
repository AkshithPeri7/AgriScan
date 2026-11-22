"""
Test suite for /api/diagnose/relocalize endpoint and 13-language instant re-localization.
"""

import sys
import os
import unittest
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.api.diagnose import relocalize_diagnosis_endpoint
from app.schemas.schemas import DiagnoseRelocalizeRequest, DiagnoseResponse
from app.services.vision_diagnosis import clear_diagnosis_cache

class TestRelocalizeEndpoint(unittest.TestCase):

    def setUp(self):
        clear_diagnosis_cache()

    def test_relocalize_to_hindi(self):
        """Verify /api/diagnose/relocalize translates diagnosis into Hindi immediately."""
        raw_payload = {
            "diagnosis": {
                "scan_id": "test_scn_001",
                "status": "success",
                "scan_target": "leaf",
                "image_observations": ["Compound pinnate leaves with necrotic circular spots"],
                "crop_identification": {
                    "name": "Potato",
                    "alternatives": ["Tomato"],
                    "confidence": None
                },
                "diagnosis": {
                    "label": "Late Blight",
                    "category": "fungal",
                    "alternatives": ["Early Blight"],
                    "severity": "Medium",
                    "severity_score": 2,
                    "severity_grade": "2/4",
                    "severity_label": "2/4 • Moderate (15-30% area)",
                    "confidence": None
                },
                "care": {
                    "immediate_steps": ["Prune affected leaves"],
                    "prevention": ["Crop rotation"],
                    "expert_review_needed": True
                },
                "questions": [],
                "crop": "Potato",
                "selected_crop": "Potato",
                "detected_crop": "Potato",
                "is_provisional": True,
                "visual_severity_score": 2,
                "visual_severity_grade": "2/4",
                "visual_severity_label": "2/4 • Moderate (15-30% area)",
                "provisional_notes": "Visual AI assessment is provisional.",
                "disease_name": "Late Blight",
                "latin_name": "Phytophthora infestans",
                "confidence": None,
                "severity": "Medium",
                "organic_cures": [
                    {
                        "step": 1,
                        "action": "Immediate Leaf Sanitation & Mechanical Removal",
                        "dosage": "100% infected leaf removal",
                        "precaution": "Do not compost diseased leaves.",
                        "description": "Prune visibly infected lower foliage.",
                        "how_to_perform": "Use sanitized pruning shears.",
                        "category": "immediate"
                    }
                ],
                "chemical_cures": [],
                "prevention_tip": "Maintain good plant spacing.",
                "timestamp": "2026-11-19T12:00:00Z"
            },
            "lang": "hi"
        }

        req = DiagnoseRelocalizeRequest(**raw_payload)
        t0 = time.perf_counter()
        data = relocalize_diagnosis_endpoint(req)
        elapsed_ms = (time.perf_counter() - t0) * 1000

        self.assertIsInstance(data, DiagnoseResponse)
        # Latency check: in-memory translation should execute in < 10ms
        self.assertLess(elapsed_ms, 20.0, f"Re-localization took {elapsed_ms:.2f}ms, expected < 20ms")

        # Crop name check
        self.assertEqual(data.crop, "आलू")
        # Disease name check
        self.assertIn("झुलसा", data.disease_name)
        # Severity label check
        self.assertIn("मध्यम", data.visual_severity_label)
        # Organic cures should have 5 standard localized steps
        self.assertEqual(len(data.organic_cures), 5)
        # Prevention tip check
        self.assertIn("सिंचाई", data.prevention_tip)

    def test_relocalize_to_urdu(self):
        """Verify /api/diagnose/relocalize handles Urdu RTL language code."""
        raw_payload = {
            "diagnosis": {
                "scan_id": "test_scn_002",
                "status": "success",
                "scan_target": "leaf",
                "crop": "Tomato",
                "disease_name": "Early Blight",
                "visual_severity_score": 1,
                "visual_severity_grade": "1/4",
                "visual_severity_label": "1/4 • Mild (<15% area)",
                "organic_cures": []
            },
            "lang": "ur"
        }

        req = DiagnoseRelocalizeRequest(**raw_payload)
        data = relocalize_diagnosis_endpoint(req)

        self.assertEqual(data.crop, "ٹماٹر")
        self.assertIn("جھلساؤ", data.disease_name)
        self.assertIn("ہلکی", data.visual_severity_label)
        self.assertEqual(len(data.organic_cures), 5)

    def test_relocalize_to_kannada(self):
        """Verify /api/diagnose/relocalize handles Kannada."""
        raw_payload = {
            "diagnosis": {
                "scan_id": "test_scn_003",
                "status": "success",
                "scan_target": "soil",
                "crop": "Agricultural Soil",
                "disease_name": "Farm Soil Surface Assessment",
                "visual_severity_score": 0,
                "visual_severity_grade": "0/4",
                "visual_severity_label": "0/4 • Healthy Foliage",
                "organic_cures": []
            },
            "lang": "kn"
        }

        req = DiagnoseRelocalizeRequest(**raw_payload)
        data = relocalize_diagnosis_endpoint(req)

        self.assertEqual(data.crop, "ಕೃಷಿ ಹೊಲದ ಮಣ್ಣು")
        self.assertIn("ಕೃಷಿ ಮಣ್ಣಿನ ದೃಶ್ಯ ಮೌಲ್ಯಮಾಪನ", data.disease_name)
        self.assertEqual(len(data.organic_cures), 5)

if __name__ == "__main__":
    unittest.main()
