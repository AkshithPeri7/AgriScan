import json
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient

from app.main import app
from app.ai_chat_and_video.video_call_service import GENERIC_VIDEO_GREETINGS

client = TestClient(app)

ALL_13_LANGS = ["en", "hi", "kn", "te", "ta", "ml", "mr", "gu", "pa", "bn", "or", "as", "ur"]


def test_brand_and_ui_locale_keys_across_all_13_languages():
    root = Path(__file__).resolve().parents[2]
    en_data = json.loads((root / "frontend/src/i18n/locales/en.json").read_text(encoding="utf-8"))

    # Expected localized brands for Telugu, Kannada, Hindi
    te_data = json.loads((root / "frontend/src/i18n/locales/te.json").read_text(encoding="utf-8"))
    kn_data = json.loads((root / "frontend/src/i18n/locales/kn.json").read_text(encoding="utf-8"))
    hi_data = json.loads((root / "frontend/src/i18n/locales/hi.json").read_text(encoding="utf-8"))

    assert te_data["brand_name"] == "అగ్రిస్కాన్"
    assert te_data["leaf_ai_left"] == "లీఫ్"
    assert te_data["leaf_ai_right"] == "ఏఐ"
    assert kn_data["brand_name"] == "ಅಗ್ರಿಸ್ಕ್ಯಾನ್"
    assert kn_data["leaf_ai_left"] == "ಲೀಫ್"
    assert kn_data["leaf_ai_right"] == "ಎಐ"
    assert hi_data["brand_name"] == "एग्रीस्कैन"
    assert hi_data["leaf_ai_left"] == "लीफ़"
    assert hi_data["leaf_ai_right"] == "एआई"

    required_new_keys = [
        "brand_name", "leaf_ai_left", "leaf_ai_right",
        "weather_data_provenance_title", "weather_spray_safeguard_title",
        "calendar_hero_eyebrow", "soil_test_required_title",
        "schemes_eyebrow", "schemes_verify_notice",
        "cat_all", "cat_sprayer", "cat_irrigation", "cat_relief", "cat_machinery", "cat_organic", "cat_credit",
        "start_video_call_btn", "ready_to_connect_title", "video_voice_unavailable", "video_call_ended"
    ]

    for lang in ALL_13_LANGS:
        f_data = json.loads((root / f"frontend/src/i18n/locales/{lang}.json").read_text(encoding="utf-8"))
        b_data = json.loads((root / f"backend/app/i18n/{lang}.json").read_text(encoding="utf-8"))
        assert f_data == b_data, f"Frontend/backend JSON mismatch for {lang}"
        assert set(f_data.keys()) == set(en_data.keys()), f"Key parity mismatch for {lang}"
        for k in required_new_keys:
            assert f_data.get(k), f"Empty key {k} in {lang}"
            if lang != "en":
                assert f_data[k] != en_data[k], f"Untranslated key {k} in {lang}"


def test_calendar_stages_and_dosage_fully_localized_preserving_numbers():
    en_stages = client.get("/api/calendar/stages?crop=Tomato&lang=en").json()
    for lang in ["te", "kn", "hi"]:
        loc_stages = client.get(f"/api/calendar/stages?crop=Tomato&lang={lang}").json()
        assert loc_stages["stages_count"] == en_stages["stages_count"]
        for s_en, s_loc in zip(en_stages["stages"], loc_stages["stages"]):
            assert s_loc["das_range"] == s_en["das_range"]
            assert s_loc["name"] != s_en["name"]
            assert s_loc["description"] != s_en["description"]
            assert s_loc["water_need"] != s_en["water_need"]
            assert s_loc["major_pests"] != s_en["major_pests"]
            assert s_loc["primary_fertilizer"] != s_en["primary_fertilizer"]
            assert s_loc["target_npk"] != s_en["target_npk"]

    en_dose = client.post("/api/calendar/calculate-dosage", json={
        "crop": "Tomato", "acres": 2.5, "stage_id": "flowering", "method": "foliar", "lang": "en"
    }).json()
    for lang in ["te", "kn", "hi", "ur"]:
        loc_dose = client.post("/api/calendar/calculate-dosage", json={
            "crop": "Tomato", "acres": 2.5, "stage_id": "flowering", "method": "foliar", "lang": lang
        }).json()
        # Exact calculations preserved verbatim
        assert loc_dose["calculated_quantities"] == en_dose["calculated_quantities"]
        assert loc_dose["acres"] == en_dose["acres"]
        # Farmer-facing text localized
        assert loc_dose["stage_name"] != en_dose["stage_name"]
        assert loc_dose["primary_fertilizer_name"] != en_dose["primary_fertilizer_name"]
        assert loc_dose["schedule_tip"] != en_dose["schedule_tip"]
        assert loc_dose["application_instructions"] != en_dose["application_instructions"]
        assert loc_dose["dosage_per_16L_tank"] != en_dose["dosage_per_16L_tank"]
        assert loc_dose["soil_test_notice"] != en_dose["soil_test_notice"]
        assert loc_dose["recommendation"] != en_dose["recommendation"]
        assert "ICAR-IIHR" in loc_dose["scientific_source"]


def test_schemes_and_categories_fully_localized_preserving_official_ids_and_urls():
    en_cats = client.get("/api/schemes/categories?lang=en").json()
    te_cats = client.get("/api/schemes/categories?lang=te").json()
    assert len(te_cats) == len(en_cats)
    assert all(tc["label"] != ec["label"] for ec, tc in zip(en_cats, te_cats))

    en_schemes = client.get("/api/schemes?lang=en").json()["schemes"]
    for lang in ["te", "kn", "hi"]:
        loc_schemes = client.get(f"/api/schemes?lang={lang}").json()["schemes"]
        assert len(loc_schemes) == len(en_schemes) == 9
        for se, sl in zip(en_schemes, loc_schemes):
            assert sl["id"] == se["id"]
            assert sl["official_portal_url"] == se["official_portal_url"]
            assert sl["helpline_number"] == se["helpline_number"]
            assert sl["hindi_name"] != se["name"]
            assert sl["category_label"] != se["category_label"]
            assert sl["subsidy_amount"] != se["subsidy_amount"]
            assert sl["subsidy_percentage"] != se["subsidy_percentage"]
            assert sl["eligibility"] != se["eligibility"]
            assert sl["description"] != se["description"]
            assert sl["how_to_apply_online"] != se["how_to_apply_online"]
            assert sl["how_to_apply_offline"] != se["how_to_apply_offline"]
            assert sl["key_benefits"] != se["key_benefits"]
            assert sl["required_documents"] != se["required_documents"]


def test_weather_endpoint_localizes_notices_and_preserves_canonical_codes():
    fake_om = {
        "current": {
            "temperature_2m": 28.4,
            "apparent_temperature": 30.1,
            "relative_humidity_2m": 62,
            "precipitation": 0.0,
            "weather_code": 2,
            "wind_speed_10m": 11.2,
            "wind_direction_10m": 90,
            "surface_pressure": 912.0,
        },
        "hourly": {
            "time": ["2026-11-25T15:00", "2026-11-25T18:00"],
            "temperature_2m": [28.4, 24.0],
            "precipitation_probability": [10, 15],
            "weather_code": [2, 1],
        },
        "daily": {
            "time": ["2026-11-25", "2026-11-26"],
            "weather_code": [2, 0],
            "temperature_2m_max": [29.0, 30.0],
            "temperature_2m_min": [18.0, 17.5],
            "precipitation_sum": [0.0, 0.0],
            "precipitation_probability_max": [10, 5],
            "uv_index_max": [6.5, 7.0],
        },
    }

    with patch("app.api.weather.fetch_open_meteo_raw", return_value=fake_om):
        en_resp = client.get("/api/weather?district=bengaluru&crop=Tomato&lang=en").json()
        te_resp = client.get("/api/weather?district=bengaluru&crop=Tomato&lang=te").json()

    assert te_resp["current"]["condition_code"] == "partly_cloudy"
    assert te_resp["current"]["condition"] != en_resp["current"]["condition"]
    assert te_resp["rain_forecast"]["spray_viability"] == en_resp["rain_forecast"]["spray_viability"]
    assert te_resp["rain_forecast"]["spray_window_note"] != en_resp["rain_forecast"]["spray_window_note"]
    assert te_resp["disclaimer"] != en_resp["disclaimer"]
    assert te_resp["current"]["temp_c"] == en_resp["current"]["temp_c"]


def test_generic_video_greetings_cover_13_languages_without_crop_bias():
    for lang in ALL_13_LANGS:
        g = GENERIC_VIDEO_GREETINGS.get(lang, "")
        assert len(g) > 15
        for forbidden in ["Tomato", "Potato", "Early Blight", "టమాటా", "ಟೊಮೆಟೊ", "टमाटर"]:
            assert forbidden not in g
