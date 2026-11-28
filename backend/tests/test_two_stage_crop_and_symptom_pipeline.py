"""
Regression tests for AgriScan Two-Stage Hint-Free Crop Identification,
Symptom-First Disease Differentiation, False-Healthy Prevention,
and Hand-Held Leaf / Non-Green Stalk Target Detection.
"""

import io
import json
import os
import sys
import unittest
from unittest.mock import patch, MagicMock
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.config import settings
from app.services.crop_registry import (
    get_condition_reference_metadata,
    get_crop_differential_reference,
)
from app.services.leaf_detector import detect_leaf_foliage
from app.services.llm_service import (
    analyze_image_with_local_provider,
    parse_vision_json_response,
    reconcile_crop_identification,
)
from app.services.treatment_localizer import localize_diagnosis_result
from app.services.vision_diagnosis import analyze_vision, clear_diagnosis_cache, result_to_diagnose_response


def _make_green_leaf() -> Image.Image:
    im = Image.new("RGB", (240, 240), (235, 240, 232))
    draw = ImageDraw.Draw(im)
    draw.ellipse([50, 30, 190, 210], fill=(42, 138, 48))
    return im


class TestLeafDetectorHandAndStalkSupport(unittest.TestCase):
    def test_leaf_held_by_hand_is_allowed(self):
        im = Image.new("RGB", (220, 220), (220, 175, 140))
        draw = ImageDraw.Draw(im)
        draw.ellipse([45, 30, 175, 190], fill=(38, 135, 45))
        res = detect_leaf_foliage(im, scan_target="leaf")
        self.assertTrue(res["is_plant"])
        self.assertIn("plant_detected", res["reason"])

    def test_split_stalk_held_by_hands_is_allowed(self):
        # Simulated textured pale cream split stalk pith + red-rot streaks in center with fingers on edges
        im = Image.new("RGB", (240, 240), (205, 155, 125))
        draw = ImageDraw.Draw(im)
        # Wide center pale stalk & outer rind (leaves ~30% border for fingers, matching hand-held stalk framing)
        draw.rectangle([40, 0, 200, 240], fill=(215, 208, 170))
        # Red-rot internal lesions & longitudinal vascular fibers creating real edge texture
        for x in range(52, 190, 12):
            draw.line([(x, 10), (x, 230)], fill=(140, 130, 95), width=2)
        for y in range(20, 220, 18):
            draw.rectangle([85, y, 155, y + 7], fill=(135, 42, 28))
            draw.rectangle([105, y + 3, 138, y + 6], fill=(75, 24, 16))
        res = detect_leaf_foliage(im, scan_target="leaf")
        self.assertTrue(res["is_plant"], f"Expected stalk-with-hand allowed, got {res}")

    def test_pure_human_face_and_blank_desk_still_rejected(self):
        face = Image.new("RGB", (200, 200), (220, 175, 140))
        res_face = detect_leaf_foliage(face, scan_target="leaf")
        self.assertFalse(res_face["is_plant"])
        self.assertEqual(res_face["reason"], "face_or_person")

        desk = Image.new("RGB", (200, 200), (110, 110, 110))
        res_desk = detect_leaf_foliage(desk, scan_target="leaf")
        self.assertFalse(res_desk["is_plant"])
        self.assertEqual(res_desk["reason"], "non_plant_object")


class TestTwoStageCropIdAndDifferentials(unittest.TestCase):
    def setUp(self):
        clear_diagnosis_cache()
        self.orig_provider = getattr(settings, "VISION_PROVIDER", "local")
        settings.VISION_PROVIDER = "local"

    def tearDown(self):
        clear_diagnosis_cache()
        settings.VISION_PROVIDER = self.orig_provider

    def test_crop_hint_mismatch_overrides_cleanly_for_all_pairs(self):
        for true_crop, wrong_hint in [
            ("Potato", "Tomato"),
            ("Rice", "Maize"),
            ("Wheat", "Sugarcane"),
            ("Cotton", "Chilli"),
        ]:
            recon = reconcile_crop_identification(
                raw_detected_crop=true_crop,
                crop_alternatives=[],
                crop_hint=wrong_hint,
                observed_characteristics=["Distinct foliar morphology"],
                plant_part="leaf",
            )
            self.assertEqual(recon["detected_crop"], true_crop)
            self.assertEqual(recon["selected_crop_hint"], wrong_hint)
            self.assertTrue(recon["crop_mismatch"])
            self.assertTrue(recon["requires_crop_confirmation"])
            self.assertEqual(recon["crop_identification_status"], "mismatch_visual_override")
            self.assertIn(wrong_hint, recon["crop_alternatives"])

    def test_unknown_crop_and_multiple_plants_do_not_auto_accept_hint(self):
        recon_unknown = reconcile_crop_identification(
            raw_detected_crop="Unknown",
            crop_alternatives=["Wild weed"],
            crop_hint="Tomato",
            observed_characteristics=["Small lobed leaves"],
        )
        self.assertEqual(recon_unknown["detected_crop"], "Unknown Plant")
        self.assertTrue(recon_unknown["requires_crop_confirmation"])
        self.assertEqual(recon_unknown["crop_identification_status"], "unidentified")

        recon_multi = reconcile_crop_identification(
            raw_detected_crop="Maize",
            crop_alternatives=["Soybean"],
            crop_hint="Maize",
            observed_characteristics=["Broad blade + trifoliate intercrop"],
            multiple_plants_detected=True,
        )
        self.assertTrue(recon_multi["requires_crop_confirmation"])
        self.assertEqual(recon_multi["crop_identification_status"], "ambiguous_needs_confirmation")

    def test_false_healthy_blocked_when_curling_or_deformation_observed(self):
        # Even if model returns category='healthy', leaf curling/puckering prevents healthy classification
        bad_healthy = json.dumps({
            "is_plant": True,
            "crop_name": "Chilli",
            "visible_symptoms": ["Severe upward curling and puckering of green leaves"],
            "abnormality_present": True,
            "abnormality_types": ["curl", "deformation"],
            "diagnosis_label": "Healthy Foliage",
            "category": "healthy",
            "severity": "Healthy",
        })
        res = parse_vision_json_response(bad_healthy, "leaf", "Chilli", "Local Ollama Vision (gemma3:4b)", "en")
        self.assertNotEqual(res.diagnosis.category, "healthy")
        self.assertIn("uncertain", res.diagnosis.label.lower())
        self.assertEqual(res.status, "uncertain")

    def test_two_stage_pipeline_withholds_hint_from_stage1_and_runs_stage2_differential(self):
        captured_prompts = []

        def fake_urlopen(req, timeout=180):
            body = json.loads(req.data.decode("utf-8"))
            captured_prompts.append(body)
            resp = MagicMock()
            if len(captured_prompts) == 1:
                # Stage 1: Hint-free visual observation (Potato leaf with late blight, hint was Tomato)
                resp.read.return_value = json.dumps({
                    "total_duration": 5_000_000_000,
                    "load_duration": 100_000_000,
                    "prompt_eval_duration": 3_000_000_000,
                    "eval_duration": 1_900_000_000,
                    "prompt_eval_count": 320,
                    "eval_count": 110,
                    "response": json.dumps({
                        "is_plant_or_part": True,
                        "multiple_plants": False,
                        "plant_part": "leaf",
                        "detected_crop": "Potato",
                        "crop_alternatives": ["Tomato"],
                        "observed_crop_characteristics": ["Smooth oval compound leaflets"],
                        "abnormality_present": True,
                        "visible_abnormalities": ["Dark water-soaked spreading marginal blotch"],
                        "abnormality_types": ["blight"],
                        "severity_extent": "medium",
                    }),
                }).encode("utf-8")
            else:
                # Stage 2: Text-only differential call
                resp.read.return_value = json.dumps({
                    "total_duration": 2_000_000_000,
                    "load_duration": 0,
                    "prompt_eval_duration": 800_000_000,
                    "eval_duration": 1_200_000_000,
                    "prompt_eval_count": 210,
                    "eval_count": 90,
                    "response": json.dumps({
                        "diagnosis_label": "Potato Late Blight",
                        "category": "fungal",
                        "disease_alternatives": ["Potato Early Blight"],
                        "severity": "Medium",
                        "differential_comparison": "Water-soaked marginal lesion matches Late Blight more closely than dry concentric Early Blight rings.",
                        "additional_observations_needed": ["Check underside for whitish downy growth."],
                        "single_image_sufficient": False,
                        "questions": ["Is white mildew visible under leaves in early morning?"],
                    }),
                }).encode("utf-8")
            ctx = MagicMock()
            ctx.__enter__.return_value = resp
            return ctx

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res = analyze_image_with_local_provider(_make_green_leaf(), crop_hint="Tomato", scan_target="leaf", lang="en")
            captured_prompts_hint_tomato = list(captured_prompts)
            captured_prompts.clear()
            analyze_image_with_local_provider(_make_green_leaf(), crop_hint="BananaHintCustom", scan_target="leaf", lang="en")
            captured_prompts_hint_custom = list(captured_prompts)

        self.assertEqual(len(captured_prompts_hint_tomato), 2)
        # Stage 1 prompt MUST be 100% invariant to UI crop hint (produce byte-identical Stage-1 prompts!)
        self.assertEqual(captured_prompts_hint_tomato[0]["prompt"], captured_prompts_hint_custom[0]["prompt"])
        self.assertNotIn("BananaHintCustom", captured_prompts_hint_custom[0]["prompt"])
        self.assertIn("images", captured_prompts_hint_tomato[0])
        # Stage 2 MUST be text-only (no images key!) and contain Potato reference
        self.assertNotIn("images", captured_prompts_hint_tomato[1])
        self.assertIn("Potato", captured_prompts_hint_tomato[1]["prompt"])
        self.assertIn("ICAR-CPRI", captured_prompts_hint_tomato[1]["prompt"])

        self.assertEqual(res.crop_identification.name, "Potato")
        self.assertTrue(res.crop_mismatch)
        self.assertEqual(res.crop_identification_status, "mismatch_visual_override")
        self.assertEqual(res.diagnosis.label, "Potato Late Blight")
        self.assertIn("Potato Early Blight", res.diagnosis.alternatives)
        self.assertEqual(res.performance_metrics["stages_executed"], 2)

        diag_resp = result_to_diagnose_response(res, scan_id="scn_2stage", lang="en")
        self.assertTrue(diag_resp.crop_mismatch)
        self.assertEqual(diag_resp.selected_crop_hint, "Tomato")
        self.assertEqual(diag_resp.detected_crop, "Potato")

        # Verify localization across Indian script works cleanly
        loc_hi = localize_diagnosis_result(diag_resp.model_dump(), "hi")
        self.assertIn("आलू", loc_hi["detected_crop"])
        self.assertIn("टमाटर", loc_hi["crop_mismatch_explanation"])

    def test_crop_differential_reference_sources_present(self):
        for crop, expected_src in [
            ("Tomato", "ICAR-IIHR"),
            ("Rice", "IRRI Rice Knowledge Bank"),
            ("Wheat", "ICAR-IIWBR"),
            ("Cotton", "ICAR-CICR"),
            ("Chilli", "ANGRAU"),
            ("Maize", "CIMMYT"),
            ("Sugarcane", "ICAR-SBI"),
        ]:
            meta = get_condition_reference_metadata(crop)
            self.assertTrue(any(expected_src in s for s in meta["reference_sources"]))
            ref_txt = get_crop_differential_reference(crop, "leaf")
            self.assertIn(crop, ref_txt)

    def test_three_state_health_classification_and_normal_feature_exclusions(self):
        # State 1: Normal grains/flowers/mild curvature with no_obvious_abnormalities MUST bypass Stage 2
        healthy_s1 = {
            "total_duration": 2_000_000_000,
            "load_duration": 0,
            "prompt_eval_duration": 1_200_000_000,
            "eval_duration": 800_000_000,
            "prompt_eval_count": 300,
            "eval_count": 60,
            "response": json.dumps({
                "is_plant_or_part": True,
                "multiple_plants": False,
                "plant_part": "leaf",
                "detected_crop": "Rice",
                "crop_alternatives": ["Wheat"],
                "observed_crop_characteristics": ["narrow parallel-veined green blade"],
                "visual_health_status": "no_obvious_abnormalities",
                "abnormality_present": False,
                "visible_abnormalities": ["some grains are yellow", "natural curvature", "yellow flower"],
                "abnormality_types": [],
                "severity_extent": "healthy",
            }),
        }
        mock_ctx = MagicMock()
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps(healthy_s1).encode("utf-8")
        mock_ctx.__enter__.return_value = mock_resp

        with patch("urllib.request.urlopen", return_value=mock_ctx) as mock_open:
            res_h = analyze_image_with_local_provider(_make_green_leaf(), crop_hint="Rice", scan_target="leaf", lang="en")
        self.assertEqual(mock_open.call_count, 1)  # Bypassed Stage 2 cleanly
        self.assertEqual(res_h.diagnosis.category, "healthy")
        self.assertEqual(res_h.visual_severity_grade, "0/4")
        self.assertEqual(res_h.performance_metrics["stages_executed"], 1)
        diag_h = result_to_diagnose_response(res_h, scan_id="scn_h1", lang="en")
        self.assertEqual(diag_h.chemical_cures, [])

        # State 3: insufficient_evidence MUST bypass Stage 2, stay uncertain, and give zero chemicals
        insuff_s1 = dict(healthy_s1)
        insuff_s1["response"] = json.dumps({
            "is_plant_or_part": True,
            "multiple_plants": False,
            "plant_part": "leaf",
            "detected_crop": "Unknown",
            "crop_alternatives": ["Rice", "Wheat"],
            "observed_crop_characteristics": ["wide field landscape view too far to inspect leaf lesions"],
            "visual_health_status": "insufficient_evidence",
            "abnormality_present": False,
            "visible_abnormalities": [],
            "abnormality_types": [],
            "severity_extent": "uncertain",
        })
        mock_resp.read.return_value = json.dumps(insuff_s1).encode("utf-8")
        with patch("urllib.request.urlopen", return_value=mock_ctx) as mock_open2:
            res_ins = analyze_image_with_local_provider(_make_green_leaf(), crop_hint="Wheat", scan_target="leaf", lang="hi")
        self.assertEqual(mock_open2.call_count, 1)
        self.assertEqual(res_ins.status, "uncertain")
        self.assertIn("insufficient evidence", res_ins.diagnosis.label.lower())
        # Selected crop stays ONLY a hint until farmer confirms manually!
        self.assertEqual(res_ins.crop_identification.name, "Unknown Plant")
        self.assertTrue(res_ins.requires_crop_confirmation)
        self.assertEqual(res_ins.selected_crop_hint, "Wheat")
        self.assertEqual(res_ins.visual_severity_grade, "Not assessable")
        diag_ins = result_to_diagnose_response(res_ins, scan_id="scn_ins1", lang="hi")
        self.assertEqual(diag_ins.chemical_cures, [])
        self.assertGreaterEqual(len(diag_ins.organic_cures), 3)
        self.assertIn("पर्याप्त प्रमाण नहीं", diag_ins.disease_name)

    def test_ambiguous_cereal_hint_not_promoted_and_bare_pest_sanitized(self):
        # When Stage 1 returns Unknown + alternatives Rice/Wheat, hint Wheat stays a HINT until confirmed
        recon = reconcile_crop_identification(
            raw_detected_crop="Unknown",
            crop_alternatives=["Rice", "Wheat"],
            crop_hint="Wheat",
            observed_characteristics=["Narrow parallel-veined cereal blade without panicle or auricle"],
        )
        self.assertEqual(recon["detected_crop"], "Unknown Plant")
        self.assertEqual(recon["selected_crop_hint"], "Wheat")
        self.assertEqual(recon["crop_alternatives"], ["Rice", "Wheat"])
        self.assertEqual(recon["crop_identification_status"], "ambiguous_hint_supported")
        self.assertTrue(recon["requires_crop_confirmation"])
        self.assertIsNone(recon["reference_crop"])

        # Bare category label 'pest' from Stage 2 must be sanitized into readable clinical label
        calls = []
        def fake_pest(req, timeout=180):
            calls.append(json.loads(req.data.decode("utf-8")))
            r = MagicMock()
            if len(calls) == 1:
                r.read.return_value = json.dumps({
                    "total_duration": 1_000_000_000, "load_duration": 0, "prompt_eval_duration": 500_000_000,
                    "eval_duration": 500_000_000, "prompt_eval_count": 200, "eval_count": 50,
                    "response": json.dumps({
                        "is_plant_or_part": True, "multiple_plants": False, "plant_part": "leaf",
                        "detected_crop": "Cotton", "crop_alternatives": [],
                        "observed_crop_characteristics": ["fuzzy broad lobed leaf"],
                        "visual_health_status": "abnormalities_detected",
                        "abnormality_present": True,
                        "visible_abnormalities": ["multiple small yellow aphids under leaf"],
                        "abnormality_types": ["pest"],
                        "severity_extent": "medium",
                    }),
                }).encode("utf-8")
            else:
                r.read.return_value = json.dumps({
                    "total_duration": 1_000_000_000, "load_duration": 0, "prompt_eval_duration": 400_000_000,
                    "eval_duration": 600_000_000, "prompt_eval_count": 180, "eval_count": 40,
                    "response": json.dumps({
                        "diagnosis_label": "pest",
                        "category": "pest",
                        "disease_alternatives": ["Cotton Aphid Infestation"],
                        "severity": "Medium",
                    }),
                }).encode("utf-8")
            cm = MagicMock()
            cm.__enter__.return_value = r
            return cm

        with patch("urllib.request.urlopen", side_effect=fake_pest):
            res_p = analyze_image_with_local_provider(_make_green_leaf(), crop_hint="Cotton", scan_target="leaf", lang="en")
        self.assertEqual(res_p.diagnosis.label, "Sucking Pest / Insect Infestation")


if __name__ == "__main__":
    unittest.main()
