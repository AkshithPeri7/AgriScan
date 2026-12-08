"""
AgriScan AI Video Call Multimodal Vision Service.
Dedicated service for live camera tele-diagnosis (leaf & soil scanning,
face/non-plant rejection, shared truth-first vision diagnosis, and 13-language spoken output).
"""

import base64
import logging
import threading
from typing import Dict, Any, List, Optional

from app.services.vision_diagnosis import analyze_vision
from app.services.crop_registry import resolve_crop_name
from app.ai_chat_and_video.chat_service import (
    classify_query_intent,
    build_expert_response,
)

logger = logging.getLogger("agriscan.video_call")

# Non-blocking concurrency lock to protect CPU from thrashing on video streams
_INFERENCE_LOCK = threading.Lock()

GENERIC_VIDEO_GREETINGS = {
    "te": "అగ్రిస్కాన్‌కు స్వాగతం. ఈ రోజు మీ వ్యవసాయ ప్రశ్నలలో నేను ఎలా సహాయపడగలను?",
    "kn": "ಅಗ್ರಿಸ್ಕ್ಯಾನ್‌ಗೆ ಸ್ವಾಗತ. ಇಂದು ನಿಮ್ಮ ಕೃಷಿ ಪ್ರಶ್ನೆಗಳಿಗೆ ನಾನು ಹೇಗೆ ಸಹಾಯ ಮಾಡಬಹುದು?",
    "hi": "एग्रीस्कैन में आपका स्वागत है। आज मैं आपके खेती से जुड़े सवालों में कैसे मदद कर सकता हूँ?",
    "ta": "அக்ரிஸ்கேனுக்கு வரவேற்கிறோம். இன்று உங்கள் விவசாய கேள்விகளுக்கு நான் எவ்வாறு உதவ முடியும்?",
    "ml": "അഗ്രിസ്കാനിലേക്ക് സ്വാഗതം. ഇന്ന് നിങ്ങളുടെ കൃഷി ചോദ്യങ്ങളിൽ എനിക്ക് എങ്ങനെ സഹായിക്കാനാകും?",
    "mr": "ॲग्रीस्कॅनमध्ये आपले स्वागत आहे. आज मी तुमच्या शेतीविषयक प्रश्नांमध्ये कशी मदत करू शकतो?",
    "gu": "એગ્રીસ્કેનમાં તમારું સ્વાગત છે. આજે હું તમારા ખેતીના પ્રશ્નોમાં કેવી રીતે મદદ કરી શકું?",
    "pa": "ਐਗਰੀਸਕੈਨ ਵਿੱਚ ਤੁਹਾਡਾ ਸਵਾਗਤ ਹੈ। ਅੱਜ ਮੈਂ ਤੁਹਾਡੇ ਖੇਤੀਬਾੜੀ ਸਵਾਲਾਂ ਵਿੱਚ ਕਿਵੇਂ ਮਦਦ ਕਰ ਸਕਦਾ ਹਾਂ?",
    "bn": "এগ্রিস্ক্যানে আপনাকে স্বাগতম। আজ আমি আপনার চাষাবাদ সংক্রান্ত প্রশ্নে কীভাবে সাহায্য করতে পারি?",
    "or": "ଏଗ୍ରିସ୍କାନକୁ ସ୍ୱାଗତ। ଆଜି ମୁଁ ଆପଣଙ୍କ ଚାଷ ସମ୍ବନ୍ଧୀୟ ପ୍ରଶ୍ନରେ କିପରି ସାହାଯ୍ୟ କରିପାରିବି?",
    "as": "এগ্ৰিস্কেনলৈ স্বাগতম। আজি মই আপোনাৰ খেতিৰ প্ৰশ্নবোৰত কেনেকৈ সহায় কৰিব পাৰোঁ?",
    "ur": "ایگری اسکین میں خوش آمدید۔ آج میں آپ کے کاشتکاری کے سوالات میں کس طرح مدد کر سکتا ہوں؟",
    "en": "Welcome to AgriScan. How can I help you with your farming questions today?"
}

PROCESSING_SPOKEN = {
    "te": "ప్రస్తుత వీడియో ఫ్రేమ్‌ను పరిశీలిస్తున్నాను, దయచేసి కెమెరాను స్థిరంగా ఉంచండి...",
    "kn": "ಪ್ರಸ್ತುತ ವೀಡಿಯೊ ಫ್ರೇಮ್ ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ, ದಯವಿಟ್ಟು ಕ್ಯಾಮೆರಾ ಸ್ಥಿರವಾಗಿಡಿ...",
    "hi": "वर्तमान वीडियो फ्रेम का विश्लेषण किया जा रहा है, कृपया कैमरा स्थिर रखें...",
    "ta": "தற்போதைய வீடியோ காட்சி பகுப்பாய்வு செய்யப்படுகிறது, கேமராவை அசையாமல் பிடிக்கவும்...",
    "ml": "നിലവിലെ വീഡിയോ ഫ്രെയിം പരിശോധിക്കുന്നു, ക്യാമറ അനക്കാതെ പിടിക്കുക...",
    "mr": "सध्याच्या व्हिडिओ फ्रेमचे विश्लेषण सुरू आहे, कृपया कॅमेरा स्थिर ठेवा...",
    "gu": "હાલની વિડિઓ ફ્રેમનું વિશ્લેષણ ચાલુ છે, કૃપા કરીને કૅમેરો સ્થિર રાખો...",
    "pa": "ਮੌਜੂਦਾ ਵੀਡੀਓ ਫਰੇਮ ਦੀ ਜਾਂਚ ਕੀਤੀ ਜਾ ਰਹੀ ਹੈ, ਕਿਰਪਾ ਕਰਕੇ ਕੈਮਰਾ ਸਥਿਰ ਰੱਖੋ...",
    "bn": "বর্তমান ভিডিও ফ্রেম বিশ্লেষণ করা হচ্ছে, অনুগ্রহ করে ক্যামেরা স্থির রাখুন...",
    "or": "ବର୍ତ୍ତମାନର ଭିଡିଓ ଫ୍ରେମ୍ ବିଶ୍ଳେଷଣ ଚାଲିଛି, ଦୟାକରି କ୍ୟାମେରା ସ୍ଥିର ରଖନ୍ତୁ...",
    "as": "বৰ্তমানৰ ভিডিঅ’ ফ্ৰেম বিশ্লেষণ কৰা হৈছে, অনুগ্ৰহ কৰি কেমেৰা স্থিৰ ৰাখক...",
    "ur": "موجودہ ویڈیو فریم کا تجزیہ جاری ہے، براہ کرم کیمرہ مستحکم رکھیں...",
    "en": "Analyzing current video frame, please hold the camera steady..."
}


def build_localized_disease_spoken_reply(lang_code: str, crop: str, condition: str, step: str, symptoms: str) -> str:
    """Builds a truthful, natural spoken sentence identifying crop and condition in farmer's language."""
    REPLIES = {
        "te": f"వీడియోలో మీ {crop} ఆకుపై {condition} లక్షణాలు కనిపిస్తున్నాయి. సిఫార్సు చేసిన తక్షణ రక్షణ చర్య: {step}.",
        "kn": f"ವೀಡಿಯೊದಲ್ಲಿ ನಿಮ್ಮ {crop} ಎಲೆಯ ಮೇಲೆ {condition} ರೋಗದ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿವೆ. ತಕ್ಷಣದ ಮುನ್ನೆಚ್ಚರಿಕೆ ಕ್ರಮ: {step}.",
        "hi": f"वीडियो में आपकी {crop} की पत्ती पर {condition} के लक्षण दिख रहे हैं। तुरंत अनुशंसित कदम: {step}।",
        "ta": f"வீடியோவில் உங்கள் {crop} இலையில் {condition} அறிகுறிகள் தெரிகின்றன. பரிந்துரைக்கப்பட்ட உடனடி நடவடிக்கை: {step}.",
        "ml": f"വീഡിയോയിൽ നിങ്ങളുടെ {crop} ഇലയിൽ {condition} ലക്ഷണങ്ങൾ കാണുന്നു. അടിയന്തര നടപടി: {step}.",
        "mr": f"व्हिडिओमध्ये आपल्या {crop} पानावर {condition} ची लक्षणे दिसत आहेत. तात्काळ उपाय: {step}.",
        "gu": f"વિડિઓમાં તમારા {crop} ના પાન પર {condition} ના લક્ષણો જણાય છે. તાત્કાલિક પગલું: {step}.",
        "pa": f"ਵੀਡੀਓ ਵਿੱਚ ਤੁਹਾਡੀ {crop} ਦੀ ਪੱਤੀ 'ਤੇ {condition} ਦੇ ਲੱਛਣ ਦਿਖ ਰਹੇ ਹਨ। ਤੁਰੰਤ ਕਦਮ: {step}।",
        "bn": f"ভিডিওতে আপনার {crop} পাতায় {condition} এর লক্ষণ দেখা যাচ্ছে। অবিলম্বে করণীয়: {step}।",
        "or": f"ଭିଡିଓରେ ଆପଣଙ୍କ {crop} ପତ୍ରରେ {condition} ର ଲକ୍ଷଣ ଦେଖାଯାଉଛି। ତୁରନ୍ତ ପଦକ୍ଷେପ: {step}।",
        "as": f"ভিডিঅ’ত আপোনাৰ {crop} পাতত {condition} ৰ লক্ষণ দেখা গৈছে। তাৎক্ষণিক পদক্ষেপ: {step}।",
        "ur": f"ویڈیو میں آپ کی {crop} کے پتے پر {condition} کی علامات نظر آ رہی ہیں۔ فوری اقدام: {step}।",
        "en": f"In the video feed for {crop}, visible symptoms suggest {condition}. Recommended immediate cultural step: {step}."
    }
    return REPLIES.get(lang_code, REPLIES["en"])


def build_localized_unavailable_spoken_reply(lang_code: str) -> str:
    """Honest spoken notification when AI vision is unconfigured or unavailable."""
    UNAVAILABLE = {
        "te": "AI వ్యాధి నిర్ధారణ సేవ ప్రస్తుతం అందుబాటులో లేదు. దయచేసి సమీప రైతు భరోసా కేంద్రం లేదా కేవీకే ని సంప్రదించండి.",
        "kn": "AI ರೋಗಪತ್ತೆ ಸೇವೆ ಲಭ್ಯವಿಲ್ಲ. ಕೃಷಿ ಸಲಹೆಗಾಗಿ ನಿಮ್ಮ ಹತ್ತಿರದ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ ಅಥವಾ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರವನ್ನು ಸಂಪರ್ಕಿಸಿ.",
        "hi": "एआई रोग निदान सेवा वर्तमान में उपलब्ध नहीं है। कृपया नजदीकी कृषि विज्ञान केंद्र या किसान केंद्र से संपर्क करें।",
        "ta": "AI நோய் கண்டறிதல் சேவை தற்போது கிடைக்கவில்லை. அருகிலுள்ள வேளாண் மையத்தை அணுகவும்.",
        "ml": "AI സേവനം താൽക്കാലികമായി ലഭ്യമല്ല. കൃഷിഭവനുമായി ബന്ധപ്പെടുക.",
        "mr": "एआय निदान सेवा सध्या अनुपलब्ध आहे. कृपया जवळच्या कृषी केंद्राशी संपर्क साधा.",
        "gu": "AI નિદાન સેવા હાલમાં ઉપલબ્ધ નથી. કૃપા કરીને નજીકના કૃષિ વિજ્ઞાન કેન્દ્રનો સંપર્ક કરો.",
        "pa": "AI ਸੇਵਾ ਫਿਲਹਾਲ ਉਪਲਬਧ ਨਹੀਂ ਹੈ। ਕਿਰਪਾ ਕਰਕੇ ਨੇੜਲੇ ਖੇਤੀਬಾੜੀ ਕੇਂਦਰ ਨਾਲ ਸੰਪਰਕ ਕਰੋ।",
        "bn": "এআই রোগ নির্ণয় সেবা বর্তমানে অনুপলব্ধ। নিকটস্থ কৃষি বিজ্ঞান কেন্দ্রের সাথে যোগাযোগ করুন।",
        "or": "AI ଚିହ୍ନଟ ସେବା ବର୍ତ୍ତମାନ ଉପଲବ୍ଧ ନାହିଁ। ନିକଟସ୍ଥ କୃଷି କେନ୍ଦ୍ର ସହ ଯୋଗାଯୋଗ କରନ୍ତୁ।",
        "as": "AI ৰোগ নিৰ্ণয় সেৱা বৰ্তমানে উপলব্ধ নহয়। ওচৰৰ কৃষি বিজ্ঞান কেন্দ্ৰৰ সৈতে যোগাযোগ কৰক।",
        "ur": "AI تشخیص سروس اس وقت دستیاب نہیں ہے۔ قریبی زرعی مرکز سے رابطہ کریں۔",
        "en": "AI vision diagnosis service is currently unconfigured or offline. No automated diagnosis was generated. Please verify your AI provider configuration (GEMINI_API_KEY or VISION_PROVIDER=local) in backend/.env or consult your local agricultural extension center."
    }
    return UNAVAILABLE.get(lang_code, UNAVAILABLE["en"])


def analyze_video_frame_multimodal(
    frame_base64: str,
    query: Optional[str] = None,
    crop: str = "Tomato",
    lang_code: str = "en",
    history: Optional[List[Dict[str, str]]] = None,
    scan_target: str = "leaf"
) -> Dict[str, Any]:
    """
    Multimodal video frame analysis powered by the shared vision diagnosis API.
    Processes live camera snapshot bytes + farmer voice query,
    detects real crop species, verifies genuine foliage/soil, and returns calibrated spoken advisory.
    """
    user_query = (query or "What do you see on this plant leaf? Is it diseased?").strip()
    q_lower = user_query.lower()
    intent = classify_query_intent(q_lower)

    # Conversational greeting: return immediately without triggering vision disease inference
    if intent == "conversational":
        return {
            "spoken_response": GENERIC_VIDEO_GREETINGS.get(lang_code, GENERIC_VIDEO_GREETINGS["en"]),
            "detected_pathogen": "Ready for Consultation",
            "severity": "Ready",
            "visual_severity_score": None,
            "visual_severity_grade": None,
            "visual_severity_label": "Ready for Consultation",
            "confidence": None,
            "bounding_box": None,
            "provider": "AgriScan Live Consultation",
            "language": lang_code,
            "lesion_percentage": 0.0,
            "status": "ready",
            "scan_target": scan_target or "leaf",
            "shared_diagnosis": None
        }

    # Determine effective scan target (leaf vs soil)
    effective_target = (scan_target or "leaf").lower().strip()
    if effective_target != "soil" and intent == "soil" and any(
        w in q_lower for w in ["analyze", "inspect", "soil sample", "ground condition"]
    ):
        effective_target = "soil"

    # 1. Clean and decode base64 frame bytes
    frame_bytes = None
    try:
        img_data = (frame_base64 or "").strip()
        if "," in img_data:
            img_data = img_data.split(",", 1)[1]
        frame_bytes = base64.b64decode(img_data)
        if len(frame_bytes) == 0:
            raise ValueError("Decoded frame bytes are empty")
    except Exception as e:
        logger.warning(f"Could not decode camera frame: {e}")
        no_frame_msg = {
            "kn": "ಕ್ಯಾಮರಾ ಫ್ರೇಮ್ ಸ್ವೀಕರಿಸಲಾಗಿಲ್ಲ. ದಯವಿಟ್ಟು ಕ್ಯಾಮರಾವನ್ನು ನೇರವಾಗಿ ಬೆಳೆಯ ಎಲೆ ಅಥವಾ ಮಣ್ಣಿನ ಮುಂದೆ ಹಿಡಿಯಿರಿ.",
            "hi": "कैमरा फ्रेम नहीं मिला। कृपया कैमरे को सीधे पौधे की पत्ती या खेत की मिट्टी के सामने रखें।",
            "te": "కెమెరా ఫ్రేమ్ అందలేదు. దయచేసి కెమెరాను నేరుగా పంట ఆకు లేదా నేల ఎదురుగా ఉంచండి.",
            "en": "Camera frame not received. Please point the camera directly at the crop leaf or soil."
        }.get(lang_code, "Camera frame not received. Please point the camera directly at the crop leaf or soil.")
        return {
            "spoken_response": no_frame_msg,
            "detected_pathogen": "No Frame Received",
            "severity": "None",
            "confidence": None,
            "bounding_box": None,
            "provider": "AgriScan Camera Service",
            "language": lang_code,
            "lesion_percentage": 0.0,
            "status": "no_target",
            "scan_target": effective_target
        }

    # Concurrency guard: on local CPU inference, do not stack concurrent frames
    if not _INFERENCE_LOCK.acquire(blocking=False):
        return {
            "spoken_response": PROCESSING_SPOKEN.get(lang_code, PROCESSING_SPOKEN["en"]),
            "detected_pathogen": "Analyzing Frame...",
            "severity": "Processing",
            "visual_severity_score": None,
            "visual_severity_grade": None,
            "visual_severity_label": None,
            "confidence": None,
            "bounding_box": None,
            "provider": "AgriScan Real-time Vision",
            "language": lang_code,
            "lesion_percentage": 0.0,
            "status": "processing",
            "scan_target": effective_target,
            "shared_diagnosis": None
        }

    try:
        # 2. Run shared vision diagnosis pipeline
        try:
            vision_result = analyze_vision(
                image_bytes=frame_bytes,
                crop_hint=crop,
                scan_target=effective_target,
                lang=lang_code,
                fast_video=True,
            )
        except ValueError as ve:
            return {
                "spoken_response": f"Image validation error: {str(ve)}",
                "detected_pathogen": "Invalid Image",
                "severity": "None",
                "confidence": None,
                "bounding_box": None,
                "provider": "AgriScan Pre-screening",
                "language": lang_code,
                "lesion_percentage": 0.0,
                "status": "no_target",
                "scan_target": effective_target
            }

        # 3. Handle NO TARGET (face, room, wall, desk, monitor, non-plant/non-soil object)
        if vision_result.status == "no_target":
            spoken_msg = (
                vision_result.warning
                or (vision_result.image_observations[0] if vision_result.image_observations else None)
                or (
                    "No soil detected. Please point your camera at a clear soil surface."
                    if effective_target == "soil"
                    else "No plant detected. Please point your camera at a crop leaf or upload a clear plant photograph."
                )
            )
            return {
                "spoken_response": spoken_msg,
                "detected_pathogen": "No Plant or Soil Detected",
                "detected_crop": None,
                "severity": "Not assessable",
                "visual_severity_score": None,
                "visual_severity_grade": "Not assessable",
                "visual_severity_label": "No plant or soil visible",
                "confidence": None,
                "bounding_box": None,
                "provider": vision_result.provider,
                "language": lang_code,
                "lesion_percentage": 0.0,
                "status": "no_target",
                "scan_target": effective_target,
                "shared_diagnosis": vision_result
            }

        # 4. Handle UNAVAILABLE (missing GEMINI_API_KEY, offline backend)
        if vision_result.status == "unavailable":
            spoken_msg = build_localized_unavailable_spoken_reply(lang_code)
            return {
                "spoken_response": spoken_msg,
                "detected_pathogen": "AI Diagnosis Not Configured",
                "severity": "Not assessed",
                "visual_severity_score": None,
                "visual_severity_grade": "Not assessable",
                "visual_severity_label": "AI Diagnosis Not Configured",
                "confidence": None,
                "bounding_box": None,
                "provider": vision_result.provider,
                "language": lang_code,
                "lesion_percentage": 0.0,
                "status": "unavailable",
                "scan_target": effective_target,
                "shared_diagnosis": vision_result
            }

        # 5. Handle SOIL SCAN
        if effective_target == "soil" or vision_result.scan_target == "soil":
            soil_obs = vision_result.image_observations[0] if vision_result.image_observations else "Visual surface inspection."
            top_crops_str = ""
            if vision_result.soil and vision_result.soil.recommendations and vision_result.soil.recommendations.best_matches:
                crops_list = [b.localized_name for b in vision_result.soil.recommendations.best_matches[:3]]
                top_crops_str = ", ".join(crops_list)

            SOIL_SPOKEN = {
                "te": f"వీడియోలో మీ నేల ఉపరితలాన్ని పరిశీలిస్తున్నాను: {soil_obs}. ఈ సీజన్‌కు సిఫార్సు చేయబడిన పంటలు: {top_crops_str or 'శనగలు, గోధుమలు, వేరుశనగ'}. ఖచ్చితమైన పోషకాల కోసం ల్యాబ్ మట్టి పరీక్ష చేయించండి.",
                "kn": f"ವೀಡಿಯೊದಲ್ಲಿ ನಿಮ್ಮ ಹೊಲದ ಮಣ್ಣನ್ನು ಗಮನಿಸುತ್ತಿದ್ದೇನೆ: {soil_obs}. ಈ ಋತುವಿಗೆ ಸೂಕ್ತವಾದ ಬೆಳೆಗಳು: {top_crops_str or 'ಕಡಲೆ, ಗೋಧಿ, ಕಡಲೆಕಾಯಿ'}. ನಿಖರವಾದ ಪೋಷಕಾಂಶಗಳಿಗಾಗಿ ಪ್ರಯೋಗಾಲಯದ ಮಣ್ಣು ಪರೀಕ್ಷೆ ಅಗತ್ಯ.",
                "hi": f"वीडियो में आपकी मिट्टी की सतह का निरीक्षण कर रहा हूँ: {soil_obs}। इस मौसम के लिए उपयुक्त फसलें: {top_crops_str or 'चना, गेहूं, मूंगफली'}। सटीक एन-पी-के के लिए प्रयोगशाला परीक्षण आवश्यक है।",
                "ta": f"வீடியோவில் உங்கள் மண் மேற்பரப்பை ஆய்வு செய்கிறேன்: {soil_obs}. துல்லியமான ஊட்டச்சத்துக்களுக்கு ஆய்வக மண் பரிசோதனை அவசியம்.",
                "ml": f"വീഡിയോയിൽ നിങ്ങളുടെ മണ്ണിന്റെ ഉപരിതലം പരിശോധിക്കുന്നു: {soil_obs}. കൃത്യമായ പോഷകങ്ങൾക്കായി ലാബ് മണ്ണ് പരിശോധന ആവശ്യമാണ്.",
                "mr": f"व्हिडिओमध्ये आपल्या शेतातील मातीची तपासणी करत आहे: {soil_obs}. अचूक खतांच्या प्रमाणासाठी प्रयोगशाळेत माती परीक्षण आवश्यक आहे.",
                "gu": f"વિડિઓમાં તમારા ખેતરની માટીનું નિરીક્ષણ કરી રહ્યો છું: {soil_obs}. ચોક્કસ પોષક તત્વો માટે લેબોરેટરી સોઇલ ટેસ્ટ જરૂરી છે.",
                "pa": f"ਵੀਡੀਓ ਵਿੱਚ ਤੁਹਾਡੀ ਮਿੱਟੀ ਦੀ ਸਤ੍ਹਾ ਦੀ ਜਾਂਚ ਕਰ ਰਿਹਾ ਹਾਂ: {soil_obs}। ਸਹੀ ਪੋਸ਼ਕ ਤੱਤਾਂ ਲਈ ਲੈਬਾਰਟਰੀ ਮਿੱਟੀ ਟੈਸਟ ਜ਼ਰੂਰੀ ਹੈ।",
                "bn": f"ভিডিওতে আপনার মাটির উপরিভাগ পরীক্ষা করছি: {soil_obs}। সঠিক পুষ্টি উপাদানের জন্য ল্যাবরেটরি মাটি পরীক্ষা প্রয়োজন।",
                "or": f"ଭିଡିଓରେ ଆପଣଙ୍କ ମାଟିର ପରୀକ୍ଷଣ କରୁଛି: {soil_obs}। ସଠିକ୍ ପୋଷକ ତତ୍ତ୍ୱ ପାଇଁ ଲାବୋରେଟୋରୀ ମାଟି ପରୀକ୍ଷା ଆବଶ୍ୟକ।",
                "as": f"ভিডিঅ’ত আপোনাৰ মাটিৰ উপৰিভাগ পৰীক্ষা কৰিছোঁ: {soil_obs}। সঠিক পুষ্টিৰ বাবে গৱেষণাগাৰৰ মাটি পৰীক্ষা প্ৰয়োজন।",
                "ur": f"ویڈیو میں آپ کی مٹی کی سطح کا معائنہ کر رہا ہوں: {soil_obs}۔ درست غذائی اجزاء کے لیے لیبارٹری مٹی کا ٹیسٹ ضروری ہے۔",
                "en": f"Inspecting visible soil surface: {soil_obs}. Suitable crops for this season: {top_crops_str or 'Chickpea, Wheat, Groundnut'}. For exact nutrients, conduct a laboratory soil test."
            }
            soil_reply = SOIL_SPOKEN.get(lang_code, SOIL_SPOKEN["en"])
            return {
                "spoken_response": soil_reply,
                "detected_pathogen": "Soil Surface Inspection",
                "severity": "Visual Soil Check",
                "visual_severity_score": None,
                "visual_severity_grade": "Not assessable",
                "visual_severity_label": "Visual Soil Check",
                "confidence": None,
                "bounding_box": None,
                "provider": vision_result.provider,
                "language": lang_code,
                "lesion_percentage": 0.0,
                "status": "success",
                "scan_target": "soil",
                "shared_diagnosis": vision_result
            }

        # 5b. Handle UNCLEAR / INSUFFICIENT TARGET before crop ID or healthy/disease fallbacks
        if (
            vision_result.status == "uncertain"
            and effective_target != "soil"
            and (vision_result.visual_severity_score is None or vision_result.visual_severity_grade == "Not assessable")
        ):
            from app.services.leaf_detector import get_target_guidance_message
            unclear_msg = vision_result.warning or get_target_guidance_message("unclear_target", lang_code, scan_target=effective_target)
            return {
                "spoken_response": unclear_msg,
                "detected_pathogen": "Target Unclear",
                "detected_crop": None,
                "selected_crop": crop,
                "severity": "Not assessable",
                "visual_severity_score": None,
                "visual_severity_grade": "Not assessable",
                "visual_severity_label": "Target Unclear",
                "confidence": None,
                "bounding_box": None,
                "treatment_steps": [],
                "provider": vision_result.provider,
                "language": lang_code,
                "lesion_percentage": 0.0,
                "status": "uncertain",
                "scan_target": effective_target,
                "shared_diagnosis": vision_result,
            }

        # 6. Extract detected crop species (independent of dropdown hint)
        raw_detected = vision_result.crop_identification.name or crop
        detected_crop = resolve_crop_name(raw_detected) or raw_detected

        # 6b. Handle explicit plant identification intent
        if intent == "plant_id":
            from app.services.treatment_localizer import CROP_NAMES_TRANSLATION, IDENTIFIED_CROP_PREFIX
            loc_crop = CROP_NAMES_TRANSLATION.get(detected_crop, {}).get(lang_code, detected_crop)
            prefix = IDENTIFIED_CROP_PREFIX.get(lang_code, "Identified Crop:")
            pathogen_lbl = f"{prefix} {loc_crop}"
            IDENTIFY_SPOKEN = {
                "te": f"ఆకు లక్షణాల ప్రకారం ఇది {loc_crop} పంటగా కనిపిస్తోంది. ఆరోగ్య పరిస్థితి లేదా తెగుళ్ల వివరాలు తెలుసుకోవాలనుకుంటున్నారా?",
                "kn": f"ಎಲೆಯ ಆಕಾರ ಮತ್ತು ಲಕ್ಷಣಗಳ ಪ್ರಕಾರ ಇದು {loc_crop} ಬೆಳೆಯಂತೆ ಕಂಡುಬರುತ್ತದೆ. ಎಲೆಗಳ ಆರೋಗ್ಯ ಅಥವಾ ರೋಗ ಲಕ್ಷಣ ಪರೀಕ್ಷಿಸಬೇಕೇ?",
                "hi": f"पत्ती की बनावट और आकार के अनुसार यह {loc_crop} की फसल प्रतीत होती है। क्या आप इसके स्वास्थ्य या रोग की जांच करना चाहते हैं?",
                "ta": f"இலை அமைப்பின் படி இது {loc_crop} பயிர் எனத் தெரிகிறது. இதன் ஆரோக்கியம் அல்லது நோய் அறிகுறிகளை ஆய்வு செய்ய வேண்டுமா?",
                "ml": f"ഇലയുടെ ഘടനയനുസരിച്ച് ഇത് {loc_crop} വിളയായി കാണപ്പെടുന്നു. രോഗലക്ഷണങ്ങൾ പരിശോധിക്കണമോ?",
                "mr": f"पानाच्या रचनेनुसार हे {loc_crop} पीक दिसत आहे. रोगाची तपासणी करायची आहे का?",
                "gu": f"પાનના આકાર મુજબ આ {loc_crop} પાક જણાય છે. શું તમે રોગના લક્ષણ તપાસવા માંગો છો?",
                "pa": f"ਪੱਤੇ ਦੀ ਬਣਤਰ ਮੁਤਾਬਕ ਇਹ {loc_crop} ਫ਼ਸਲ ਲੱਗਦੀ ਹੈ। ਕੀ ਤੁਸੀਂ ਬਿਮਾਰੀ ਦੇ ਲੱਛਣ ਜਾਂਚਣਾ ਚਾਹੁੰਦੇ ਹੋ?",
                "bn": f"পাতার গঠন অনুযায়ী এটি {loc_crop} ফসল বলে মনে হচ্ছে। আপনি কি রোগ লক্ষণ পরীক্ষা করতে চান?",
                "or": f"ପତ୍ରର ଗଠନ ଅନୁଯାୟୀ ଏହା {loc_crop} ଫସଲ ପରି ଜଣାପଡୁଛି। ଆପଣ ରୋଗ ଲକ୍ଷଣ ପରୀକ୍ଷା କରିବାକୁ ଚାହାଁନ୍ତି କି?",
                "as": f"পাতৰ গঠন অনুসৰি এইটো {loc_crop} খেতি যেন লাগিছে। ৰোগৰ লক্ষণ পৰীক্ষা কৰিব বিচাৰে নেকি?",
                "ur": f"پتے کی ساخت کے مطابق یہ {loc_crop} کی فصل معلوم ہوتی ہے۔ کیا آپ بیماری کی علامات جانچنا چاہتے ہیں؟",
                "en": f"Based on foliar morphology, this plant appears to be {detected_crop}. Would you like me to check for disease symptoms or soil condition?"
            }
            return {
                "spoken_response": IDENTIFY_SPOKEN.get(lang_code, IDENTIFY_SPOKEN["en"]),
                "detected_pathogen": pathogen_lbl,
                "detected_crop": loc_crop,
                "selected_crop": crop,
                "severity": "Identified",
                "visual_severity_score": vision_result.visual_severity_score,
                "visual_severity_grade": vision_result.visual_severity_grade,
                "visual_severity_label": pathogen_lbl,
                "confidence": None,
                "bounding_box": None,
                "treatment_steps": [],
                "provider": vision_result.provider,
                "language": lang_code,
                "lesion_percentage": 0.0,
                "status": "success",
                "scan_target": "leaf",
                "shared_diagnosis": vision_result
            }

        # 7. Handle explicit agronomic question intent (e.g. dosage, organic, fertilizer, dealers)
        is_agronomic_query = intent in [
            "chemical_dosage", "dosage", "organic", "prevention", "prevent",
            "pest", "fertilizer", "symptom_yellow", "symptom_curl", "dealers"
        ]
        if is_agronomic_query:
            expert_res = build_expert_response(detected_crop, intent, lang_code)
            raw_text = expert_res.get("reply", "")
            clean_text = raw_text.replace("**", "").replace("•", "").replace("✅", "").replace("🔍", "").replace("🌸", "").replace("🛡️", "").replace("🧪", "").replace("🌿", "").replace("🍂", "").replace("🐛", "").replace("🌾", "").strip()
            first_sentence = clean_text.split("\n\n")[0] if "\n\n" in clean_text else clean_text
            if len(first_sentence) > 220:
                first_sentence = first_sentence[:220].rsplit(" ", 1)[0] + "..."
            spoken_resp = first_sentence

            return {
                "spoken_response": spoken_resp,
                "detected_pathogen": f"{detected_crop}: {vision_result.diagnosis.label}",
                "severity": vision_result.diagnosis.severity,
                "visual_severity_score": vision_result.visual_severity_score,
                "visual_severity_grade": vision_result.visual_severity_grade,
                "visual_severity_label": vision_result.visual_severity_label,
                "confidence": None,
                "bounding_box": None,
                "provider": vision_result.provider,
                "language": lang_code,
                "lesion_percentage": 0.0,
                "status": vision_result.status,
                "scan_target": "leaf",
                "shared_diagnosis": vision_result
            }

        # 8. Handle HEALTHY LEAF VERIFICATION
        is_healthy = vision_result.diagnosis.category == "healthy" or "healthy" in vision_result.diagnosis.label.lower()
        if is_healthy:
            HEALTHY_SPOKEN = {
                "te": f"నేను వీడియోలో మీ {detected_crop} ఆకులను స్పష్టంగా చూస్తున్నాను. పంట ఆకులు ఎంతో ఆరోగ్యంగా, పచ్చగా ఉన్నాయి! ఎలాంటి తెగులు లేదా వ్యాధి మచ్చలు లేవు.",
                "kn": f"ನಾನು ವೀಡಿಯೊದಲ್ಲಿ ನಿಮ್ಮ {detected_crop} ಎಲೆಯನ್ನು ನೋಡುತ್ತಿದ್ದೇನೆ. ಎಲೆಯು ಸಂಪೂರ್ಣವಾಗಿ ಆರೋಗ್ಯಕರ ಮತ್ತು ಹಸಿರಾಗಿದೆ! ಯಾವುದೇ ರೋಗದ ಲಕ್ಷಣಗಳಿಲ್ಲ.",
                "hi": f"मैं वीडियो में आपकी {detected_crop} की पत्ती देख रहा हूँ। फसल पूरी तरह से स्वस्थ, हरी-भरी और रोगमुक्त है! कोई रोग नहीं दिखा।",
                "ta": f"வீடியோவில் உங்கள் {detected_crop} இலையைப் பார்க்கிறேன். இலைகள் மிகவும் ஆரோக்கியமாகவும் பசுமையாகவும் உள்ளன! நோய் அறிகுறிகள் இல்லை.",
                "ml": f"വീഡിയോയിൽ നിങ്ങളുടെ {detected_crop} ഇലകൾ കാണുന്നു. ഇലകൾ പൂർണ്ണമായും ആരോഗ്യകരവും രോഗവിമുക്തവുമാണ്!",
                "mr": f"मी व्हिडिओमध्ये आपल्या {detected_crop} पिकाचे पान पाहत आहे. पाने पूर्णपणे निरोगी आणि रोगमुक्त आहेत!",
                "gu": f"હું વિડિઓમાં તમારા {detected_crop} ના પાંદડા જોઈ રહ્યો છું. પાંદડા સંપૂર્ણ સ્વસ્થ અને રોગમુક્ત છે!",
                "pa": f"ਮੈਂ ਵੀਡੀਓ ਵਿੱਚ ਤੁਹਾਡੀ {detected_crop} ਫ਼ਸਲ ਦੇ ਪੱਤੇ ਦੇਖ ਰਿਹਾ ਹਾਂ। ਪੱਤੇ ਬਿਲਕੁਲ ਤੰਦਰੁਸਤ ਅਤੇ ਰੋਗਮੁਕਤ ਹਨ!",
                "bn": f"আমি ভিডিওতে আপনার {detected_crop} পাতা দেখছি। পাতাগুলি সম্পূর্ণ সুস্থ এবং রোগমুক্ত!",
                "or": f"ମୁଁ ଭିଡିଓରେ ଆପଣଙ୍କ {detected_crop} ପତ୍ର ଦେଖୁଛି। ପତ୍ର ସମ୍ପୂର୍ଣ୍ଣ ସୁସ୍ଥ ଅଛି!",
                "as": f"মই ভিডিঅ’ত আপোনাৰ {detected_crop} পাত দেখিছোঁ। পাতবোৰ সম্পূৰ্ণ সুস্থ!",
                "ur": f"میں ویڈیو میں آپ کی {detected_crop} کے پتے دیکھ رہا ہوں۔ پتے بالکل تندرست ہیں!",
                "en": f"I can see your {detected_crop} foliage clearly in the live video. The leaves appear visually healthy and vibrant with no pathogen lesions detected."
            }
            return {
                "spoken_response": HEALTHY_SPOKEN.get(lang_code, HEALTHY_SPOKEN["en"]),
                "detected_pathogen": "Healthy Foliage",
                "detected_crop": detected_crop,
                "selected_crop": crop,
                "severity": "Healthy",
                "visual_severity_score": vision_result.visual_severity_score,
                "visual_severity_grade": vision_result.visual_severity_grade,
                "visual_severity_label": vision_result.visual_severity_label,
                "confidence": None,
                "bounding_box": None,
                "treatment_steps": [s.model_dump() for s in vision_result.care.steps] if vision_result.care.steps else [],
                "provider": vision_result.provider,
                "language": lang_code,
                "lesion_percentage": 0.0,
                "status": "success",
                "scan_target": "leaf",
                "shared_diagnosis": vision_result
            }

        # 9. Handle ABNORMAL / DISEASED LEAF
        condition_label = vision_result.diagnosis.label or "Foliar Condition"
        if not condition_label.lower().startswith("suspected"):
            pathogen_display = f"Suspected {condition_label}"
        else:
            pathogen_display = condition_label

        step = vision_result.care.immediate_steps[0] if vision_result.care.immediate_steps else "Monitor plant and avoid overhead watering."
        symptoms = vision_result.image_observations[0] if vision_result.image_observations else "Visible foliar lesions"
        spoken_reply = build_localized_disease_spoken_reply(lang_code, detected_crop, condition_label, step, symptoms)
        steps_dicts = [s.model_dump() for s in vision_result.care.steps] if vision_result.care.steps else []

        return {
            "spoken_response": spoken_reply,
            "detected_pathogen": pathogen_display,
            "detected_crop": detected_crop,
            "selected_crop": crop,
            "severity": vision_result.diagnosis.severity,
            "visual_severity_score": vision_result.visual_severity_score,
            "visual_severity_grade": vision_result.visual_severity_grade,
            "visual_severity_label": vision_result.visual_severity_label,
            "severity_evidence": vision_result.diagnosis.severity_evidence,
            "is_provisional": vision_result.is_provisional,
            "confidence": None,  # Strictly None across all live calls
            "bounding_box": None,
            "cure_recommendation": step,
            "treatment_steps": steps_dicts,
            "provider": vision_result.provider,
            "language": lang_code,
            "lesion_percentage": 0.0,
            "status": vision_result.status,
            "scan_target": "leaf",
            "shared_diagnosis": vision_result
        }
    finally:
        _INFERENCE_LOCK.release()
