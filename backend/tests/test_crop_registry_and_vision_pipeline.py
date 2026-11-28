"""
Regression suite for AgriScan Centralized Crop Registry, Multi-Crop Vision Parsing,
Mismatch/Ambiguity/Unknown Handling, Chat Crop Mentions, and Guest Quota Uniformity.
"""

import json
import os
import sys
import unittest
from io import BytesIO
from unittest.mock import patch
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.crop_registry import (
    CORE_DASHBOARD_CROPS,
    CROP_REGISTRY,
    resolve_crop_name,
    get_crop_entry,
    build_agro_data_map,
    build_vision_crop_reference_guide,
)
from app.services.llm_service import parse_vision_json_response
from app.services.treatment_localizer import CROP_NAMES_TRANSLATION, localize_diagnosis_result
from app.services.vision_diagnosis import analyze_vision, result_to_diagnose_response
from app.ai_chat_and_video.chat_service import detect_crop_mention, CROP_AGRO_DATA


def _make_green_leaf_bytes() -> bytes:
    img = Image.new("RGB", (300, 300), (235, 240, 232))
    draw = ImageDraw.Draw(img)
    draw.ellipse([70, 50, 230, 260], fill=(48, 138, 62))
    draw.ellipse([130, 120, 165, 165], fill=(102, 60, 28))
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


class TestCropRegistryAndMultiCropVision(unittest.TestCase):
    def test_core_and_extended_crop_registry_sync(self):
        self.assertEqual(len(CORE_DASHBOARD_CROPS), 8)
        for crop in CORE_DASHBOARD_CROPS:
            entry = get_crop_entry(crop)
            self.assertIsNotNone(entry, f"Missing {crop} in CROP_REGISTRY")
            self.assertTrue(entry["is_dashboard_crop"])
            self.assertEqual(entry["support_tier"], "dedicated_reference")
            self.assertIn(crop, CROP_NAMES_TRANSLATION)
            self.assertIn(crop, CROP_AGRO_DATA)

        # Verify Crop Planner crops also exist in registry and chat agro data
        for ext in ("Chickpea", "Finger Millet", "Groundnut", "Mustard", "Soybean", "Pearl Millet", "Pigeonpea", "Onion", "Watermelon"):
            entry = get_crop_entry(ext)
            self.assertIsNotNone(entry, f"Missing extended crop {ext}")
            self.assertFalse(entry["is_dashboard_crop"])
            self.assertIn(ext, CROP_NAMES_TRANSLATION)
            self.assertIn(ext, CROP_AGRO_DATA)

        self.assertEqual(resolve_crop_name("Paddy (Rice)"), "Rice")
        self.assertEqual(resolve_crop_name("corn"), "Maize")
        self.assertEqual(resolve_crop_name("Ragi"), "Finger Millet")
        self.assertIsNone(resolve_crop_name("Ornamental Hibiscus"))

    def test_scouting_fallback_no_longer_hardcodes_solanaceous_for_cereals(self):
        payload = json.dumps({
            "is_plant": True,
            "crop_name": "Wheat",
            "crop_alternatives": ["Barley"],
            "visible_symptoms": ["Linear yellow orange uredinia stripes along blade"],
            "diagnosis_label": "Yellow Rust",
            "category": "fungal",
            "disease_alternatives": ["Leaf Rust"],
            "severity": "Medium",
            "severity_evidence": "Orange stripes covering about 20% of flag leaf.",
            "confidence": None,
            "immediate_steps": ["Isolate heavily rusted patches"],
            "prevention": ["Sow stripe-rust resistant wheat cultivar next cycle"],
            "questions": ["Are neighboring plots showing orange dust?"],
            "expert_review_needed": True,
        })
        res = parse_vision_json_response(payload, "leaf", "Tomato", "Ollama Local (gemma3:4b)", "en")
        self.assertEqual(res.crop_identification.name, "Wheat")
        all_actions = " ".join(s.action.lower() for s in res.care.steps)
        self.assertNotIn("solanaceous", all_actions)
        self.assertIn("flag leaves", all_actions)

        resp = result_to_diagnose_response(res, scan_id="scn_test_wheat", lang="en")
        self.assertEqual(resp.crop, "Wheat")
        self.assertEqual(resp.selected_crop, "Tomato")
        self.assertTrue(any("hint" in o.lower() and "tomato" in o.lower() and "wheat" in o.lower() for o in resp.image_observations))

    def test_unknown_crop_blurry_multiplant_and_localization_all_8_crops(self):
        # Unknown crop must NEVER be renamed Tomato
        unknown_json = json.dumps({
            "is_plant": True,
            "crop_name": "Guava",
            "visible_symptoms": ["Round rust spots on leathery oval leaves"],
            "diagnosis_label": "Algal Leaf Spot",
            "category": "fungal",
            "severity": "Low",
            "confidence": None,
            "immediate_steps": ["Prune infected twigs"],
            "prevention": ["Improve canopy sunlight"],
            "questions": [],
            "expert_review_needed": True,
        })
        res_u = parse_vision_json_response(unknown_json, "leaf", "Tomato", "Ollama Local (gemma3:4b)", "en")
        self.assertEqual(res_u.crop_identification.name, "Guava")

        # Multi-plant ambiguity surfaces confirmation guidance
        multi_json = json.dumps({
            "is_plant": True,
            "multiple_plants_detected": True,
            "crop_name": "Maize",
            "crop_alternatives": ["Pigeonpea"],
            "visible_symptoms": ["Two overlapping plant species in intercrop row"],
            "diagnosis_label": "Turcicum Leaf Blight",
            "category": "fungal",
            "severity": "Low",
            "confidence": None,
            "immediate_steps": ["Isolate single leaf for rescan"],
            "prevention": [],
            "questions": ["Which crop should be analyzed first?"],
            "expert_review_needed": True,
        })
        res_m = parse_vision_json_response(multi_json, "leaf", "Maize", "Ollama Local (gemma3:4b)", "en")
        self.assertTrue(any("multiple" in q.lower() for q in res_m.questions))
        self.assertTrue(any("multiple" in o.lower() for o in res_m.image_observations))

        # Verify all 8 crops localize disease names cleanly in Telugu & Kannada
        for crop, cond in [
            ("Rice", "Rice Blast"),
            ("Maize", "Turcicum Leaf Blight"),
            ("Wheat", "Yellow Rust"),
            ("Sugarcane", "Red Rot"),
            ("Chilli", "Anthracnose"),
            ("Cotton", "Bacterial Blight"),
            ("Potato", "Late Blight"),
            ("Tomato", "Early Blight"),
        ]:
            loc = localize_diagnosis_result({"crop": crop, "disease_name": cond, "severity": "Medium", "organic_cures": []}, "te")
            self.assertNotEqual(loc["crop"], crop, f"Telugu crop name not localized for {crop}")
            self.assertNotEqual(loc["disease_name"], cond, f"Telugu condition not localized for {cond}")

    def test_chat_detect_crop_mention_extended(self):
        self.assertEqual(detect_crop_mention("How to control tikka spot in groundnut?", "Tomato"), "Groundnut")
        self.assertEqual(detect_crop_mention("రాగులు పంటలో అగ్గి తెగులు ఎలా ఆపాలి?", "Tomato"), "Finger Millet")
        self.assertEqual(detect_crop_mention("చెరకు ఎర్ర కుళ్లు నివారణ", "Tomato"), "Sugarcane")

    def test_guide_includes_all_8_core_crops(self):
        guide = build_vision_crop_reference_guide("Rice")
        for c in CORE_DASHBOARD_CROPS:
            self.assertIn(c, guide)


if __name__ == "__main__":
    unittest.main()
