"""
Manual verification script with a local crop leaf photograph.
Usage:
    python backend/tests/test_real_uploaded_photo.py path/to/leaf.jpg
Or set AGRISCAN_TEST_PHOTO=path/to/leaf.jpg
"""

import sys
import os
import time

sys.path.insert(0, os.path.abspath("backend"))

from app.services.vision_diagnosis import analyze_vision, result_to_diagnose_response


def run_real_photo_test(photo_path: str | None = None):
    target_path = photo_path or os.environ.get("AGRISCAN_TEST_PHOTO") or (sys.argv[1] if len(sys.argv) > 1 else "")
    if not target_path or not os.path.exists(target_path):
        print("No sample photo supplied. Pass a file path as CLI argument or set AGRISCAN_TEST_PHOTO.")
        return
    with open(target_path, "rb") as f:
        image_bytes = f.read()

    print("=== LIVE USER PHOTO TEST WITH OLLAMA ===")
    print("User UI Crop Hint: Tomato (deliberate mismatch)")
    print(f"Photo Size: {len(image_bytes)} bytes")

    t_start = time.time()
    result = analyze_vision(
        image_bytes=image_bytes,
        crop_hint="Tomato",
        scan_target="leaf",
        lang="en"
    )
    t_elapsed = time.time() - t_start

    print(f"\n[TIMING] Inference completed in {t_elapsed:.2f} seconds!")
    print(f"[STATUS] {result.status}")
    print(f"[AI-DETECTED CROP] {result.crop_identification.name}")
    print(f"[SELECTED CROP HINT] {result.selected_crop_hint}")
    print(f"[DIAGNOSIS LABEL] {result.diagnosis.label}")
    print(f"[SEVERITY] {result.diagnosis.severity}")
    print(f"[SEVERITY EVIDENCE] {result.diagnosis.severity_evidence}")
    print(f"[CONFIDENCE] {result.diagnosis.confidence}")
    print(f"[IS PROVISIONAL] {result.is_provisional}")
    print(f"[NUMBER OF TREATMENT STEPS] {len(result.care.steps)}")

    print("\n--- TREATMENT & CARE PLAN ---")
    for s in result.care.steps:
        print(f"Step {s.step} [{s.category.upper()}]: {s.title}")
        print(f"   Action: {s.action}")
        print(f"   Why it helps: {s.description}")
        print(f"   Precaution: {s.precaution}")
        print(f"   How to perform: {s.how_to_perform}")
        print(f"   Dosage: {s.dosage}")

    diagnose_resp = result_to_diagnose_response(result)
    print("\n--- SERIALIZED DIAGNOSE RESPONSE ---")
    print(f"crop: {diagnose_resp.crop}")
    print(f"selected_crop: {diagnose_resp.selected_crop}")
    print(f"detected_crop: {diagnose_resp.detected_crop}")
    print(f"disease_name: {diagnose_resp.disease_name}")
    print(f"organic_cures count: {len(diagnose_resp.organic_cures)}")
    print(f"chemical_cures count: {len(diagnose_resp.chemical_cures)}")

if __name__ == "__main__":
    run_real_photo_test()
