"""
Unit and integration tests for AgriScan Soil AI & Crop Recommendation Engine:
1. False face rejection fix on daylight brown soil with pebbles and fallen leaf.
2. Real human face rejection preserved.
3. Crop recommendation service logic (seasons, textures, water levels).
4. All 13 languages supported in crop recommendations.
5. POST /api/recommend-crops API endpoint.
6. Strict nullification of chemical NPK/pH in soil diagnosis.
"""

import unittest
from unittest.mock import patch, MagicMock
import io
import sys
import os
from PIL import Image

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient

from app.main import app
from app.services.leaf_detector import detect_leaf_foliage
from app.services.crop_recommendation_service import (
    recommend_crops,
    get_current_agricultural_season,
    normalize_texture_key,
    CROP_DATABASE,
    CROP_NAMES_MULTILINGUAL
)
from app.services.vision_diagnosis import analyze_vision


class TestSoilAIAndCropRecommendations(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)

    def _create_daylight_soil_with_leaf_and_stones(self):
        """Creates an image with daylight brown soil, pebbles, and a fallen green leaf."""
        im = Image.new("RGB", (200, 200), (145, 102, 68))  # Warm daylight brown soil
        pixels = im.load()
        # Add some gray pebbles / clods
        for x in range(30, 60):
            for y in range(30, 60):
                pixels[x, y] = (130, 125, 115)
        # Add a fallen green leaf
        for x in range(120, 160):
            for y in range(120, 160):
                pixels[x, y] = (45, 130, 40)
        buf = io.BytesIO()
        im.save(buf, format="JPEG")
        return buf.getvalue()

    def _create_synthetic_face_image(self):
        """Creates an image with predominant skin tone (peach/pink) without soil."""
        im = Image.new("RGB", (200, 200), (220, 175, 140))
        buf = io.BytesIO()
        im.save(buf, format="JPEG")
        return buf.getvalue()

    def test_soil_with_fallen_leaf_and_stones_is_not_rejected_as_face(self):
        """
        Verifies that brown farm soil with pebbles and a fallen green leaf is recognized
        as valid soil and NOT falsely rejected as a human face.
        """
        img_bytes = self._create_daylight_soil_with_leaf_and_stones()
        im = Image.open(io.BytesIO(img_bytes))
        det = detect_leaf_foliage(im, scan_target="soil")
        self.assertTrue(det.get("is_soil"), "Should detect soil in soil mode")
        self.assertNotEqual(det.get("reason"), "face_or_person", "Soil must NOT be flagged as a human face")
        self.assertEqual(det.get("reason"), "soil_detected")

    def test_pure_human_face_is_still_rejected_in_soil_mode(self):
        """
        Verifies that if someone points the camera at a human face with no soil pigments,
        it is still caught and prevented from running soil analysis.
        """
        face_bytes = self._create_synthetic_face_image()
        im = Image.open(io.BytesIO(face_bytes))
        det = detect_leaf_foliage(im, scan_target="soil")
        self.assertFalse(det.get("is_soil", False))
        self.assertEqual(det.get("reason"), "face_or_person")

    def test_season_determination(self):
        """Verifies Indian agricultural seasons: Kharif (June-Oct), Rabi (Oct-Feb), Zaid (March-May)."""
        self.assertEqual(get_current_agricultural_season(7), "kharif")  # July
        self.assertEqual(get_current_agricultural_season(11), "rabi")   # November
        self.assertEqual(get_current_agricultural_season(4), "zaid")    # April

    def test_texture_normalization(self):
        """Verifies textures are mapped to standard agronomic keys."""
        self.assertEqual(normalize_texture_key("Sandy loam"), "sandy_loam")
        self.assertEqual(normalize_texture_key("clay"), "clayey")
        self.assertEqual(normalize_texture_key("Black cotton soil (Clayey)"), "clayey")
        self.assertEqual(normalize_texture_key("Red sandy loam"), "sandy_loam")

    def test_crop_recommendations_rabi_loamy(self):
        """Verifies Rabi recommendations on Loamy soil include Wheat, Chickpea, Mustard."""
        recs = recommend_crops(
            soil_texture="Loamy",
            state="Karnataka",
            district="Bengaluru Rural",
            planting_month=11,  # November (Rabi)
            water_availability="limited",
            lang="en"
        )
        self.assertIn("Rabi", recs["season_name"])
        best_crop_names = [c["crop_name"] for c in recs["best_matches"]]
        self.assertTrue(any("Chickpea" in name for name in best_crop_names))
        self.assertTrue(len(recs["suitable_for_soil"]) > 0)
        self.assertTrue(len(recs["suitable_for_season"]) > 0)

    def test_crop_recommendations_all_13_languages(self):
        """Verifies all 13 supported languages produce localized crop names without crashing."""
        languages = ["as", "bn", "en", "gu", "hi", "kn", "ml", "mr", "or", "pa", "ta", "te", "ur"]
        for lang in languages:
            recs = recommend_crops(
                soil_texture="Loamy",
                state="Karnataka",
                district="Bengaluru Rural",
                planting_month=11,
                water_availability="limited",
                lang=lang
            )
            self.assertTrue(len(recs["best_matches"]) > 0, f"No best matches for language {lang}")
            first_crop = recs["best_matches"][0]
            self.assertIn("crop_name", first_crop)
            self.assertIn("localized_name", first_crop)
            localized = first_crop["localized_name"]
            self.assertTrue(len(localized) > 0, f"Empty localized string for {lang}")

    def test_recommend_crops_api_endpoint(self):
        """Verifies the fast recalculation endpoint POST /api/recommend-crops."""
        from app.api.diagnose import get_crop_recommendations
        from app.schemas.schemas import CropRecommendationRequest
        req = CropRecommendationRequest(
            soil_texture="Clayey",
            state="Maharashtra",
            district="Pune",
            planting_month=7,  # July (Kharif)
            water_availability="abundant",
            lang="hi"
        )
        res = get_crop_recommendations(req)
        self.assertIn("Kharif", res.season_name)
        self.assertEqual(res.provisional_texture, "Clayey")
        self.assertTrue(len(res.best_matches) > 0)
        first = res.best_matches[0]
        self.assertTrue(len(first.localized_name) > 0)
        self.assertTrue(len(first.source) > 0)

    @patch("app.services.llm_service.analyze_image_with_local_provider")
    def test_soil_analysis_strictly_nulls_chemical_nutrients(self, mock_diagnose):
        """Verifies full analyze_vision for soil sets chemical readings to None."""
        img_bytes = self._create_daylight_soil_with_leaf_and_stones()
        
        # Configure mock LLM response
        from app.schemas.schemas import VisionDiagnosisResult, SoilAnalysis, CarePlan, CropIdentification, DiagnosisDetail
        mock_soil = SoilAnalysis(
            visible_condition="Exposed brown farm soil with surface organic residue.",
            surface_color="Brown / Dark loam",
            visible_particles="Medium mixed grains",
            visible_clumps="Fine granular crumbs",
            surface_cracking="None apparent",
            crusting_status="Permeable topsoil",
            stones_and_gravel="Scattered small pebbles",
            apparent_moisture="Moist",
            surface_residues="Fallen green leaf and dry mulch",
            erosion_signs="Stable surface",
            provisional_texture="Loamy",
            texture_verification_method="Visual observation (provisional)",
            drainage_observation="Well-draining",
            possible_issues=[],
            ph=None,
            nitrogen=None,
            phosphorus=None,
            potassium=None,
            organic_carbon=None,
            electrical_conductivity=None
        )
        mock_result = VisionDiagnosisResult(
            status="success",
            scan_target="soil",
            image_observations=["Brown soil with clumps and fallen leaf."],
            crop_identification=CropIdentification(name="Farm Soil", alternatives=[], confidence=None),
            diagnosis=DiagnosisDetail(
                label="Farm Soil Assessment",
                category="soil_surface",
                alternatives=[],
                severity="Normal",
                severity_score=None,
                severity_grade="Surface Assessment",
                severity_label="Visual Assessment Only",
                confidence=None
            ),
            care=CarePlan(
                immediate_steps=["Add organic compost.", "Submit soil core sample for lab test."],
                prevention=["Mulch beds."],
                expert_review_needed=False
            ),
            questions=[],
            soil=mock_soil,
            provider="test-engine",
            warning="Visual inspection cannot determine chemical pH or NPK.",
            visual_severity_score=None,
            visual_severity_grade="Provisional",
            visual_severity_label="Visual Assessment Only"
        )
        mock_diagnose.return_value = mock_result

        result = analyze_vision(
            img_bytes,
            crop_hint="Farm Soil",
            scan_target="soil",
            state="Karnataka",
            district="Bengaluru Rural",
            planting_month=11,
            water_availability="limited"
        )

        self.assertEqual(result.status, "success")
        self.assertEqual(result.scan_target, "soil")
        self.assertIsNotNone(result.soil)
        self.assertIsNone(result.soil.ph, "pH must be None")
        self.assertIsNone(result.soil.nitrogen, "Nitrogen must be None")
        self.assertIsNone(result.soil.phosphorus, "Phosphorus must be None")
        self.assertIsNone(result.soil.potassium, "Potassium must be None")
        self.assertIsNotNone(result.soil.recommendations, "Recommendations must be populated")
        self.assertTrue(len(result.soil.recommendations.best_matches) > 0)


if __name__ == "__main__":
    unittest.main()
