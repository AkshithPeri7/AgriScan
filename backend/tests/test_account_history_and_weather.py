import unittest
import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app.models.models import User, Scan

# Create an isolated in-memory SQLite database for testing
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

class TestAccountHistoryAndWeather(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=test_engine)
        app.dependency_overrides[get_db] = override_get_db
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=test_engine)

    def test_new_account_history_isolation(self):
        """
        Verify that a newly created account starts with an empty history,
        and that scans are strictly private to the farmer who created them.
        """
        # 1. Register Farmer A
        resp_a = self.client.post("/api/users/signup", json={
            "name": "Farmer Ramesh",
            "phone": "9845011221",
            "password": "Password123",
            "preferred_lang": "en"
        })
        self.assertEqual(resp_a.status_code, 201)
        data_a = resp_a.json()
        token_a = data_a["access_token"]
        user_id_a = data_a["id"]
        headers_a = {"Authorization": f"Bearer {token_a}"}

        # 2. Check Farmer A history initially - MUST BE EMPTY
        hist_a_initial = self.client.get("/api/history", headers=headers_a)
        self.assertEqual(hist_a_initial.status_code, 200)
        self.assertEqual(hist_a_initial.json(), [])

        # 3. Insert a scan owned by Farmer A directly into DB session
        db = TestingSessionLocal()
        scan_a = Scan(
            id="scn_test_farmer_a_potato",
            user_id=user_id_a,
            crop_name="Potato",
            disease_name="Potato Late Blight",
            latin_name="Phytophthora infestans",
            confidence=95.0,
            severity="High",
            image_url="/uploads/potato.jpg",
            notes=json.dumps({
                "scan_id": "scn_test_farmer_a_potato",
                "status": "success",
                "scan_target": "leaf",
                "image_observations": ["Large water-soaked necrotic lesions on potato leaflet.", "White fungal growth visible on underside."],
                "visual_severity_score": 3,
                "visual_severity_grade": "3/4",
                "visual_severity_label": "Extensive visible damage (35–65% leaf area)",
                "prevention_tip": "Avoid overhead irrigation and bury infected vines."
            })
        )
        db.add(scan_a)
        db.commit()
        db.close()

        # 4. Farmer A now sees exactly their 1 scan
        hist_a_after = self.client.get("/api/history", headers=headers_a)
        self.assertEqual(hist_a_after.status_code, 200)
        scans_a = hist_a_after.json()
        self.assertEqual(len(scans_a), 1)
        self.assertEqual(scans_a[0]["id"], "scn_test_farmer_a_potato")
        self.assertEqual(scans_a[0]["crop_name"], "Potato")

        # 5. Register Farmer B
        resp_b = self.client.post("/api/users/signup", json={
            "name": "Farmer Suresh",
            "phone": "9845011222",
            "password": "Password456",
            "preferred_lang": "en"
        })
        self.assertEqual(resp_b.status_code, 201)
        data_b = resp_b.json()
        token_b = data_b["access_token"]
        user_id_b = data_b["id"]
        headers_b = {"Authorization": f"Bearer {token_b}"}

        # 6. Farmer B logs in and checks history - MUST BE COMPLETELY EMPTY (NO FARMER A SCANS)
        hist_b_initial = self.client.get("/api/history", headers=headers_b)
        self.assertEqual(hist_b_initial.status_code, 200)
        self.assertEqual(hist_b_initial.json(), [])

        # 7. Insert a scan owned by Farmer B
        db = TestingSessionLocal()
        scan_b = Scan(
            id="scn_test_farmer_b_tomato",
            user_id=user_id_b,
            crop_name="Tomato",
            disease_name="Healthy Leaf",
            latin_name="Solanum lycopersicum",
            confidence=98.0,
            severity="Healthy",
            image_url="/uploads/tomato.jpg",
            notes=json.dumps({
                "scan_id": "scn_test_farmer_b_tomato",
                "status": "success",
                "scan_target": "leaf",
                "image_observations": ["Smooth green foliage without chlorosis."],
                "visual_severity_score": 0,
                "visual_severity_grade": "0/4",
                "visual_severity_label": "No obvious visible damage",
                "prevention_tip": "Maintain balanced nutrition and regular scouting."
            })
        )
        db.add(scan_b)
        db.commit()
        db.close()

        # 8. Farmer B sees only their tomato scan
        hist_b_after = self.client.get("/api/history", headers=headers_b)
        self.assertEqual(hist_b_after.status_code, 200)
        scans_b = hist_b_after.json()
        self.assertEqual(len(scans_b), 1)
        self.assertEqual(scans_b[0]["id"], "scn_test_farmer_b_tomato")
        self.assertEqual(scans_b[0]["crop_name"], "Tomato")

        # 9. Farmer A logs back in and still sees ONLY their potato scan
        hist_a_verify = self.client.get("/api/history", headers=headers_a)
        self.assertEqual(hist_a_verify.status_code, 200)
        scans_a_verify = hist_a_verify.json()
        self.assertEqual(len(scans_a_verify), 1)
        self.assertEqual(scans_a_verify[0]["id"], "scn_test_farmer_a_potato")

    def test_unauthorized_report_access_and_deletion(self):
        """
        Verify that Farmer B cannot view or delete Farmer A's diagnosis report by modifying IDs.
        """
        # Register Farmer 1 and Farmer 2
        r1 = self.client.post("/api/users/signup", json={"name": "Owner Farmer", "phone": "9811122233", "password": "pass"})
        token_1 = r1.json()["access_token"]
        user_id_1 = r1.json()["id"]

        r2 = self.client.post("/api/users/signup", json={"name": "Intruder Farmer", "phone": "9822233344", "password": "pass"})
        token_2 = r2.json()["access_token"]
        user_id_2 = r2.json()["id"]

        # Insert private scan for Farmer 1
        db = TestingSessionLocal()
        private_scan = Scan(
            id="scn_private_f1_report",
            user_id=user_id_1,
            crop_name="Chilli",
            disease_name="Chilli Anthracnose",
            latin_name="Colletotrichum capsici",
            confidence=94.0,
            severity="Medium",
            image_url="/uploads/chilli.jpg",
            notes="Identified with 94% confidence."
        )
        db.add(private_scan)
        db.commit()
        db.close()

        # 1. Unauthenticated request to private scan -> 403 Forbidden
        unauth_resp = self.client.get("/api/history/scn_private_f1_report")
        self.assertEqual(unauth_resp.status_code, 403)

        # 2. Farmer 2 attempts to read Farmer 1's report -> 403 Forbidden
        intruder_read = self.client.get(
            "/api/history/scn_private_f1_report",
            headers={"Authorization": f"Bearer {token_2}"}
        )
        self.assertEqual(intruder_read.status_code, 403)

        # 3. Farmer 2 attempts to delete Farmer 1's report -> 403 Forbidden
        intruder_del = self.client.delete(
            "/api/history/scn_private_f1_report",
            headers={"Authorization": f"Bearer {token_2}"}
        )
        self.assertEqual(intruder_del.status_code, 403)

        # 4. Genuine Owner (Farmer 1) reads their report -> 200 OK
        owner_read = self.client.get(
            "/api/history/scn_private_f1_report",
            headers={"Authorization": f"Bearer {token_1}"}
        )
        self.assertEqual(owner_read.status_code, 200)
        self.assertEqual(owner_read.json()["id"], "scn_private_f1_report")

        # 5. Genuine Owner deletes their report -> 200 OK
        owner_del = self.client.delete(
            "/api/history/scn_private_f1_report",
            headers={"Authorization": f"Bearer {token_1}"}
        )
        self.assertEqual(owner_del.status_code, 200)
        self.assertEqual(owner_del.json()["status"], "deleted")

        # 6. Subsequent read -> 404 Not Found
        not_found_resp = self.client.get(
            "/api/history/scn_private_f1_report",
            headers={"Authorization": f"Bearer {token_1}"}
        )
        self.assertEqual(not_found_resp.status_code, 404)

    def test_history_formatting_and_zero_raw_json(self):
        """
        Verify that raw JSON is never leaked into card notes,
        and that complex modern JSON, double-serialized JSON, and legacy formats normalize cleanly.
        """
        r = self.client.post("/api/users/signup", json={"name": "Format Farmer", "phone": "9833344455", "password": "pass"})
        token = r.json()["access_token"]
        user_id = r.json()["id"]

        db = TestingSessionLocal()
        # Scan 1: Modern DiagnoseResponse JSON notes
        s1 = Scan(
            id="scn_fmt_modern",
            user_id=user_id,
            crop_name="Tomato",
            disease_name="Tomato Early Blight",
            latin_name="Alternaria solani",
            confidence=92.0,
            severity="Medium",
            notes=json.dumps({
                "scan_id": "scn_fmt_modern",
                "status": "success",
                "scan_target": "leaf",
                "image_observations": ["Concentric brown rings on lower tomato foliage."],
                "visual_severity_score": 2,
                "visual_severity_grade": "2/4",
                "visual_severity_label": "Moderate visible damage (10–35% leaf area)",
                "prevention_tip": "Prune lower infected leaves and avoid overhead watering."
            })
        )
        # Scan 2: Farm Soil Assessment JSON notes
        s2 = Scan(
            id="scn_fmt_soil",
            user_id=user_id,
            crop_name="Farm Soil",
            disease_name="Soil Surface Assessment",
            latin_name="Agricultural Soil Matrix",
            confidence=88.0,
            severity="Low",
            notes=json.dumps({
                "scan_id": "scn_fmt_soil",
                "status": "success",
                "scan_target": "soil",
                "image_observations": ["Red loamy soil with moderate moisture and small aggregates."],
                "visual_severity_score": 1,
                "visual_severity_grade": "1/4",
                "visual_severity_label": "Adequate structure",
                "prevention_tip": "Incorporate vermicompost before sowing."
            })
        )
        # Scan 3: Legacy plain text notes
        s3 = Scan(
            id="scn_fmt_legacy",
            user_id=user_id,
            crop_name="Maize",
            disease_name="Maize Turcicum Leaf Blight",
            latin_name="Exserohilum turcicum",
            confidence=91.0,
            severity="Medium",
            notes="Identified with 91% confidence. Recommended 2 organic and 1 chemical controls."
        )
        # Scan 4: Double-serialized JSON notes
        s4 = Scan(
            id="scn_fmt_doubleserialized",
            user_id=user_id,
            crop_name="Potato",
            disease_name="Healthy Leaf",
            latin_name="Solanum tuberosum",
            confidence=99.0,
            severity="Healthy",
            notes=json.dumps(json.dumps({
                "scan_id": "scn_fmt_doubleserialized",
                "status": "success",
                "scan_target": "leaf",
                "image_observations": ["Vibrant green foliage with no fungal lesions."],
                "visual_severity_score": 0,
                "visual_severity_grade": "0/4",
                "visual_severity_label": "No obvious visible damage"
            }))
        )
        db.add_all([s1, s2, s3, s4])
        db.commit()
        db.close()

        resp = self.client.get("/api/history", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(resp.status_code, 200)
        items = resp.json()
        self.assertEqual(len(items), 4)

        for item in items:
            # Critical check: raw JSON text must NEVER be returned as notes
            notes = item.get("notes") or ""
            self.assertFalse(notes.strip().startswith("{"), f"Raw JSON leaked in notes: {notes}")
            self.assertFalse(notes.strip().startswith("{\""), f"Raw JSON leaked in notes: {notes}")
            # Ensure observations and grades are present
            self.assertIsNotNone(item.get("summary_observation"))
            self.assertIn("visual_severity_grade", item)
            self.assertIn("scan_target", item)

    def test_real_weather_open_meteo_and_locations(self):
        """
        Verify live Open-Meteo weather endpoint returns genuine data,
        proper location resolution for different districts, caching, and 13-language support.
        """
        # 1. Fetch live weather for Bengaluru
        resp_blr = self.client.get("/api/weather?district=bengaluru&crop=Tomato&lang=en")
        self.assertEqual(resp_blr.status_code, 200)
        data_blr = resp_blr.json()

        # Verify provenance
        self.assertEqual(data_blr["provider"], "Open-Meteo")
        self.assertTrue(data_blr["is_live"])
        self.assertFalse(data_blr["is_simulated"])
        self.assertIn("Open-Meteo", data_blr["data_source"])
        self.assertIn("observation_time", data_blr)
        self.assertIn("last_updated", data_blr)

        # Verify meteorological parameters
        self.assertIsInstance(data_blr["temp_c"], (int, float))
        self.assertIsInstance(data_blr["humidity_pct"], int)
        self.assertIsInstance(data_blr["rain_chance_pct"], int)
        self.assertIsInstance(data_blr["wind_kmh"], (int, float))
        self.assertIn("condition", data_blr)

        # Verify forecast arrays
        self.assertIn("hourly_forecast", data_blr)
        self.assertGreater(len(data_blr["hourly_forecast"]), 0)
        self.assertIn("daily_forecast", data_blr)
        self.assertGreater(len(data_blr["daily_forecast"]), 0)

        # 2. Fetch live weather for Hyderabad (different coordinates)
        resp_hyd = self.client.get("/api/weather?district=hyderabad&crop=Tomato&lang=en")
        self.assertEqual(resp_hyd.status_code, 200)
        data_hyd = resp_hyd.json()
        coords_hyd = data_hyd["location"]["coordinates"]
        self.assertAlmostEqual(coords_hyd["lat"], 17.38, delta=0.1)
        self.assertAlmostEqual(coords_hyd["lng"], 78.48, delta=0.1)

        # 3. Fetch with exact GPS coordinates for Bengaluru without hardcoding district
        resp_gps = self.client.get("/api/weather?lat=12.9716&lng=77.5946&accuracy=2500&crop=Tomato")
        self.assertEqual(resp_gps.status_code, 200)
        data_gps = resp_gps.json()
        self.assertAlmostEqual(data_gps["location"]["coordinates"]["lat"], 12.97, delta=0.05)
        # Must resolve to Bengaluru Urban, NOT Mandya!
        self.assertIn("Bengaluru", data_gps["location"]["district"])
        self.assertIn("Karnataka", data_gps["location"]["state"])
        self.assertEqual(data_gps["location"]["accuracy_m"], 2500.0)
        self.assertTrue(data_gps["location"]["is_approximate"])

        # 4. Fetch with Mandya GPS coordinates
        resp_mnd = self.client.get("/api/weather?lat=12.5229&lng=76.8967&accuracy=50&crop=Tomato")
        self.assertEqual(resp_mnd.status_code, 200)
        data_mnd = resp_mnd.json()
        self.assertIn("Mandya", data_mnd["location"]["district"])
        self.assertFalse(data_mnd["location"]["is_approximate"])

        # 5. Verify 15-minute caching on repeat request
        resp_cache = self.client.get("/api/weather?lat=12.9716&lng=77.5946&accuracy=2500&crop=Tomato")
        self.assertEqual(resp_cache.status_code, 200)
        self.assertTrue(resp_cache.json().get("is_cached", False))

        # 6. Verify Language Independence (Weather condition in Hindi)
        resp_hi = self.client.get("/api/weather?district=bengaluru&crop=Tomato&lang=hi")
        self.assertEqual(resp_hi.status_code, 200)
        data_hi = resp_hi.json()
        # Location is still Bengaluru Karnataka, but condition text is rendered in Hindi
        self.assertIn("Karnataka", data_hi["location"]["state"])
        self.assertIsInstance(data_hi["condition"], str)
        self.assertGreater(len(data_hi["condition"]), 0)

    def test_save_videocall_report_idempotent_and_isolated(self):
        """
        Verify Video Call assessment saving:
        - Requires authenticated farmer (401 for unauthenticated guests).
        - Idempotent on assessment_id (repeated Save clicks never create duplicate DB rows).
        - Preserves source_type='video_call' and image_preview cleanly.
        - Enforces cross-account ownership isolation on GET and DELETE.
        """
        payload = {
            "assessment_id": "test_vc_tomato_101",
            "crop_name": "Tomato",
            "disease_name": "Suspected Early Blight",
            "latin_name": "Alternaria solani (Provisional)",
            "severity": "Medium",
            "scan_target": "leaf",
            "source_type": "video_call",
            "image_data_url": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP///",
            "diagnosis_data": {
                "image_observations": ["Concentric brown necrotic rings on lower leaf."],
                "visual_severity_score": 2,
                "visual_severity_grade": "2/4",
                "visual_severity_label": "Moderate visible damage",
                "prevention_tip": "Avoid overhead watering and prune lower affected foliage.",
                "organic_cures": [{"step": 1, "action": "Neem oil foliar spray", "dosage": "3 ml/L"}],
            },
            "lang": "en",
        }

        # 1. Guest/unauthenticated save must fail cleanly (401)
        guest_resp = self.client.post("/api/history/save", json=payload)
        self.assertEqual(guest_resp.status_code, 401)

        # 2. Signup Farmer A & Farmer B
        a_resp = self.client.post("/api/users/signup", json={
            "name": "Ravi Video",
            "phone": "9988112201",
            "password": "pass_vc_a",
            "preferred_lang": "en",
        })
        self.assertEqual(a_resp.status_code, 201)
        token_a = a_resp.json()["access_token"]

        b_resp = self.client.post("/api/users/signup", json={
            "name": "Sita Video",
            "phone": "9988112202",
            "password": "pass_vc_b",
            "preferred_lang": "en",
        })
        self.assertEqual(b_resp.status_code, 201)
        token_b = b_resp.json()["access_token"]

        # 3. Save report first time
        save1 = self.client.post(
            "/api/history/save",
            json=payload,
            headers={"Authorization": f"Bearer {token_a}"},
        )
        self.assertEqual(save1.status_code, 200)
        d1 = save1.json()
        self.assertEqual(d1["source_type"], "video_call")
        self.assertTrue(d1["id"].startswith("vc_"))
        self.assertIn("image_preview", d1["diagnosis_data"])

        # 4. Repeat save click with same assessment_id must NOT duplicate record
        save2 = self.client.post(
            "/api/history/save",
            json=payload,
            headers={"Authorization": f"Bearer {token_a}"},
        )
        self.assertEqual(save2.status_code, 200)
        self.assertEqual(save2.json()["id"], d1["id"])

        hist_a = self.client.get("/api/history", headers={"Authorization": f"Bearer {token_a}"}).json()
        self.assertEqual(len(hist_a), 1)
        self.assertEqual(hist_a[0]["source_type"], "video_call")

        # 5. Farmer B cannot view or delete Farmer A's saved Video Call report
        hist_b = self.client.get("/api/history", headers={"Authorization": f"Bearer {token_b}"}).json()
        self.assertEqual(len(hist_b), 0)

        get_b = self.client.get(f"/api/history/{d1['id']}", headers={"Authorization": f"Bearer {token_b}"})
        self.assertEqual(get_b.status_code, 403)

if __name__ == "__main__":
    unittest.main()
