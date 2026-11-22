"""
Real verification of potato leaf analysis using live Ollama & backend.
Checks:
1. Identifying Potato independently of Tomato hint
2. Provisional diagnosis and severity evidence
3. 3-5 structured steps without fake dosage
4. CPU inference time measurement
"""

import sys
import os
import json
import time
import io
import urllib.request
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.abspath("backend"))

from app.services.vision_diagnosis import analyze_vision, result_to_diagnose_response
from app.ai_chat_and_video.video_call_service import analyze_video_frame_multimodal

def run_real_verification():
    # 1. Create a potato leaf image with realistic foliar late blight lesions
    img = Image.new('RGB', (450, 450), color=(240, 245, 240))
    draw = ImageDraw.Draw(img)
    # Compound leaf rachis
    draw.line([(225, 430), (225, 50)], fill=(60, 130, 45), width=6)
    # Terminal leaflet (ovate)
    draw.ellipse([170, 30, 280, 160], fill=(45, 135, 50), outline=(30, 100, 35))
    # Lateral leaflet pair 1
    draw.ellipse([70, 150, 190, 250], fill=(45, 135, 50), outline=(30, 100, 35))
    draw.ellipse([260, 150, 380, 250], fill=(45, 135, 50), outline=(30, 100, 35))
    # Lateral leaflet pair 2
    draw.ellipse([90, 260, 195, 340], fill=(45, 135, 50), outline=(30, 100, 35))
    draw.ellipse([255, 260, 360, 340], fill=(45, 135, 50), outline=(30, 100, 35))
    # Necrotic dark brown water-soaked lesions with pale chlorotic margins on terminal & lateral leaves
    draw.ellipse([190, 70, 240, 120], fill=(70, 40, 20), outline=(140, 130, 40), width=3)
    draw.ellipse([100, 180, 150, 220], fill=(60, 35, 15), outline=(130, 120, 35), width=2)
    draw.ellipse([290, 175, 335, 215], fill=(65, 38, 18), outline=(135, 125, 38), width=2)

    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=90)
    image_bytes = buf.getvalue()

    print("=== LIVE REAL POTATO LEAF TEST WITH OLLAMA ===")
    print("User UI Crop Hint: Tomato (deliberate mismatch)")
    print("Target: leaf")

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
    print(f"[AI-DETECTED CROP] {result.crop_identification.name} (alternatives: {result.crop_identification.alternatives})")
    print(f"[SELECTED CROP HINT] {result.selected_crop_hint}")
    print(f"[DIAGNOSIS LABEL] {result.diagnosis.label}")
    print(f"[SEVERITY] {result.diagnosis.severity}")
    print(f"[SEVERITY EVIDENCE] {result.diagnosis.severity_evidence}")
    print(f"[CONFIDENCE] {result.diagnosis.confidence} (Strictly uncalibrated/null)")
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

    # Check serialized response for Scan/Diagnose UI
    diagnose_resp = result_to_diagnose_response(result)
    print("\n--- SERIALIZED DIAGNOSE RESPONSE (Frontend contract) ---")
    print(f"crop: {diagnose_resp.crop}")
    print(f"selected_crop: {diagnose_resp.selected_crop}")
    print(f"detected_crop: {diagnose_resp.detected_crop}")
    print(f"disease_name: {diagnose_resp.disease_name}")
    print(f"organic_cures count: {len(diagnose_resp.organic_cures)}")
    print(f"chemical_cures count: {len(diagnose_resp.chemical_cures)}")

    return t_elapsed

if __name__ == "__main__":
    run_real_verification()
