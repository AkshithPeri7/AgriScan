"""
Tests for Video Call Open Multilingual Greeting, Intent Detection,
and Dedicated Crop Recommendation / Planner Endpoints.
"""

import unittest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.api.diagnose import get_crop_recommendations
from app.schemas.schemas import CropRecommendationRequest
from app.ai_chat_and_video.chat_service import classify_query_intent
from app.ai_chat_and_video.video_call_service import (
    GENERIC_VIDEO_GREETINGS,
    analyze_video_frame_multimodal,
)
from app.services.crop_recommendation_service import recommend_crops


class TestVideoCallGreetingAndCropPlanner(unittest.TestCase):

    def test_generic_video_greetings_all_13_languages_exist_and_no_tomato(self):
        """Verify all 13 languages have open warm greetings without hardcoding Tomato."""
        expected_langs = ["en", "kn", "hi", "te", "ta", "ml", "mr", "gu", "pa", "bn", "or", "as", "ur"]
        for lang in expected_langs:
            self.assertIn(lang, GENERIC_VIDEO_GREETINGS, f"Missing greeting for {lang}")
            greeting = GENERIC_VIDEO_GREETINGS[lang]
            self.assertTrue(len(greeting) > 15, f"Greeting too short for {lang}")
            self.assertNotIn("Tomato", greeting, f"Greeting for {lang} should not hardcode Tomato")
            self.assertNotIn("ಟೊಮೆಟೊ", greeting, f"Greeting for {lang} should not hardcode Tomato")
            self.assertNotIn("टमाटर", greeting, f"Greeting for {lang} should not hardcode Tomato")
            self.assertNotIn("టమోటా", greeting, f"Greeting for {lang} should not hardcode Tomato")

    def test_conversational_greetings_do_not_trigger_disease_diagnosis(self):
        """Conversational greetings ('hello', 'namaste', 'ನಮಸ್ಕಾರ') return 'ready' status without foliar diagnosis."""
        greetings = [
            ("Hello", "en"),
            ("ನಮಸ್ಕಾರ", "kn"),
            ("नमस्ते", "hi"),
            ("నమస్కారం", "te"),
            ("வணக்கம்", "ta")
        ]
        for query_text, lang in greetings:
            # We pass empty or dummy frame bytes; conversational intent must return before vision analysis
            res = analyze_video_frame_multimodal(
                frame_base64="",
                query=query_text,
                crop="Tomato",
                lang_code=lang,
                scan_target="leaf"
            )
            self.assertEqual(res["status"], "ready")
            self.assertEqual(res["detected_pathogen"], "Ready for Consultation")
            self.assertIn(res["spoken_response"], GENERIC_VIDEO_GREETINGS.values())

    def test_plant_id_intent_classification(self):
        """Queries asking to identify the plant/crop are classified as 'plant_id'."""
        queries = [
            "What plant is this?",
            "Which crop is this?",
            "Can you identify this plant leaf?",
            "ಯಾವ ಬೆಳೆ ಇದು?",
            "ಏನು ಬೆಳೆ?",
            "यह कौन सा पौधा है?",
            "पौधा पहचानें",
            "ఈ పంట ఏది?",
            "என்ன தாவரம் இது?"
        ]
        for q in queries:
            intent = classify_query_intent(q.lower())
            self.assertEqual(intent, "plant_id", f"Query '{q}' should be classified as plant_id, got '{intent}'")

    def test_crop_recommendations_service_loamy_kharif(self):
        """Verify recommend_crops returns high-match crops for Loamy in July (Kharif)."""
        res = recommend_crops(
            soil_texture="Loamy",
            state="Karnataka",
            district="Bengaluru Rural",
            planting_month=7,
            water_availability="limited",
            lang="kn"
        )
        self.assertEqual(res["provisional_texture"], "Loamy")
        self.assertIn("Kharif", res["season_name"])
        self.assertTrue(len(res["best_matches"]) >= 3)
        self.assertTrue(len(res["suitable_for_soil"]) >= 3)
        self.assertTrue(len(res["suitable_for_season"]) >= 3)

        # Check Kannada localization on best matches
        first = res["best_matches"][0]
        self.assertTrue(len(first["localized_name"]) > 0)
        self.assertTrue(len(first["source"]) > 5)

    def test_crop_recommendations_endpoint_api(self):
        """Verify get_crop_recommendations API function returns structured CropRecommendationResult."""
        req = CropRecommendationRequest(
            soil_texture="Sandy loam",
            state="Maharashtra",
            district="Nashik",
            planting_month=10,
            water_availability="assured",
            lang="mr"
        )
        res = get_crop_recommendations(req)
        self.assertEqual(res.provisional_texture, "Sandy loam")
        self.assertIn("Rabi", res.season_name)
        self.assertTrue(len(res.best_matches) > 0)
        for crop in res.best_matches:
            self.assertTrue(0 <= crop.suitability_score <= 100)


if __name__ == "__main__":
    unittest.main()
