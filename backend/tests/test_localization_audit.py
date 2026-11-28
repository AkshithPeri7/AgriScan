"""
Comprehensive Localization Audit Tests
Ensures 100% key parity, zero missing values, and proper locale catalogs across all 13 languages.
"""
import json
import os
import unittest

LANGS = ["en", "hi", "kn", "te", "ta", "ml", "mr", "gu", "pa", "bn", "or", "as", "ur"]
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FRONTEND_LOCALES = os.path.join(ROOT_DIR, "frontend", "src", "i18n", "locales")
BACKEND_LOCALES = os.path.join(ROOT_DIR, "backend", "app", "i18n")

class TestLocalizationAudit(unittest.TestCase):
    def test_frontend_locales_exist_and_match(self):
        catalogs = {}
        for lang in LANGS:
            path = os.path.join(FRONTEND_LOCALES, f"{lang}.json")
            self.assertTrue(os.path.exists(path), f"Missing frontend locale file: {path}")
            with open(path, "r", encoding="utf-8") as f:
                catalogs[lang] = json.load(f)

        en_keys = set(catalogs["en"].keys())
        self.assertGreater(len(en_keys), 500, "Locale catalog should contain over 500 translation keys")

        for lang in LANGS:
            lang_keys = set(catalogs[lang].keys())
            missing = en_keys - lang_keys
            extra = lang_keys - en_keys
            self.assertEqual(len(missing), 0, f"Frontend '{lang}' missing keys: {missing}")
            self.assertEqual(len(extra), 0, f"Frontend '{lang}' extra keys: {extra}")

            # Verify no empty or whitespace-only values
            for k, val in catalogs[lang].items():
                self.assertIsNotNone(val, f"Key '{k}' in frontend '{lang}' is None")
                self.assertTrue(isinstance(val, str), f"Key '{k}' in frontend '{lang}' is not a string")
                self.assertTrue(bool(val.strip()), f"Key '{k}' in frontend '{lang}' is empty or whitespace")

    def test_backend_locales_exist_and_match(self):
        catalogs = {}
        for lang in LANGS:
            path = os.path.join(BACKEND_LOCALES, f"{lang}.json")
            self.assertTrue(os.path.exists(path), f"Missing backend locale file: {path}")
            with open(path, "r", encoding="utf-8") as f:
                catalogs[lang] = json.load(f)

        en_keys = set(catalogs["en"].keys())
        for lang in LANGS:
            lang_keys = set(catalogs[lang].keys())
            missing = en_keys - lang_keys
            self.assertEqual(len(missing), 0, f"Backend '{lang}' missing keys: {missing}")

            for k, val in catalogs[lang].items():
                self.assertIsNotNone(val, f"Key '{k}' in backend '{lang}' is None")
                self.assertTrue(bool(val.strip()), f"Key '{k}' in backend '{lang}' is empty")

    def test_frontend_backend_parity(self):
        for lang in LANGS:
            fe_path = os.path.join(FRONTEND_LOCALES, f"{lang}.json")
            be_path = os.path.join(BACKEND_LOCALES, f"{lang}.json")
            with open(fe_path, "r", encoding="utf-8") as fe, open(be_path, "r", encoding="utf-8") as be:
                fe_dict = json.load(fe)
                be_dict = json.load(be)
            self.assertEqual(set(fe_dict.keys()), set(be_dict.keys()), f"Frontend/Backend key set mismatch for '{lang}'")

    def test_critical_keys_present_in_all_languages(self):
        critical_keys = [
            "precision_farming", "ai_diagnostics", "crop_analysis", "smart_fields_sub",
            "nav_calendar", "nav_updates", "nav_schemes", "nav_settings",
            "no_diagnosis_yet", "no_diagnosis_desc", "registered_farmer",
            "farmer_account_sync", "theme_section_title", "language_section_title",
            "about_agriscan", "about_agriscan_desc", "auth_footer",
            "login_identifier_label", "login_btn_short", "signup_btn_short",
            "view_full_report", "save_report_btn", "report_saved_btn",
            "save_pdf_btn", "share_report_btn", "replay_response_btn",
            "assessment_complete", "report_downloaded", "unable_to_save_report",
            "ai_video_call_assessment", "tag_sowing", "tag_duration",
            "tag_water", "tag_yield", "agronomic_fit", "crop_management",
            "ask_ai_doctor"
        ]
        for lang in LANGS:
            fe_path = os.path.join(FRONTEND_LOCALES, f"{lang}.json")
            with open(fe_path, "r", encoding="utf-8") as fe:
                catalog = json.load(fe)
            for k in critical_keys:
                self.assertIn(k, catalog, f"Critical key '{k}' missing in '{lang}'")
                self.assertTrue(bool(catalog[k].strip()), f"Critical key '{k}' empty in '{lang}'")

    def test_no_vtu_academic_branding_in_locales(self):
        forbidden = ["vtu", "5th-semester", "5th semester", "cse mini project", "mini project", "విటియు", "ವಿಟಿಯು", "वीटीयू"]
        for root_dir in (FRONTEND_LOCALES, BACKEND_LOCALES):
            for lang in LANGS:
                fpath = os.path.join(root_dir, f"{lang}.json")
                raw = open(fpath, "r", encoding="utf-8").read().lower()
                for term in forbidden:
                    self.assertNotIn(term, raw, f"Forbidden branding term '{term}' found in {fpath}")

if __name__ == "__main__":
    unittest.main()
