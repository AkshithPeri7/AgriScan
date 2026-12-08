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
        "en": "No plant detected. Please point your camera at a crop leaf or upload a clear plant photograph.",
        "kn": "ಯಾವುದೇ ಸಸ್ಯ ಪತ್ತೆಯಾಗಿಲ್ಲ. ದಯವಿಟ್ಟು ಕ್ಯಾಮರಾವನ್ನು ಬೆಳೆಯ ಎಲೆಯ ಕಡೆಗೆ ಹಿಡಿಯಿರಿ ಅಥವಾ ಸ್ಪಷ್ಟವಾದ ಸಸ್ಯದ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
        "te": "ఎలాంటి మొక్క గుర్తించబడలేదు. దయచేసి కెమెరాను పంట ఆకు వైపు చూపించండి లేదా స్పష్టమైన మొక్క ఫోటోను అప్‌లోడ్ చేయండి.",
        "hi": "कोई पौधा नहीं मिला। कृपया अपना कैमरा फसल की पत्ती की ओर करें या पौधे की स्पष्ट तस्वीर अपलोड करें।",
        "ta": "தாவரம் எதுவும் கண்டறியப்படவில்லை. கேமராவை பயிர் இலையை நோக்கிப் பிடிக்கவும் அல்லது தெளிவான செடி புகைப்படத்தைப் பதிவேற்றவும்.",
        "ml": "സസ്യമൊന്നും കണ്ടെത്തിയില്ല. ദയവായി ക്യാമറ വിളയുടെ ഇലയിലേക്ക് തിരിക്കുക അല്ലെങ്കിൽ വ്യക്തമായ ചെടിയുടെ ഫോട്ടോ അപ്‌ലോഡ് ചെയ്യുക.",
        "mr": "कोणतीही वनस्पती आढळली नाही. कृपया कॅमेरा पिकाच्या पानाकडे धरा किंवा स्पष्ट रोपाचा फोटो अपलोड करा.",
        "gu": "કોઈ છોડ મળ્યો નથી. કૃપા કરીને તમારો કૅમેરો પાકના પાન તરફ રાખો અથવા છોડનો સ્પષ્ટ ફોટો અપલોડ કરો.",
        "pa": "ਕੋਈ ਪੌਦਾ ਨਹੀਂ ਮਿਲਿਆ। ਕਿਰਪਾ ਕਰਕੇ ਕੈਮਰਾ ਫ਼ਸਲ ਦੇ ਪੱਤੇ ਵੱਲ ਕਰੋ ਜਾਂ ਪੌਦੇ ਦੀ ਸਾਫ਼ ਤਸਵੀਰ ਅੱਪਲੋਡ ਕਰੋ।",
        "bn": "কোনো উদ্ভিদ শনাক্ত হয়নি। অনুগ্রহ করে ক্যামেরাটি ফসলের পাতার দিকে ধরুন অথবা স্পষ্ট উদ্ভিদের ছবি আপলোড করুন।",
        "or": "କୌଣସି ଉଦ୍ଭିଦ ଚିହ୍ନଟ ହୋଇନାହିଁ। ଦୟାକରି କ୍ୟାମେରାକୁ ଫସଲ ପତ୍ର ଆଡ଼କୁ ରଖନ୍ତୁ କିମ୍ବା ସ୍ପଷ୍ଟ ଗଛର ଫଟୋ ଅପଲୋଡ୍ କରନ୍ତୁ।",
        "as": "কোনো উদ্ভিদ চিনাক্ত হোৱা নাই। অনুগ্ৰহ কৰি কেমেৰাটো শস্যৰ পাতৰ ফালে ধৰক বা স্পষ্ট গছৰ ফটো আপলোড কৰক।",
        "ur": "کوئی پودا نہیں ملا۔ براہ کرم اپنا کیمرہ فصل کے پتے کی طرف رکھیں یا پودے کی واضح تصویر اپ لوڈ کریں۔"
    },
    "no_soil_surface": {
        "en": "No soil detected. Please point your camera at a clear soil surface.",
        "kn": "ಯಾವುದೇ ಮಣ್ಣು ಪತ್ತೆಯಾಗಿಲ್ಲ. ದಯವಿಟ್ಟು ಕ್ಯಾಮರಾವನ್ನು ಸ್ಪಷ್ಟವಾದ ಮಣ್ಣಿನ ಮೇಲ್ಮೈ ಕಡೆಗೆ ಹಿಡಿಯಿರಿ.",
        "te": "ఎలాంటి నేల గుర్తించబడలేదు. దయచేసి కెమెరాను స్పష్టమైన నేల ఉపరితలం వైపు చూపించండి.",
        "hi": "कोई मिट्टी नहीं मिली। कृपया अपना कैमरा साफ मिट्टी की सतह की ओर करें।",
        "ta": "மண் எதுவும் கண்டறியப்படவில்லை. கேமராவைத் தெளிவான மண் மேற்பரப்பை நோக்கிப் பிடிக்கவும்.",
        "ml": "മണ്ണ് കണ്ടെത്തിയില്ല. ദയവായി ക്യാമറ വ്യക്തമായ മണ്ണിന്റെ ഉപരിതലത്തിലേക്ക് തിരിക്കുക.",
        "mr": "कोणतीही माती आढळली नाही. कृपया कॅमेरा स्पष्ट मातीच्या पृष्ठभागाकडे धरा.",
        "gu": "કોઈ માટી મળી નથી. કૃપા કરીને કૅમેરો સ્પષ્ટ માટીની સપાટી તરફ રાખો.",
        "pa": "ਕੋਈ ਮਿੱਟੀ ਨਹੀਂ ਮਿਲੀ। ਕਿਰਪਾ ਕਰਕੇ ਕੈਮਰਾ ਸਾਫ਼ ਮਿੱਟੀ ਦੀ ਸਤ੍ਹਾ ਵੱਲ ਕਰੋ।",
        "bn": "কোনো মাটি শনাক্ত হয়নি। অনুগ্রহ করে ক্যামেরাটি স্পষ্ট মাটির উপরিভাগের দিকে ধরুন।",
        "or": "କୌଣସି ମାଟି ଚିହ୍ନଟ ହୋଇନାହିଁ। ଦୟାକରି କ୍ୟାମେରାକୁ ସ୍ପଷ୍ଟ ମାଟି ପୃଷ୍ଠ ଆଡ଼କୁ ରଖନ୍ତୁ।",
        "as": "কোনো মাটি চিনাক্ত হোৱা নাই। অনুগ্ৰহ কৰি কেমেৰাটো স্পষ্ট মাটিৰ উপৰিভাগৰ ফালে ধৰক।",
        "ur": "کوئی مٹی نہیں ملی۔ براہ کرم اپنا کیمرہ صاف مٹی کی سطح کی طرف رکھیں۔"
    },
    "unclear_target": {
        "en": "Unable to identify the target clearly. Please capture a clearer image.",
        "kn": "ಲಕ್ಷ್ಯವನ್ನು ಸ್ಪಷ್ಟವಾಗಿ ಗುರುತಿಸಲು ಸಾಧ್ಯವಾಗುತ್ತಿಲ್ಲ. ದಯವಿಟ್ಟು ಹೆಚ್ಚು ಸ್ಪಷ್ಟವಾದ ಚಿತ್ರವನ್ನು ಸೆರೆಹಿಡಿಯಿರಿ.",
        "te": "లక్ష్యాన్ని స్పష్టంగా గుర్తించలేకపోతున్నాము. దಯచేసి మరింత స్పష్టమైన చిత్రాన్ని తీయండి.",
        "hi": "लक्ष्य की स्पष्ट पहचान नहीं हो सकी। कृपया अधिक स्पष्ट तस्वीर लें।",
        "ta": "இலக்கைத் தெளிவாக அடையாளம் காண முடியவில்லை. தயவுசெய்து தெளிவான படத்தை எடுக்கவும்.",
        "ml": "ലക്ഷ്യം വ്യക്തമായി തിരിച്ചറിയാൻ കഴിയുന്നില്ല. ദയവായി കൂടുതൽ വ്യക്തമായ ചിത്രം പകർത്തുക.",
        "mr": "लक्ष्य स्पष्टपणे ओळखता आले नाही. कृपया अधिक स्पष्ट छायाचित्र घ्या.",
        "gu": "લક્ષ્યને સ્પષ્ટપણે ઓળખી શકાયું નથી. કૃપા કરીને વધુ સ્પષ્ટ છબી લો.",
        "pa": "ਨਿਸ਼ਾਨੇ ਦੀ ਸਪੱਸ਼ਟ ਪਛਾਣ ਨਹੀਂ ਹੋ ਸਕੀ। ਕਿਰਪਾ ਕਰਕੇ ਵਧੇਰੇ ਸਾਫ਼ ਤਸਵੀਰ ਲਓ।",
        "bn": "লক্ষ্যটি স্পষ্টভাবে শনাক্ত করা যায়নি। অনুগ্রহ করে আরও পরিষ্কার একটি ছবি তুলুন।",
        "or": "ଲକ୍ଷ୍ୟକୁ ସ୍ପଷ୍ଟ ଭାବରେ ଚିହ୍ନଟ କରାଯାଇପାରିଲା ନାହିଁ। ଦୟାକରି ଅଧିକ ସ୍ପଷ୍ଟ ଛବି ଉଠାନ୍ତୁ।",
        "as": "লক্ষ্যটো স্পষ্টকৈ চিনাক্ত কৰিব পৰা নগ'ল। অনুগ্ৰহ কৰি অধিক স্পষ্ট ছবি তোলক।",
        "ur": "ہدف کی واضح شناخت ممکن نہیں ہو سکی۔ براہ کرم زیادہ واضح تصویر لیں۔"
    },
    "uncertain": {
        "en": "Visual features are ambiguous. Please retake the photo with steady natural lighting, holding the camera 15-30 cm from the crop leaf or farm soil.",
        "kn": "ಚಿತ್ರವು ಸ್ಪಷ್ಟವಾಗಿಲ್ಲ. ದಯವಿಟ್ಟು ಸೂರ್ಯನ ಬೆಳಕಿನಲ್ಲಿ ಕ್ಯಾಮರಾವನ್ನು ಸ್ಥಿರವಾಗಿ ಹಿಡಿದು, ಬೆಳೆಯ ಎಲೆ ಅಥವಾ ಮಣ್ಣಿನ ಸ್ಪಷ್ಟ ಫೋಟೋ ತೆಗೆದುಕೊಳ್ಳಿ.",
        "te": "చిత్రం స్పష్టంగా లేదు. దయచేసి సహజ కాంతిలో కెమెరాను కదలకుండా ఉంచి, పంట ఆకు లేదా నేల స్పష్టమైన ఫోటో తీయండి.",
        "hi": "छवि अस्पष्ट है। कृपया अच्छी रोशनी में कैमरे को स्थिर रखते हुए पौधे की पत्ती या खेत की मिट्टी की स्पष्ट तस्वीर लें।",
        "ta": "படம் தெளிவாக இல்லை. நல்ல வெளிச்சத்தில் கேமராவை அசையாமல் வைத்து பயிர் இலை அல்லது மண்ணின் தெளிவான படத்தை எடுக்கவும்.",
        "ml": "ചിത്രം വ്യക്തമല്ല. ദയവായി നല്ല വെളിച്ചത്തിൽ ക്യാമറ ഇളകാതെ വച്ച് ഇലയുടെയോ മണ്ണിന്റെയോ വ്യക്തമായ ഫോട്ടോ എടുക്കുക.",
        "mr": "चित्र अस्पष्ट आहे. कृपया चांगल्या प्रकाशात कॅमेरा स्थिर ठेवून पानाचा किंवा शेतातील मातीचा स्पष्ट फोटो घ्या.",
        "gu": "ચિત્ર અસ્પષ્ટ છે. કૃપા કરીને સારા પ્રકાશમાં કેમેરા સ્થિર રાખીને પાંદડા કે ખેતરની માટીનો સ્પષ્ટ ફોટો લો.",
        "pa": "ਤਸਵੀਰ ਅਸਪਸ਼ਟ ਹੈ। ਕਿਰਪਾ ਕਰਕੇ ਚੰਗੀ ਰੋਸ਼ਨੀ ਵਿੱਚ ਕੈਮਰਾ ਸਥਿਰ ਰੱਖ ਕੇ ਪੱਤੇ ਜਾਂ ਮਿੱਟੀ ਦੀ ਸਾਫ਼ ਤਸਵੀਰ ਲਓ।",
        "bn": "ছবিটি স্পষ্ট নয়। অনুগ্রহ করে পর্যাপ্ত আলোতে ক্যামেরা স্থির রেখে আক্রান্ত পাতা বা মাটির একটি পরিষ্কার ছবি তুলুন।",
        "or": "ଚିତ୍ର ସ୍ପଷ୍ଟ ନାହିଁ। ଦୟାକରି ଉଜ୍ଜ୍ୱଳ ଆଲୋକରେ କ୍ୟାମେରା ସ୍ଥିର ରଖି ପତ୍ର ବା ମାଟିର ସ୍ପଷ୍ଟ ଫଟୋ ଉଠାନ୍ତୁ।",
        "as": "ছবিখন স্পষ্ট নহয়। অনুগ্ৰহ কৰি পৰ্যাপ্ত পোহৰত কেমেৰা স্থিৰ ৰাখি পাত বা মাটিৰ স্পষ্ট ছবি তোলক।",
        "ur": "تصویر واضح نہیں ہے۔ برائے مہربانی مناسب روشنی میں کیمرہ ساکت رکھتے ہوئے پتے یا مٹی کی صاف تصویر لیں۔"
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
        hsv_data = list(img_hsv.get_flattened_data() if hasattr(img_hsv, "get_flattened_data") else img_hsv.getdata())
        rgb_data = list(img_rgb.get_flattened_data() if hasattr(img_rgb, "get_flattened_data") else img_rgb.getdata())
        total = max(len(hsv_data), 1)
        is_soil_mode = (scan_target or "leaf").lower().strip() == "soil"

        green_count = 0
        chlorosis_count = 0
        necrotic_count = 0
        stalk_tissue_count = 0
        red_rot_count = 0
        skin_count = 0
        soil_count = 0
        object_count = 0

        center_total = 0
        center_skin_count = 0
        center_green_count = 0
        center_plant_or_tissue_count = 0
        edge_count = 0
        dark_screen_bg_count = 0
        blue_ui_count = 0
        tile_greens = [0] * 256  # 16x16 grid of 8x8 pixel tiles across 128x128 frame

        for idx, ((h, s, v), (r, g, b)) in enumerate(zip(hsv_data, rgb_data)):
            x = idx % width
            y = idx // width
            in_center = (28 <= x < 100) and (28 <= y < 100)
            if in_center:
                center_total += 1

            # Track dark IDE/monitor backgrounds & cool blue/slate digital UI chrome
            if v <= 78 and abs(r - g) <= 22 and abs(g - b) <= 22:
                dark_screen_bg_count += 1
            if b >= r + 15 and b >= g + 8 and v >= 60:
                blue_ui_count += 1

            # Edge / texture contrast against immediate neighbor (separates flat walls/faces from textured stalks/leaves)
            if x > 0 and y > 0:
                pr, pg, pb = rgb_data[idx - 1]
                tr, tg, tb = rgb_data[idx - width]
                if (abs(r - pr) + abs(g - pg) + abs(b - pb) > 40) or (abs(r - tr) + abs(g - tg) + abs(b - tb) > 40):
                    edge_count += 1

            # Excess Green Index (chlorophyll indicator)
            exg = (2 * g) - r - b

            # 1. Authentic Chlorophyll Green Leaf Foliage
            is_green_leaf = (
                (40 <= h <= 116)
                and s >= 45
                and v >= 25
                and g >= 30
                and g >= r + 4
                and g > b * 1.15
                and exg >= 20
            )

            # 2. Fibrous / Pale Plant Stalk, Pith, or Stem Tissue (e.g. sugarcane pith, maize stem, straw)
            is_pale_pith = (
                not is_green_leaf
                and r >= 145
                and g >= 135
                and b >= 85
                and abs(r - g) <= 22
                and (r - b) >= 18
                and v >= 135
            )

            # 3. Deep Crimson / Red-Rot / Rust Lesions (e.g. sugarcane red rot, severe rust pustules)
            is_red_rot_or_rust = (
                not is_green_leaf
                and r >= 65
                and (r - g) >= 28
                and (r - b) >= 35
                and b < 95
            )

            # 4. Agricultural Soil Spectrum (Covering brown loam, red laterite, black vertisol, sandy loam & gravel)
            is_brown_loam = (
                r >= 30 and g >= 20 and b >= 10
                and r >= g >= b - 12
                and (r - b) >= 4
                and r <= 240
                and v <= 240
            )
            is_red_laterite = (
                r >= 50 and g >= 20 and b >= 10
                and r > g > b
                and (r - g) >= 6
                and (r - b) >= 12
                and v <= 240
            )
            is_black_soil = (
                r <= 95 and g <= 95 and b <= 95
                and abs(r - g) <= 24
                and abs(g - b) <= 24
                and v >= 12
            )
            is_sandy = (
                r >= 95 and g >= 75 and b >= 45
                and r >= g > b
                and (r - b) >= 8
                and v <= 245
            )
            is_soil_earth = (
                is_brown_loam or is_red_laterite or is_black_soil or is_sandy
            ) and not is_green_leaf

            is_pebbles = (
                abs(r - g) <= 12
                and abs(g - b) <= 12
                and 40 <= r <= 150
                and not is_green_leaf
            )

            # 5. YCbCr + RGB Human Skin Detection (excluding authentic pale pith and red-rot lesions)
            cb = 128.0 - 0.168736 * r - 0.331264 * g + 0.5 * b
            cr = 128.0 + 0.5 * r - 0.418688 * g - 0.081312 * b
            is_skin_candidate = (
                not is_green_leaf
                and not is_pale_pith
                and not is_red_rot_or_rust
                and (74 <= cb <= 130)
                and (132 <= cr <= 178)
                and r >= 95
                and v >= 95
                and g >= 35
                and b >= 20
                and r > g
                and r > b + 10
                and (r - b) >= 14
            )

            # High-brightness peach/skin pixels (r >= 175) are human faces/hands, not agricultural soil
            is_soil = is_soil_earth and not (is_skin_candidate and r >= 175)

            # In soil mode, genuine agricultural earth pigments are not misclassified as skin
            is_skin = is_skin_candidate and not (is_soil_mode and is_soil)

            # 6. Yellow / Chlorotic Leaf Area (distinct from human skin & warm walls)
            is_yellow_leaf = (
                not is_green_leaf
                and not is_skin
                and not is_soil
                and (24 <= h <= 40)
                and s >= 60
                and v >= 50
                and g >= r * 0.85
                and g > b * 1.40
                and b < 120
                and r >= 60
            )

            # 7. Dark Necrotic Leaf / Stem Lesions
            is_necrotic = (
                not is_green_leaf
                and not is_skin
                and not is_yellow_leaf
                and b < 65
                and g < 90
                and r < 145
                and r > b * 1.15
                and (r + g + b) < 250
            )

            if is_green_leaf:
                green_count += 1
                tile_idx = (y // 8) * 16 + (x // 8)
                if 0 <= tile_idx < 256:
                    tile_greens[tile_idx] += 1
                if in_center:
                    center_green_count += 1
                    center_plant_or_tissue_count += 1
            elif is_pale_pith:
                stalk_tissue_count += 1
                if in_center:
                    center_plant_or_tissue_count += 1
                if is_soil:
                    soil_count += 1
            elif is_red_rot_or_rust:
                red_rot_count += 1
                necrotic_count += 1
                if in_center:
                    center_plant_or_tissue_count += 1
                if is_soil:
                    soil_count += 1
            elif is_soil:
                soil_count += 1
            elif is_skin:
                skin_count += 1
                if in_center:
                    center_skin_count += 1
            elif is_yellow_leaf:
                chlorosis_count += 1
                if in_center:
                    center_plant_or_tissue_count += 1
            elif is_necrotic:
                necrotic_count += 1
                if in_center:
                    center_plant_or_tissue_count += 1
            else:
                object_count += 1

        green_ratio = green_count / total
        chlorosis_ratio = chlorosis_count / total
        necrotic_ratio = necrotic_count / total
        stalk_ratio = stalk_tissue_count / total
        red_rot_ratio = red_rot_count / total
        skin_ratio = skin_count / total
        soil_ratio = soil_count / total
        edge_ratio = edge_count / total

        center_denom = max(center_total, 1)
        center_skin_ratio = center_skin_count / center_denom
        center_green_ratio = center_green_count / center_denom
        center_plant_ratio = center_plant_or_tissue_count / center_denom
        dark_bg_ratio = dark_screen_bg_count / total
        blue_ui_ratio = blue_ui_count / total
        dense_green_tiles = sum(1 for c in tile_greens if c >= 44)

        # ── DECISION RULES ────────────────────────────────────────────────
        # Rule 1: Soil Scan Mode (PRIORITIZED when scan_target == 'soil')
        if is_soil_mode:
            # Reject dark digital monitor bezels / black screen backgrounds with minimal earth tone
            if dark_bg_ratio >= 0.55 and edge_ratio < 0.02 and soil_ratio < 0.25:
                return {
                    "is_plant": False,
                    "is_soil": False,
                    "reason": "no_soil_surface",
                    "is_healthy": False,
                    "foliage_ratio": round(green_ratio, 3),
                    "soil_ratio": round(soil_ratio, 3),
                    "skin_ratio": round(skin_ratio, 3),
                    "lesion_ratio": 0.0,
                    "health_summary": "No clear agricultural soil surface detected"
                }
            # Genuine soil surface (even with fallen leaves, organic mulch, clods, or stones)
            if soil_ratio >= 0.12 or (soil_ratio + green_ratio >= 0.15 and soil_ratio >= 0.06):
                return {
                    "is_plant": True,
                    "is_soil": True,
                    "reason": "soil_detected",
                    "is_healthy": True,
                    "foliage_ratio": round(green_ratio, 3),
                    "soil_ratio": round(soil_ratio, 3),
                    "skin_ratio": round(skin_ratio, 3),
                    "lesion_ratio": 0.0,
                    "health_summary": "Agricultural soil surface detected"
                }

            # Human face in soil mode only if skin overwhelmingly dominates and no soil is visible
            if skin_ratio >= 0.20 and center_skin_ratio >= 0.25 and soil_ratio < 0.08:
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

        # Rule 2: Plant Leaf / Stem / Stalk / Hand-held Plant Part Detection (scan_target == 'leaf')
        # Guard against dark code editors / computer screens with scattered green syntax text or UI icons
        is_digital_green_screen = (
            (dark_bg_ratio >= 0.38 and green_ratio < 0.22 and dense_green_tiles <= 1)
            or (blue_ui_ratio >= 0.16 and green_ratio < 0.12 and dense_green_tiles <= 1)
        )

        # 2a. Authentic green or chlorotic foliage (including leaves held by hands or with person in background)
        has_foliage = (
            not is_digital_green_screen
            and (
                green_ratio >= 0.045
                or (green_ratio + chlorosis_ratio >= 0.065 and (green_ratio >= 0.015 or necrotic_ratio >= 0.025))
                or (center_green_ratio >= 0.05 and skin_ratio < 0.70)
            )
        )
        if has_foliage:
            total_leaf_pixels = green_count + chlorosis_count
            plant_area = max(total_leaf_pixels + necrotic_count, 1)
            lesion_ratio = round(((necrotic_count + (chlorosis_count * 0.45)) / plant_area) * 100, 1)
            is_healthy = lesion_ratio < 4.0
            reason_code = "plant_detected_with_hand" if skin_ratio >= 0.05 else "plant_detected"
            health_summary = (
                "Healthy leaf (no visible lesions)"
                if is_healthy
                else f"Symptoms detected ({lesion_ratio}% lesion area)"
            )
            return {
                "is_plant": True,
                "is_soil": False,
                "reason": reason_code,
                "is_healthy": is_healthy,
                "foliage_ratio": round(green_ratio + chlorosis_ratio, 3),
                "soil_ratio": round(soil_ratio, 3),
                "skin_ratio": round(skin_ratio, 3),
                "lesion_ratio": lesion_ratio,
                "health_summary": health_summary
            }

        # 2b. Hand-held non-green plant part (e.g. split sugarcane stalk, stem, cob, dried leaf blade)
        # Allows textured botanical tissue in the center frame even when fingers hold the edges
        has_handheld_or_nongreen_plant_part = (
            edge_ratio >= 0.05
            and center_skin_ratio < 0.45
            and skin_ratio < 0.58
            and (
                red_rot_ratio >= 0.03
                or (stalk_ratio >= 0.18 and necrotic_ratio >= 0.04 and edge_ratio >= 0.06 and center_plant_ratio >= 0.18)
            )
        )
        if has_handheld_or_nongreen_plant_part:
            lesion_ratio = round((necrotic_ratio / max(stalk_ratio + necrotic_ratio + green_ratio, 0.01)) * 100, 1)
            return {
                "is_plant": True,
                "is_soil": False,
                "reason": "plant_part_with_hand" if skin_ratio >= 0.05 else "plant_part_detected",
                "is_healthy": lesion_ratio < 4.0,
                "foliage_ratio": round(green_ratio + chlorosis_ratio, 3),
                "soil_ratio": round(soil_ratio, 3),
                "skin_ratio": round(skin_ratio, 3),
                "lesion_ratio": min(lesion_ratio, 100.0),
                "health_summary": "Non-green plant stem/stalk specimen detected for vision assessment"
            }

        # Rule 3: Pure Human Face / Person Rejection in Leaf Mode (only when no plant foliage/part is visible)
        if (skin_ratio >= 0.12 or center_skin_ratio >= 0.15) and green_ratio < 0.03:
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


def get_target_guidance_message(reason: str, lang_code: str = "en", scan_target: str = "leaf") -> str:
    """Returns a clear, localized message explaining how to frame the requested target."""
    if reason in ("unclear_target", "uncertain"):
        group = NO_PLANT_MESSAGES["unclear_target"]
    elif scan_target == "soil" or reason == "no_soil_surface":
        if reason == "face_or_person":
            group = NO_PLANT_MESSAGES["face_or_person"]
        else:
            group = NO_PLANT_MESSAGES["no_soil_surface"]
    else:
        group = NO_PLANT_MESSAGES.get(reason, NO_PLANT_MESSAGES["non_plant_object"])
    return group.get(lang_code) or group.get("en")


def get_no_plant_spoken_message(reason: str, lang_code: str = "en", scan_target: str = "leaf") -> str:
    """Returns an empathetic, accurate spoken message when no plant or soil is visible."""
    return get_target_guidance_message(reason=reason, lang_code=lang_code, scan_target=scan_target)
