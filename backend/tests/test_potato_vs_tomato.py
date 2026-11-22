import urllib.request
import json
import base64
import io
import time
from PIL import Image, ImageDraw

def test_potato_leaf():
    # Potato leaf has compound/pinnate leaves with rounded/ovate leaflets
    img = Image.new('RGB', (450, 450), color=(245, 245, 245))
    draw = ImageDraw.Draw(img)
    # Stem / rachis
    draw.line([(225, 420), (225, 60)], fill=(70, 140, 50), width=6)
    # Terminal leaflet (large ovate)
    draw.ellipse([175, 40, 275, 170], fill=(40, 135, 45), outline=(30, 95, 35))
    # Lateral leaflet pair 1
    draw.ellipse([80, 160, 190, 250], fill=(45, 140, 50), outline=(30, 95, 35))
    draw.ellipse([260, 160, 370, 250], fill=(45, 140, 50), outline=(30, 95, 35))
    # Lateral leaflet pair 2
    draw.ellipse([100, 260, 195, 335], fill=(45, 140, 50), outline=(30, 95, 35))
    draw.ellipse([255, 260, 350, 335], fill=(45, 140, 50), outline=(30, 95, 35))

    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=90)
    b64 = base64.b64encode(buf.getvalue()).decode('utf-8')

    prompt = (
        "You are AgriScan's expert agricultural vision pathologist.\n"
        "Inspect this photograph of a crop leaf carefully.\n"
        "CRITICAL: The user has selected 'Tomato' in the UI dropdown, but this is only an unverified hint.\n"
        "Examine the actual visual leaf morphology (compound pinnate leaves, ovate leaflets). "
        "Determine the true plant species from visual evidence. If it is Potato (Solanum tuberosum), state Potato. "
        "Do not blindly accept the Tomato hint.\n"
        "Respond strictly with a JSON object: is_plant (bool), crop_name (str), crop_alternatives (list), "
        "visible_symptoms (list), diagnosis_label (str), category (str), severity (str), confidence (null), "
        "immediate_steps (list), prevention (list), questions (list), expert_review_needed (bool), "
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

    print("Testing Potato Leaf identification vs Tomato hint with Ollama...")
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=120) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        print(f"Ollama returned in {time.time() - t0:.2f}s!")
        print("Model Response:")
        print(res.get("response"))

if __name__ == "__main__":
    test_potato_leaf()
