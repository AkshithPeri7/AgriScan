import unittest
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db, ensure_schema_migrations
from app.models.models import User, Scan
from app.security import hash_password

# Isolated in-memory SQLite database for testing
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

class TestFarmerSignupAndAuth(unittest.TestCase):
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

    def test_01_valid_required_signup(self):
        """1. Signup with valid required details (Name, Mobile, Password) without crop or region."""
        resp = self.client.post("/api/users/signup", json={
            "name": "Basavaraj Patil",
            "phone": "9876501234",
            "password": "SecurePassword123",
            "preferred_lang": "kn"
        })
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertEqual(data["name"], "Basavaraj Patil")
        self.assertEqual(data["phone"], "9876501234")
        self.assertIsNone(data.get("email"))
        self.assertIsNotNone(data.get("access_token"))
        self.assertTrue(data.get("isLoggedIn"))
        self.assertEqual(data.get("scan_count"), 0)

    def test_02_signup_missing_or_short_name(self):
        """2. Signup without Full Name or name < 2 characters must be rejected with 400."""
        resp = self.client.post("/api/users/signup", json={
            "name": "A",
            "phone": "9876501235",
            "password": "SecurePassword123"
        })
        self.assertEqual(resp.status_code, 400)
        self.assertIn("at least 2 characters", resp.json()["detail"])

        resp2 = self.client.post("/api/users/signup", json={
            "name": "   ",
            "phone": "9876501236",
            "password": "SecurePassword123"
        })
        self.assertEqual(resp2.status_code, 400)

    def test_03_signup_indian_scripts(self):
        """3. Full name written in Indian scripts (Kannada, Hindi) must be accepted."""
        # Kannada name: ರಮೇಶ್ ಗೌಡ
        resp_kn = self.client.post("/api/users/signup", json={
            "name": "ರಮೇಶ್ ಗೌಡ",
            "phone": "9876501237",
            "password": "PasswordKn123",
            "preferred_lang": "kn"
        })
        self.assertEqual(resp_kn.status_code, 201)
        self.assertEqual(resp_kn.json()["name"], "ರಮೇಶ್ ಗೌಡ")

        # Hindi name: सुरेश शर्मा
        resp_hi = self.client.post("/api/users/signup", json={
            "name": "सुरेश शर्मा",
            "phone": "9876501238",
            "password": "PasswordHi123",
            "preferred_lang": "hi"
        })
        self.assertEqual(resp_hi.status_code, 201)
        self.assertEqual(resp_hi.json()["name"], "सुरेश शर्मा")

    def test_04_signup_missing_or_invalid_mobile(self):
        """4. Signup with invalid or short mobile number must be rejected."""
        # Less than 10 digits
        resp = self.client.post("/api/users/signup", json={
            "name": "Test Farmer",
            "phone": "98765",
            "password": "SecurePassword123"
        })
        self.assertEqual(resp.status_code, 400)
        self.assertIn("10-digit mobile number", resp.json()["detail"])

    def test_05_mobile_normalization_and_duplicate_prevention(self):
        """5. Phone numbers with +91, spaces, or dashes are normalized, and duplicate numbers are rejected."""
        phone_orig = "9845011999"
        # First signup
        resp1 = self.client.post("/api/users/signup", json={
            "name": "Farmer Venkat",
            "phone": phone_orig,
            "password": "VenkatPassword1"
        })
        self.assertEqual(resp1.status_code, 201)

        # Duplicate signup with formatted +91 number must be rejected
        resp_dup = self.client.post("/api/users/signup", json={
            "name": "Venkat Duplicate",
            "phone": "+91 98450-11999",
            "password": "AnotherPassword"
        })
        self.assertEqual(resp_dup.status_code, 400)
        self.assertIn("already registered", resp_dup.json()["detail"])

    def test_06_optional_email_validation_and_uniqueness(self):
        """6. Optional email is validated when provided and prevented from duplicates."""
        # Invalid email format
        resp_invalid = self.client.post("/api/users/signup", json={
            "name": "Email Test Farmer",
            "phone": "9876501240",
            "email": "not-a-valid-email",
            "password": "Password123"
        })
        self.assertEqual(resp_invalid.status_code, 400)
        self.assertIn("valid email", resp_invalid.json()["detail"])

        # Valid email signup
        resp_valid = self.client.post("/api/users/signup", json={
            "name": "Anand Rao",
            "phone": "9876501241",
            "email": "anand.rao@example.com",
            "password": "Password123"
        })
        self.assertEqual(resp_valid.status_code, 201)
        self.assertEqual(resp_valid.json()["email"], "anand.rao@example.com")

        # Duplicate email registration rejected
        resp_dup_email = self.client.post("/api/users/signup", json={
            "name": "Different Anand",
            "phone": "9876501242",
            "email": "anand.rao@example.com",
            "password": "Password456"
        })
        self.assertEqual(resp_dup_email.status_code, 400)
        self.assertIn("email address already exists", resp_dup_email.json()["detail"])

    def test_07_login_and_empty_history_for_new_account(self):
        """7. Login using the newly created account returns JWT, and scan history is empty."""
        phone = "9876501250"
        password = "FarmerLoginPass123"

        # Signup
        signup_resp = self.client.post("/api/users/signup", json={
            "name": "Kavitha Gowda",
            "phone": phone,
            "password": password
        })
        self.assertEqual(signup_resp.status_code, 201)
        user_id = signup_resp.json()["id"]

        # Login with mobile number
        login_resp = self.client.post("/api/users/login", json={
            "identifier": phone,
            "password": password
        })
        self.assertEqual(login_resp.status_code, 200)
        token = login_resp.json()["access_token"]
        self.assertIsNotNone(token)

        # History is empty initially
        headers = {"Authorization": f"Bearer {token}"}
        hist_resp = self.client.get("/api/history", headers=headers)
        self.assertEqual(hist_resp.status_code, 200)
        self.assertEqual(hist_resp.json(), [])

    def test_08_optional_farming_details_saved_in_profile(self):
        """8. Farm characteristics (primary crop, state, district, irrigation) can be saved later in Profile."""
        phone = "9876501260"
        password = "ProfilePassword1"

        signup_resp = self.client.post("/api/users/signup", json={
            "name": "Manjunath K",
            "phone": phone,
            "password": password
        })
        self.assertEqual(signup_resp.status_code, 201)
        user_id = signup_resp.json()["id"]
        token = signup_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Update profile with optional farming preferences
        update_resp = self.client.put(f"/api/users/profile/{user_id}", json={
            "primary_crop": "Potato",
            "state": "Karnataka",
            "district": "Hassan",
            "irrigation_type": "Drip System",
            "farm_description": "2 acres red sandy loam soil under drip fertigation"
        }, headers=headers)
        self.assertEqual(update_resp.status_code, 200)
        data = update_resp.json()
        self.assertEqual(data["primary_crop"], "Potato")
        self.assertEqual(data["state"], "Karnataka")
        self.assertEqual(data["district"], "Hassan")
        self.assertEqual(data["irrigation_type"], "Drip System")
        self.assertIn("red sandy loam", data["farm_description"])

    def test_09_existing_users_compatibility(self):
        """9. Pre-existing accounts continue to log in without issues."""
        # Insert a legacy user with no email or primary_crop
        db = TestingSessionLocal()
        legacy_user = User(
            name="Legacy Farmer Doddanna",
            phone="9845099888",
            password_hash=hash_password("LegacyPass123"),
            preferred_lang="kn",
            created_at=None
        )
        db.add(legacy_user)
        db.commit()
        db.close()

        # Login with legacy account
        resp = self.client.post("/api/users/login", json={
            "identifier": "9845099888",
            "password": "LegacyPass123"
        })
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["name"], "Legacy Farmer Doddanna")

if __name__ == "__main__":
    unittest.main()
