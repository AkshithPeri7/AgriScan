import urllib.request
import json
import base64
import io
import time
from PIL import Image, ImageDraw

def create_sample_potato_leaf():
    img = Image.new('RGB', (450, 450), color=(245, 245, 245))
    draw = ImageDraw.Draw(img)
    # Stem
    draw.line([(225, 420), (225, 60)], fill=(70, 140, 50), width=6)
    # Compound leaflets
    draw.ellipse([175, 40, 275, 170], fill=(40, 135, 45), outline=(30, 95, 35))
    draw.ellipse([80, 160, 190, 250], fill=(45, 140, 50), outline=(30, 95, 35))
    draw.ellipse([260, 160, 370, 250], fill=(45, 140, 50), outline=(30, 95, 35))
    draw.ellipse([100, 260, 195, 335], fill=(45, 140, 50), outline=(30, 95, 35))
    draw.ellipse([255, 260, 350, 335], fill=(45, 140, 50), outline=(30, 95, 35))
    # Water-soaked dark necrotic lesions (Late Blight)
    draw.ellipse([190, 70, 240, 120], fill=(50, 40, 25), outline=(30, 25, 15))
    draw.ellipse([100, 180, 145, 225], fill=(55, 45, 30))
    draw.ellipse([280, 190, 330, 230], fill=(50, 40, 25))
    return img

def benchmark_optimized_call():
    img = create_sample_potato_leaf()
    # Optimize resolution: max 512x512
    img.thumbnail((512, 512), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    b64 = base64.b64encode(buf.getvalue()).decode("utf-8")

    # Concise, high-density agronomic prompt
    prompt = (
        "You are AgriScan agricultural pathologist. Inspect this leaf photo.\n"
        "UI Crop Hint: 'Tomato' (verify independently; if leaf is Potato, state Potato).\n"
        "Identify crop species, lesions, condition, provisional severity (Low/Medium/High with evidence), "
        "and 3-5 distinct practical care steps (action, why it helps, precaution, category: immediate/cultural/monitoring/prevention/professional).\n"
        "Never fabricate chemical doses or confidence percentages. Output strictly valid JSON:\n"
        "{\n"
        '  "is_plant": true,\n'
        '  "crop_name": "Identified Crop",\n'
        '  "crop_alternatives": ["Alternative crop"],\n'
        '  "diagnosis_label": "Suspected Condition",\n'
        '  "category": "fungal | bacterial | viral | pest | nutrient | healthy",\n'
        '  "disease_alternatives": ["Alternative 1"],\n'
        '  "severity": "Low | Medium | High | Healthy",\n'
        '  "severity_evidence": "Visible lesion appearance justifying severity",\n'
        '  "confidence": null,\n'
        '  "visible_symptoms": ["Symptom 1", "Symptom 2"],\n'
        '  "treatment_steps": [\n'
        '    {"step": 1, "title": "Short title", "action": "What to do", "why_it_helps": "Rationale", "precaution": "Safety note", "category": "immediate"}\n'
        "  ],\n"
        '  "prevention_tip": "Cultural field practice",\n'
        '  "expert_review_needed": true\n'
        "}"
    )

    payload = {
        "model": "gemma3:4b",
        "prompt": prompt,
        "images": [b64],
        "stream": False,
        "format": "json",
        "options": {
            "num_predict": 384,
            "temperature": 0.1
        },
        "keep_alive": "15m"
    }

    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    print("Running optimized Ollama call...")
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        dt = time.time() - t0
        print(f"Completed in {dt:.2f}s!")
        print("Prompt tokens:", data.get("prompt_eval_count"))
        print("Generated tokens:", data.get("eval_count"))
        print("Prompt eval time (s):", (data.get("prompt_eval_duration", 0) / 1e9))
        print("Generation time (s):", (data.get("eval_duration", 0) / 1e9))
        print("\nResponse JSON:")
        print(data.get("response"))

if __name__ == "__main__":
    benchmark_optimized_call()
