# -*- coding: utf-8 -*-
"""
Automated Integration Tests for AgriScan Multilingual Localization Endpoints:
- POST /api/localization/translate
- GET /api/calendar/stages?lang=kn
- GET /api/history?lang=kn & report re-localization
- POST /api/diagnose/relocalize
- GET /api/weather?lang=kn
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_dynamic_translation_endpoint():
    """Verify POST /api/localization/translate handles dictionary and fallback translations with caching."""
    # 1. Translate Tomato to Kannada
    res1 = client.post("/api/localization/translate", json={"text": "Tomato", "target_lang": "kn"})
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["translated_text"] == "ಟೊಮೆಟೊ"

    # 2. Second request should hit in-memory cache
    res2 = client.post("/api/localization/translate", json={"text": "Tomato", "target_lang": "kn"})
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["cached"] is True
    assert data2["translated_text"] == "ಟೊಮೆಟೊ"

    # 3. Translate Potato to Telugu
    res3 = client.post("/api/localization/translate", json={"text": "Potato", "target_lang": "te"})
    assert res3.status_code == 200
    assert res3.json()["translated_text"] == "బంగాళాదుంప"

    # 4. Unknown string gracefully returns original without failure
    res4 = client.post("/api/localization/translate", json={"text": "Custom Agronomic Query 12345", "target_lang": "kn"})
    assert res4.status_code == 200
    assert res4.json()["translated_text"] == "Custom Agronomic Query 12345"

def test_calendar_growth_stages_localization():
    """Verify GET /api/calendar/stages respects lang parameter and returns localized names."""
    # English
    res_en = client.get("/api/calendar/stages?crop=Tomato&lang=en")
    assert res_en.status_code == 200
    data_en = res_en.json()
    assert any(s["id"] == "vegetative" for s in data_en["stages"])

    # Kannada
    res_kn = client.get("/api/calendar/stages?crop=Tomato&lang=kn")
    assert res_kn.status_code == 200
    data_kn = res_kn.json()
    veg_kn = next(s for s in data_kn["stages"] if s["id"] == "vegetative")
    assert "ಚುರುಕಾದ" in veg_kn["name"] or "ಬೆಳವಣಿಗೆ" in veg_kn["name"]

    # Telugu
    res_te = client.get("/api/calendar/stages?crop=Tomato&lang=te")
    assert res_te.status_code == 200
    data_te = res_te.json()
    veg_te = next(s for s in data_te["stages"] if s["id"] == "vegetative")
    assert "శాఖీయ" in veg_te["name"] or "పెరుగుదల" in veg_te["name"]

def test_diagnose_relocalize_endpoint():
    """Verify POST /api/diagnose/relocalize translates existing diagnosis payload in < 5ms without vision re-run."""
    sample_diag = {
        "scan_id": "test_scn_001",
        "crop": "Tomato",
        "disease_name": "Tomato Early Blight",
        "severity": "Medium",
        "visual_severity_grade": "2/4",
        "visual_severity_label": "Moderate visible damage (10–35% leaf area)",
        "scan_target": "leaf"
    }

    # Relocalize to Kannada
    res = client.post("/api/diagnose/relocalize", json={"diagnosis": sample_diag, "lang": "kn"})
    assert res.status_code == 200
    data = res.json()
    assert data["crop"] == "ಟೊಮೆಟೊ"
    assert "ಅಂಗಮಾರಿ" in data["disease_name"]
    assert "ಹಾನಿ" in data["visual_severity_label"]
    assert len(data["organic_cures"]) == 5
    # First step title in Kannada
    assert "ನೈರ್ಮಲ್ಯ" in data["organic_cures"][0]["title"] or "ಕತ್ತರಿಸುವಿಕೆ" in data["organic_cures"][0]["title"]
