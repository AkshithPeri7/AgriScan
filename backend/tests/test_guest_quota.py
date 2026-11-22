import unittest
import io
import os
import sys
import json
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db, ensure_schema_migrations
from app.models.models import User, Scan, GuestUsage
from app.schemas.schemas import VisionDiagnosisResult, CropIdentification, DiagnosisDetail, CarePlan, TreatmentStep

# Isolated in-memory SQLite database
TEST_DATABASE_URL = "sqlite:///:memory:"
test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

def make_dummy_jpeg():
    """Generates minimal valid JPEG header/bytes for file upload testing."""
    return b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x01\x00`\x00`\x00\x00\xff\xdb\x00C\x00\x08\x06\x06\x07\x06\x05\x08\x07\x07\x07\t\t\x08\n\x0c\x14\r\x0c\x0b\x0b\x0c\x19\x12\x13\x0f\x14\x1d\x1a\x1f\x1e\x1d\x1a\x1c\x1c $.' \",#\x1c\x1c(7),01444\x1f'9=82<.342\xff\xc0\x00\x0b\x08\x00\x01\x00\x01\x01\x01\x11\x00\xff\xda\x00\x08\x01\x01\x00\x00?\x00\xbf\x00\xff\xd9"

def make_mock_vision_success(crop="Tomato", disease="Early Blight", scan_target="leaf"):
    return VisionDiagnosisResult(
        status="success",
        scan_target=scan_target,
        selected_crop_hint=crop,
        image_observations=["Visible foliar symptoms observed."],
        crop_identification=CropIdentification(name=crop, confidence=0.95),
        diagnosis=DiagnosisDetail(label=disease, severity="Medium", confidence=0.91, category="disease", latin_name="Alternaria solani"),
        care=CarePlan(immediate_steps=["Spray Neem Oil"], steps=[TreatmentStep(step=1, action="Neem Oil", dosage="5ml/L", precaution="Apply at evening", description="Anti-fungal")]),
        model_provider="AgriScan Vision Test",
        is_provisional=True,
        visual_severity_score=2,
        visual_severity_grade="2/4",
        visual_severity_label="Moderate visible damage",
        provisional_notes="Test provisional observation",
        performance_metrics={"inference_ms": 10.0}
    )

class TestGuestQuotaEnforcement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=test_engine)
        ensure_schema_migrations(test_engine)
        app.dependency_overrides[get_db] = override_get_db
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=test_engine)

    def setUp(self):
        self.db = TestingSessionLocal()
        self.client.cookies.clear()

    def tearDown(self):
        self.db.close()

    def test_01_new_guest_starts_with_two_scans(self):
        """Scenario 1: Fresh anonymous visitor has 2 remaining free scans."""
        resp = self.client.get("/api/guest/quota")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["is_guest"])
        self.assertEqual(data["scan_limit"], 2)
        self.assertEqual(data["scans_used"], 0)
        self.assertEqual(data["scans_remaining"], 2)
        self.assertTrue(data["can_scan"])
        self.assertIn("agriscan_guest_session", resp.cookies)

    @patch("app.api.diagnose.analyze_vision")
    def test_02_first_successful_scan_consumes_one(self, mock_vision):
        """Scenario 2: Successful leaf diagnosis consumes 1 scan (1 remains)."""
        mock_vision.return_value = make_mock_vision_success(crop="Tomato", disease="Early Blight", scan_target="leaf")

        dummy_img = make_dummy_jpeg()
        session_id = "gst_test_session_user_alpha"
        resp = self.client.post(
            "/api/diagnose",
            data={"crop": "Tomato", "lang": "en", "scan_target": "leaf"},
            files={"image": ("test_leaf.jpg", dummy_img, "image/jpeg")},
            headers={"X-Guest-Session-ID": session_id}
        )
        self.assertEqual(resp.status_code, 200)
        diag = resp.json()
        self.assertEqual(diag["crop"], "Tomato")
        self.assertIn("Early Blight", diag["disease_name"])
        self.assertIsNotNone(diag.get("guest_quota"))
        self.assertEqual(diag["guest_quota"]["scans_used"], 1)
        self.assertEqual(diag["guest_quota"]["scans_remaining"], 1)
        self.assertTrue(diag["guest_quota"]["can_scan"])

        # Verify quota endpoint reflects 1/2
        q_resp = self.client.get("/api/guest/quota", headers={"X-Guest-Session-ID": session_id})
        self.assertEqual(q_resp.json()["scans_used"], 1)
        self.assertEqual(q_resp.json()["scans_remaining"], 1)

    @patch("app.api.diagnose.analyze_vision")
    def test_03_second_successful_scan_consumes_second(self, mock_vision):
        """Scenario 3: Second successful diagnosis consumes second scan (0 remain)."""
        mock_vision.return_value = make_mock_vision_success(crop="Farm Soil", disease="Loamy Soil Surface", scan_target="soil")

        dummy_img = make_dummy_jpeg()
        session_id = "gst_test_session_user_alpha"
        resp = self.client.post(
            "/api/diagnose",
            data={"crop": "Farm Soil", "lang": "en", "scan_target": "soil"},
            files={"image": ("test_soil.jpg", dummy_img, "image/jpeg")},
            headers={"X-Guest-Session-ID": session_id}
        )
        self.assertEqual(resp.status_code, 200)
        diag = resp.json()
        self.assertEqual(diag["guest_quota"]["scans_used"], 2)
        self.assertEqual(diag["guest_quota"]["scans_remaining"], 0)
        self.assertFalse(diag["guest_quota"]["can_scan"])

    @patch("app.api.diagnose.analyze_vision")
    def test_04_third_scan_is_strictly_blocked(self, mock_vision):
        """Scenario 4: Third scan attempt is rejected with 403 before invoking vision/Ollama."""
        dummy_img = make_dummy_jpeg()
        session_id = "gst_test_session_user_alpha"
        resp = self.client.post(
            "/api/diagnose",
            data={"crop": "Tomato", "lang": "en", "scan_target": "leaf"},
            files={"image": ("test_leaf3.jpg", dummy_img, "image/jpeg")},
            headers={"X-Guest-Session-ID": session_id}
        )
        self.assertEqual(resp.status_code, 403)
        detail = resp.json().get("detail", {})
        self.assertEqual(detail.get("code"), "GUEST_SCAN_LIMIT_REACHED")
        self.assertEqual(detail.get("scan_limit"), 2)
        self.assertEqual(detail.get("scans_used"), 2)
        self.assertEqual(detail.get("scans_remaining"), 0)
        # Verify vision model was NEVER called on third scan
        mock_vision.assert_not_called()

    @patch("app.api.diagnose.analyze_vision")
    def test_05_failed_image_does_not_consume_scan(self, mock_vision):
        """Scenario 5: Non-plant image rejection does not consume a scan slot."""
        mock_vision.return_value = VisionDiagnosisResult(
            status="no_target",
            warning="No plant leaf or agricultural foliage detected. Please photograph actual crops.",
            crop_identification=CropIdentification(name="None", confidence=0.0),
            diagnosis=DiagnosisDetail(label="No Plant", severity="None", confidence=0.0)
        )

        dummy_img = make_dummy_jpeg()
        session_id = "gst_test_session_user_beta"
        resp = self.client.post(
            "/api/diagnose",
            data={"crop": "Tomato", "lang": "en", "scan_target": "leaf"},
            files={"image": ("selfie.jpg", dummy_img, "image/jpeg")},
            headers={"X-Guest-Session-ID": session_id}
        )
        self.assertEqual(resp.status_code, 200)
        # Scans used must remain 0
        q_resp = self.client.get("/api/guest/quota", headers={"X-Guest-Session-ID": session_id})
        self.assertEqual(q_resp.json()["scans_used"], 0)
        self.assertEqual(q_resp.json()["scans_remaining"], 2)

    def test_06_text_only_chat_does_not_consume_scan(self):
        """Scenario 7: Ordinary text questions in AI chat do not consume quota."""
        session_id = "gst_test_session_user_gamma"
        resp = self.client.post(
            "/api/chat",
            json={"message": "What is the recommended fertilizer for tomato?", "crop": "Tomato", "lang_code": "en"},
            headers={"X-Guest-Session-ID": session_id}
        )
        self.assertEqual(resp.status_code, 200)
        # Quota remains 2
        q_resp = self.client.get("/api/guest/quota", headers={"X-Guest-Session-ID": session_id})
        self.assertEqual(q_resp.json()["scans_used"], 0)
        self.assertEqual(q_resp.json()["scans_remaining"], 2)

    def test_07_video_call_greetings_do_not_consume_scan(self):
        """Scenario 8: Conversational greetings in video call do not consume quota."""
        session_id = "gst_test_session_user_gamma"
        resp = self.client.post(
            "/api/video-chat",
            json={"frame_base64": "data:image/jpeg;base64,dummyframebytes", "query": "Hello", "crop": "Tomato", "lang_code": "en"},
            headers={"X-Guest-Session-ID": session_id}
        )
        self.assertEqual(resp.status_code, 200)
        # Quota remains 2
        q_resp = self.client.get("/api/guest/quota", headers={"X-Guest-Session-ID": session_id})
        self.assertEqual(q_resp.json()["scans_used"], 0)
        self.assertEqual(q_resp.json()["scans_remaining"], 2)

    @patch("app.services.vision_diagnosis.analyze_vision")
    def test_08_chat_attached_photo_diagnosis_consumes_scan(self, mock_vision):
        """Scenario 10: Explicit photo attachment in chat consumes 1 quota."""
        mock_vision.return_value = make_mock_vision_success(crop="Tomato", disease="Leaf Spot", scan_target="leaf")

        dummy_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        session_id = "gst_test_session_user_delta"
        resp = self.client.post(
            "/api/chat",
            json={"message": "Diagnose this leaf", "crop": "Tomato", "lang_code": "en", "image_base64": dummy_b64},
            headers={"X-Guest-Session-ID": session_id}
        )
        self.assertEqual(resp.status_code, 200)
        q_resp = self.client.get("/api/guest/quota", headers={"X-Guest-Session-ID": session_id})
        self.assertEqual(q_resp.json()["scans_used"], 1)
        self.assertEqual(q_resp.json()["scans_remaining"], 1)

    def test_09_database_persistence_across_restart(self):
        """Scenario 13: Usage records persist in database across simulated restarts."""
        session_id = "gst_test_session_user_alpha"
        # Directly query the database
        record = self.db.query(GuestUsage).filter(GuestUsage.session_id == session_id).first()
        self.assertIsNotNone(record)
        self.assertEqual(record.scans_used, 2)

    def test_10_authenticated_farmer_is_unlimited(self):
        """Scenario 17: Registered farmer login bypasses guest scan limits."""
        # Create registered farmer
        signup_resp = self.client.post("/api/users/signup", json={
            "name": "Eshwar Gowda",
            "phone": "9900112233",
            "password": "Password99",
            "preferred_lang": "kn"
        })
        self.assertEqual(signup_resp.status_code, 201)
        token = signup_resp.json()["access_token"]
        user_id = signup_resp.json()["id"]

        # Check quota as authenticated user
        resp = self.client.get("/api/guest/quota", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertFalse(data["is_guest"])
        self.assertTrue(data["can_scan"])
        self.assertIsNone(data["scan_limit"])
        self.assertIsNone(data["scans_remaining"])

    def test_11_claim_guest_scans_to_account(self):
        """Scenario 19 & 20: Guest reports can be claimed safely by newly created user."""
        session_id = "gst_test_session_to_claim"
        # Insert a scan record owned by this guest session
        scan_id = "scn_guest_claim_01"
        scan = Scan(
            id=scan_id,
            user_id=None,
            guest_session_id=session_id,
            crop_name="Tomato",
            disease_name="Early Blight",
            latin_name="Alternaria solani",
            confidence=0.94,
            severity="Medium",
            image_url="/uploads/sample.jpg",
            notes="{}"
        )
        self.db.add(scan)
        self.db.commit()

        # Signup new user
        signup_resp = self.client.post("/api/users/signup", json={
            "name": "Shivanna Patil",
            "phone": "9845012345",
            "password": "SecurePassword1",
            "preferred_lang": "kn"
        })
        self.assertEqual(signup_resp.status_code, 201)
        token = signup_resp.json()["access_token"]
        user_id = signup_resp.json()["id"]

        # Claim scans with matching session cookie and confirmed consent
        from app.services.guest_quota_service import sign_session_token
        self.client.cookies.set("agriscan_guest_session", sign_session_token(session_id))
        claim_resp = self.client.post(
            "/api/guest/claim",
            json={"guest_session_id": session_id, "confirm_consent": True},
            headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(claim_resp.status_code, 200)
        self.assertEqual(claim_resp.json()["claimed_scans"], 1)

        # Verify scan record in DB now belongs to Shivanna
        updated = self.db.query(Scan).filter(Scan.id == scan_id).first()
        self.assertEqual(updated.user_id, user_id)

    def test_12_all_13_languages_contain_quota_strings(self):
        """Scenario 21: All 13 languages contain complete, non-empty quota keys."""
        locales_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app", "i18n"))
        langs = ["en", "kn", "hi", "te", "ta", "mr", "bn", "gu", "pa", "ml", "or", "as", "ur"]
        required_keys = [
            "guest_mode_badge",
            "guest_2_free_scans",
            "guest_1_scan_remaining",
            "guest_0_scans_remaining",
            "guest_limit_title",
            "guest_limit_desc",
            "guest_limit_create_account",
            "guest_limit_login",
            "guest_limit_not_now",
            "guest_limit_back_to_home",
            "continue_exploring",
            "no_scans_remaining",
            "free_scan_limit_reached"
        ]

        for lang in langs:
            p = os.path.join(locales_dir, f"{lang}.json")
            self.assertTrue(os.path.exists(p), f"Missing locale: {lang}.json")
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            for k in required_keys:
                self.assertIn(k, data, f"Missing key '{k}' in {lang}.json")
                self.assertTrue(len(data[k].strip()) > 0, f"Empty key '{k}' in {lang}.json")

    def test_13_long_running_inference_safe_lease_and_renewal(self):
        """Scenario 22: Safe for long-running requests (>90s Ollama inference) with lease renewal."""
        from datetime import datetime, timedelta
        from app.services.guest_quota_service import (
            reserve_guest_scan,
            renew_guest_scan_lease,
            finalize_guest_scan,
            get_or_create_usage_record,
            DEFAULT_RESERVATION_TIMEOUT_SECONDS
        )

        session_id = "gst_long_runner_test"
        # 1. Default reservation timeout is at least 180s (safe for >90s inference)
        self.assertGreaterEqual(DEFAULT_RESERVATION_TIMEOUT_SECONDS, 180)

        # 2. Reserve slot
        res_id = reserve_guest_scan(self.db, session_id=session_id)
        usage = get_or_create_usage_record(self.db, session_id)
        self.assertEqual(usage.status, "processing")
        self.assertEqual(usage.reservation_id, res_id)

        # Verify reserved_until is well past 90s from now
        now = datetime.utcnow()
        self.assertGreater(usage.reserved_until, now + timedelta(seconds=120))

        # 3. Test explicit lease renewal during long inference run
        renewed = renew_guest_scan_lease(self.db, session_id=session_id, reservation_id=res_id, extension_seconds=240)
        self.assertTrue(renewed)
        self.db.refresh(usage)
        self.assertGreater(usage.reserved_until, now + timedelta(seconds=200))

        # 4. Finalize after simulated long-running inference
        quota = finalize_guest_scan(self.db, session_id=session_id, reservation_id=res_id)
        self.assertEqual(quota["scans_used"], 1)
        self.db.refresh(usage)
        self.assertEqual(usage.status, "idle")
        self.assertIsNone(usage.reservation_id)
        self.assertEqual(usage.last_completed_reservation_id, res_id)

    def test_14_simultaneous_requests_prevent_quota_bypass_and_double_charge(self):
        """Scenario 23: Simultaneous scans cannot bypass quota; retries cannot double-charge."""
        from fastapi import HTTPException
        from app.services.guest_quota_service import (
            reserve_guest_scan,
            finalize_guest_scan,
            get_or_create_usage_record
        )

        session_id = "gst_concurrency_guard_test"
        # Guest starts at 1 scan used
        usage = get_or_create_usage_record(self.db, session_id)
        usage.scans_used = 1
        self.db.commit()

        # Request A starts and locks the slot
        res_a = reserve_guest_scan(self.db, session_id=session_id, idempotency_key="req_key_a")
        self.assertEqual(res_a, "req_key_a")

        # Request B attempts to reserve concurrently while Request A is processing
        with self.assertRaises(HTTPException) as ctx:
            reserve_guest_scan(self.db, session_id=session_id, idempotency_key="req_key_b")
        self.assertEqual(ctx.exception.status_code, 429)
        self.assertEqual(ctx.exception.detail["code"], "CONCURRENT_SCAN_IN_PROGRESS")

        # Request A finalizes successfully
        quota_after_a = finalize_guest_scan(self.db, session_id=session_id, reservation_id=res_a)
        self.assertEqual(quota_after_a["scans_used"], 2)

        # Retry of Request A with same reservation_id must NOT double-charge!
        quota_retry = finalize_guest_scan(self.db, session_id=session_id, reservation_id=res_a)
        self.assertEqual(quota_retry["scans_used"], 2)  # Remains 2, not 3!

        # Now that 2/2 scans used, any new scan attempt is strictly blocked with 403
        with self.assertRaises(HTTPException) as ctx:
            reserve_guest_scan(self.db, session_id=session_id, idempotency_key="req_key_c")
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertEqual(ctx.exception.detail["code"], "GUEST_SCAN_LIMIT_REACHED")

    def test_15_guest_history_ownership_and_stolen_id_rejection(self):
        """Scenario 24: Possession of a guessed/stolen identifier cannot access another guest's reports."""
        from app.services.guest_quota_service import sign_session_token

        victim_session = "gst_genuine_victim_12345"
        attacker_session = "gst_attacker_probe_67890"

        # Create private guest scan belonging to victim_session
        scan_id = "scn_secret_guest_report"
        scan = Scan(
            id=scan_id,
            user_id=None,
            guest_session_id=victim_session,
            crop_name="Tomato",
            disease_name="Bacterial Spot",
            latin_name="Xanthomonas",
            confidence=0.92,
            severity="Medium",
            image_url="/uploads/secret.jpg",
            notes="{}"
        )
        self.db.add(scan)
        self.db.commit()

        # 1. Attacker tries to access report with attacker's cookie -> 403 Forbidden
        self.client.cookies.set("agriscan_guest_session", sign_session_token(attacker_session))
        resp_attacker = self.client.get(f"/api/history/{scan_id}")
        self.assertEqual(resp_attacker.status_code, 403)

        # 2. Attacker attempts to forge victim session without server signature -> 403 Forbidden
        self.client.cookies.set("agriscan_guest_session", "gst_genuine_victim_12345.forged_bad_signature")
        resp_forged = self.client.get(f"/api/history/{scan_id}")
        self.assertEqual(resp_forged.status_code, 403)

        # 3. Genuine victim with genuine server-signed cookie can view report -> 200 OK
        self.client.cookies.set("agriscan_guest_session", sign_session_token(victim_session))
        resp_victim = self.client.get(f"/api/history/{scan_id}")
        self.assertEqual(resp_victim.status_code, 200)
        self.assertEqual(resp_victim.json()["id"], scan_id)
        self.assertEqual(resp_victim.json()["disease_name"], "Bacterial Spot")

    def test_16_authenticated_report_claiming_security_and_consent(self):
        """Scenario 25: POST /guest/claim verifies identity from JWT token, confirms consent, and prevents session mismatch."""
        from app.services.guest_quota_service import sign_session_token

        # Farmer signs up and gets JWT token
        signup_resp = self.client.post("/api/users/signup", json={
            "name": "Basavaraj Bommai",
            "phone": "9845099887",
            "password": "SecurePassword2",
            "preferred_lang": "kn"
        })
        self.assertEqual(signup_resp.status_code, 201)
        token = signup_resp.json()["access_token"]
        farmer_id = signup_resp.json()["id"]

        own_session = "gst_my_active_session_456"
        other_session = "gst_someone_elses_session_999"

        # Create scan for own_session
        scan_own = Scan(
            id="scn_own_guest_01",
            user_id=None,
            guest_session_id=own_session,
            crop_name="Chilli",
            disease_name="Anthracnose",
            latin_name="Colletotrichum",
            confidence=0.88,
            severity="Medium",
            image_url="/uploads/chilli.jpg",
            notes="{}"
        )
        # Create scan for other_session
        scan_other = Scan(
            id="scn_other_guest_02",
            user_id=None,
            guest_session_id=other_session,
            crop_name="Cotton",
            disease_name="Boll Rot",
            latin_name="Fusarium",
            confidence=0.85,
            severity="High",
            image_url="/uploads/cotton.jpg",
            notes="{}"
        )
        self.db.add_all([scan_own, scan_other])
        self.db.commit()

        # 1. Attacker tries to claim without consent -> 400 Bad Request
        self.client.cookies.set("agriscan_guest_session", sign_session_token(own_session))
        resp_no_consent = self.client.post(
            "/api/guest/claim",
            json={"confirm_consent": False},
            headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(resp_no_consent.status_code, 400)

        # 2. Attacker tries to claim someone else's session ID -> 403 Forbidden (Session Mismatch)
        resp_mismatch = self.client.post(
            "/api/guest/claim",
            json={"guest_session_id": other_session, "confirm_consent": True},
            headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(resp_mismatch.status_code, 403)
        self.assertIn("Session mismatch", resp_mismatch.json()["detail"])

        # 3. Legitimate claim with active session cookie and confirmed consent -> 200 OK
        resp_valid = self.client.post(
            "/api/guest/claim",
            json={"confirm_consent": True},
            headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(resp_valid.status_code, 200)
        self.assertEqual(resp_valid.json()["claimed_scans"], 1)

        # Verify scan_own now belongs to Basavaraj, and scan_other was NOT touched
        self.db.refresh(scan_own)
        self.db.refresh(scan_other)
        self.assertEqual(scan_own.user_id, farmer_id)
        self.assertIsNone(scan_other.user_id)  # other guest's scan is completely untouched!


if __name__ == "__main__":
    unittest.main()
