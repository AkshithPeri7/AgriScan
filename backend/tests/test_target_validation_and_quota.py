"""
Target Validation, Non-Plant/Unclear Rejection, Video Call Quota & History Guard Tests.
Uses an isolated temporary SQLite database and never mutates production agriscan.db.
"""

import io
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, get_db
from app.config import settings
from app.services.leaf_detector import detect_leaf_foliage, get_target_guidance_message
from app.services.llm_service import _resolve_fast_differential, parse_vision_json_response
from app.services.vision_diagnosis import analyze_vision, clear_diagnosis_cache


def _img_to_bytes(im: Image.Image) -> bytes:
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


def _make_dark_ide_green_code_image() -> Image.Image:
    """Simulates a dark monitor / VSCode screen with scattered syntax-highlighted green code lines."""
    im = Image.new("RGB", (320, 240), (24, 26, 31))
    draw = ImageDraw.Draw(im)
    # Thin horizontal green & light-blue syntax strokes across dark IDE background
    for y in range(18, 220, 14):
        draw.line([(24, y), (140, y)], fill=(78, 201, 140), width=1)
        draw.line([(155, y), (260, y)], fill=(120, 175, 225), width=1)
        draw.line([(45, y + 6), (110, y + 6)], fill=(95, 165, 95), width=1)
    return im


def _make_smooth_wooden_desk_image() -> Image.Image:
    """Simulates a smooth tan/beige wooden desk without foliar leaf or stalk red-rot."""
    im = Image.new("RGB", (240, 240), (192, 162, 126))
    draw = ImageDraw.Draw(im)
    for y in range(0, 240, 24):
        draw.line([(0, y), (240, y)], fill=(182, 152, 118), width=2)
    return im


class TestTargetValidationAndQuota(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp_dir = tempfile.TemporaryDirectory()
        cls._db_path = os.path.join(cls._tmp_dir.name, "test_target_gate.db")
        cls._engine = create_engine(f"sqlite:///{cls._db_path}", connect_args={"check_same_thread": False})
        cls._SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=cls._engine)
        Base.metadata.create_all(bind=cls._engine)

    @classmethod
    def tearDownClass(cls):
        cls._engine.dispose()
        cls._tmp_dir.cleanup()

    def setUp(self):
        clear_diagnosis_cache()
        self.orig_provider = getattr(settings, "VISION_PROVIDER", "local")
        settings.VISION_PROVIDER = "local"

        def _override_get_db():
            db = self._SessionLocal()
            try:
                yield db
            finally:
                db.close()

        self._prev_override = app.dependency_overrides.get(get_db)
        app.dependency_overrides[get_db] = _override_get_db
        self.client = TestClient(app)

    def tearDown(self):
        clear_diagnosis_cache()
        settings.VISION_PROVIDER = self.orig_provider
        if self._prev_override is not None:
            app.dependency_overrides[get_db] = self._prev_override
        else:
            app.dependency_overrides.pop(get_db, None)

    def test_dark_ide_green_code_monitor_and_wood_desk_rejected_by_leaf_detector(self):
        ide_res = detect_leaf_foliage(_make_dark_ide_green_code_image(), scan_target="leaf")
        self.assertFalse(ide_res["is_plant"], f"Dark IDE screen with green code must be rejected, got {ide_res}")
        self.assertEqual(ide_res["reason"], "non_plant_object")

        desk_res = detect_leaf_foliage(_make_smooth_wooden_desk_image(), scan_target="leaf")
        self.assertFalse(desk_res["is_plant"], f"Smooth wooden desk must not pass as plant stalk, got {desk_res}")

    def test_13_language_guidance_messages_exist(self):
        langs = ["en", "kn", "te", "hi", "ta", "ml", "mr", "gu", "pa", "bn", "or", "as", "ur"]
        for lc in langs:
            p_msg = get_target_guidance_message("non_plant_object", lc, scan_target="leaf")
            s_msg = get_target_guidance_message("no_soil_surface", lc, scan_target="soil")
            u_msg = get_target_guidance_message("unclear_target", lc, scan_target="leaf")
            self.assertTrue(len(p_msg.strip()) > 10)
            self.assertTrue(len(s_msg.strip()) > 10)
            self.assertTrue(len(u_msg.strip()) > 10)
            if lc == "en":
                self.assertIn("No plant detected", p_msg)
                self.assertIn("No soil detected", s_msg)
                self.assertIn("Unable to identify the target clearly", u_msg)

    def test_stage1_monitor_desk_rescue_rejects_without_unknown_plant_or_severity(self):
        # Simulate VLM hallucinating is_plant_or_part=true on a monitor/wooden desk observation
        mock_stage1 = json.dumps({
            "is_plant_or_part": True,
            "multiple_plants": False,
            "plant_part": "leaf",
            "detected_crop": "Unknown",
            "crop_alternatives": [],
            "observed_crop_characteristics": ["Computer monitor displaying dark code editor on wooden desk"],
            "visual_health_status": "abnormalities_detected",
            "abnormality_present": True,
            "visible_abnormalities": ["Green text on screen"],
            "abnormality_types": ["none"],
            "severity_extent": "uncertain",
        })
        im = Image.new("RGB", (220, 220), (35, 130, 42))
        with patch("app.services.llm_service._post_ollama_generate", return_value={
            "raw_text": mock_stage1, "total_duration_s": 0.1, "load_duration_s": 0.0,
            "prompt_eval_duration_s": 0.0, "eval_duration_s": 0.0, "prompt_eval_count": 10, "eval_count": 10
        }):
            res = analyze_vision(_img_to_bytes(im), crop_hint="Tomato", scan_target="leaf", lang="en")
        self.assertEqual(res.status, "no_target")
        self.assertIsNone(res.crop_identification.name)
        self.assertIsNone(res.visual_severity_score)
        self.assertEqual(res.visual_severity_grade, "Not assessable")
        self.assertIn("No plant detected", res.warning)

    def test_soil_mode_rejects_wooden_desk_with_no_target(self):
        mock_soil_desk = json.dumps({
            "is_plant": False,
            "is_soil": True,
            "surface_color": "Light brown wooden desk surface",
            "apparent_moisture": "dry",
            "provisional_texture": "Loamy",
            "drainage_observation": "Smooth tabletop",
            "visible_symptoms": ["Smooth indoor wooden table surface"],
        })
        im = Image.new("RGB", (220, 220), (145, 102, 68))
        with patch("app.services.llm_service._post_ollama_generate", return_value={
            "raw_text": mock_soil_desk, "total_duration_s": 0.1, "load_duration_s": 0.0,
            "prompt_eval_duration_s": 0.0, "eval_duration_s": 0.0, "prompt_eval_count": 10, "eval_count": 10
        }):
            res = analyze_vision(_img_to_bytes(im), crop_hint="Farm Soil", scan_target="soil", lang="en")
        self.assertEqual(res.status, "no_target")
        self.assertIsNone(res.soil)
        self.assertIn("No soil detected", res.warning)

    def test_fast_differential_and_unclear_never_default_to_medium_2_4(self):
        diff = _resolve_fast_differential(
            crop_recon={"reference_crop": None, "detected_crop": "Unknown Plant"},
            visible_abns=["Faint minor speckle"],
            abn_types=[],
            severity_s1="uncertain",
        )
        self.assertNotEqual(diff["severity"], "Medium")

        unclear_parsed = parse_vision_json_response(
            {
                "is_plant": True,
                "crop_name": "Unknown",
                "visual_health_status": "insufficient_evidence",
                "visible_symptoms": ["Dark heavy motion blur"],
                "diagnosis_label": "Insufficient evidence",
                "severity": "Not assessable",
            },
            scan_target="leaf",
            crop_hint="Tomato",
            provider_name="Test Local",
            lang="en",
        )
        self.assertEqual(unclear_parsed.status, "uncertain")
        self.assertIsNone(unclear_parsed.crop_identification.name)
        self.assertIsNone(unclear_parsed.visual_severity_score)
        self.assertEqual(unclear_parsed.visual_severity_grade, "Not assessable")
        self.assertIn("Unable to identify the target clearly", unclear_parsed.warning)

    def test_video_call_and_diagnose_release_quota_on_no_target_and_unclear(self):
        session_id = "gst_vc_no_target_test"
        im_bytes = _img_to_bytes(_make_dark_ide_green_code_image())
        import base64
        b64 = "data:image/jpeg;base64," + base64.b64encode(im_bytes).decode("ascii")

        # 1. Video call on dark IDE green screen -> no_target + zero quota deducted
        vc_resp = self.client.post(
            "/api/video-chat",
            json={"frame_base64": b64, "question": "Check foliage", "crop": "Tomato", "lang_code": "en", "scan_target": "leaf"},
            headers={"X-Guest-Session-ID": session_id},
        )
        self.assertEqual(vc_resp.status_code, 200)
        vc_data = vc_resp.json()
        self.assertEqual(vc_data["status"], "no_target")
        self.assertIsNone(vc_data.get("visual_severity_score"))
        self.assertIn("No plant detected", vc_data["spoken_response"])

        q1 = self.client.get("/api/guest/quota", headers={"X-Guest-Session-ID": session_id}).json()
        self.assertEqual(q1["scans_used"], 0)

        # 2. Blurry / unclear frame on Video Call -> Target Unclear + zero quota deducted
        with patch("app.services.llm_service._post_ollama_generate", return_value={
            "raw_text": json.dumps({
                "is_plant_or_part": True,
                "plant_part": "leaf",
                "detected_crop": "Unknown",
                "visual_health_status": "insufficient_evidence",
                "abnormality_present": False,
                "visible_abnormalities": ["Heavy blur"],
                "abnormality_types": ["none"],
                "severity_extent": "uncertain",
            }),
            "total_duration_s": 0.1, "load_duration_s": 0.0,
            "prompt_eval_duration_s": 0.0, "eval_duration_s": 0.0, "prompt_eval_count": 5, "eval_count": 5,
        }):
            green_leaf_b64 = "data:image/jpeg;base64," + base64.b64encode(_img_to_bytes(Image.new("RGB", (200, 200), (35, 135, 42)))).decode("ascii")
            vc_unclear = self.client.post(
                "/api/video-chat",
                json={"frame_base64": green_leaf_b64, "question": "Check", "crop": "Tomato", "lang_code": "en", "scan_target": "leaf"},
                headers={"X-Guest-Session-ID": session_id},
            )
            self.assertEqual(vc_unclear.status_code, 200)
            self.assertEqual(vc_unclear.json()["detected_pathogen"], "Target Unclear")
            self.assertEqual(vc_unclear.json()["visual_severity_grade"], "Not assessable")
            self.assertIn("Unable to identify the target clearly", vc_unclear.json()["spoken_response"])

        q2 = self.client.get("/api/guest/quota", headers={"X-Guest-Session-ID": session_id}).json()
        self.assertEqual(q2["scans_used"], 0)

    def test_history_save_rejects_non_target_and_unassessable_payloads(self):
        su = self.client.post("/api/users/signup", json={
            "name": "Target Guard Farmer",
            "phone": "9000009911",
            "password": "Password123!"
        })
        self.assertIn(su.status_code, (200, 201))
        token = su.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        bad_save = self.client.post(
            "/api/history/save",
            headers=headers,
            json={
                "assessment_id": "vc_desk_reject",
                "crop_name": "Unknown Plant",
                "disease_name": "No Plant or Soil Detected",
                "severity": "Not assessable",
                "scan_target": "leaf",
                "diagnosis_data": {
                    "status": "no_target",
                    "visual_severity_score": None,
                    "visual_severity_grade": "Not assessable",
                },
            },
        )
        self.assertEqual(bad_save.status_code, 422)

        hist = self.client.get("/api/history", headers=headers).json()
        self.assertEqual(len(hist), 0)
