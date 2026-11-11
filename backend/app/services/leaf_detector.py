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
        "en": "No plant leaf or soil detected. An object like a pen, wall, desk, or room background is in view. Please point your camera directly at the crop leaf for diagnosis.",
        "kn": "ಯಾವುದೇ ಬೆಳೆಯ ಎಲೆ ಅಥವಾ ಮಣ್ಣು ಕಾಣಿಸುತ್ತಿಲ್ಲ. ಪೆನ್, ಗೋಡೆ ಅಥವಾ ಇತರ ವಸ್ತುಗಳು ಕಾಣಿಸುತ್ತಿವೆ. ರೋಗ ಪತ್ತೆಹಚ್ಚಲು ದಯವಿಟ್ಟು ಕ್ಯಾಮರಾವನ್ನು ನೇರವಾಗಿ ಸಸ್ಯದ ಎಲೆಯ ಮುಂದೆ ಹಿಡಿಯಿರಿ.",
        "te": "ఎలాంటి పంట ఆకు లేదా నేల కనిపించడం లేదు. పెన్, గోడ లేదా ఇతర వస్తువులు కనిపిస్తున్నాయి. వ్యాధి నిర్ధారణ కోసం దయచేసి కెమెరాను నేరుగా పంట ఆకు ఎదురుగా ఉంచండి.",
        "hi": "कैमरे में कोई पौधे की पत्ती या मिट्टी दिखाई नहीं दे रही है। पेन, दीवार या अन्य वस्तुएं दिख रही हैं। कृपया रोग की जांच के लिए कैमरे को सीधे पौधे की पत्ती के सामने रखें।",
        "ta": "தாவர இலை அல்லது மண் எதுவும் தெரியவில்லை. பேனா, சுவர் போன்ற பிற பொருட்கள் தெரிகின்றன. நோயைக் கண்டறிய கேமராவை செடியின் இலைக்கு நேராகக் காட்டவும்.",
        "ml": "ചെടിയുടെ ഇലയോ മണ്ണോ കണ്ടെത്താനായില്ല. പേനയോ ചുവരോ മറ്റ് വസ്തുക്കളോ ആണ് കാണുന്നത്. രോഗനിർണ്ണയത്തിനായി ക്യാമറ ഇലയുടെ നേരെ തിരിക്കുക.",
        "mr": "कॅमेऱ्यात कोणत्याही पिकाचे पान किंवा माती दिसत नाही. पेन, भिंत किंवा इतर वस्तू दिसत आहेत. रोग निदानासाठी कृपया कॅमेरा थेट वनस्पतीच्या पानासमोर धरा.",
        "gu": "કોઈ છોડનું પાંદડું કે માટી દેખાતી નથી. પેન, દીવાલ અથવા અન્ય વસ્તુઓ દેખાઈ રહી છે. કૃપા કરીને રોગ નિદાન માટે કૅમેરો સીધો પાંદડા સામે રાખો.",
        "pa": "ਕੋਈ ਪੌਦੇ ਦਾ ਪੱਤਾ ਜਾਂ ਮਿੱਟੀ ਨਹੀਂ ਦਿਖ ਰਹੀ। ਪੈੱਨ, ਕੰਧ ਜਾਂ ਹੋਰ ਵਸਤਾਂ ਦਿਖ ਰਹੀਆਂ ਹਨ। ਕਿਰਪਾ ਕਰਕੇ ਬਿਮਾਰੀ ਜਾਂਚ ਲਈ ਕੈਮਰਾ ਸਿੱਧਾ ਪੱਤੇ ਵੱਲ ਕਰੋ।",
        "bn": "কোনো গাছের পাতা বা মাটি সনাক্ত করা যায়নি। কলম, দেয়াল বা অন্য বস্তু দেখা যাচ্ছে। রোগ নির্ণয়ের জন্য দয়া করে ক্যামেরা সরাসরি আক্রান্ত পাতার সামনে ধরুন।",
        "or": "କୌଣସି ପତ୍ର ବା ମାଟି ଦେଖାଯାଉନାହିଁ। ପେନ୍, କାନ୍ଥ ବା ଅନ୍ୟ ବସ୍ତୁ ଦେଖାଯାଉଛି। ରୋଗ ଚିହ୍ନଟ ପାଇଁ ଦୟାକରି କ୍ୟାମେରାକୁ ସିଧାସଳଖ ପତ୍ର ସମ୍ମୁଖରେ ରଖନ୍ତୁ।",
        "as": "কোনো শস্যৰ পাত বা মাটি ধৰা পৰা নাই। কলম, বেৰ আদি বস্তু দেখা গৈছে। ৰোগ নিৰ্ণয়ৰ বাবে অনুগ্ৰহ কৰি কেমেৰাখন পোনপটীয়াভাৱে পাতৰ সমুখত ৰাখক।",
        "ur": "پودے کا کوئی پتہ یا مٹی نظر نہیں آ رہی۔ پین، دیوار یا دیگر اشیاء نظر آ رہی ہیں۔ برائے مہربانی تشخیص کے لیے کیمرہ پتے کے سامنے رکھیں۔"
    }
}


def detect_leaf_foliage(image: Image.Image, scan_target: str = "leaf") -> Dict[str, Any]:
    """
    Analyzes an image to strictly differentiate authentic crop foliage / plant leaves
    (and agricultural soil when scan_target == 'soil') from human faces, indoor walls,
    wooden desks, shirts, pens, and non-plant objects.
    """
    try:
        width = 128
        height = 128
        small = image.resize((width, height))
        img_hsv = small.convert("HSV")
        img_rgb = small.convert("RGB")
        hsv_data = list(img_hsv.getdata())
        rgb_data = list(img_rgb.getdata())
        total = max(len(hsv_data), 1)
        is_soil_mode = (scan_target or "leaf").lower().strip() == "soil"

        green_count = 0
        chlorosis_count = 0
        necrotic_count = 0
        skin_count = 0
        soil_count = 0
        object_count = 0

        center_total = 0
        center_skin_count = 0
        center_green_count = 0

        for idx, ((h, s, v), (r, g, b)) in enumerate(zip(hsv_data, rgb_data)):
            x = idx % width
            y = idx // width
            in_center = (32 <= x < 96) and (32 <= y < 96)
            if in_center:
                center_total += 1

            # Excess Green Index (chlorophyll indicator)
            exg = (2 * g) - r - b

            # 1. Authentic Chlorophyll Green Leaf Foliage
            # Strictly greener than red and blue with real botanical saturation (rejects grey/sage walls & warm lighting)
            is_green_leaf = (
                (40 <= h <= 116)
                and s >= 52
                and v >= 28
                and g >= 35
                and g >= r + 6
                and g > b * 1.18
                and exg >= 26
            )

            # 2. YCbCr + RGB Human Skin Detection (evaluated BEFORE yellow leaf & soil!)
            # Covers fair, medium, olive, brown, and dark skin under warm/cool indoor lighting
            cb = 128.0 - 0.168736 * r - 0.331264 * g + 0.5 * b
            cr = 128.0 + 0.5 * r - 0.418688 * g - 0.081312 * b
            min_skin_r = 95 if is_soil_mode else 85
            min_skin_v = 95 if is_soil_mode else 85
            is_skin = (
                not is_green_leaf
                and (74 <= cb <= 130)
                and (132 <= cr <= 178)
                and r >= min_skin_r
                and v >= min_skin_v
                and g >= 35
                and b >= 20
                and r > g
                and r > b + 10
                and (r - b) >= 14
            )

            # 3. Agricultural Soil (ONLY recognized when explicitly in 'soil' mode)
            is_soil = (
                is_soil_mode
                and not is_green_leaf
                and not is_skin
                and (20 <= r <= 115)
                and (14 <= g <= 85)
                and (10 <= b <= 65)
                and r > g >= b
                and (r - b) >= 8
                and s >= 25
                and v <= 125
            )

            # 4. Yellow / Chlorotic Leaf Area (strictly distinct from human skin & warm walls)
            is_yellow_leaf = (
                not is_green_leaf
                and not is_skin
                and not is_soil
                and (24 <= h <= 40)
                and s >= 65
                and v >= 55
                and g >= r * 0.88
                and g > b * 1.45
                and b < 115
                and r >= 65
            )

            # 5. Dark Necrotic Leaf Lesions
            is_necrotic = (
                not is_green_leaf
                and not is_skin
                and not is_soil
                and not is_yellow_leaf
                and b < 50
                and g < 75
                and r < 115
                and r > b * 1.15
                and (r + g + b) < 210
            )

            if is_green_leaf:
                green_count += 1
                if in_center:
                    center_green_count += 1
            elif is_skin:
                skin_count += 1
                if in_center:
                    center_skin_count += 1
            elif is_soil:
                soil_count += 1
            elif is_yellow_leaf:
                chlorosis_count += 1
            elif is_necrotic:
                necrotic_count += 1
            else:
                object_count += 1

        green_ratio = green_count / total
        chlorosis_ratio = chlorosis_count / total
        skin_ratio = skin_count / total
        soil_ratio = soil_count / total

        center_denom = max(center_total, 1)
        center_skin_ratio = center_skin_count / center_denom
        center_green_ratio = center_green_count / center_denom

        # ── DECISION RULES ────────────────────────────────────────────────
        # Rule 1: Face / Person Rejection (High Priority)
        # If human skin is present in the frame or center webcam crop without overwhelming green leaf dominance
        has_overwhelming_leaf = (
            green_ratio >= 0.25
            and center_green_ratio >= 0.20
            and green_ratio > skin_ratio * 1.5
        )
        if (skin_ratio >= 0.08 or center_skin_ratio >= 0.10) and not has_overwhelming_leaf:
            return {
                "is_plant": False,
                "is_soil": False,
                "reason": "face_or_person",
                "is_healthy": False,
                "foliage_ratio": round(green_ratio, 3),
                "soil_ratio": round(soil_ratio, 3),
                "skin_ratio": round(skin_ratio, 3),
                "lesion_ratio": 0.0,
                "health_summary": "Human face or person in camera view"
            }

        # Rule 2: Soil Scan Mode (ONLY when explicitly requested via scan_target='soil')
        if is_soil_mode:
            if soil_ratio >= 0.22 and skin_ratio < 0.06 and center_skin_ratio < 0.08:
                return {
                    "is_plant": True,
                    "is_soil": True,
                    "reason": "soil_detected",
                    "is_healthy": True,
                    "foliage_ratio": round(green_ratio, 3),
                    "soil_ratio": round(soil_ratio, 3),
                    "skin_ratio": round(skin_ratio, 3),
                    "lesion_ratio": 0.0,
                    "health_summary": "Agricultural soil / farm ground detected"
                }
            if skin_ratio >= 0.05 or center_skin_ratio >= 0.07:
                return {
                    "is_plant": False,
                    "is_soil": False,
                    "reason": "face_or_person",
                    "is_healthy": False,
                    "foliage_ratio": round(green_ratio, 3),
                    "soil_ratio": round(soil_ratio, 3),
                    "skin_ratio": round(skin_ratio, 3),
                    "lesion_ratio": 0.0,
                    "health_summary": "Human face or person in camera view"
                }
            return {
                "is_plant": False,
                "is_soil": False,
                "reason": "non_plant_object",
                "is_healthy": False,
                "foliage_ratio": round(green_ratio, 3),
                "soil_ratio": round(soil_ratio, 3),
                "skin_ratio": round(skin_ratio, 3),
                "lesion_ratio": 0.0,
                "health_summary": "No agricultural soil detected in camera view"
            }

        # Rule 3: Authentic Plant Leaf Foliage Mode
        # Must contain genuine chlorophyll green (prevents yellow walls/wood/lamps from triggering a cure)
        if green_ratio >= 0.08 and green_ratio > skin_ratio * 1.5:
            total_leaf_pixels = green_count + chlorosis_count
            plant_area = max(total_leaf_pixels + necrotic_count, 1)
            lesion_ratio = round(((necrotic_count + (chlorosis_count * 0.45)) / plant_area) * 100, 1)
            is_healthy = lesion_ratio < 4.0
            health_summary = (
                "Healthy leaf (no visible lesions)"
                if is_healthy
                else f"Symptoms detected ({lesion_ratio}% lesion area)"
            )
            return {
                "is_plant": True,
                "is_soil": False,
                "reason": "plant_detected",
                "is_healthy": is_healthy,
                "foliage_ratio": round(green_ratio + chlorosis_ratio, 3),
                "soil_ratio": round(soil_ratio, 3),
                "skin_ratio": round(skin_ratio, 3),
                "lesion_ratio": lesion_ratio,
                "health_summary": health_summary
            }

        # Rule 4: Non-Plant Rejection (face, pen, wall, desk, phone, shirt, etc.)
        if skin_ratio >= 0.05 or center_skin_ratio >= 0.07:
            return {
                "is_plant": False,
                "is_soil": False,
                "reason": "face_or_person",
                "is_healthy": False,
                "foliage_ratio": round(green_ratio, 3),
                "soil_ratio": round(soil_ratio, 3),
                "skin_ratio": round(skin_ratio, 3),
                "lesion_ratio": 0.0,
                "health_summary": "Human face or person in camera view"
            }

        return {
            "is_plant": False,
            "is_soil": False,
            "reason": "non_plant_object",
            "is_healthy": False,
            "foliage_ratio": round(green_ratio, 3),
            "soil_ratio": round(soil_ratio, 3),
            "skin_ratio": round(skin_ratio, 3),
            "lesion_ratio": 0.0,
            "health_summary": "Non-plant object or background in camera view"
        }

    except Exception as e:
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
