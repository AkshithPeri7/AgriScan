"""
Regression test for FastAPI application startup, router imports, and exported localization symbols.
Prevents regression of ImportError: cannot import name 'HEALTHY_DISEASE_NAMES' from 'app.services.treatment_localizer'.
"""

import sys
import os
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

class TestStartupAndRouterIntegrity(unittest.TestCase):

    def test_app_and_routers_import_cleanly(self):
        """Verifies app.main and all registered routers import without any circular or missing symbols."""
        from app.main import app
        from app.api import api_router
        self.assertIsNotNone(app)
        self.assertIsNotNone(api_router)
        self.assertGreater(len(app.routes), 0)

    def test_treatment_localizer_exported_symbols(self):
        """Verifies critical symbols required by history.py and diagnose.py are present and well-formed."""
        from app.services.treatment_localizer import (
            CROP_NAMES_TRANSLATION,
            HEALTHY_DISEASE_NAMES,
            HEALTHY_LATIN_NAMES,
            DISEASE_LOCALIZED_DATA,
            DISEASE_NAME_MAP,
            SEVERITY_LABEL_TRANSLATIONS,
            PROVISIONAL_NOTES_MAP,
            PREVENTION_TIPS_MAP,
            STANDARD_FOLIAR_STEPS_13,
            STANDARD_SOIL_STEPS_13,
            localize_diagnosis_result
        )

        # 13 languages check
        expected_langs = ["en", "kn", "hi", "te", "ta", "mr", "bn", "gu", "ml", "pa", "or", "as", "ur"]

        for lang in expected_langs:
            self.assertIn(lang, HEALTHY_DISEASE_NAMES, f"Missing {lang} in HEALTHY_DISEASE_NAMES")
            self.assertIn(lang, HEALTHY_LATIN_NAMES, f"Missing {lang} in HEALTHY_LATIN_NAMES")

        self.assertIn("Tomato", DISEASE_LOCALIZED_DATA)
        self.assertIn("Potato", DISEASE_LOCALIZED_DATA)
        self.assertIn("Wheat", DISEASE_LOCALIZED_DATA)
        self.assertIn("Rice", DISEASE_LOCALIZED_DATA)

    def test_history_localization_function(self):
        """Verifies history.py localize_scan_item works cleanly across languages."""
        from app.api.history import localize_scan_item
        from app.schemas.schemas import ScanHistoryItem

        healthy_item = ScanHistoryItem(
            id="scn_1",
            crop_name="Tomato",
            disease_name="Healthy Tomato Foliage",
            latin_name="Solanum lycopersicum",
            confidence=None,
            severity="Healthy",
            created_at="2026-11-19T10:00:00Z"
        )
        localized_hi = localize_scan_item(healthy_item, "hi")
        self.assertIn("टमाटर", localized_hi.disease_name)
        self.assertIn("स्वस्थ", localized_hi.disease_name)

if __name__ == "__main__":
    unittest.main()
