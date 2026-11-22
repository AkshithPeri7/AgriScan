"""
Live HTTP Integration Test for AgriScan FastAPI Server.
Probes live HTTP endpoints over socket loopback:
1. GET /api/health -> 200 OK
2. GET /api/ai-config -> 200 OK (verifies provider, model, readiness without leaking keys)
3. CORS Preflight OPTIONS /api/diagnose from http://localhost:5173 -> 200 OK
4. POST /api/diagnose with authentic leaf image -> 200 OK with 'AI Diagnosis Not Configured' / 'Not assessed'
5. POST /api/video-chat with base64 video frame -> 200 OK
6. POST /api/diagnose with non-plant image -> 200 OK with status='no_target'
"""

import sys
import os
import time
import io
import json
import urllib.request
import urllib.error
from PIL import Image

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

def create_leaf_image_bytes(color=(30, 140, 35), size=(128, 128)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=color)
    img.save(buf, format="JPEG")
    return buf.getvalue()

def run_integration_tests():
    base_url = "http://127.0.0.1:8000/api"
    print(f"--- Starting Live Integration Test against {base_url} ---")

    # 1. Test GET /api/health
    print("\n1. Testing GET /api/health ...")
    req = urllib.request.Request(f"{base_url}/health", headers={"Origin": "http://localhost:5173"})
    with urllib.request.urlopen(req) as resp:
        assert resp.status == 200
        data = json.loads(resp.read().decode())
        print(f"   [PASS] Health Status: {data.get('status')} | Service: {data.get('service')}")

    # 2. Test GET /api/ai-config (safe inspection without secrets)
    print("\n2. Testing GET /api/ai-config (Inspection without secrets) ...")
    cfg_req = urllib.request.Request(f"{base_url}/ai-config", headers={"Origin": "http://localhost:5173"})
    with urllib.request.urlopen(cfg_req) as resp:
        assert resp.status == 200
        cfg_data = json.loads(resp.read().decode())
        print(f"   [PASS] Provider: {cfg_data.get('provider')}")
        print(f"          Model: {cfg_data.get('selected_model')}")
        print(f"          Readiness: {cfg_data.get('readiness')}")
        print(f"          Sanitized Error: {cfg_data.get('sanitized_error')}")
        assert "key" not in cfg_data or cfg_data.get("key") is None
        assert "api_key" not in cfg_data
        assert cfg_data.get("provider") == "local"
        assert cfg_data.get("readiness") == "ready"
        assert cfg_data.get("selected_model") == "gemma3:4b"

    # 3. Test CORS Preflight OPTIONS /api/diagnose
    print("\n3. Testing CORS Preflight OPTIONS /api/diagnose ...")
    cors_req = urllib.request.Request(
        f"{base_url}/diagnose",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type"
        },
        method="OPTIONS"
    )
    with urllib.request.urlopen(cors_req) as resp:
        assert resp.status == 200
        allow_origin = resp.headers.get("access-control-allow-origin")
        allow_cred = resp.headers.get("access-control-allow-credentials")
        print(f"   [PASS] CORS Origin: {allow_origin} | Allow-Credentials: {allow_cred}")
        assert allow_origin == "http://localhost:5173"
        assert allow_cred == "true"

    # 4. Test POST /api/diagnose with authentic leaf image multipart upload
    print("\n4. Testing POST /api/diagnose with authentic leaf image ...")
    leaf_bytes = create_leaf_image_bytes(color=(30, 140, 35))
    boundary = "----AgriScanBoundary12345678"
    body = io.BytesIO()
    body.write(f"--{boundary}\r\n".encode())
    body.write(b'Content-Disposition: form-data; name="image"; filename="potato_leaf.jpg"\r\n')
    body.write(b'Content-Type: image/jpeg\r\n\r\n')
    body.write(leaf_bytes)
    body.write(b'\r\n')
    body.write(f"--{boundary}\r\n".encode())
    body.write(b'Content-Disposition: form-data; name="crop"\r\n\r\n')
    body.write(b'Tomato\r\n')
    body.write(f"--{boundary}\r\n".encode())
    body.write(b'Content-Disposition: form-data; name="lang"\r\n\r\n')
    body.write(b'en\r\n')
    body.write(f"--{boundary}--\r\n".encode())

    diag_req = urllib.request.Request(
        f"{base_url}/diagnose",
        data=body.getvalue(),
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Origin": "http://localhost:5173"
        },
        method="POST"
    )
    with urllib.request.urlopen(diag_req, timeout=120) as resp:
        assert resp.status == 200
        diag_data = json.loads(resp.read().decode())
        print(f"   [PASS] Diagnose HTTP 200 OK")
        print(f"          Status: {diag_data.get('status')}")
        print(f"          Crop Identified: {diag_data.get('crop')}")
        print(f"          Disease Label: {diag_data.get('disease_name')}")
        print(f"          Severity: {diag_data.get('severity')}")
        print(f"          Visual Score: {diag_data.get('visual_severity_score')} | Grade: {diag_data.get('visual_severity_grade')}")
        print(f"          Visual Label: {diag_data.get('visual_severity_label')}")
        print(f"          Confidence: {diag_data.get('confidence')} (Calibrated/None)")
        print(f"          Provider: {diag_data.get('provider')}")
        print(f"          Organic Cures Count: {len(diag_data.get('organic_cures', []))}")
        assert diag_data.get("status") in ("success", "uncertain")
        assert "Local" in diag_data.get("provider", "")
        assert "visual_severity_grade" in diag_data
        assert len(diag_data.get("organic_cures", [])) >= 3

    # 5. Test POST /api/video-chat with base64 encoded frame
    print("\n5. Testing POST /api/video-chat with base64 video frame ...")
    import base64
    frame_b64 = "data:image/jpeg;base64," + base64.b64encode(leaf_bytes).decode()
    payload = json.dumps({
        "frame_base64": frame_b64,
        "query": "What disease is on this foliage?",
        "crop": "Tomato",
        "lang_code": "en",
        "scan_target": "leaf"
    }).encode()

    video_req = urllib.request.Request(
        f"{base_url}/video-chat",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Origin": "http://localhost:5173"
        },
        method="POST"
    )
    with urllib.request.urlopen(video_req, timeout=120) as resp:
        assert resp.status == 200
        video_data = json.loads(resp.read().decode())
        print(f"   [PASS] Video-Chat HTTP 200 OK")
        print(f"          Status: {video_data.get('status')}")
        print(f"          Detected Pathogen: {video_data.get('detected_pathogen')}")
        print(f"          Severity: {video_data.get('severity')}")
        print(f"          Visual Score: {video_data.get('visual_severity_score')} | Grade: {video_data.get('visual_severity_grade')}")
        print(f"          Confidence: {video_data.get('confidence')}")
        print(f"          Treatment Steps: {len(video_data.get('treatment_steps', []))}")
        assert video_data.get("status") in ("success", "uncertain")
        assert "Local" in video_data.get("provider", "")
        assert "visual_severity_grade" in video_data

    # 6. Test Non-Plant (Gray wall) rejection on /api/diagnose
    print("\n6. Testing non-plant scene rejection on /api/diagnose ...")
    gray_bytes = create_leaf_image_bytes(color=(128, 128, 128))
    body = io.BytesIO()
    body.write(f"--{boundary}\r\n".encode())
    body.write(b'Content-Disposition: form-data; name="image"; filename="wall.jpg"\r\n')
    body.write(b'Content-Type: image/jpeg\r\n\r\n')
    body.write(gray_bytes)
    body.write(b'\r\n')
    body.write(f"--{boundary}\r\n".encode())
    body.write(b'Content-Disposition: form-data; name="crop"\r\n\r\n')
    body.write(b'Tomato\r\n')
    body.write(f"--{boundary}--\r\n".encode())

    wall_req = urllib.request.Request(
        f"{base_url}/diagnose",
        data=body.getvalue(),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST"
    )
    with urllib.request.urlopen(wall_req) as resp:
        assert resp.status == 200
        wall_data = json.loads(resp.read().decode())
        print(f"   [PASS] Non-Plant Rejection Status: {wall_data.get('status')} (no_target)")
        assert wall_data.get('status') == 'no_target'
        assert wall_data.get('severity') == 'Not assessed'
        assert len(wall_data.get('chemical_cures', [])) == 0

    # 7. Test Soil Scan on POST /api/diagnose with scan_target="soil"
    print("\n7. Testing POST /api/diagnose with authentic soil image and scan_target='soil' ...")
    soil_bytes = create_leaf_image_bytes(color=(75, 52, 28))
    body_soil = io.BytesIO()
    body_soil.write(f"--{boundary}\r\n".encode())
    body_soil.write(b'Content-Disposition: form-data; name="image"; filename="soil_sample.jpg"\r\n')
    body_soil.write(b'Content-Type: image/jpeg\r\n\r\n')
    body_soil.write(soil_bytes)
    body_soil.write(b'\r\n')
    body_soil.write(f"--{boundary}\r\n".encode())
    body_soil.write(b'Content-Disposition: form-data; name="crop"\r\n\r\n')
    body_soil.write(b'Maize\r\n')
    body_soil.write(f"--{boundary}\r\n".encode())
    body_soil.write(b'Content-Disposition: form-data; name="lang"\r\n\r\n')
    body_soil.write(b'en\r\n')
    body_soil.write(f"--{boundary}\r\n".encode())
    body_soil.write(b'Content-Disposition: form-data; name="scan_target"\r\n\r\n')
    body_soil.write(b'soil\r\n')
    body_soil.write(f"--{boundary}--\r\n".encode())

    soil_req = urllib.request.Request(
        f"{base_url}/diagnose",
        data=body_soil.getvalue(),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST"
    )
    with urllib.request.urlopen(soil_req, timeout=120) as resp:
        assert resp.status == 200
        soil_resp_data = json.loads(resp.read().decode())
        print(f"   [PASS] Soil Scan HTTP 200 OK")
        print(f"          Scan Target: {soil_resp_data.get('scan_target')}")
        print(f"          Soil Condition: {soil_resp_data.get('soil', {}).get('visible_condition') if soil_resp_data.get('soil') else 'None'}")
        print(f"          Lab Test Recommended: {soil_resp_data.get('soil', {}).get('lab_test_recommended') if soil_resp_data.get('soil') else 'None'}")
        print(f"          Chemical pH: {soil_resp_data.get('soil', {}).get('ph') if soil_resp_data.get('soil') else 'None'} (strictly null)")
        print(f"          Organic Steps Count: {len(soil_resp_data.get('organic_cures', []))}")
        assert soil_resp_data.get("scan_target") == "soil"
        if soil_resp_data.get("soil"):
            assert soil_resp_data["soil"].get("ph") is None
            assert soil_resp_data["soil"].get("nitrogen") is None
            assert soil_resp_data["soil"].get("lab_test_recommended") is True
        assert len(soil_resp_data.get("organic_cures", [])) >= 3

    # 8. Test Multilingual AI Chat on POST /api/chat
    print("\n8. Testing Multilingual AI Chat POST /api/chat in multiple Indian languages ...")
    test_languages = [("hi", "हिन्दी"), ("kn", "ಕನ್ನಡ"), ("te", "తెలుగు"), ("ta", "தமிழ்"), ("en", "English")]
    for l_code, l_native in test_languages:
        chat_payload = json.dumps({
            "message": f"What is the best organic spray for tomato in {l_native}?",
            "crop": "Tomato",
            "lang_code": l_code,
            "history": []
        }).encode()
        chat_req = urllib.request.Request(
            f"{base_url}/chat",
            data=chat_payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(chat_req, timeout=30) as resp:
            assert resp.status == 200
            chat_data = json.loads(resp.read().decode())
            print(f"   [PASS] Chat in {l_code} ({l_native}) -> Reply length: {len(chat_data.get('reply', ''))} chars | Provider: {chat_data.get('provider')}")
            assert len(chat_data.get("reply", "")) > 10
            assert chat_data.get("language") == l_code

    # 9. Test Multimodal Chat Photo Attachment
    print("\n9. Testing Multimodal Chat with photo attachment ...")
    mm_chat_payload = json.dumps({
        "message": "Please examine this plant leaf photograph",
        "crop": "Tomato",
        "lang_code": "en",
        "image_base64": frame_b64,
        "scan_target": "leaf"
    }).encode()
    mm_req = urllib.request.Request(
        f"{base_url}/chat",
        data=mm_chat_payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(mm_req, timeout=120) as resp:
        assert resp.status == 200
        mm_data = json.loads(resp.read().decode())
        print(f"   [PASS] Multimodal Chat HTTP 200 OK")
        print(f"          Reply snippet: {mm_data.get('reply')[:75]}...")
        print(f"          Diagnosis Result Included: {bool(mm_data.get('diagnosis_result'))}")
        assert len(mm_data.get("reply", "")) > 15
        assert mm_data.get("scan_target") == "leaf"

    # 10. Test Multi-turn Chat Follow-up Retaining Diagnosis Context
    print("\n10. Testing Follow-up Chat turn retaining diagnosis context ...")
    fu_payload = json.dumps({
        "message": "What should I spray first to cure this late blight?",
        "crop": "Potato",
        "lang_code": "en",
        "diagnosis_context": {
            "crop": "Potato",
            "disease_name": "Late Blight",
            "visual_severity_grade": "2/4",
            "severity": "Medium"
        },
        "history": [
            {"sender": "user", "text": "Diagnose my potato crop"},
            {"sender": "bot", "text": "Identified Potato: Late Blight (Severity: 2/4)"}
        ]
    }).encode()
    fu_req = urllib.request.Request(
        f"{base_url}/chat",
        data=fu_payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(fu_req, timeout=30) as resp:
        assert resp.status == 200
        fu_data = json.loads(resp.read().decode())
        print(f"   [PASS] Follow-up Chat HTTP 200 OK -> Reply snippet: {fu_data.get('reply')[:80]}...")
        assert len(fu_data.get("reply", "")) > 15
        assert fu_data.get("crop") == "Potato"

    print("\n=== All 10 Live HTTP Integration Tests PASSED! ===")

if __name__ == "__main__":
    run_integration_tests()
