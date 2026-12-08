"""
Comprehensive isolated regression suite covering:
1. Canonical SQLite path normalization & persistent Scan History across relogin / server restarts.
2. Profile total_scans_completed vs saved_reports_count & Profile never clearing access_token.
3. Account isolation, 401 on invalid Bearer token, and idempotent /history/save duplicate prevention.
4. Tomato-vs-Potato mismatch, Powdery Mildew differential + Surface Dust alternative, zero 'Not assessable • Medium' contradiction.
5. Progressive streaming (/api/diagnose/stream), fast_video=True single-pass, and fast deterministic Chat routing.
"""

import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from PIL import Image

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import Settings, _CANONICAL_DB_PATH
from app.database import Base, get_db
from app.main import app
from app.services.llm_service import (
    analyze_image_with_local_provider,
    calculate_visual_severity,
    parse_vision_json_response,
)
from app.ai_chat_and_video.chat_service import generate_chat_llm
from app.services.treatment_localizer import localize_diagnosis_result


def _green_leaf_bytes() -> bytes:
    img = Image.new("RGB", (240, 240), color=(42, 138, 52))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


class TestCanonicalDbAndHistoryPersistence(unittest.TestCase):
    def setUp(self):
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.db_file = Path(self._tmp_dir.name) / "isolated_agriscan_test.db"
        self.db_url = f"sqlite:///{self.db_file.as_posix()}"
        self.engine = create_engine(self.db_url, connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        def _override_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = _override_db
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.pop(get_db, None)
        self.engine.dispose()
        self._tmp_dir.cleanup()

    def test_canonical_db_url_resolves_to_backend_directory(self):
        s_rel = Settings(DATABASE_URL="sqlite:///./agriscan.db")
        resolved = s_rel.resolved_database_url
        self.assertTrue(resolved.startswith("sqlite:///"))
        self.assertEqual(Path(resolved.replace("sqlite:///", "")).resolve(), _CANONICAL_DB_PATH.resolve())

    @patch("app.api.diagnose.analyze_vision")
    def test_history_persists_across_profile_visit_relogin_and_engine_reopen(self, mock_vision):
        from app.schemas.schemas import (
            CarePlan,
            CropIdentification,
            DiagnosisDetail,
            TreatmentStep,
            VisionDiagnosisResult,
        )

        mock_vision.return_value = VisionDiagnosisResult(
            status="uncertain",
            scan_target="leaf",
            selected_crop_hint="Potato",
            crop_mismatch=True,
            crop_identification_status="mismatch_visual_override",
            crop_identification=CropIdentification(name="Tomato", alternatives=["Potato"], confidence=None),
            diagnosis=DiagnosisDetail(
                label="Provisional Powdery Mildew (Foliar Fungal Coating)",
                category="fungal",
                alternatives=["Surface Dust / Chemical Spray Residue"],
                severity="Medium",
                severity_score=2,
                severity_grade="2/4",
                severity_label="Moderate visible damage (10–35% leaf area, multiple lesions)",
                confidence=None,
            ),
            care=CarePlan(
                steps=[
                    TreatmentStep(
                        step=1,
                        title="Sanitation & Leaf Removal",
                        action="Prune heavily coated lower leaves without shaking spores.",
                        category="immediate",
                        action_type="curative",
                    )
                ],
                expert_review_needed=True,
            ),
            visual_severity_score=2,
            visual_severity_grade="2/4",
            visual_severity_label="Moderate visible damage (10–35% leaf area, multiple lesions)",
            image_observations=["White powdery coating across upper tomato leaf surface."],
            provider="Local Ollama Vision (gemma3:4b)",
        )

        # 1. Signup farmer
        su = self.client.post("/api/users/signup", json={
            "name": "Test Farmer One",
            "phone": "9000001111",
            "password": "Password123!",
            "preferred_lang": "en",
        })
        self.assertEqual(su.status_code, 201)
        user_data = su.json()
        token = user_data["access_token"]
        uid = user_data["id"]
        headers = {"Authorization": f"Bearer {token}"}

        # 2. Run /diagnose -> persisted + total_scans_completed incremented
        diag_res = self.client.post(
            "/api/diagnose",
            files={"image": ("tomato_leaf.jpg", _green_leaf_bytes(), "image/jpeg")},
            data={"crop": "Potato", "lang": "en", "scan_target": "leaf"},
            headers=headers,
        )
        self.assertEqual(diag_res.status_code, 200)
        diag_json = diag_res.json()
        self.assertTrue(diag_json["history_saved"])
        self.assertEqual(diag_json["detected_crop"], "Tomato")
        self.assertTrue(diag_json["crop_mismatch"])
        self.assertEqual(diag_json["visual_severity_score"], 2)
        self.assertEqual(diag_json["visual_severity_grade"], "2/4")
        self.assertEqual(diag_json["severity"], "Medium")

        # 3. Profile check: stats match AND Bearer /me works cleanly
        prof = self.client.get(f"/api/users/profile/{uid}", headers=headers).json()
        self.assertEqual(prof["total_scans_completed"], 1)
        self.assertEqual(prof["saved_reports_count"], 1)
        me = self.client.get("/api/users/me", headers=headers)
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["id"], uid)

        # 4. Duplicate /history/save with same assessment_id stays idempotent
        dup = self.client.post("/api/history/save", json={
            "assessment_id": diag_json["scan_id"],
            "crop_name": diag_json["crop"],
            "disease_name": diag_json["disease_name"],
            "severity": diag_json["severity"],
            "diagnosis_data": diag_json,
        }, headers=headers)
        self.assertEqual(dup.status_code, 200)

        # 5. Simulate server restart by disposing SQLAlchemy pool & re-opening new engine on same SQLite file
        self.engine.dispose()
        self.engine = create_engine(self.db_url, connect_args={"check_same_thread": False})
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        # Relogin fresh token
        li = self.client.post("/api/users/login", json={"identifier": "9000001111", "password": "Password123!"})
        self.assertEqual(li.status_code, 200)
        headers2 = {"Authorization": f"Bearer {li.json()['access_token']}"}
        hist = self.client.get("/api/history", headers=headers2)
        self.assertEqual(hist.status_code, 200)
        rows = hist.json()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["canonical_crop"], "Tomato")
        self.assertEqual(rows[0]["visual_severity_grade"], "2/4")

        # 6. Invalid Bearer token returns 401; bare anonymous returns []
        bad_hist = self.client.get("/api/history", headers={"Authorization": "Bearer invalid.token.value"})
        self.assertEqual(bad_hist.status_code, 401)
        anon_hist = self.client.get("/api/history")
        self.assertEqual(anon_hist.status_code, 200)
        self.assertEqual(anon_hist.json(), [])

        # 7. Deleting saved report reduces saved_reports_count to 0 while keeping total_scans_completed=1
        del_resp = self.client.delete(f"/api/history/{diag_json['scan_id']}", headers=headers2)
        self.assertEqual(del_resp.status_code, 200)
        prof_after_del = self.client.get(f"/api/users/profile/{uid}", headers=headers2).json()
        self.assertEqual(prof_after_del["saved_reports_count"], 0)
        self.assertEqual(prof_after_del["total_scans_completed"], 1)

    @patch("app.api.diagnose.analyze_vision")
    def test_streaming_diagnose_emits_stage1_before_complete(self, mock_vision):
        from app.schemas.schemas import (
            CarePlan,
            CropIdentification,
            DiagnosisDetail,
            TreatmentStep,
            VisionDiagnosisResult,
        )

        def _fake_analyze(**kwargs):
            cb = kwargs.get("progress_callback")
            if cb:
                cb({
                    "stage": "stage1",
                    "detected_crop": "Tomato",
                    "crop_mismatch": True,
                    "visual_severity_score": 2,
                    "visual_severity_grade": "2/4",
                    "visible_symptoms": ["White powdery mold patches"],
                })
            return VisionDiagnosisResult(
                status="success",
                scan_target="leaf",
                crop_identification=CropIdentification(name="Tomato", alternatives=["Potato"], confidence=None),
                diagnosis=DiagnosisDetail(
                    label="Powdery Mildew",
                    category="fungal",
                    alternatives=["Surface Dust / Chemical Spray Residue"],
                    severity="Medium",
                    severity_score=2,
                    severity_grade="2/4",
                    severity_label="Moderate visible damage",
                ),
                care=CarePlan(steps=[TreatmentStep(step=1, title="Sanitation", action="Remove coated lower leaves", category="immediate", action_type="curative")]),
                visual_severity_score=2,
                visual_severity_grade="2/4",
                image_observations=["White powdery mold patches"],
                provider="Local Ollama Vision (gemma3:4b)",
            )

        mock_vision.side_effect = _fake_analyze

        su = self.client.post("/api/users/signup", json={"name": "Stream Farmer", "phone": "9000002222", "password": "Password123!"})
        token = su.json()["access_token"]
        resp = self.client.post(
            "/api/diagnose/stream",
            files={"image": ("leaf.jpg", _green_leaf_bytes(), "image/jpeg")},
            data={"crop": "Potato", "lang": "en", "scan_target": "leaf"},
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(resp.status_code, 200)
        events = [json.loads(line) for line in resp.text.strip().splitlines() if line.strip()]
        ev_names = [e["event"] for e in events]
        self.assertEqual(ev_names, ["stage1", "complete"])
        self.assertEqual(events[0]["data"]["detected_crop"], "Tomato")
        self.assertTrue(events[1]["data"]["history_saved"])

    def test_failed_diagnose_releases_guest_quota(self):
        session_id = "gst_release_quota_test"
        with patch("app.api.diagnose.analyze_vision", side_effect=RuntimeError("Simulated Ollama offline")):
            resp = self.client.post(
                "/api/diagnose",
                files={"image": ("leaf.jpg", _green_leaf_bytes(), "image/jpeg")},
                data={"crop": "Tomato", "lang": "en", "scan_target": "leaf"},
                headers={"X-Guest-Session-ID": session_id},
            )
        self.assertEqual(resp.status_code, 500)
        q_resp = self.client.get("/api/guest/quota", headers={"X-Guest-Session-ID": session_id})
        self.assertEqual(q_resp.status_code, 200)
        self.assertEqual(q_resp.json()["scans_used"], 0)


class TestSeverityConsistencyPowderyMildewAndSpeedRouting(unittest.TestCase):
    def test_uncertain_powdery_abnormality_never_contradicts_severity(self):
        raw = json.dumps({
            "is_plant": True,
            "crop_name": "Tomato",
            "crop_alternatives": ["Potato"],
            "visible_symptoms": ["White powdery mold patches on serrated leaflets"],
            "diagnosis_label": "Visible abnormality detected — cause uncertain",
            "category": "unknown",
            "severity": "Medium",
        })
        res = parse_vision_json_response(raw, scan_target="leaf", crop_hint="Potato", provider_name="Local Ollama Vision (gemma3:4b)", lang="en")
        self.assertIsNotNone(res.visual_severity_score)
        self.assertIn(res.visual_severity_grade, ("1/4", "2/4", "3/4", "4/4"))
        self.assertIn("powdery mildew", res.diagnosis.label.lower())
        self.assertEqual(res.diagnosis.category, "fungal")
        self.assertIn("Surface Dust / Chemical Spray Residue", res.diagnosis.alternatives)
        self.assertGreaterEqual(len(res.care.steps), 4)

    def test_insufficient_evidence_never_emits_medium_severity(self):
        raw = json.dumps({
            "is_plant": True,
            "visual_health_status": "insufficient_evidence",
            "visible_symptoms": ["Blurry out-of-focus foliage"],
            "diagnosis_label": "Insufficient evidence to determine visible health status",
            "category": "unknown",
            "severity": "Medium",
        })
        res = parse_vision_json_response(raw, scan_target="leaf", crop_hint="Tomato", provider_name="Local", lang="hi")
        self.assertIsNone(res.visual_severity_score)
        self.assertEqual(res.visual_severity_grade, "Not assessable")
        self.assertEqual(res.diagnosis.severity, "Not assessable")
        loc_hi = localize_diagnosis_result({"visual_severity_grade": "Not assessable", "severity": "Not assessable", "disease_name": "Insufficient Evidence"}, "hi")
        self.assertIn("निर्धारित नहीं", loc_hi["visual_severity_label"])

    def test_fast_video_single_stage_skips_stage2(self):
        call_count = 0

        def fake_urlopen(req, timeout=180):
            nonlocal call_count
            call_count += 1
            resp = MagicMock()
            resp.read.return_value = json.dumps({
                "total_duration": 1_000_000_000,
                "load_duration": 0,
                "prompt_eval_duration": 500_000_000,
                "eval_duration": 500_000_000,
                "prompt_eval_count": 200,
                "eval_count": 60,
                "response": json.dumps({
                    "is_plant_or_part": True,
                    "plant_part": "leaf",
                    "detected_crop": "Tomato",
                    "crop_alternatives": ["Potato"],
                    "observed_crop_characteristics": ["Deeply serrated compound leaflets"],
                    "visual_health_status": "abnormalities_detected",
                    "abnormality_present": True,
                    "visible_abnormalities": ["White powdery coating on upper blade"],
                    "abnormality_types": ["powdery"],
                    "severity_extent": "medium",
                }),
            }).encode("utf-8")
            ctx = MagicMock()
            ctx.__enter__.return_value = resp
            return ctx

        img = Image.new("RGB", (200, 200), color=(40, 140, 50))
        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res = analyze_image_with_local_provider(img, crop_hint="Potato", scan_target="leaf", lang="en", fast_video=True)
        self.assertEqual(call_count, 1)
        self.assertEqual(res.performance_metrics["stages_executed"], 1)
        self.assertIn("Powdery Mildew", res.diagnosis.label)
        self.assertEqual(res.visual_severity_score, 2)

    @patch("urllib.request.urlopen", side_effect=AssertionError("Should NOT call slow Ollama for deterministic math/agro dosage"))
    def test_chat_math_and_dosage_bypass_ollama(self, _mock_net):
        math_reply = generate_chat_llm(message="Calculate 2.5 acres * 200 ml/acre total", crop="Tomato", lang_code="en")
        self.assertIn("500", math_reply["reply"])
        agro_reply = generate_chat_llm(
            message="What organic dosage or treatment is best for powdery mildew?",
            crop="Tomato",
            lang_code="en",
            diagnosis_context={"crop": "Tomato", "disease_name": "Powdery Mildew"},
        )
        self.assertIn("Tomato", agro_reply["reply"])
        self.assertTrue(len(agro_reply["reply"]) > 30)

    def test_conditional_fast_path_single_pass_confirmed_crop(self):
        call_count = 0

        def fake_urlopen(req, timeout=180):
            nonlocal call_count
            call_count += 1
            resp = MagicMock()
            resp.read.return_value = json.dumps({
                "total_duration": 1_200_000_000,
                "load_duration": 0,
                "prompt_eval_duration": 700_000_000,
                "eval_duration": 500_000_000,
                "prompt_eval_count": 220,
                "eval_count": 65,
                "response": json.dumps({
                    "is_plant_or_part": True,
                    "plant_part": "leaf",
                    "detected_crop": "Tomato",
                    "crop_alternatives": [],
                    "observed_crop_characteristics": ["Deeply serrated compound leaflets"],
                    "visual_health_status": "abnormalities_detected",
                    "abnormality_present": True,
                    "visible_abnormalities": ["White powdery coating on upper leaf surface"],
                    "abnormality_types": ["powdery"],
                    "severity_extent": "medium",
                }),
            }).encode("utf-8")
            ctx = MagicMock()
            ctx.__enter__.return_value = resp
            return ctx

        img = Image.new("RGB", (600, 600), color=(40, 140, 50))
        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res = analyze_image_with_local_provider(img, crop_hint="Tomato", scan_target="leaf", lang="en", fast_video=False)
        self.assertEqual(call_count, 1)
        self.assertEqual(res.performance_metrics["stages_executed"], 1)
        self.assertTrue(res.performance_metrics["fast_path_used"])
        self.assertEqual(res.performance_metrics["fast_path_reason"], "confirmed_crop_unambiguous_symptom")
        self.assertEqual(res.performance_metrics["image_dims_sent"], "512x512")
        self.assertLess(res.performance_metrics["care_retrieval_duration_s"], 0.1)
        self.assertIn("Powdery Mildew", res.diagnosis.label)
        self.assertGreaterEqual(len(res.care.steps), 4)

    def test_conditional_fast_path_escalates_on_mismatch_and_ambiguous_symptoms(self):
        def _run_case(detected_crop, crop_hint, abn_types):
            calls = 0

            def fake_urlopen(req, timeout=180):
                nonlocal calls
                calls += 1
                resp = MagicMock()
                if calls == 1:
                    payload = {
                        "is_plant_or_part": True,
                        "plant_part": "leaf",
                        "detected_crop": detected_crop,
                        "crop_alternatives": ["Potato"] if detected_crop == "Tomato" else ["Tomato"],
                        "observed_crop_characteristics": ["Deeply toothed serrated leaflets"],
                        "visual_health_status": "abnormalities_detected",
                        "abnormality_present": True,
                        "visible_abnormalities": ["Mixed foliar discoloration and spots"],
                        "abnormality_types": abn_types,
                        "severity_extent": "medium",
                    }
                else:
                    payload = {
                        "diagnosis_label": f"Provisional {detected_crop} Foliar Syndrome",
                        "category": "fungal",
                        "disease_alternatives": ["Early Blight", "Nutrient Chlorosis"],
                        "severity": "Medium",
                        "differential_comparison": "Escalated Stage-2 differential verified mismatch/mixed signals.",
                        "additional_observations_needed": ["Inspect lower foliage in daylight."],
                    }
                resp.read.return_value = json.dumps({
                    "total_duration": 1_000_000_000,
                    "load_duration": 0,
                    "prompt_eval_duration": 600_000_000,
                    "eval_duration": 400_000_000,
                    "prompt_eval_count": 200,
                    "eval_count": 50,
                    "response": json.dumps(payload),
                }).encode("utf-8")
                ctx = MagicMock()
                ctx.__enter__.return_value = resp
                return ctx

            img = Image.new("RGB", (240, 240), color=(45, 130, 55))
            with patch("urllib.request.urlopen", side_effect=fake_urlopen):
                res = analyze_image_with_local_provider(img, crop_hint=crop_hint, scan_target="leaf", lang="en", fast_video=False)
            return calls, res

        # Case A: Tomato image with Potato hint -> crop mismatch escalates to Stage 2
        calls_mismatch, res_mismatch = _run_case("Tomato", "Potato", ["powdery"])
        self.assertEqual(calls_mismatch, 2)
        self.assertEqual(res_mismatch.performance_metrics["stages_executed"], 2)
        self.assertFalse(res_mismatch.performance_metrics["fast_path_used"])
        self.assertEqual(res_mismatch.performance_metrics["fast_path_reason"], "crop_mismatch")

        # Case B: Mixed 3-way conflicting abnormalities -> escalates to Stage 2
        calls_mixed, res_mixed = _run_case("Tomato", "Tomato", ["spot", "powdery", "yellowing"])
        self.assertEqual(calls_mixed, 2)
        self.assertEqual(res_mixed.performance_metrics["stages_executed"], 2)
        self.assertEqual(res_mixed.performance_metrics["fast_path_reason"], "multiple_conflicting_abnormality_types")

    def test_13_language_localization_completeness(self):
        base = {
            "scan_id": "scn_loc_test",
            "status": "success",
            "crop": "Tomato",
            "disease_name": "Suspected Powdery Mildew",
            "severity": "Medium",
            "visual_severity_grade": "2/4",
            "organic_cures": [
                {"step": 1, "title": "Prune Infected Leaves", "action": "Remove heavily spotted lower leaves.", "category": "immediate", "action_type": "curative"}
            ],
            "chemical_cures": [],
            "prevention_tip": "Avoid overhead evening irrigation.",
        }
        langs = ["en", "hi", "kn", "te", "ta", "mr", "gu", "pa", "bn", "ml", "or", "as", "ur"]
        for code in langs:
            out = localize_diagnosis_result(dict(base), lang=code)
            self.assertEqual(out.get("scan_id"), "scn_loc_test", f"Failed lang {code}")
            self.assertTrue(out.get("visual_severity_label"), f"Missing visual_severity_label for {code}")


if __name__ == "__main__":
    unittest.main()
