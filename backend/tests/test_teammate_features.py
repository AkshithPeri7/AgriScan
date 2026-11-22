import unittest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db

# Create an isolated in-memory SQLite database for testing so agriscan.db is NEVER touched or polluted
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

class TestTeammateFeatures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=test_engine)
        app.dependency_overrides[get_db] = override_get_db
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=test_engine)

    def test_weather_endpoints(self):
        """Verify /api/weather returns valid structured agro-meteorological data with simulation notice."""
        resp = self.client.get("/api/weather?district=bengaluru&crop=Tomato")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        
        # Verify top-level accessors
        self.assertIn("temp_c", data)
        self.assertIn("condition", data)
        self.assertIn("humidity_pct", data)
        self.assertIn("rain_chance_pct", data)
        self.assertIn("agronomic_advisory", data)
        self.assertIsInstance(data["agronomic_advisory"], list)
        
        # Verify scientific & transparency safeguards
        self.assertIn("data_source", data)
        self.assertIn("provider", data)
        self.assertIn("disclaimer", data)
        self.assertIn("current", data)
        self.assertIn("location", data)

    def test_schemes_endpoints(self):
        """Verify /api/schemes and categories return government welfare data safely."""
        # 1. Categories
        cat_resp = self.client.get("/api/schemes/categories")
        self.assertEqual(cat_resp.status_code, 200)
        cats = cat_resp.json()
        self.assertGreater(len(cats), 0)

        # 2. Schemes list (safely handles response model {"count": n, "schemes": [...]})
        schemes_resp = self.client.get("/api/schemes")
        self.assertEqual(schemes_resp.status_code, 200)
        schemes_data = schemes_resp.json()
        
        self.assertIn("count", schemes_data)
        self.assertIn("schemes", schemes_data)
        schemes_list = schemes_data["schemes"]
        self.assertGreater(len(schemes_list), 0)
        self.assertTrue(any("pm-kisan" in s["id"] for s in schemes_list))

        # 3. Single scheme detail
        detail_resp = self.client.get("/api/schemes/pm-kisan")
        self.assertEqual(detail_resp.status_code, 200)
        detail = detail_resp.json()
        self.assertEqual(detail["id"], "pm-kisan")
        self.assertIn("how_to_apply_online", detail)

    def test_calendar_endpoints(self):
        """Verify /api/calendar/stages and dosage calculation return responsible indicative guidance."""
        stages_resp = self.client.get("/api/calendar/stages?crop=Tomato")
        self.assertEqual(stages_resp.status_code, 200)
        stages_data = stages_resp.json()
        self.assertIn("stages", stages_data)
        self.assertGreater(len(stages_data["stages"]), 0)

        calc_resp = self.client.post("/api/calendar/calculate-dosage", json={
            "crop": "Tomato",
            "acres": 2.5,
            "stage_id": "vegetative",
            "method": "drip"
        })
        self.assertEqual(calc_resp.status_code, 200)
        dosage_data = calc_resp.json()
        
        self.assertIn("recommendation", dosage_data)
        self.assertIn("calculated_quantity", dosage_data)
        self.assertTrue(dosage_data.get("is_indicative_only", False))
        self.assertIn("soil_test_notice", dosage_data)
        self.assertIn("Soil Health Card", dosage_data["soil_test_notice"])

    def test_tankmix_safety_rules(self):
        """Verify /api/tankmix/check properly identifies hazardous combinations with safety warnings."""
        # Check Copper + Phosphate incompatibility
        resp = self.client.post("/api/tankmix/check", json={
            "product1": "Copper Oxychloride",
            "product2": "19:19:19 Soluble Fertilizer",
            "product3": "None",
            "crop": "Tomato"
        })
        self.assertEqual(resp.status_code, 200)
        res = resp.json()
        self.assertEqual(res["status"], "danger")
        self.assertIn("recommendation", res)
        # Ensure mandatory safety disclaimer and jar test requirement are present
        self.assertIn("safety_disclaimer", res)
        self.assertIn("jar_test_mandatory", res)

    def test_users_auth_flow(self):
        """Verify signup, login, profile view, update, cross-user 403 denial, and password change."""
        test_phone_a = "9876543210"
        test_name_a = "Ramesh Kumar"
        test_password_a = "SecurePassword123"

        # 1. Signup Farmer A
        signup_resp_a = self.client.post("/api/users/signup", json={
            "name": test_name_a,
            "phone": test_phone_a,
            "password": test_password_a,
            "preferred_lang": "hi"
        })
        self.assertEqual(signup_resp_a.status_code, 201)
        user_a = signup_resp_a.json()
        user_a_id = user_a["id"]
        token_a = user_a.get("access_token")
        self.assertIsNotNone(token_a)

        # 2. Duplicate signup should be rejected
        dup_resp = self.client.post("/api/users/signup", json={
            "name": test_name_a,
            "phone": test_phone_a,
            "password": test_password_a,
            "preferred_lang": "hi"
        })
        self.assertEqual(dup_resp.status_code, 400)

        # 3. Signup Farmer B
        test_phone_b = "9123456789"
        test_name_b = "Suresh Patel"
        test_password_b = "AnotherSecurePwd456"
        signup_resp_b = self.client.post("/api/users/signup", json={
            "name": test_name_b,
            "phone": test_phone_b,
            "password": test_password_b,
            "preferred_lang": "kn"
        })
        self.assertEqual(signup_resp_b.status_code, 201)
        user_b = signup_resp_b.json()
        user_b_id = user_b["id"]
        token_b = user_b.get("access_token")
        self.assertIsNotNone(token_b)

        # 4. Login with Mobile Number
        login_resp = self.client.post("/api/users/login", json={
            "identifier": test_phone_a,
            "password": test_password_a,
            "preferred_lang": "kn"
        })
        self.assertEqual(login_resp.status_code, 200)
        self.assertEqual(login_resp.json()["id"], user_a_id)
        self.assertEqual(login_resp.json()["preferred_lang"], "kn")

        # 5. Login with Wrong Password
        bad_login = self.client.post("/api/users/login", json={
            "identifier": test_phone_a,
            "password": "WrongPassword",
            "preferred_lang": "kn"
        })
        self.assertEqual(bad_login.status_code, 401)

        # 6. Cross-User Authorization Check: Farmer A attempts to modify Farmer B's profile
        unauth_update = self.client.put(
            f"/api/users/profile/{user_b_id}",
            json={"birthdate": "1985-01-01", "farm_description": "Hacked Profile"},
            headers={"Authorization": f"Bearer {token_a}"}
        )
        self.assertEqual(unauth_update.status_code, 403)

        # 7. Cross-User Authorization Check: Farmer A attempts to change Farmer B's password
        unauth_pwd = self.client.post(
            f"/api/users/change-password/{user_b_id}",
            json={"current_password": test_password_b, "new_password": "HackedPassword999"},
            headers={"Authorization": f"Bearer {token_a}"}
        )
        self.assertEqual(unauth_pwd.status_code, 403)

        # 8. Authorized profile update by Farmer A for own profile
        update_resp = self.client.put(
            f"/api/users/profile/{user_a_id}",
            json={
                "birthdate": "1990-05-15",
                "farm_description": "5 acres irrigated tomato farm with drip irrigation"
            },
            headers={"Authorization": f"Bearer {token_a}"}
        )
        self.assertEqual(update_resp.status_code, 200)
        self.assertEqual(update_resp.json()["farm_description"], "5 acres irrigated tomato farm with drip irrigation")

        # 9. Change Password for Farmer A
        pwd_resp = self.client.post(
            f"/api/users/change-password/{user_a_id}",
            json={
                "current_password": test_password_a,
                "new_password": "NewSecurePassword456"
            },
            headers={"Authorization": f"Bearer {token_a}"}
        )
        self.assertEqual(pwd_resp.status_code, 200)

        # 10. Verify login with new password works
        new_login = self.client.post("/api/users/login", json={
            "identifier": test_phone_a,
            "password": "NewSecurePassword456"
        })
        self.assertEqual(new_login.status_code, 200)

if __name__ == "__main__":
    unittest.main()
