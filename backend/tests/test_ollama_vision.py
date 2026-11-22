import urllib.request
import json
import base64
import io
import time
from PIL import Image, ImageDraw

def run_test():
    # Create a synthetic leaf with visible brown spots
    img = Image.new('RGB', (400, 400), color=(240, 240, 240))
    draw = ImageDraw.Draw(img)
    draw.polygon([(200, 40), (320, 160), (280, 320), (200, 370), (120, 320), (80, 160)], fill=(45, 130, 40))
    draw.line([(200, 50), (200, 360)], fill=(70, 170, 60), width=4)
    draw.line([(200, 150), (290, 120)], fill=(70, 170, 60), width=2)
    draw.line([(200, 150), (110, 120)], fill=(70, 170, 60), width=2)
    draw.line([(200, 230), (270, 210)], fill=(70, 170, 60), width=2)
    draw.line([(200, 230), (130, 210)], fill=(70, 170, 60), width=2)
    draw.ellipse([210, 160, 250, 200], fill=(90, 50, 20), outline=(50, 25, 10))
    draw.ellipse([140, 240, 175, 275], fill=(85, 45, 15), outline=(50, 25, 10))

    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=90)
    b64 = base64.b64encode(buf.getvalue()).decode('utf-8')

    prompt = (
        "You are AgriScan's expert agricultural vision pathologist.\n"
        "Inspect this photograph of a crop leaf.\n"
        "The user selected 'Tomato' in the UI as a hint, but determine the crop and condition from visual evidence.\n"
        "Respond strictly with a JSON object with keys: is_plant (bool), crop_name (str), crop_alternatives (list), "
        "visible_symptoms (list), diagnosis_label (str), category (str), disease_alternatives (list), severity (str), "
        "confidence (null), immediate_steps (list), prevention (list), questions (list), expert_review_needed (bool), "
        "evidence_explanation (str).\n"
    )

    payload = {
        "model": "gemma3:4b",
        "prompt": prompt,
        "images": [b64],
        "stream": False,
        "format": "json"
    }

    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    print("Sending request to Ollama...")
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=120) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        dt = time.time() - t0
        print(f"Ollama returned in {dt:.2f}s!")
        print("Raw response:")
        print(res.get("response"))

if __name__ == "__main__":
    run_test()
