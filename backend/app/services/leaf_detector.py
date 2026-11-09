"""
AgriScan Computer Vision Leaf & Plant Presence Detector.
Distinguishes between actual crop foliage / plant leaves vs
human faces, persons, room walls, and inanimate non-plant objects (pens, pencils, desk).
"""

from typing import Dict, Any
from PIL import Image

NO_PLANT_MESSAGES = {
    "face_or_person": {
        "en": "No plant leaf or soil detected. A human face is in view. Please point your camera directly at the crop leaf or farm soil for diagnosis.",
        "kn": "ಯಾವುದೇ ಬೆಳೆಯ ಎಲೆ ಅಥವಾ ಮಣ್ಣು ಕಾಣಿಸುತ್ತಿಲ್ಲ. ಕ್ಯಾಮರಾದಲ್ಲಿ ಮುಖ ಕಾಣಿಸುತ್ತಿದೆ. ರೋಗ ಪತ್ತೆಹಚ್ಚಲು ದಯವಿಟ್ಟು ಕ್ಯಾಮರಾವನ್ನು ನೇರವಾಗಿ ಸಸ್ಯದ ಎಲೆ ಅಥವಾ ಮಣ್ಣಿನ ಮುಂದೆ ಹಿಡಿಯಿರಿ.",
        "te": "ఎలాంటి పంట ఆకు లేదా నేల కనిపించడం లేదు. కెమెరాలో ముఖం కనిపిస్తోంది. వ్యాధి నిర్ధారణ కోసం దయచేసి కెమెరాను నేరుగా మొక్క ఆకు లేదా మట్టి ఎదురుగా ఉంచండి.",
        "hi": "कोई पौधे की पत्ती या मिट्टी नहीं दिख रही है। कैमरे में चेहरा दिख रहा है। कृपया रोग की जांच के लिए कैमरे को सीधे पौधे की पत्ती या खेत की मिट्टी के सामने रखें।",
        "ta": "தாவர இலை அல்லது மண் எதுவும் தெரியவில்லை. கேமராவில் முகம் தெரிகிறது. நோயைக் கண்டறிய கேமராவை செடியின் இலை அல்லது மண்ணுக்கு நேராகக் காட்டவும்.",
        "ml": "ചെടിയുടെ ഇലയോ മണ്ണോ കണ്ടെത്താനായില്ല. ക്യാമറയിൽ മുഖമാണ് കാണുന്നത്. രോഗനിർണ്ണയത്തിനായി ക്യാമറ ഇലയുടെയോ മണ്ണിന്റെയോ നേരെ തിരിക്കുക.",
        "mr": "कोणत्याही पिकाचे पान किंवा माती दिसत नाही. कॅमेऱ्यात चेहरा दिसत आहे. रोग निदानासाठी कृपया कॅमेरा थेट वनस्पतीच्या पानासमोर किंवा मातीसमोर धरा.",
        "gu": "કોઈ છોડનું પાંદડું કે માટી દેખાતી નથી. કૅમેરામાં ચહેરો દેખાઈ રહ્યો છે. કૃપા કરીને રોગ નિદાન માટે કૅમેરો સીધો પાંદડા કે માટી સામે રાખો.",
        "pa": "ਕੋਈ ਪੌਦੇ ਦਾ ਪੱਤਾ ਜਾਂ ਮਿੱਟੀ ਨਹੀਂ ਦਿਖ ਰਹੀ। ਕੈਮਰੇ ਵਿੱਚ ਚਿਹਰਾ ਦਿਖ ਰਿਹਾ ਹੈ। ਕਿਰਪਾ ਕਰਕੇ ਬਿਮਾਰੀ ਜਾਂਚ ਲਈ ਕੈਮਰਾ ਸਿੱਧਾ ਪੱਤੇ ਜਾਂ ਮਿੱਟੀ ਵੱਲ ਕਰੋ।",
        "bn": "কোনো গাছের পাতা বা মাটি দেখা যাচ্ছে না। ক্যামেরায় মুখ দেখা যাচ্ছে। রোগ নির্ণয়ের জন্য দয়া করে ক্যামেরা সরাসরি আক্রান্ত পাতা বা মাটির সামনে ধরুন।",
        "or": "କୌଣସି ପତ୍ର ବା ମାଟି ଦେଖାଯାଉନାହିଁ। କ୍ୟାମେରାରେ ମୁହଁ ଦେଖାଯାଉଛି। ରୋଗ ଚିହ୍ନଟ ପାଇଁ ଦୟାକରି କ୍ୟାମେରାକୁ ସିଧାସଳଖ ପତ୍ର ବା ମାଟି ସମ୍ମୁଖରେ ରଖନ୍ତୁ।",
        "as": "কোনো শস্যৰ পাত বা মাটি দেখা পোৱা নাই। কেমেৰাত মুখ দেখা গৈছে। ৰোগ নিৰ্ণয়ৰ বাবে অনুগ্ৰহ কৰি কেমেৰাখন পোনপটীয়াভাৱে পাত বা মাটিৰ সমুখত ৰাখক।",
        "ur": "پودے کا کوئی پتہ یا مٹی نظر نہیں آ رہی۔ کیمرے میں چہرہ نظر آ رہا ہے۔ برائے مہربانی تشخیص کے لیے کیمرہ پتے یا مٹی کے سامنے رکھیں۔"
    },
    "non_plant_object": {
        "en": "No plant leaf or soil detected. An object like a pen, pencil, or desk is in view. Please point your camera directly at the crop leaf or farm soil for diagnosis.",
        "kn": "ಯಾವುದೇ ಬೆಳೆಯ ಎಲೆ ಅಥವಾ ಮಣ್ಣು ಕಾಣಿಸುತ್ತಿಲ್ಲ. ಪೆನ್, ಪೆನ್ಸಿಲ್ ಅಥವಾ ಇತರ ವಸ್ತುಗಳು ಕಾಣಿಸುತ್ತಿವೆ. ರೋಗ ಪತ್ತೆಹಚ್ಚಲು ದಯವಿಟ್ಟು ಕ್ಯಾಮರಾವನ್ನು ನೇರವಾಗಿ ಸಸ್ಯದ ಎಲೆ ಅಥವಾ ಮಣ್ಣಿನ ಮುಂದೆ ಹಿಡಿಯಿರಿ.",
        "te": "ఎలాంటి పంట ఆకు లేదా నేల కనిపించడం లేదు. పెన్, పెన్సిల్ లేదా ఇతర వస్తువులు కనిపిస్తున్నాయి. వ్యాధి నిర్ధారణ కోసం దయచేసి కెమెరాను నేరుగా పంట ఆకు లేదా మట్టి ఎదురుగా ఉంచండి.",
        "hi": "कैमरे में कोई पौधे की पत्ती या मिट्टी दिखाई नहीं दे रही है। पेन, पेंसिल या अन्य वस्तुएं दिख रही हैं। कृपया रोग की जांच के लिए कैमरे को सीधे पौधे की पत्ती या खेत की मिट्टी के सामने रखें।",
        "ta": "தாவர இலை அல்லது மண் எதுவும் தெரியவில்லை. பேனா, பென்சில் போன்ற பிற பொருட்கள் தெரிகின்றன. நோயைக் கண்டறிய கேமராவை செடியின் இலை அல்லது மண்ணுக்கு நேராகக் காட்டவும்.",
        "ml": "ചെടിയുടെ ഇലയോ മണ്ണോ കണ്ടെത്താനായില്ല. പേനയോ പെൻസിലോ പോലുള്ള മറ്റ് വസ്തുക്കളാണ് കാണുന്നത്. രോഗനിർണ്ണയത്തിനായി ക്യാമറ ഇലയുടെയോ മണ്ണിന്റെയോ നേരെ തിരിക്കുക.",
        "mr": "कॅमेऱ्यात कोणत्याही पिकाचे पान किंवा माती दिसत नाही. पेन, पेन्सिल किंवा इतर वस्तू दिसत आहेत. रोग निदानासाठी कृपया कॅमेरा थेट वनस्पतीच्या पानासमोर किंवा मातीसमोर धरा.",
        "gu": "કોઈ છોડનું પાંદડું કે માટી દેખાતી નથી. પેન, પેન્સિલ અથવા અન્ય વસ્તુઓ દેખાઈ રહી છે. કૃપા કરીને રોગ નિદાન માટે કૅમેરો સીધો પાંદડા કે માટી સામે રાખો.",
        "pa": "ਕੋਈ ਪੌਦੇ ਦਾ ਪੱਤਾ ਜਾਂ ਮਿੱਟੀ ਨਹੀਂ ਦਿਖ ਰਹੀ। ਪੈੱਨ, ਪੈਨਸਿਲ ਜਾਂ ਹੋਰ ਵਸਤਾਂ ਦਿਖ ਰਹੀਆਂ ਹਨ। ਕਿਰਪਾ ਕਰਕੇ ਬਿਮਾਰੀ ਜਾਂਚ ਲਈ ਕੈਮਰਾ ਸਿੱਧਾ ਪੱਤੇ ਜਾਂ ਮਿੱਟੀ ਵੱਲ ਕਰੋ।",
        "bn": "কোনো গাছের পাতা বা মাটি সনাক্ত করা যায়নি। কলম, পেন্সিল বা অন্য বস্তু দেখা যাচ্ছে। রোগ নির্ণয়ের জন্য দয়া করে ক্যামেরা সরাসরি আক্রান্ত পাতা বা মাটির সামনে ধরুন।",
        "or": "କୌଣସି ପତ୍ର ବା ମାଟି ଦେଖାଯାଉନାହିଁ। ପେନ୍, ପେନ୍ସିଲ୍ ବା ଅନ୍ୟ ବସ୍ତୁ ଦେଖାଯାଉଛି। ରୋଗ ଚିହ୍ନଟ ପାଇଁ ଦୟାକରି କ୍ୟାମେରାକୁ ସିଧାସଳଖ ପତ୍ର ବା ମାଟି ସମ୍ମୁଖରେ ରଖନ୍ତୁ।",
        "as": "কোনো শস্যৰ পাত বা মাটি ধৰা পৰা নাই। কলম, পেঞ্চিল আদি বস্তু দেখা গৈছে। ৰোগ নিৰ্ণয়ৰ বাবে অনুগ্ৰহ কৰি কেমেৰাখন পোনপটীয়াভাৱে পাত বা মাটিৰ সমুখত ৰাখক।",
        "ur": "پودے کا کوئی پتہ یا مٹی نظر نہیں آ رہی۔ پین، پنسل یا دیگر اشیاء نظر آ رہی ہیں۔ برائے مہربانی تشخیص کے لیے کیمرہ پتے یا مٹی کے سامنے رکھیں۔"
    }
}

def detect_leaf_foliage(image: Image.Image) -> Dict[str, Any]:
    """
    Analyzes an image to determine:
    1. is_plant: True ONLY if authentic crop foliage / plant leaf is visible.
    2. is_soil: True if agricultural soil / farm ground is visible.
    3. reason: "plant_detected", "soil_detected", "face_or_person", or "non_plant_object".
    4. is_healthy: True if leaf has minimal or no necrotic lesions (< 4.0%).
    5. lesion_ratio: Percentage of necrotic/spot/chlorotic area on the leaf.
    6. foliage_ratio: Percentage of frame occupied by plant foliage.
    """
    try:
        small = image.resize((128, 128))
        img_hsv = small.convert("HSV")
        img_rgb = small.convert("RGB")
        hsv_data = list(img_hsv.getdata())
        rgb_data = list(img_rgb.getdata())
        total = max(len(hsv_data), 1)

        foliage_count = 0
        chlorosis_count = 0
        necrotic_count = 0
        skin_count = 0
        soil_count = 0
        object_count = 0

        for (h, s, v), (r, g, b) in zip(hsv_data, rgb_data):
            # 1. Green Leaf Foliage (Chlorophyll reflectance)
            # PIL HSV scale: 0..255. 32..120 corresponds to yellow-green to deep green
            is_green_leaf = (
                (32 <= h <= 120)
                and s >= 25
                and v >= 25
                and g >= 35
                and g >= r * 0.95
                and g > b * 1.15
            )

            # 2. Chlorotic / Yellow Leaf Foliage (carotenoid dominant)
            is_yellow_leaf = (
                (18 <= h <= 32)
                and s >= 40
                and v >= 45
                and g >= r * 0.82
                and g > b * 1.4
                and b < 120
                and r >= 60
            )

            # 3. Agricultural Farm Ground / Soil (rich earthy tones, laterite, dark humus)
            is_soil = (
                not is_green_leaf
                and not is_yellow_leaf
                and (25 <= r <= 170)
                and (15 <= g <= 130)
                and (10 <= b <= 100)
                and r > g >= b
                and (r - b) >= 10
                and (6 <= h <= 32)
                and (s >= 30 and v <= 155)
            )

            # 4. Human Skin (melanin & hemoglobin warmth in face/body)
            # Illuminated skin has higher brightness (v >= 85, r >= 105) compared to dark soil
            is_skin = (
                not is_green_leaf
                and not is_yellow_leaf
                and not is_soil
                and r >= 105
                and g >= 60
                and b >= 35
                and r > g >= b
                and (r - g) >= 14
                and (r - b) >= 24
                and (h <= 25 or h >= 235)
                and (20 <= s <= 140)
                and v >= 85
            )

            # 5. Necrotic lesions / dark spots on leaf
            is_necrotic = (
                not is_green_leaf
                and not is_yellow_leaf
                and not is_skin
                and not is_soil
                and b < 50
                and g < 75
                and r < 120
                and r > b * 1.15
                and (r + g + b) < 220
            )

            if is_green_leaf:
                foliage_count += 1
            elif is_yellow_leaf:
                chlorosis_count += 1
            elif is_soil:
                soil_count += 1
            elif is_skin:
                skin_count += 1
            elif is_necrotic:
                necrotic_count += 1
            else:
                object_count += 1

        total_leaf_pixels = foliage_count + chlorosis_count
        foliage_ratio = total_leaf_pixels / total
        skin_ratio = skin_count / total
        soil_ratio = soil_count / total

        # DECISION RULES:
        # Rule 1: Authentic Plant Leaf Foliage
        # Requires >= 7% real leaf foliage AND foliage must exceed skin (allows farmer holding leaf)
        if foliage_ratio >= 0.07 and foliage_ratio >= skin_ratio * 0.6:
            plant_area = max(total_leaf_pixels + necrotic_count, 1)
            lesion_ratio = round(((necrotic_count + (chlorosis_count * 0.4)) / plant_area) * 100, 1)
            is_healthy = lesion_ratio < 4.0
            health_summary = "Healthy leaf (no visible lesions)" if is_healthy else f"Symptoms detected ({lesion_ratio}% lesion area)"
            return {
                "is_plant": True,
                "is_soil": False,
                "reason": "plant_detected",
                "is_healthy": is_healthy,
                "foliage_ratio": round(foliage_ratio, 3),
                "soil_ratio": round(soil_ratio, 3),
                "skin_ratio": round(skin_ratio, 3),
                "lesion_ratio": lesion_ratio,
                "health_summary": health_summary
            }

        # Rule 2: Farm Ground / Soil Scan
        # Requires >= 15% soil texture AND soil dominates skin
        if soil_ratio >= 0.15 and soil_ratio >= skin_ratio * 1.5:
            return {
                "is_plant": True,
                "is_soil": True,
                "reason": "soil_detected",
                "is_healthy": True,
                "foliage_ratio": round(foliage_ratio, 3),
                "soil_ratio": round(soil_ratio, 3),
                "skin_ratio": round(skin_ratio, 3),
                "lesion_ratio": 0.0,
                "health_summary": "Agricultural soil / farm ground detected"
            }

        # Rule 3: Human Face or Person rejection
        # If skin is visible (>= 10%) and leaf foliage is low (< 7%)
        if skin_ratio >= 0.10:
            return {
                "is_plant": False,
                "is_soil": False,
                "reason": "face_or_person",
                "is_healthy": False,
                "foliage_ratio": round(foliage_ratio, 3),
                "soil_ratio": round(soil_ratio, 3),
                "skin_ratio": round(skin_ratio, 3),
                "lesion_ratio": 0.0,
                "health_summary": "Human face or person in camera view"
            }

        # Rule 4: Non-Plant Object rejection (pen, pencil, desk, paper, room background, etc.)
        return {
            "is_plant": False,
            "is_soil": False,
            "reason": "non_plant_object",
            "is_healthy": False,
            "foliage_ratio": round(foliage_ratio, 3),
            "soil_ratio": round(soil_ratio, 3),
            "skin_ratio": round(skin_ratio, 3),
            "lesion_ratio": 0.0,
            "health_summary": "Non-plant object or background in camera view"
        }

    except Exception as e:
        # Safe fallback: return no-plant to avoid false positives on bad images
        return {
            "is_plant": False,
            "is_soil": False,
            "reason": "non_plant_object",
            "is_healthy": False,
            "foliage_ratio": 0.0,
            "soil_ratio": 0.0,
            "skin_ratio": 0.0,
            "lesion_ratio": 0.0,
            "health_summary": f"Detection error: {e}"
        }

def get_no_plant_spoken_message(reason: str, lang_code: str = "en") -> str:
    """Returns an empathetic, accurate spoken message when no plant is visible."""
    group = NO_PLANT_MESSAGES.get(reason, NO_PLANT_MESSAGES["non_plant_object"])
    return group.get(lang_code) or group.get("en")

