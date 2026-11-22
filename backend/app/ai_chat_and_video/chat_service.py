import os
import re
import json
import base64
import urllib.request
import logging
from typing import Dict, Any, List, Optional
from app.config import settings
from app.services.knowledge_service import get_disease_knowledge_base
from app.database import SessionLocal
from app.ai_chat_and_video.general_llm_engine import (
    try_solve_math,
    synthesize_general_llm_answer,
    fetch_wikipedia_knowledge,
)

logger = logging.getLogger("agriscan.llm")

# Try initializing Google Generative AI if key is set
genai_client = None
active_gemini_key = settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY")
if active_gemini_key:
    try:
        import google.generativeai as genai
        genai.configure(api_key=active_gemini_key)
        genai_client = genai
        logger.info(f"Google Gemini client configured with model: {settings.LLM_MODEL}")
    except Exception as e:
        logger.warning(f"Could not initialize Google Gemini client: {e}")

LANGUAGE_NAMES = {
    "en": "English",
    "kn": "Kannada (ಕನ್ನಡ)",
    "hi": "Hindi (हिन्दी)",
    "ta": "Tamil (தமிழ்)",
    "te": "Telugu (తెలుగు)",
    "ml": "Malayalam (മലയാളം)",
    "mr": "Marathi (मराठी)",
    "gu": "Gujarati (ગુજરાતી)",
    "pa": "Punjabi (ਪੰਜਾਬੀ)",
    "bn": "Bengali (বাংলা)",
    "or": "Odia (ଓଡ଼ିଆ)",
    "as": "Assamese (অসমীয়া)",
    "ur": "Urdu (اردو)"
}

# =====================================================================
# DEEP AGRONOMIC KNOWLEDGE BASE PER CROP
# =====================================================================
CROP_AGRO_DATA = {
    "Tomato": {
        "disease": "Tomato Early Blight & Leaf Curl",
        "pathogen": "Alternaria solani / Geminivirus",
        "pests": "Fruit borer, Whiteflies, Aphids, Leaf miners",
        "organic_spray": "Neem Oil 1500 ppm @ 5 ml/L + 1 ml liquid soap",
        "chemical_spray": "Mancozeb 75% WP @ 2.5 g/L (for blight) OR Imidacloprid 17.8% SL @ 0.5 ml/L (for whiteflies/curl)",
        "fertilizer": "NPK 19:19:19 @ 5 g/L foliar spray; Calcium nitrate @ 2 g/L to prevent blossom end rot",
        "water_tip": "Avoid overhead sprinkler irrigation on tomato foliage. Use drip lines at root zone.",
    },
    "Potato": {
        "disease": "Potato Late Blight",
        "pathogen": "Phytophthora infestans",
        "pests": "Aphids (virus vectors), Potato tuber moth, Cutworms",
        "organic_spray": "Bordeaux Mixture 1% (100g copper sulphate + 100g lime in 10L water) OR Trichoderma viride 10 g/L",
        "chemical_spray": "Metalaxyl 8% + Mancozeb 64% WP (Ridomil MZ) @ 2.5 g/L of water",
        "fertilizer": "Well-rotted FYM 10 tons/acre + NPK 12:32:16 @ 50 kg/acre as basal dose. Earthing up at 30 days.",
        "water_tip": "Do not let water stagnate in ridges. Excessive moisture accelerates late blight spread.",
    },
    "Maize": {
        "disease": "Turcicum Leaf Blight & Downy Mildew",
        "pathogen": "Exserohilum turcicum",
        "pests": "Fall Armyworm (FAW - Spodoptera frugiperda), Stem borer",
        "organic_spray": "Panchagavya 3% (30 ml/L) OR Bacillus thuringiensis (Bt) @ 2 g/L for armyworm",
        "chemical_spray": "Chlorantraniliprole 18.5% SC @ 0.4 ml/L OR Emamectin Benzoate 5% SG @ 0.4 g/L in leaf whorls",
        "fertilizer": "Urea top dressing in 2 splits: knee-high stage and tasseling stage (30 kg/acre each)",
        "water_tip": "Critical watering stages: silking and grain filling. Maintain good soil drainage.",
    },
    "Rice": {
        "disease": "Rice Blast & Sheath Blight",
        "pathogen": "Magnaporthe oryzae / Rhizoctonia solani",
        "pests": "Brown Planthopper (BPH), Yellow Stem Borer, Leaf folder",
        "organic_spray": "Pseudomonas fluorescens 1% WP @ 10 g/L foliar spray + 5% Neem Seed Kernel Extract (NSKE)",
        "chemical_spray": "Tricyclazole 75% WP @ 0.6 g/L (for blast) OR Hexaconazole 5% EC @ 2 ml/L (for sheath blight)",
        "fertilizer": "Basal DAP 40 kg + MOP 20 kg/acre. Zinc sulphate 10 kg/acre basal to prevent Khaira disease.",
        "water_tip": "Alternate wetting and drying (AWD) irrigation reduces BPH attack and saves 25% water.",
    },
    "Cotton": {
        "disease": "Bacterial Blight & Leaf Curl Virus",
        "pathogen": "Xanthomonas citri pv. malvacearum / Begomovirus",
        "pests": "Pink Bollworm, Whiteflies, Jassids, Thrips",
        "organic_spray": "Dashaparni Ark 5% OR Neem Oil (1500 ppm) @ 5 ml/L + Yellow sticky traps (15/acre)",
        "chemical_spray": "Copper Oxychloride 50% WP @ 3 g/L + Streptocycline 1 g/10L (for bacterial blight) OR Flonicamid 50% WG @ 0.4 g/L (for sucking pests)",
        "fertilizer": "DAP 50 kg + Potash 25 kg/acre basal. Foliar spray of 1% Magnesium Sulphate at flowering to prevent leaf reddening.",
        "water_tip": "Avoid waterlogging during square and boll formation. Ensure drainage in black cotton soil.",
    },
    "Chilli": {
        "disease": "Chilli Leaf Curl & Anthracnose (Die-back / Fruit Rot)",
        "pathogen": "Colletotrichum capsici / Geminivirus (vector: thrips/mites)",
        "pests": "Chilli Thrips, Yellow Mites, Fruit borer, Aphids",
        "organic_spray": "Sour buttermilk spray (50 ml/L) + Neem Oil (5 ml/L). Blue and yellow sticky traps (20/acre)",
        "chemical_spray": "Azoxystrobin 23% SC @ 1 ml/L (for anthracnose) OR Diafenthiuron 50% WP @ 1.2 g/L (for thrips & mites)",
        "fertilizer": "Foliar 19:19:19 @ 5 g/L + Micronutrient mixture @ 2 g/L at 40 and 60 days after transplanting.",
        "water_tip": "Drip irrigation is ideal. Avoid flooding which causes sudden wilt and damping-off.",
    },
    "Wheat": {
        "disease": "Yellow / Stripe Rust & Karnal Bunt",
        "pathogen": "Puccinia striiformis",
        "pests": "Termites, Aphids, Armyworm",
        "organic_spray": "Trichoderma viride @ 10 g/L foliar spray + wood ash dusting early morning with dew",
        "chemical_spray": "Propiconazole 25% EC (Tilt) @ 1 ml/L of water at first sign of yellow rust pustules",
        "fertilizer": "Urea 50 kg/acre in two splits: first irrigation (CRI stage) and tillering stage.",
        "water_tip": "Crown Root Initiation (CRI) at 21 days after sowing is the most critical irrigation stage.",
    },
    "Sugarcane": {
        "disease": "Sugarcane Red Rot & Smut",
        "pathogen": "Colletotrichum falcatum / Sporisorium scitamineum",
        "pests": "Early Shoot Borer, Top Borer, White Grub, Pyrilla",
        "organic_spray": "Sett treatment with Trichoderma harzianum @ 10 g/L water for 30 minutes before planting",
        "chemical_spray": "Carbendazim 50% WP @ 1 g/L (sett treatment) OR Chlorantraniliprole 0.4% G @ 7.5 kg/acre in soil against borers",
        "fertilizer": "Basal FYM 10 tons + DAP 75 kg + MOP 40 kg/acre. Heavy nitrogen top dressing during tillering.",
        "water_tip": "Trash mulching between furrows retains moisture and prevents shoot borer attack.",
    }
}


def detect_crop_mention(message: str, current_crop: str) -> str:
    """Detects if farmer explicitly asked about another crop in their query."""
    m = message.lower()
    crop_keywords = {
        "Tomato": ["tomato", "టమోటా", "తక్కాళి", "టమాటా", "ಟೊಮೆಟೊ", "टमाटर", "தக்காளி"],
        "Potato": ["potato", "బంగాళాదుంప", "ఆలూ", "ఆలుగడ్డ", "ಆಲೂಗಡ್ಡೆ", "आलू", "உருளைக்கிழங்கு"],
        "Maize": ["maize", "corn", "మొక్కజొన్న", "జొన్న", "ಮೆಕ್ಕೆಜೋಳ", "मक्का", "மக்காச்சோளம்"],
        "Rice": ["rice", "paddy", "వరి", "వరిధాన్యం", "వరిపంట", "ಭತ್ತ", "चावल", "धान", "நெல்"],
        "Cotton": ["cotton", "పత్తి", "దూది", "ಹತ್ತಿ", "कपास", "பருத்தி"],
        "Chilli": ["chilli", "chili", "pepper", "మిరప", "మిర్చి", "ಮೆಣಸಿನಕಾಯಿ", "मिर्च", "மிளகாய்"],
        "Wheat": ["wheat", "గోధుమ", "గోధుమలు", "ಗೋಧಿ", "गेहूं", "கோதுமை"],
        "Sugarcane": ["sugarcane", "చెరకు", "చెరుకు", "ಕಬ್ಬು", "गन्ना", "கரும்பு"]
    }
    for crop_name, aliases in crop_keywords.items():
        if any(alias in m for alias in aliases):
            return crop_name
    return current_crop or "Tomato"


# =====================================================================
# INTENT CLASSIFICATION & DYNAMIC MULTILINGUAL RESPONSE ENGINE
# =====================================================================

def classify_query_intent(msg_lower: str) -> str:
    """Categorizes farmer query into specific agricultural domain."""
    # 0. Soil, Earth, Land Preparation, Ground Health
    if any(k in msg_lower for k in [
        "soil", "earth", "dirt", "ground", "land", "loam", "clay", "bed", "root zone", "drainage",
        "మట్టి", "నేల", "భూమి", "మన్ను", "నల్లరేగడి", "ఎర్రనేల",
        "ಮಣ್ಣು", "ಭೂಮಿ", "ನೆಲ", "ಕಪ್ಪು ಮಣ್ಣು", "ಕೆಂಪು ಮಣ್ಣು",
        "मिट्टी", "जमीन", "भूमि", "काली मिट्टी", "दोमट",
        "மண்", "நிலம்", "செம்மண்", "മണ്ണ്", "കരിമണ്ണ്", "माती", "જમીન", "ਮਿੱਟੀ", "মাটি", "ମାଟି"
    ]):
        return "soil"

    # 1. Pests & Insects
    if any(k in msg_lower for k in [
        "pest", "insect", "worm", "caterpillar", "aphid", "borer", "whitefly", "thrips", "mite", "armyworm",
        "mealybug", "bug", "beetle", "eating", "holes", "పురుగు", "కీటకాలు", "పేనుబంక", "తెల్లదోమ", "కత్తెర పురుగు",
        "దోమ", "నల్లి", "రంద్రాలు", "రంధ్రాలు", "తింటున్నాయి", "హుಳು", "ಕೀಟ", "ಸೇರೆ ಹುಳು", "ಕೀಟಗಳು",
        "ರಂಧ್ರ", "कीट", "कीड़ा", "इल्ली", "माहू", "सफेद मक्खी", "छेद", "பூச்சி", "புழு", "அசுவினி"
    ]):
        return "pest"

    # 2. Symptoms: Yellow Leaves (Chlorosis)
    if any(k in msg_lower for k in [
        "yellow", "yellowing", "pale", "chlorosis", "పసుపు", "పాలిపోయిన", "హళది", "हळದಿ",
        "पीला", "पीली", "மஞ்சள்", "மஞ்சள் நிறம்"
    ]):
        return "symptom_yellow"

    # 3. Symptoms: Leaf Curling / Virus
    if any(k in msg_lower for k in [
        "curl", "curling", "twisted", "wrinkled", "cup", "ముడుత", "ముడత", "ముడుచుకు",
        "ముడతలు", "ಮುರುಟು", "ಸುರುಟು", "मरोड़िया", "मुड़ना", "சுருட்டை", "சுருங்குதல்"
    ]):
        return "symptom_curl"

    # 4. Symptoms: Spots, Blight, Lesions
    if any(k in msg_lower for k in [
        "spot", "spots", "blight", "brown spot", "black spot", "ring", "concentric", "lesion",
        "మచ్చలు", "నల్ల మచ్చలు", "ఆకుమాడు", "కలకలు", "ಕಲೆಗಳು", "ಮಚ್ಚೆ", "ಕರಕಲು",
        "धब्बा", "धब्बे", "झुलसा", "काले धब्बे", "புள்ளி", "கருகல்"
    ]):
        return "symptom_spots"

    # 5. Symptoms: Wilt, Droop, Rot
    if any(k in msg_lower for k in [
        "wilt", "wilting", "rot", "decay", "drying", "droop", "collar rot", "root rot",
        "ఎండు", "కుళ్లు", "వాడిపోవడం", "వేరు కుళ్లు", "కాండం కుళ్లు", "ಸೊರಗು", "ಕೊಳೆತ",
        "ಬೇರು ಕೊಳೆತ", "उकठा", "सड़न", "जड़ सड़न", "सूखना", "வாடல்", "அழுகல்"
    ]):
        return "symptom_wilt"

    # 6. Symptoms: Powdery Mildew, Rust, White coating
    if any(k in msg_lower for k in [
        "white powder", "powdery", "mildew", "rust", "fungus", "బూడిద", "తుప్పు", "శిలీంధ్రం",
        "బూది", "ತುಕ್ಕು", "ಶಿಲೀಂಧ್ರ", "चूर्णिल", "गेरुई", "फफूंद", "சாம்பல்", "துரு"
    ]):
        return "symptom_mildew"

    # 7. Flower / Fruit Dropping
    if any(k in msg_lower for k in [
        "drop", "fall", "falling", "shedding", "flower drop", "fruit drop", "రాలిపోవడం", "రాలడం",
        "పూత రాలడం", "కాయ రాలడం", "ಉದುರುವುದು", "ಹೂ ಉದುರುವುದು", "झड़ना", "गिरना", "फूल झड़ना", "உதிர்தல்"
    ]):
        return "symptom_drop"

    # 8. Fertilizer, Nutrients, Soil, NPK, Compost
    if any(k in msg_lower for k in [
        "fertilizer", "manure", "npk", "urea", "dap", "potash", "zinc", "calcium", "nitrogen",
        "growth", "compost", "vermicompost", "nutrient", "ఎరువు", "ఎరువులు", "యూరియా", "డిఎపి",
        "పొటాష్", "జింక్", "బలం", "గ్రోత్", "పోషకాలు", "వర్మీ కంపోస్ట్", "ಗೊಬ್ಬರ", "ಪೋಷಕಾಂಶ",
        "ಸಾರಜನಕ", "ಉರ್ವರಕ", "उर्वरक", "खाद", "यूरिया", "पोटाश", "जिंक", "वृद्धि", "உரம்", "சாணம்"
    ]):
        return "fertilizer"

    # 9. Organic Remedies, Neem, Jeevamrutha, Bio
    if any(k in msg_lower for k in [
        "organic", "natural", "neem", "panchagavya", "jeevamrutha", "bio", "home remedy",
        "preparation", "recipe", "how to make", "how to prepare", "trichoderma", "pseudomonas",
        "సేంద్రీయ", "సహజ", "వేప నూనె", "పంచగవ్య", "జీవామృతం", "తయారీ", "ఎలా తయారు చేయాలి",
        "ట్రైకోడెర్మా", "సಾವಯವ", "ಬೇವಿನ ಎಣ್ಣೆ", "ಜೀವಾಮೃತ", "ತಯಾರಿಸುವುದು", "जैविक", "नीम का तेल",
        "जीवामृत", "पंचगव्य", "बनाने की विधि", "இயற்கை", "வேப்பெண்ணெய்"
    ]):
        return "organic"

    # 10. Chemical Pesticides & Exact Dosages
    if any(k in msg_lower for k in [
        "dosage", "how much", "quantity", "measure", "spray", "chemical", "fungicide", "pesticide",
        "mancozeb", "imidacloprid", "chlorantraniliprole", "litres", "liter", "ml", "gram",
        "మోతాదు", "ఎంత కలపాలి", "పిచికారీ", "ప్రమాణం", "రసాయన", "మందు", "రసాయనాలు",
        "ಔಷಧ", "ಪ್ರಮಾಣ", "ಸಿಂಪಡಣೆ", "ರಾಸಾಯನಿಕ", "दवा", "मात्रा", "छिड़काव", "कीटनाशक",
        "மருந்து", "அளவு", "தெளிப்பு"
    ]):
        return "chemical_dosage"

    # 11. Water, Irrigation, Rain
    if any(k in msg_lower for k in [
        "water", "watering", "irrigation", "drip", "rain", "monsoon", "wet", "flood",
        "drainage", "నీరు", "నీటి", "తడి", "డ్రిప్", "వర్షం", "మురుగు నీరు", "నీటి యాజమాన్యం",
        "ನೀರು", "ಹನಿ ನೀರಾವರಿ", "ಮಳೆ", "నీటి", "पानी", "सिंचाई", "ड्रिप", "जल निकासी", "தண்ணீர்", "பாசனம்"
    ]):
        return "irrigation"

    # 12. Dealer, RSK, RBK, KVK, Buy inputs, Subsidies
    if any(k in msg_lower for k in [
        "dealer", "shop", "store", "rsk", "kvk", "rbk", "subsidy", "where to buy", "price",
        "contact", "market", "రైతు భరోసా", "ఆర్బికె", "కేంద్రం", "దుకాణం", "ఎక్కడ లభిస్తుంది",
        "రైతు సంపర్క", "ధర", "సబ్సిడీ", "ಎಲ್ಲಿ ಸಿಗುತ್ತದೆ", "ಕೇಂದ್ರ", "ರೈತ ಸಂಪರ್ಕ", "ದರ",
        "दुकान", "कहाँ मिलेगा", "कृषि केंद्र", "सब्सिडी", "உழவர் மையம்"
    ]):
        return "dealers"

    # 13. Prevention & Disease Control
    if any(k in msg_lower for k in [
        "prevent", "prevention", "avoid", "protect", "stop", "recurrence", "control",
        "నివారణ", "నివారించడం", "చర్యలు", "తడే", "తಡೆಗಟ್ಟುವಿಕೆ", "ತಡೆಗಟ್ಟುವುದು",
        "बचाव", "रोकथाम", "தடுப்பு", "கட்டுப்படுத்துவது"
    ]):
        return "prevention"

    # 14. Plant / Crop Identification Intent
    if any(k in msg_lower for k in [
        "identify", "what plant", "which plant", "what crop", "which crop", "name of this plant",
        "identify plant", "identify crop", "identify leaf", "what is this plant", "what is this crop",
        "ಯಾವ ಬೆಳೆ", "ಏನು ಬೆಳೆ", "ಯಾವ ಸಸ್ಯ", "ಸಸ್ಯ ಯಾವುದು", "ಬೆಳೆ ಯಾವುದು",
        "कौन सा पौधा", "कौन सी फसल", "पौधा पहचानें", "फसल पहचानें",
        "ఏ పంట", "ఏ మొక్క", "పంట ఏది", "మొక్క ఏది", "ఈ పంట", "ఈ మొక్క", "మొక్కను గుర్తించండి", "పంటను గుర్తించండి",
        "எந்த பயிர்", "என்ன தாவரம்", "தாவரத்தை அடையாளம் காணவும்",
        "ഏത് വിള", "ഏത് ചെടി", "ചെടി തിരിച്ചറിയുക",
        "कोणते पीक", "कोणते रोप", "पीक ओळखा",
        "કયો પાક", "કયો છોડ", "છોડ ઓળખો",
        "ਕਿਹੜੀ ਫ਼ਸਲ", "ਕਿਹੜਾ ਬੂਟਾ", "ਫ਼ਸਲ ਪਛਾਣੋ",
        "কোন ফসল", "গাছটি কী", "উদ্ভিদ শনাক্তকরণ",
        "କେଉଁ ଫସଲ", "କେଉଁ ଗଛ", "ଫସଲ ଚିହ୍ନଟ",
        "কি খেতি", "কি উদ্ভিদ", "উদ্ভিদ চিনাক্তকৰণ",
        "کون سا پودا", "کون سی فصل", "پودے کی شناخت"
    ]):
        return "plant_id"

    # 15. Conversational / Greetings / Courtesy
    words = set(re.findall(r'\b\w+\b', msg_lower, re.UNICODE))
    short_greetings = {"hi", "hey", "hello", "namaste", "namaskara", "namaskar", "namaskaram", "vanakkam", "salaam", "adaab", "pranam"}
    if any(k in words for k in short_greetings) or any(k in msg_lower for k in [
        "sat sri akal", "assalam", "kem cho", "radhe radhe",
        "good morning", "good evening", "good afternoon", "how are you", "who are you",
        "thank you", "thanks", "ధన్యవాదాలు", "నమస్కారం", "నమస్తే", "బాగున్నారా", "ధన్యవాదం", "మీరెవరు",
        "ಧನ್ಯವಾದ", "ನಮಸ್ಕಾರ", "ನಮಸ್ತೆ", "ಹಲೋ", "ಚೆನ್ನಾಗಿದ್ದೀರಾ",
        "नमस्ते", "प्रणाम", "धन्यवाद", "कैसे हैं",
        "வணக்கம்", "நன்றி", "நலமா",
        "നമസ്കാരം", "ഹലോ", "നന്ദി",
        "नमस्कार", "धन्यवाद", "कसे आहात",
        "નમસ્તે", "કેમ છો", "આભાર",
        "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ", "ਧੰਨਵਾਦ",
        "নমস্কার", "ধন্যবাদ", "কেমন আছেন",
        "ନମସ୍କାର", "ଧନ୍ୟବାଦ",
        "নমস্কাৰ", "ধন্যবাদ",
        "السلام علیکم", "شکریہ", "سلام"
    ]):
        return "conversational"

    return "general_advice"


# =====================================================================
# MULTILINGUAL EXCELLENCE ENGINE: TELUGU, KANNADA, HINDI, TAMIL, ENGLISH
# =====================================================================

def build_expert_response(crop: str, intent: str, lang_code: str) -> Dict[str, Any]:
    """
    Constructs a detailed, highly accurate agronomic response in the user's selected language.
    Strictly answers in native script with clear diagnosis, organic remedies, dosages, and precautions.
    """
    data = CROP_AGRO_DATA.get(crop, CROP_AGRO_DATA["Tomato"])
    c = crop

    # ------------------ TELUGU (తెలుగు) ------------------
    if lang_code == "te":
        if intent == "pest":
            reply = (
                f"🌾 **{c} పంటలో పురుగుల నివారణ సమాచారం:**\n\n"
                f"🔍 **సమస్య:** {c} పంటలో ప్రధానంగా ఆశించే పురుగులు: **{data['pests']}**.\n\n"
                f"🌿 **సేంద్రీయ నియంత్రణ:**\n"
                f"• లీటరు నీటికి **5 మి.లీ వేప నూనె (1500 ppm)** మరియు 1 మి.లీ సబ్బు ద్రావణం కలిపి పిచికారీ చేయండి.\n"
                f"• ఎకరానికి 10-15 పసుపు మరియు నీలి రంగు జిగురు అట్టలను అమర్చండి (తెల్లదోమ మరియు తామర పురుగుల కోసం).\n\n"
                f"🧪 **రసాయన నియంత్రణ:**\n"
                f"• రసం పీల్చే పురుగులకు: **ఇమిడాక్లోప్రిడ్ 17.8% SL** (లీటరు నీటికి 0.5 మి.లీ).\n"
                f"• కాయ/కాండం తొలుచు పురుగులకు: **క్లోరాంట్రానిలిప్రోల్ 18.5% SC** (లీటరు నీటికి 0.3 మి.లీ) లేదా ఎమామెక్టిన్ బెంజోయేట్ (0.4 గ్రా/లీ).\n\n"
                f"⚠️ **జాగ్రత్త:** ఎండ తీవ్రత లేని ఉదయం 7 నుండి 9 గంటల మధ్య లేదా సాయంత్రం వేళల్లో పిచికారీ చేయండి."
            )
            suggestions = [
                f"{c} పంటకు వేప నూనె ఎలా తయారు చేయాలి?",
                f"{c} కు సిఫార్సు చేసిన రసాయన మోతాదు ఎంత?",
                "సమీప రైతు భరోసా కేంద్రం ఎక్కడ ఉంది?"
            ]

        elif intent == "symptom_yellow":
            reply = (
                f"🍂 **{c} లో ఆకులు పసుపు రంగులోకి మారడానికి కారణాలు & నివారణ:**\n\n"
                f"🔍 **కారణ విశ్లేషణ:**\n"
                f"1. **నత్రజని లోపం:** కింద ఆకులు మొదట పసుపు రంగులోకి మారితే అది పోషక లోపం.\n"
                f"2. **అధిక తేమ / వేరు కుళ్లు:** పొలంలో నీరు నిలిచి ఉంటే వేర్లు ఊపిరాడక ఆకులు పసుపుబారతాయి.\n"
                f"3. **వైరస్ లేదా రసం పీల్చే పురుగులు:** తెల్లదోమలు రసం పీల్చడం వల్ల ఎల్లో మొజాయిక్ వ్యాపిస్తుంది.\n\n"
                f"✅ **తక్షణ పరిష్కారాలు:**\n"
                f"• **19:19:19 నీటిలో కరిగే ఎరువు:** లీటరు నీటికి 5 గ్రాములు కలిపి ఆకులపై పిచికారీ చేయండి.\n"
                f"• **జింక్ సల్ఫేట్:** లీటరు నీటికి 2 గ్రాములు పిచికారీ చేస్తే పాలిపోయిన ఆకులు తిరిగి పచ్చబడతాయి.\n"
                f"• పొలంలో నిలిచిన అదనపు నీటిని వెంటనే బయటకు పంపేలా డ్రైనేజీ చేయండి."
            )
            suggestions = [
                f"{c} కి ఎరువుల షెడ్యూల్ ఏమిటి?",
                "వేరు కుళ్లు తెగులుకు మందు ఏమిటి?",
                "వేప నూనె స్ప్రే మోతాదు ఎంత?"
            ]

        elif intent == "symptom_curl":
            reply = (
                f"🍃 **{c} లో ఆకు ముడుత తెగులు (Leaf Curl) నివారణ:**\n\n"
                f"🔍 **లక్షణాలు:** ఆకులు పైకి లేదా కిందికి గిన్నెలా ముడుచుకుపోయి, ఈనెలు గట్టిపడి ఎదుగుదల ఆగిపోతుంది.\n"
                f"కారణం: తామర పురుగులు (థ్రిప్స్), నల్లి లేదా తెల్లదోమలు ఈ వైరస్‌ను వ్యాప్తి చేస్తాయి.\n\n"
                f"🌿 **సేంద్రీయ చర్యలు:**\n"
                f"• లీటరు నీటికి 5 మి.లీ వేప నూనె (1500 ppm) పిచికారీ చేయండి.\n"
                f"• పుల్లటి మజ్జిగ ద్రావణం (లీటరుకు 50 మి.లీ) స్ప్రే చేయడం ద్వారా వైరస్ తీవ్రత తగ్గుతుంది.\n"
                f"• ఎకరానికి 15-20 పసుపు రంగు జిగురు అట్టలు పెట్టండి.\n\n"
                f"🧪 **రసాయన నివారణ:**\n"
                f"• తెల్లదోమ/తామర పురుగుల నియంత్రణకు **డయాఫెంతియురాన్ 50% WP** (1.2 గ్రా/లీ) లేదా **ఇమిడాక్లోప్రిడ్ 17.8% SL** (0.5 మి.లీ/లీ) పిచికారీ చేయండి.\n"
                f"• తీవ్రంగా ముడుత సోకిన మొక్కలను పీకి నాశనం చేయండి."
            )
            suggestions = [
                f"{c} ముడుతకు జిగురు అట్టలు ఎక్కడ దొరుకుతాయి?",
                "పుల్లటి మజ్జిగ స్ప్రే ఎలా చేయాలి?",
                "రసాయన మందుల ఖచ్చితమైన మోతాదు ఎంత?"
            ]

        elif intent in ["symptom_spots", "symptom_mildew"]:
            reply = (
                f"🎯 **{c} లో ఆకుమచ్చ, బూడిద తెగులు & ఆకుమాడు (Blight / Mildew / Leaf Spot):**\n\n"
                f"🔍 **లక్షణాలు:** ఆకులపై ముదురు గోధుమ/నల్లటి మచ్చలు లేదా తెల్లటి బూడిద లాంటి పొర ఏర్పడి క్రమంగా ఆకులు ఎండి రాలిపోతాయి.\n"
                f"ప్రధాన వ్యాధికారకం: **{data['pathogen']}**.\n\n"
                f"🌿 **సేంద్రీయ చికిత్స:**\n"
                f"• **ట్రైకోడెర్మా విరిడే (Trichoderma viride):** లీటరు నీటికి 10 గ్రాములు కలిపి మొదళ్ల వద్ద తడపండి మరియు పిచికారీ చేయండి.\n"
                f"• వేప నూనె 5 మి.లీ/లీ కలిపి తొలి దశలోనే పిచికారీ చేయండి.\n\n"
                f"🧪 **రసాయన చికిత్స:**\n"
                f"• **మాంకోజెబ్ 75% WP (Indofil M-45):** లీటరు నీటికి 2.5 గ్రాములు కలిపి 10 రోజుల వ్యవధిలో రెండుసార్లు పిచికారీ చేయండి.\n"
                f"• తీవ్రత ఎక్కువగా ఉంటే: **అజాక్సిస్ట్రోబిన్ + డైఫెనోకోనజోల్** (1 మి.లీ/లీటర్ నీటికి)."
            )
            suggestions = [
                f"{c} మచ్చల తెగులుకు మాంకోజెబ్ మోతాదు ఎంత?",
                "సేంద్రీయ పద్ధతిలో ఎలా నయం చేయాలి?",
                "సమీప రైతు భరోసా కేంద్రం చిరునామా కావాలి"
            ]

        elif intent == "symptom_wilt":
            reply = (
                f"🥀 **{c} లో ఎండు తెగులు / వేరు కుళ్లు (Wilt & Root Rot) సమగ్ర నివారణ:**\n\n"
                f"🔍 **లక్షణాలు:** పొలంలో తగినంత తేమ ఉన్నప్పటికీ మొక్కలు నిలువునా వాడిపోయి చనిపోతాయి. కాండం చీల్చి చూస్తే లోపల గోధుమ రంగు కనిపిస్తుంది.\n\n"
                f"✅ **తక్షణ నివారణ చర్యలు:**\n"
                f"1. **కాపర్ ఆక్సిక్లోరైడ్ 50% WP (COC):** లీటరు నీటికి 3 గ్రాములు కలిపి వ్యాధి సోకిన మొక్కల మొదళ్ల వద్ద బాగా తడపాలి (Soil Drenching).\n"
                f"2. **జీవ నియంత్రణ:** లీటరు నీటికి 10 గ్రాముల ట్రైకోడెర్మా హార్జియానమ్ కలిపి మొదళ్ల వద్ద పోయండి.\n"
                f"3. పొలంలో నీరు నిల్వ ఉండకుండా వెంటనే కాలువల ద్వారా బయటకు పంపండి. పంట మార్పిడి తప్పనిసరిగా పాటించండి."
            )
            suggestions = [
                "కాపర్ ఆక్సిక్లోరైడ్ డ్రెంచింగ్ ఎలా చేయాలి?",
                f"{c} లో నీటి యాజమాన్యం ఎలా చేయాలి?",
                "రైతు కేంద్రం ఎక్కడ ఉంది?"
            ]

        elif intent == "symptom_drop":
            reply = (
                f"🌸 **{c} లో పూత మరియు పిందె రాలడం నివారణ:**\n\n"
                f"🔍 **కారణాలు:** తీవ్రమైన ఎండ వేడి, నీటి ఎద్దడి లేదా బోరాన్ పోషక లోపం.\n\n"
                f"✅ **సిఫార్సులు:**\n"
                f"• **బోరాన్ 20%:** లీటరు నీటికి 1.5 గ్రాములు కలిపి పూత దశలో పిచికారీ చేయండి.\n"
                f"• **ప్లానోఫిక్స్ (Planofix):** 4.5 లీటర్ల నీటికి 1 మి.లీ కలిపి పిచికారీ చేస్తే పూత రాలడం వెంటనే ఆగిపోతుంది.\n"
                f"• పూత మరియు పిందె దశల్లో భూమిలో తగినంత తేమ ఉండేలా డ్రిప్ ద్వారా నీరు అందించండి."
            )
            suggestions = [
                f"{c} కి పూత దశలో ఏ ఎరువులు వాడాలి?",
                "బోరాన్ స్ప్రే మోతాదు ఎంత?",
                "సమీప రైతు కేంద్రం ఎక్కడ ఉంది?"
            ]

        elif intent == "fertilizer":
            reply = (
                f"🌱 **{c} పంటకు సమగ్ర పోషక యాజమాన్యం & ఎరువుల మోతాదు:**\n\n"
                f"1. **మొదటి దశ (దుక్కిలో):** ఎకరానికి 5-8 టన్నుల పశువుల ఎరువు + డిఎపి 50 కిలోలు + పొటాష్ 25 కిలోలు వేయాలి.\n"
                f"2. **శాఖీయ దశ (25-30 రోజులు):** యూరియా 25 కిలోలు ఎకరానికి వేసి నీరు పెట్టాలి. పైపాటుగా **19:19:19 (5 గ్రా/లీ)** స్ప్రే చేయండి.\n"
                f"3. **పూత మరియు కాయ దశ:** పొటాషియం నైట్రేట్ (13-00-45) లీటరుకు 5 గ్రాములు + బోరాన్ 1 గ్రాము పిచికారీ చేయండి.\n"
                f"4. **సూక్ష్మ పోషకాలు:** జింక్ లోపం నివారణకు జింక్ సల్ఫేట్ 2 గ్రా/లీ పిచికారీ చేయండి."
            )
            suggestions = [
                f"{c} కి 19:19:19 ఎప్పుడు పిచికారీ చేయాలి?",
                "సేంద్రీయ జీవామృతం ఎలా తయారు చేయాలి?",
                "రైతు భరోసా కేంద్రంలో ఎరువులు లభిస్తాయా?"
            ]

        elif intent == "organic":
            reply = (
                f"🌿 **{c} కోసం ధృవీకరించబడిన సేంద్రీయ పద్ధతులు & తయారీ విధానం:**\n\n"
                f"1. **వేప నూనె స్ప్రే తయారీ:**\n"
                f"• 1 లీటరు గోరువెచ్చని నీటికి 5 మి.లీ వేప నూనె (1500 ppm) మరియు 1 మి.లీ సబ్బు నూనె కలిపి పాలులా మారే వరకు గిలకొట్టండి. ఉదయం వేళల్లో స్ప్రే చేయండి.\n\n"
                f"2. **జీవామృతం తయారీ:**\n"
                f"• 10 కిలోల దేశవాళీ ఆవు పేడ + 10 లీటర్ల ఆవు మూత్రం + 2 కిలోల బెల్లం + 2 కిలోల శనగపిండి + గుప్పెడు పొలం మట్టి 200 లీటర్ల నీటిలో కలిపి 48 గంటలు పులియబెట్టండి. ఎకరానికి పాదుల వద్ద అందించండి.\n\n"
                f"3. **ట్రైకోడెర్మా విరిడే:** లీటరుకు 10 గ్రాములు వేర్ల వద్ద పోస్తే నేల ద్వారా వచ్చే తెగుళ్లు నయమవుతాయి."
            )
            suggestions = [
                f"{c} లో రసాయన మందుల అవసరం ఉందా?",
                "జీవామృతం ఎన్ని రోజులకు వాడాలి?",
                "సమీప రైతు కేంద్రం ఎక్కడ ఉంది?"
            ]

        elif intent in ["chemical_dosage", "dosage"]:
            reply = (
                f"🧪 **{c} పంటకు శాస్త్రీయ రసాయన మందుల మోతాదు (Dosage):**\n\n"
                f"• **శిలీంధ్ర తెగుళ్లకు (Blight / Rot):** {data['chemical_spray']}.\n"
                f"• **మాంకోజెబ్ 75% WP:** లీటరు నీటికి 2.5 గ్రాములు (ఎకరానికి 500 గ్రాములు 200 లీటర్ల నీటిలో).\n"
                f"• **పురుగుల నివారణకు:** ఇమిడాక్లోప్రిడ్ 17.8% SL లీటరుకు 0.5 మి.లీ లేదా క్లోరాంట్రానిలిప్రోల్ 0.3 మి.లీ/లీ.\n\n"
                f"⚠️ **భద్రతా సూచనలు:**\n"
                f"• పిచికారీ చేసేటప్పుడు తప్పనిసరిగా మాస్క్ మరియు చేతి తొడుగులు ధరించండి.\n"
                f"• కాయలు కోసే ముందు 7 రోజుల వ్యవధి (Waiting Period) పాటించండి."
            )
            suggestions = [
                f"{c} కి సేంద్రీయ ప్రత్యామ్నాయం ఏమిటి?",
                "మందులు కొట్టడానికి సరైన సమయం ఏది?",
                "సమీప డీలర్ షాప్ చిరునామా"
            ]

        elif intent == "irrigation":
            reply = (
                f"💧 **{c} పంటకు నీటి యాజమాన్య సూత్రాలు:**\n\n"
                f"• **డ్రిప్ పద్ధతి:** {data['water_tip']}\n"
                f"• ఆకులపై నేరుగా నీరు పడకుండా చూసుకోండి; ఆకులు తడిగా ఉంటే శిలీంధ్ర తెగుళ్లు వేగంగా వ్యాపిస్తాయి.\n"
                f"• పూత మరియు కాయ ఎదుగుదల దశల్లో నీటి ఎద్దడి రాకుండా క్రమం తప్పకుండా నీరు అందించండి.\n"
                f"• భారీ వర్షాలు కురిసినప్పుడు పొలంలో నీరు నిల్వ ఉండకుండా డ్రైనేజీ కాలువలు తీయండి."
            )
            suggestions = [
                f"{c} కి డ్రిప్ లో ఎరువులు ఎలా ఇవ్వాలి?",
                "వేరు కుళ్లు తెగులు లక్షణాలు ఏమిటి?",
                "సమీప రైతు భరోసా కేంద్రం"
            ]

        elif intent == "dealers":
            reply = (
                f"🏛️ **ప్రభుత్వ రైతు కేంద్రాలు & సబ్సిడీ వివరాలు:**\n\n"
                f"• మీ సమీపంలోని **రైతు భరోసా కేంద్రం (RBK)** లేదా **కృషి విజ్ఞాన కేంద్రం (KVK)** లో నాణ్యమైన విత్తనాలు, వేప నూనె మరియు పురుగుమందులు రాయితీపై లభిస్తాయి.\n"
                f"• ఉచిత వ్యవసాయ సలహాల కోసం కిసాన్ కాల్ సెంటర్ టోల్-ఫ్రీ నంబర్: **1800-180-1551** కు డయల్ చేయండి.\n"
                f"• యాప్‌లోని **'Remedy Dealers'** ట్యాబ్ ద్వారా మీ మండలంలోని డీలర్ల దూరం మరియు ఫోన్ నంబర్లు నేరుగా చూడవచ్చు."
            )
            suggestions = [
                f"{c} మందుల ధరలు ఎంత?",
                "సబ్సిడీ విత్తనాలు ఎప్పుడు ఇస్తారు?",
                "రైతు భరోసా కేంద్రం చిరునామా"
            ]

        elif intent in ["prevention", "prevent"]:
            reply = (
                f"🛡️ **{c} పంటలో తెగుళ్ల సమగ్ర నివారణ & రక్షణ చర్యలు (Prevention):**\n\n"
                f"1. **పరిశుభ్రమైన సాగు:** పంట మార్పిడి తప్పనిసరిగా పాటించండి. తెగులు సోకిన ఆకులను, రాలిన కాయలను వెంటనే ఏరి కాల్చివేయండి.\n"
                f"2. **నీటి యాజమాన్యం:** ఆకులపై నేరుగా నీరు చల్లకుండా డ్రిప్ ద్వారా మొదళ్ల వద్ద నీరు అందించండి. పొలంలో నీరు నిల్వ ఉండకుండా మురుగు కాలువలు తీయండి.\n"
                f"3. **జీవ రక్షణ:** విత్తే ముందు విత్తన శుద్ధి ట్రైకోడెర్మా విరిడే (10 గ్రా/కిలో విత్తనాలకు) తో చేయండి. ఎకరానికి 15 పసుపు, నీలి జిగురు అట్టలు పెట్టండి.\n"
                f"4. **ముందస్తు పిచికారీ:** తెగుళ్ల లక్షణాలు కనిపించక ముందే 15 రోజుల వ్యవధిలో వేప నూనె 5 మి.లీ/లీ స్ప్రే చేయండి."
            )
            suggestions = [
                f"{c} లో విత్తన శుద్ధి ఎలా చేయాలి?",
                f"{c} వేప నూనె స్ప్రే మోతాదు ఎంత?",
                "సమీప రైతు భరోసా కేంద్రం చిరునామా"
            ]

        elif intent == "conversational":
            reply = (
                f"నమస్కారం! నేను మీ అగ్రిస్కాన్ డిజిటల్ వ్యవసాయ నిపుణుడిని. మీ **{c}** పంటను ఆరోగ్యంగా ఉంచడానికి నేను సహాయం చేస్తాను. "
                f"ఆకులపై మచ్చలు, పురుగుల బెడద, ఎరువుల మోతాదు లేదా సేంద్రీయ మందుల తయారీ గురించి ఏదైనా అడగండి. మీరు మాట్లాడవచ్చు లేదా టైప్ చేయవచ్చు!"
            )
            suggestions = [
                f"{c} లో ఆకులు పసుపు రంగులోకి మారుతున్నాయి ఎందుకు?",
                f"{c} పురుగుల నివారణకు ఏ మందు కొట్టాలి?",
                "వేప నూనె తయారీ ఎలా చేయాలి?"
            ]

        else:
            reply = (
                f"నమస్కారం! **{c}** పంట సంరక్షణ కోసం సిఫార్సులు:\n\n"
                f"• **తెగుళ్ల నివారణ:** {data['organic_spray']}.\n"
                f"• **రసాయన రక్షణ:** {data['chemical_spray']}.\n"
                f"• **నీటి యాజమాన్యం:** {data['water_tip']}.\n\n"
                f"మీకు నిర్దిష్టంగా ఆకులపై మచ్చలు, పురుగులు, ఎరువులు లేదా మందుల మోతాదు గురించి వివరాలు కావాలంటే అడగండి!"
            )
            suggestions = [
                f"{c} లో పురుగుల నివారణ ఎలా?",
                f"{c} ఎరువుల మోతాదు ఎంత?",
                "వేప నూనె స్ప్రే తయారీ విధానం"
            ]

    # ------------------ KANNADA (ಕನ್ನಡ) ------------------
    elif lang_code == "kn":
        if intent == "pest":
            reply = (
                f"🌾 **{c} ಬೆಳೆಯಲ್ಲಿ ಕೀಟ ಬಾಧೆ ನಿಯಂತ್ರಣ ಕ್ರಮಗಳು:**\n\n"
                f"🔍 **ಕಂಡುಬರುವ ಪ್ರಮುಖ ಕೀಟಗಳು:** {data['pests']}.\n\n"
                f"🌿 **ಸಾವಯವ ನಿಯಂತ್ರಣ:**\n"
                f"• ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ **5 ಮಿ.ಲೀ ಬೇವಿನ ಎಣ್ಣೆ (1500 ppm)** ಮತ್ತು 1 ಮಿ.ಲೀ ಸಾಬೂನಿನ ದ್ರಾವಣ ಬೆರೆಸಿ ಸಿಂಪಡಿಸಿ.\n"
                f"• ಪ್ರತಿ ಎಕರೆಗೆ 10-15 ಹಳದಿ ಮತ್ತು ನೀಲಿ ಅಂಟಿನ ಬಲೆಗಳನ್ನು ಅಳವಡಿಸಿ.\n\n"
                f"🧪 **ರಾಸಾಯನಿಕ ನಿಯಂತ್ರಣ:**\n"
                f"• ರಸಹೀರುವ ಕೀಟಗಳಿಗೆ: **ಇಮಿಡಾಕ್ಲೋಪ್ರಿಡ್ 17.8% SL** (0.5 ಮಿ.ಲೀ/ಲೀ ನೀರಿಗೆ).\n"
                f"• ಕಾಯಿ ಕೊರೆಯುವ ಹುಳುಗಳಿಗೆ: **ಕ್ಲೋರಾಂಟ್ರಾನಿಲಿಪ್ರೋಲ್ 18.5% SC** (0.3 ಮಿ.ಲೀ/ಲೀ ನೀರಿಗೆ) ಸಿಂಪಡಿಸಿ."
            )
            suggestions = [
                f"{c} ಬೇವಿನ ಎಣ್ಣೆ ಸಿಂಪಡಣೆ ಪ್ರಮಾಣ ಎಷ್ಟು?",
                f"{c} ರಸಗೊಬ್ಬರ ಪ್ರಮಾಣ ತಿಳಿಸಿ",
                "ಹತ್ತಿರದ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ ಎಲ್ಲಿದೆ?"
            ]

        elif intent == "symptom_yellow":
            reply = (
                f"🍂 **{c} ಬೆಳೆಯಲ್ಲಿ ಎಲೆ ಹಳದಿಯಾಗಲು ಕಾರಣ ಮತ್ತು ಪರಿಹಾರ:**\n\n"
                f"🔍 **ಕಾರಣಗಳು:**\n"
                f"1. **ಸಾರಜನಕ ಕೊರತೆ:** ಹಳೆಯ ಎಲೆಗಳು ಹಳದಿಯಾದರೆ ಸಾರಜನಕದ ಕೊರತೆಯಾಗಿದೆ.\n"
                f"2. **ಹೆಚ್ಚು ನೀರು / ಬೇರು ಕೊಳೆತ:** ನೀರು ನಿಂತರೆ ಬೇರುಗಳು ಕೊಳೆತು ಎಲೆಗಳು ಹಳದಿಯಾಗುತ್ತವೆ.\n\n"
                f"✅ **ಪರಿಹಾರ:**\n"
                f"• **19:19:19 ನೀರಿನಲ್ಲಿ ಕರಗುವ ಗೊಬ್ಬರ:** ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 5 ಗ್ರಾಂ ಬೆರೆಸಿ ಎಲೆಗಳ ಮೇಲೆ ಸಿಂಪಡಿಸಿ.\n"
                f"• ಜಿಂಕ್ ಸಲ್ಫೇಟ್ 2 ಗ್ರಾಂ/ಲೀಟರ್ ಬೆರೆಸಿ ಸಿಂಪಡಿಸಿ. ಜಮೀನಿನಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ಬಸಿಗಾಲುವೆ ಮಾಡಿ."
            )
            suggestions = [
                f"{c} ಗೆ ಯಾವ ಗೊಬ್ಬರ ಹಾಕಬೇಕು?",
                "ಬೇರು ಕೊಳೆತ ರೋಗಕ್ಕೆ ಔಷಧ ಯಾವುದು?",
                "ಬೇವಿನ ಎಣ್ಣೆ ತಯಾರಿಸುವುದು ಹೇಗೆ?"
            ]

        elif intent == "symptom_curl":
            reply = (
                f"🍃 **{c} ಬೆಳೆಯಲ್ಲಿ ಎಲೆ ಮುರುಟು ರೋಗ (Leaf Curl) ನಿಯಂತ್ರಣ:**\n\n"
                f"🔍 **ಲಕ್ಷಣ:** ಎಲೆಗಳು ಮೇಲ್ಮುಖವಾಗಿ ಅಥವಾ ಕೆಳಮುಖವಾಗಿ ದೋಣಿಯಂತೆ ಮುರುಟಿಕೊಳ್ಳುತ್ತವೆ.\n"
                f"ಕಾರಣ: ನುಸಿ ಹುಳುಗಳು (ಥ್ರಿಪ್ಸ್) ಮತ್ತು ಬಿಳಿ ನೊಣಗಳಿಂದ ಹರಡುವ ವೈರಸ್.\n\n"
                f"🌿 **ಸಾವಯವ ಪರಿಹಾರ:**\n"
                f"• ಬೇವಿನ ಎಣ್ಣೆ (1500 ppm) 5 ಮಿ.ಲೀ/ಲೀಟರ್ ಸಿಂಪಡಿಸಿ. ಹುಳಿ ಮಜ್ಜಿಗೆ ದ್ರಾವಣ (50 ಮಿ.ಲೀ/ಲೀ) ಸಿಂಪಡಿಸಿ.\n\n"
                f"🧪 **ರಾಸಾಯನಿಕ ಪರಿಹಾರ:**\n"
                f"• ಡಯಾಫೆಂಥಿಯುರಾನ್ 50% WP (1.2 ಗ್ರಾಂ/ಲೀ) ಅಥವಾ ಇಮಿಡಾಕ್ಲೋಪ್ರಿಡ್ 0.5 ಮಿ.ಲೀ/ಲೀ ಸಿಂಪಡಿಸಿ."
            )
            suggestions = [
                f"{c} ಮುರುಟು ರೋಗಕ್ಕೆ ಅಂಟಿನ ಬಲೆ ಎಲ್ಲಿ ಸಿಗುತ್ತದೆ?",
                "ಬೇವಿನ ಎಣ್ಣೆ ಪ್ರಮಾಣ ಎಷ್ಟು?",
                "ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದ ವಿಳಾಸ"
            ]

        elif intent in ["symptom_spots", "symptom_mildew"]:
            reply = (
                f"🎯 **{c} ಬೆಳೆಯಲ್ಲಿ ಎಲೆ ಚುಕ್ಕೆ ಮತ್ತು ಕರಕಲು ರೋಗ (Blight / Leaf Spot):**\n\n"
                f"🔍 **ಕಾರಣ:** ರೋಗಕಾರಕ ಶಿಲೀಂಧ್ರ: {data['pathogen']}.\n\n"
                f"🌿 **ಜೈವಿಕ ನಿಯಂತ್ರಣ:**\n"
                f"• ಟ್ರೈಕೋಡರ್ಮಾ ವಿರಿಡಿ (Trichoderma viride) 10 ಗ್ರಾಂ ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ ಬೆರೆಸಿ ಬೇರಿಗೆ ಸುರಿಯಿರಿ.\n\n"
                f"🧪 **ರಾಸಾಯನಿಕ ಸಿಂಪಡಣೆ:**\n"
                f"• **ಮ್ಯಾಂಕೋಜೆಬ್ 75% WP (Indofil M-45):** ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 2.5 ಗ್ರಾಂ ಬೆರೆಸಿ ಮುಂಜಾನೆ ಸಿಂಪಡಿಸಿ.\n"
                f"• ರೋಗ ತೀವ್ರವಾಗಿದ್ದರೆ ಅಜೋಕ್ಸಿಸ್ಟ್ರೋಬಿನ್ (1 ಮಿ.ಲೀ/ಲೀ) ಸಿಂಪಡಿಸಿ."
            )
            suggestions = [
                f"{c} ಗೆ ಮ್ಯಾಂಕೋಜೆಬ್ ಸಿಂಪಡಿಸುವ ಪ್ರಮಾಣ ಎಷ್ಟು?",
                "ಸಾವಯವ ಪರಿಹಾರಗಳು ಯಾವುವು?",
                "ಹತ್ತಿರದ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ ಎಲ್ಲಿದೆ?"
            ]

        elif intent == "fertilizer":
            reply = (
                f"🌱 **{c} ಬೆಳೆಗೆ ಸಮಗ್ರ ಪೋಷಕಾಂಶ ಮತ್ತು ರಸಗೊಬ್ಬರ ನಿರ್ವಹಣೆ:**\n\n"
                f"1. **ಬಿತ್ತನೆಗೆ ಮುನ್ನ:** ಎಕರೆಗೆ 5-8 ಟನ್ ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರ + ಡಿಎಪಿ 50 ಕೆಜಿ + ಪೊಟ್ಯಾಶ್ 25 ಕೆಜಿ.\n"
                f"2. **ಬೆಳವಣಿಗೆ ಹಂತ (30 ದಿನ):** ಯೂರಿಯಾ 25 ಕೆಜಿ ಮೇಲುಗೊಬ್ಬರವಾಗಿ ನೀಡಿ. ಎಲೆಗಳ ಮೇಲೆ 19:19:19 (5 ಗ್ರಾಂ/ಲೀ) ಸಿಂಪಡಿಸಿ.\n"
                f"3. **ಹೂವು ಮತ್ತು ಕಾಯಿ ಹಂತ:** ಪೊಟ್ಯಾಶಿಯಂ ನೈಟ್ರೇಟ್ (13:0:45) 5 ಗ್ರಾಂ/ಲೀ ಮತ್ತು ಬೋರಾನ್ 1 ಗ್ರಾಂ/ಲೀ ಸಿಂಪಡಿಸಿ."
            )
            suggestions = [
                f"{c} ಬೆಳೆಗೆ 19:19:19 ಯಾವಾಗ ಸಿಂಪಡಿಸಬೇಕು?",
                "ಜೀವಾಮೃತ ತಯಾರಿಸುವುದು ಹೇಗೆ?",
                "ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದಲ್ಲಿ ರಿಯಾಯಿತಿ ಸಿಗುತ್ತದೆಯೇ?"
            ]

        elif intent == "organic":
            reply = (
                f"🌿 **{c} ಬೆಳೆಗೆ ಪರಿಣಾಮಕಾರಿ ಸಾವಯವ ವಿಧಾನಗಳು:**\n\n"
                f"1. **ಬೇವಿನ ಎಣ್ಣೆ ಸಿಂಪಡಣೆ:** 1 ಲೀಟರ್ ನೀರಿಗೆ 5 ಮಿ.ಲೀ ಬೇವಿನ ಎಣ್ಣೆ (1500 ppm) + 1 ಮಿ.ಲೀ ಸಾಬೂನಿನ ದ್ರಾವಣ ಬೆರೆಸಿ ಬೆಳಿಗ್ಗೆ ಸಿಂಪಡಿಸಿ.\n"
                f"2. **ಜೀವಾಮೃತ:** 10 ಕೆಜಿ ನಾಟಿ ಹಸುವಿನ ಸಗಣಿ, 10 ಲೀ ಗಂಜಲ, 2 ಕೆಜಿ ಬೆಲ್ಲ, 2 ಕೆಜಿ ಕಡಲೆಹಿಟ್ಟು, ಹಿಡಿ ಮಣ್ಣನ್ನು 200 ಲೀಟರ್ ನೀರಿನಲ್ಲಿ 48 ಗಂಟೆ ಹುದುಗಿಸಿ ಎಕರೆಗೆ ನೀರಾವರಿಯಲ್ಲಿ ಹಾಯಿಸಿ.\n"
                f"3. **ಟ್ರೈಕೋಡರ್ಮಾ:** 10 ಗ್ರಾಂ/ಲೀಟರ್ ಬೇರಿಗೆ ನೀಡಿದರೆ ಮಣ್ಣಿನಿಂದ ಬರುವ ಶಿಲೀಂಧ್ರ ರೋಗಗಳು ತಡೆಯಲ್ಪಡುತ್ತವೆ."
            )
            suggestions = [
                f"{c} ಗೆ ರಾಸಾಯನಿಕ ಔಷಧಿ ಅಗತ್ಯವಿದೆಯೇ?",
                "ಜೀವಾಮೃತ ಎಷ್ಟು ದಿನಕ್ಕೊಮ್ಮೆ ಕೊಡಬೇಕು?",
                "ಹತ್ತಿರದ ಕೃಷಿ ಕೇಂದ್ರ ಎಲ್ಲಿದೆ?"
            ]

        elif intent == "symptom_wilt":
            reply = (
                f"🥀 **{c} ಬೆಳೆಯಲ್ಲಿ ಸೊರಗು ರೋಗ ಮತ್ತು ಬೇರು ಕೊಳೆತ (Wilt & Root Rot) ನಿಯಂತ್ರಣ:**\n\n"
                f"🔍 **ಲಕ್ಷಣ:** ಗಿಡದಲ್ಲಿ ತೇವಾಂಶವಿದ್ದರೂ ಗಿಡ ಒಣಗಿ ಸೊರಗುತ್ತದೆ. ಕಾಂಡದ ಒಳಭಾಗ ಕಂದು ಬಣ್ಣಕ್ಕೆ ತಿರುಗುತ್ತದೆ.\n\n"
                f"✅ **ತಕ್ಷಣದ ಕ್ರಮಗಳು:**\n"
                f"1. **ಕಾಪರ್ ಆಕ್ಸಿಕ್ಲೋರೈಡ್ 50% WP (COC):** ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 3 ಗ್ರಾಂ ಬೆರೆಸಿ ಪೀಡಿತ ಗಿಡದ ಬುಡಕ್ಕೆ ಸುರಿಯಿರಿ (Soil Drenching).\n"
                f"2. ಟ್ರೈಕೋಡರ್ಮಾ ಹಾರ್ಜಿಯಾನಮ್ 10 ಗ್ರಾಂ/ಲೀಟರ್ ಬೇರಿಗೆ ನೀಡಿ.\n"
                f"3. ಹೊಲದಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ತಕ್ಷಣ ಬಸಿಗಾಲುವೆ ನಿರ್ವಹಿಸಿ."
            )
            suggestions = [
                "ಕಾಪರ್ ಆಕ್ಸಿಕ್ಲೋರೈಡ್ ಹೇಗೆ ಬಳಸಬೇಕು?",
                f"{c} ಬೆಳೆಗೆ ನೀರಾವರಿ ಸಲಹೆಗಳು",
                "ಹತ್ತಿರದ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ"
            ]

        elif intent == "symptom_drop":
            reply = (
                f"🌸 **{c} ಬೆಳೆಯಲ್ಲಿ ಹೂವು ಮತ್ತು ಕಾಯಿ ಉದುರುವುದು ತಡೆಗಟ್ಟುವುದು:**\n\n"
                f"🔍 **ಕಾರಣಗಳು:** ತೀವ್ರ ಶಾಖ, ನೀರಿನ ಕೊರತೆ ಅಥವಾ ಬೋರಾನ್ ಪೋಷಕಾಂಶದ ಕೊರತೆ.\n\n"
                f"✅ **ಪರಿಹಾರ:**\n"
                f"• **ಬೋರಾನ್ 20%:** ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 1.5 ಗ್ರಾಂ ಬೆರೆಸಿ ಹೂ ಬಿಡುವ ಹಂತದಲ್ಲಿ ಸಿಂಪಡಿಸಿ.\n"
                f"• **ಪ್ಲಾನೋಫಿಕ್ಸ್:** 4.5 ಲೀಟರ್ ನೀರಿಗೆ 1 ಮಿ.ಲೀ ಬೆರೆಸಿ ಸಿಂಪಡಿಸಿದರೆ ಹೂ ಉದುರುವುದು ನಿಲ್ಲುತ್ತದೆ."
            )
            suggestions = [
                f"{c} ಬೆಳೆಗೆ ಹೂ ಬಿಡುವಾಗ ಯಾವ ಗೊಬ್ಬರ ನೀಡಬೇಕು?",
                "ಬೋರಾನ್ ಸಿಂಪಡಣೆ ಪ್ರಮಾಣ ಎಷ್ಟು?",
                "ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ ಎಲ್ಲಿದೆ?"
            ]

        elif intent in ["chemical_dosage", "dosage"]:
            reply = (
                f"🧪 **{c} ಬೆಳೆಗೆ ಶಿಫಾರಸು ಮಾಡಿದ ಔಷಧಿ ಪ್ರಮಾಣ:**\n\n"
                f"• **ಶಿಲೀಂಧ್ರ ರೋಗಗಳಿಗೆ:** ಮ್ಯಾಂಕೋಜೆಬ್ 75% WP ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 2.5 ಗ್ರಾಂ (ಎಕರೆಗೆ 500 ಗ್ರಾಂ / 200 ಲೀ ನೀರು).\n"
                f"• **ಕೀಟನಾಶಕ:** ಇಮಿಡಾಕ್ಲೋಪ್ರಿಡ್ 0.5 ಮಿ.ಲೀ/ಲೀ ಅಥವಾ ಕ್ಲೋರಾಂಟ್ರಾನಿಲಿಪ್ರೋಲ್ 0.3 ಮಿ.ಲೀ/ಲೀ.\n\n"
                f"⚠️ **ಮುನ್ನೆಚ್ಚರಿಕೆ:** ಸಿಂಪಡಣೆ ಮಾಡುವಾಗ ಮುಖಗವಸು ಮತ್ತು ಕೈಗವಸು ಧರಿಸಿ. ಬೆಳೆ ಕಟಾವಿಗೆ ಕನಿಷ್ಠ 7 ದಿನ ಮುಂಚಿತವಾಗಿ ಸಿಂಪಡಣೆ ನಿಲ್ಲಿಸಿ."
            )
            suggestions = [
                f"{c} ಗೆ ಸಾವಯವ ಔಷಧಿ ಯಾವುದು?",
                "ಔಷಧಿ ಸಿಂಪಡಿಸಲು ಉತ್ತಮ ಸಮಯ ಯಾವುದು?",
                "ಹತ್ತಿರದ ಡೀಲರ್ ಅಂಗಡಿ ಎಲ್ಲಿದೆ?"
            ]

        elif intent == "irrigation":
            reply = (
                f"💧 **{c} ಬೆಳೆಗೆ ನೀರಾವರಿ ಮತ್ತು ನೀರಿನ ನಿರ್ವಹಣೆ:**\n\n"
                f"• **ವಿಧಾನ:** {data['water_tip']}\n"
                f"• ಎಲೆಗಳ ಮೇಲೆ ನೇರವಾಗಿ ನೀರು ಸಿಂಪಡಿಸಬೇಡಿ; ಇದರಿಂದ ಶಿಲೀಂಧ್ರ ರೋಗಗಳು ವೇಗವಾಗಿ ಹರಡುತ್ತವೆ.\n"
                f"• ಹೂವು ಮತ್ತು ಕಾಯಿ ಬಿಡುವ ಹಂತದಲ್ಲಿ ನಿಯಮಿತವಾಗಿ ತೇವಾಂಶ ಕಾಪಾಡಿಕೊಳ್ಳಿ.\n"
                f"• ಮಳೆಗಾಲದಲ್ಲಿ ಹೊಲದಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ಚರಂಡಿ ವ್ಯವಸ್ಥೆ ಮಾಡಿ."
            )
            suggestions = [
                f"{c} ಗೆ ಹನಿ ನೀರಾವರಿ ಹೇಗೆ ಮಾಡುವುದು?",
                "ಬೇರು ಕೊಳೆತ ರೋಗದ ಲಕ್ಷಣಗಳು",
                "ಹತ್ತಿರದ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ"
            ]

        elif intent == "dealers":
            reply = (
                f"🏛️ **ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ (RSK) & ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರ (KVK):**\n\n"
                f"• ನಿಮ್ಮ ಹೋಬಳಿಯ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದಲ್ಲಿ ರಿಯಾಯಿತಿ ದರದಲ್ಲಿ ಬಿತ್ತನೆ ಬೀಜ, ಬೇವಿನ ಎಣ್ಣೆ ಮತ್ತು ಗೊಬ್ಬರ ಲಭ್ಯವಿವೆ.\n"
                f"• ಉಚಿತ ಕೃಷಿ ಸಹಾಯವಾಣಿ ಸಂಖ್ಯೆ: **1800-180-1551**.\n"
                f"• ಆ್ಯಪ್‌ನ **'Remedy Dealers'** ವಿಭಾಗದಲ್ಲಿ ನಿಮ್ಮ ಹತ್ತಿರದ ವಿತರಕರ ವಿಳಾಸ ಮತ್ತು ಫೋನ್ ನಂಬರ್ ಲಭ್ಯವಿದೆ."
            )
            suggestions = [
                f"{c} ಔಷಧಿಯ ಬೆಲೆ ಎಷ್ಟು?",
                "ಸಹಾಯಧನ ಬೀಜಗಳು ಯಾವಾಗ ದೊರೆಯುತ್ತವೆ?",
                "ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದ ವಿಳಾಸ"
            ]

        elif intent in ["prevention", "prevent"]:
            reply = (
                f"🛡️ **{c} ಬೆಳೆಯಲ್ಲಿ ರೋಗ ಮತ್ತು ಕೀಟ ತಡೆಗಟ್ಟುವ ಸಮಗ್ರ ಕ್ರಮಗಳು (Prevention):**\n\n"
                f"1. **ಶುಚಿತ್ವ:** ಬೆಳೆ ಪರಿವರ್ತನೆ (Crop Rotation) ಅನುಸರಿಸಿ. ರೋಗಪೀಡಿತ ಎಲೆ ಮತ್ತು ಕಾಯಿಗಳನ್ನು ಕಿತ್ತು ನಾಶಪಡಿಸಿ.\n"
                f"2. **ನೀರಾವರಿ:** ಎಲೆಗಳ ಮೇಲೆ ನೀರು ಬೀಳದಂತೆ ಬುಡಕ್ಕೆ ಮಾತ್ರ ನೀರು ಹಾಯಿಸಿ. ಹೊಲದಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ನೋಡಿಕೊಳ್ಳಿ.\n"
                f"3. **ಬೀಜೋಪಚಾರ:** ಬಿತ್ತನೆಗೆ ಮುನ್ನ ಟ್ರೈಕೋಡರ್ಮಾ (10 ಗ್ರಾಂ/ಕೆಜಿ ಬೀಜಕ್ಕೆ) ನಿಂದ ಬೀಜೋಪಚಾರ ಮಾಡಿ. ಎಕರೆಗೆ 15 ಹಳದಿ ಮತ್ತು ನೀಲಿ ಅಂಟಿನ ಬಲೆಗಳನ್ನು ಅಳವಡಿಸಿ.\n"
                f"4. **ಮುನ್ನೆಚ್ಚರಿಕೆ ಸಿಂಪಡಣೆ:** ರೋಗ ಬರುವ ಮುನ್ನವೇ 15 ದಿನಕ್ಕೊಮ್ಮೆ ಬೇವಿನ ಎಣ್ಣೆ 5 ಮಿ.ಲೀ/ಲೀಟರ್ ಸಿಂಪಡಿಸಿ."
            )
            suggestions = [
                f"{c} ಬೀಜೋಪಚಾರ ಹೇಗೆ ಮಾಡುವುದು?",
                f"{c} ಬೇವಿನ ಎಣ್ಣೆ ಸಿಂಪಡಣೆ ಪ್ರಮಾಣ ಎಷ್ಟು?",
                "ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದ ವಿಳಾಸ"
            ]

        elif intent == "conversational":
            reply = (
                f"ನಮಸ್ಕಾರ! ನಾನು ನಿಮ್ಮ ಅಗ್ರಿಸ್ಕ್ಯಾನ್ ಡಿಜಿಟಲ್ ಕೃಷಿ ತಜ್ಞ. ನಿಮ್ಮ **{c}** ಬೆಳೆಗೆ ರೋಗ, ಕೀಟ ಬಾಧೆ, ಗೊಬ್ಬರದ ಪ್ರಮಾಣ ಅಥವಾ ಬೇವಿನ ಔಷಧಿಯ ಬಗ್ಗೆ ಪ್ರಶ್ನೆ ಕೇಳಿ. "
                f"ನೀವು ನೇರವಾಗಿ ಮಾತನಾಡಬಹುದು ಅಥವಾ ಟೈಪ್ ಮಾಡಬಹುದು!"
            )
            suggestions = [
                f"{c} ಎಲೆ ಹಳದಿಯಾಗುತ್ತಿರುವುದಕ್ಕೆ ಕಾರಣವೇನು?",
                f"{c} ಕೀಟ ನಿವಾರಣೆಗೆ ಯಾವ ಔಷಧಿ ಸಿಂಪಡಿಸಬೇಕು?",
                "ಬೇವಿನ ಎಣ್ಣೆ ಹೇಗೆ ತಯಾರಿಸುವುದು?"
            ]

        else:
            reply = (
                f"ನಮಸ್ಕಾರ! **{c}** ಬೆಳೆ ಸಂರಕ್ಷಣಾ ಮಾಹಿತಿ:\n\n"
                f"• **ಸಾವಯವ ಪರಿಹಾರ:** {data['organic_spray']}.\n"
                f"• **ರಾಸಾಯನಿಕ ಪರಿಹಾರ:** {data['chemical_spray']}.\n"
                f"• **ನೀರಿನ ನಿರ್ವಹಣೆ:** {data['water_tip']}."
            )
            suggestions = [
                f"{c} ರೋಗ ನಿವಾರಣೆ ಹೇಗೆ?",
                f"{c} ರಸಗೊಬ್ಬರ ಪ್ರಮಾಣ ಎಷ್ಟು?",
                "ಬೇವಿನ ಎಣ್ಣೆ ಸಿಂಪಡಣೆ ಮಾಹಿತಿ"
            ]

    # ------------------ HINDI (हिन्दी) ------------------
    elif lang_code == "hi":
        if intent == "pest":
            reply = (
                f"🌾 **{c} फसल में कीट नियंत्रण की पूरी जानकारी:**\n\n"
                f"🔍 **प्रमुख कीट:** {data['pests']}.\n\n"
                f"🌿 **जैविक नियंत्रण:**\n"
                f"• 5 मिलीलीटर नीम का तेल (1500 ppm) प्रति लीटर पानी में 1 मिली शैम्पू मिलाकर सुबह छिड़कें।\n"
                f"• प्रति एकड़ 10-15 पीले और नीले चिपचिपे ट्रैप (Sticky Traps) लगाएं।\n\n"
                f"🧪 **रासायनिक नियंत्रण:**\n"
                f"• रस चूसक कीटों के लिए: **इमिडाक्लोप्रिड 17.8% SL** (0.5 मिली/लीटर)।\n"
                f"• फल/तना छेदक इल्ली के लिए: **कोराजन (Chlorantraniliprole 18.5% SC)** @ 0.3 मिली/लीटर पानी में छिड़कें।"
            )
            suggestions = [
                f"{c} के लिए नीम तेल की मात्रा क्या है?",
                f"{c} में खाद का सही समय क्या है?",
                "नजदीकी कृषि विज्ञान केंद्र कहाँ है?"
            ]

        elif intent == "symptom_yellow":
            reply = (
                f"🍂 **{c} में पत्तियां पीली पड़ने के कारण एवं उपचार:**\n\n"
                f"🔍 **कारण:**\n"
                f"1. **नाइट्रोजन की कमी:** निचली पत्तियां पीली पड़ रही हैं तो यह पोषक तत्व की कमी है।\n"
                f"2. **खेत में जलभराव:** जड़ों में पानी रुकने से जड़ सड़न होती है और पत्तियां पीली हो जाती हैं।\n\n"
                f"✅ **उपचार:**\n"
                f"• **NPK 19:19:19 घुलनशील खाद:** 5 ग्राम प्रति लीटर पानी में मिलाकर पत्तियों पर स्प्रे करें।\n"
                f"• जिंक सल्फेट 2 ग्राम/लीटर का छिड़काव करें और खेत से अतिरिक्त पानी तुरंत निकालें।"
            )
            suggestions = [
                f"{c} के लिए खाद का शेड्यूल क्या है?",
                "जड़ सड़न के लिए कौन सी दवा डालें?",
                "नीम का तेल कैसे बनाएं?"
            ]

        elif intent == "symptom_curl":
            reply = (
                f"🍃 **{c} में पत्ती मरोड़िया रोग (Leaf Curl Virus) की रोकथाम:**\n\n"
                f"🔍 **लक्षण:** पत्तियां ऊपर या नीचे की ओर मुड़ जाती हैं और पौधा बौना रह जाता है।\n"
                f"कारण: सफेद मक्खी (Whitefly) और थ्रिप्स द्वारा वायरस का प्रसार।\n\n"
                f"🌿 **जैविक उपाय:** नीम का तेल 5 मिली/लीटर + खट्टी छाछ (50 मिली/लीटर) का स्प्रे करें।\n"
                f"🧪 **रासायनिक उपाय:** डायाफेन्थियूरॉन 50% WP (1.2 ग्राम/लीटर) या इमिडाक्लोप्रिड (0.5 मिली/लीटर) छिड़कें।"
            )
            suggestions = [
                f"{c} के लिए चिपचिपे ट्रैप कहाँ मिलेंगे?",
                "दवा की सही मात्रा क्या है?",
                "नजदीकी कृषि केंद्र कहाँ है?"
            ]

        elif intent in ["symptom_spots", "symptom_mildew"]:
            reply = (
                f"🎯 **{c} में पत्ती धब्बा एवं झुलसा रोग (Blight / Spot):**\n\n"
                f"🔍 **रोगजनक:** {data['pathogen']}.\n\n"
                f"🌿 **जैविक उपचार:** ट्राइकोडर्मा विरिडी (10 ग्राम प्रति लीटर पानी) जड़ में दें और पत्तियों पर स्प्रे करें।\n"
                f"🧪 **रासायनिक उपचार:** **मैंकोजेब 75% WP (Indofil M-45)** @ 2.5 ग्राम प्रति लीटर पानी में मिलाकर सुबह छिड़कें।"
            )
            suggestions = [
                f"{c} के लिए मैंकोजेब की मात्रा?",
                "जैविक उपचार कैसे करें?",
                "नजदीकी किसान केंद्र कहाँ है?"
            ]

        elif intent == "fertilizer":
            reply = (
                f"🌱 **{c} के लिए संतुलित उर्वरक एवं खाद प्रबंधन:**\n\n"
                f"1. **बुवाई के समय:** 5-8 टन सड़ी गोबर खाद + डीएपी 50 किलो + पोटाश 25 किलो प्रति एकड़।\n"
                f"2. **वानस्पतिक वृद्धि:** यूरिया 25 किलो प्रति एकड़ टॉप ड्रेसिंग। साथ में NPK 19:19:19 (5 ग्राम/लीटर) का छिड़काव।\n"
                f"3. **फूल और फल अवस्था:** पोटेशियम नाइट्रेट (13-0-45) 5 ग्राम/लीटर + बोरॉन 1 ग्राम/लीटर स्प्रे करें।"
            )
            suggestions = [
                f"{c} में 19:19:19 कब डालना चाहिए?",
                "जीवामृत कैसे तैयार करें?",
                "सरकारी केंद्र से खाद कैसे लें?"
            ]

        elif intent == "organic":
            reply = (
                f"🌿 **{c} के लिए प्रामाणिक जैविक तरीके:**\n\n"
                f"1. **नीम तेल स्प्रे:** 5 मिली नीम तेल (1500 ppm) + 1 मिली तरल साबुन 1 लीटर गुनगुने पानी में मिलाकर सुबह या शाम स्प्रे करें।\n"
                f"2. **जीवामृत विधि:** 10 किलो गाय का गोबर, 10 लीटर गोमूत्र, 2 किलो गुड़, 2 किलो बेसन और मुट्ठी भर मिट्टी 200 लीटर पानी में 48 घंटे रखें। खेत में सिंचाई के साथ दें।"
            )
            suggestions = [
                f"{c} में रासायनिक दवा की जरूरत है क्या?",
                "जीवामृत कितने दिन में डालना चाहिए?",
                "कृषि विज्ञान केंद्र कहाँ है?"
            ]

        elif intent == "symptom_wilt":
            reply = (
                f"🥀 **{c} में उकठा रोग एवं जड़ सड़न (Wilt & Root Rot) का पक्का इलाज:**\n\n"
                f"🔍 **लक्षण:** खेत में पर्याप्त नमी होने पर भी पौधे अचानक मुरझा जाते हैं। तना चीरने पर अंदर भूरा रंग दिखता है।\n\n"
                f"✅ **तत्काल नियंत्रण:**\n"
                f"1. **कॉपर ऑक्सीक्लोराइड 50% WP (COC):** 3 ग्राम प्रति लीटर पानी में घोलकर ग्रसित पौधों की जड़ों के पास अच्छी तरह डालें (Soil Drenching)।\n"
                f"2. ट्राइकोडर्मा 10 ग्राम प्रति लीटर पानी में जड़ में दें।\n"
                f"3. खेत से पानी निकासी तुरंत सुनिश्चित करें।"
            )
            suggestions = [
                "कॉपर ऑक्सीक्लोराइड का उपयोग कैसे करें?",
                f"{c} में सिंचाई का सही तरीका",
                "नजदीकी किसान सेवा केंद्र"
            ]

        elif intent == "symptom_drop":
            reply = (
                f"🌸 **{c} में फूल एवं फल झड़ने से रोकने के उपाय:**\n\n"
                f"🔍 **कारण:** अत्यधिक तापमान, पानी का तनाव या बोरॉन पोषक तत्व की कमी।\n\n"
                f"✅ **उपचार:**\n"
                f"• **बोरॉन 20%:** 1.5 ग्राम प्रति लीटर पानी में मिलाकर फूल आने पर छिड़कें।\n"
                f"• **प्लानोफिक्स:** 4.5 लीटर पानी में 1 मिली मिलाकर स्प्रे करने से फूल झड़ना तुरंत रुकता है।"
            )
            suggestions = [
                f"{c} में फूल आने पर कौन सी खाद डालें?",
                "बोरॉन स्प्रे की सही मात्रा?",
                "नजदीकी कृषि विज्ञान केंद्र"
            ]

        elif intent in ["chemical_dosage", "dosage"]:
            reply = (
                f"🧪 **{c} के लिए अनुशंसित दवा की मात्रा (Dosage):**\n\n"
                f"• **फफूंदनाशक:** मैंकोजेब 75% WP @ 2.5 ग्राम प्रति लीटर (500 ग्राम प्रति 200 लीटर पानी/एकड़)।\n"
                f"• **कीटनाशक:** इमिडाक्लोप्रिड 17.8% SL @ 0.5 मिली प्रति लीटर पानी।\n\n"
                f"⚠️ **सावधानी:** छिड़काव के समय मास्क और दस्ताने पहनें। तुड़ाई से 7 दिन पूर्व दवा बंद रखें।"
            )
            suggestions = [
                f"{c} के जैविक विकल्प क्या हैं?",
                "दवा छिड़कने का सही समय क्या है?",
                "नजदीकी डीलर की दुकान"
            ]

        elif intent == "irrigation":
            reply = (
                f"💧 **{c} फसल के लिए जल प्रबंधन एवं सिंचाई दिशानिर्देश:**\n\n"
                f"• **सिंचाई विधि:** {data['water_tip']}\n"
                f"• पत्तियों पर फव्वारे से सीधे पानी न डालें, नमी से फफूंद तेजी से फैलती है।\n"
                f"• फूल और फल बनने के समय खेत में नमी बनाए रखें।\n"
                f"• बारिश के दिनों में जलभराव न होने दें।"
            )
            suggestions = [
                f"{c} में ड्रिप सिंचाई कैसे करें?",
                "जड़ सड़न के लक्षण क्या हैं?",
                "नजदीकी कृषि केंद्र"
            ]

        elif intent == "dealers":
            reply = (
                f"🏛️ **कृषि विज्ञान केंद्र (KVK) एवं सरकारी किसान केंद्र:**\n\n"
                f"• नजदीकी किसान सेवा केंद्र या KVK से प्रमाणित बीज और सब्सिडी वाली दवाएं प्राप्त करें।\n"
                f"• किसान कॉल सेंटर टोल-फ्री नंबर: **1800-180-1551**.\n"
                f"• ऐप में **'Remedy Dealers'** टैब से अपने पास की दुकानों का नंबर देखें।"
            )
            suggestions = [
                f"{c} दवा की कीमत क्या है?",
                "सब्सिडी के बीज कब मिलेंगे?",
                "नजदीकी केंद्र का पता"
            ]

        elif intent in ["prevention", "prevent"]:
            reply = (
                f"🛡️ **{c} फसल में रोग रोकथाम एवं बचाव के उपाय (Prevention):**\n\n"
                f"1. **खेत की स्वच्छता:** फसल चक्र अपनाएं। ग्रसित पत्तियों और फलों को तुरंत तोड़कर खेत से दूर नष्ट करें।\n"
                f"2. **जल निकासी:** खेत में जलभराव बिल्कुल न होने दें, जड़ों तक हवा पहुंचना जरूरी है।\n"
                f"3. **बीजोपचार:** बुवाई पूर्व ट्राइकोडर्मा (10 ग्राम/किलो बीज) से उपचार करें। खेत में 15 पीले-नीले चिपचिपे ट्रैप लगाएं।\n"
                f"4. **नियमित स्प्रे:** रोग आने से पहले ही हर 15 दिन में नीम तेल 5 मिली/लीटर का छिड़काव करें।"
            )
            suggestions = [
                f"{c} का बीजोपचार कैसे करें?",
                f"{c} में नीम तेल स्प्रे की मात्रा",
                "नजदीकी कृषि विज्ञान केंद्र"
            ]

        elif intent == "conversational":
            reply = (
                f"नमस्ते! मैं आपका एग्रीस्कैन कृषि डॉक्टर हूँ। आपकी **{c}** फसल में रोग, कीट, खाद या दवा की मात्रा के बारे में पूछें। "
                f"आप बोलकर भी पूछ सकते हैं और लिखकर भी!"
            )
            suggestions = [
                f"{c} की पत्तियां पीली क्यों हो रही हैं?",
                f"{c} में कीट के लिए कौन सी दवा डालें?",
                "नीम का तेल कैसे बनाएं?"
            ]

        else:
            reply = (
                f"नमस्ते! **{c}** फसल सुरक्षा दिशानिर्देश:\n\n"
                f"• **जैविक उपाय:** {data['organic_spray']}.\n"
                f"• **रासायनिक उपाय:** {data['chemical_spray']}.\n"
                f"• **सिंचाई सुझाव:** {data['water_tip']}."
            )
            suggestions = [
                f"{c} के लिए सही मात्रा क्या है?",
                f"{c} खाद प्रबंधन कैसे करें?",
                "जैविक उपचार की विधि"
            ]

    # ------------------ TAMIL (தமிழ்) ------------------
    elif lang_code == "ta":
        if intent == "pest":
            reply = (
                f"🌾 **{c} பயிரில் பூச்சி கட்டுப்பாடு வழிகாட்டுதல்:**\n\n"
                f"🔍 **தாக்கும் பூச்சிகள்:** {data['pests']}.\n\n"
                f"🌿 **இயற்கை முறை:**\n"
                f"• ஒரு லிட்டர் தண்ணீருக்கு **5 மி.லி வேப்பெண்ணெய் (1500 ppm)** மற்றும் 1 மி.லி சோப்பு கரைசல் கலந்து தெளிக்கவும்.\n"
                f"• ஏக்கருக்கு 10-15 மஞ்சள் மற்றும் நீல வண்ண ஒட்டும் பொறிகளை அமைக்கவும்.\n\n"
                f"🧪 **இரசாயன முறை:**\n"
                f"• சாறு உறிஞ்சும் பூச்சிகளுக்கு: **இமிடாக்ளோபிரிட் 17.8% SL** (0.5 மி.லி/லிட்டர்).\n"
                f"• காய்ப்புழுவிற்கு: **குளோரான்ட்ரானிலிப்ரோல் 18.5% SC** (0.3 மி.லி/லிட்டர்)."
            )
            suggestions = [
                f"{c} வேப்பெண்ணெய் தெளிக்கும் அளவு?",
                f"{c} உர அளவு என்ன?",
                "அருகிலுள்ள உழவர் மையம் எங்குள்ளது?"
            ]
        elif intent == "symptom_yellow":
            reply = (
                f"🍂 **{c} பயிரில் இலைகள் மஞ்சள் நிறமாக மாறுவதற்கு காரணங்கள் & தீர்வு:**\n\n"
                f"• **தழைச்சத்து (நைட்ரஜன்) குறைபாடு:** அடி இலைகள் மஞ்சளானால் ஊட்டச்சத்து குறைபாடு.\n"
                f"• **தீர்வு:** 19:19:19 நீரில் கரையும் உரம் (5 கிராம்/லிட்டர்) மற்றும் ஜிங்க் சல்பேட் (2 கிராம்/லிட்டர்) இலைகளில் தெளிக்கவும்.\n"
                f"• வயலில் தண்ணீர் தேங்காமல் வடிகால் வசதி செய்யவும்."
            )
            suggestions = [
                f"{c} உர மேலாண்மை எப்படி?",
                "வேர் அழுகல் நோய்க்கு மருந்து என்ன?",
                "வேப்பெண்ணெய் தயாரிப்பது எப்படி?"
            ]
        elif intent in ["symptom_spots", "symptom_mildew"]:
            reply = (
                f"🎯 **{c} இலைப்புள்ளி மற்றும் கருகல் நோய் (Blight / Spot):**\n\n"
                f"• **இயற்கை தீர்வு:** டிரைக்கோடெர்மா விரிடி (10 கிராம்/லிட்டர்) வேர் பகுதியில் ஊற்றவும்.\n"
                f"• **இரசாயன தீர்வு:** **மேன்கோசெப் 75% WP** ஒரு லிட்டர் தண்ணீருக்கு 2.5 கிராம் கலந்து காலை வேளையில் தெளிக்கவும்."
            )
            suggestions = [
                f"{c} மேன்கோசெப் மருந்து அளவு என்ன?",
                "இயற்கை பூச்சிக்கொல்லி எது?",
                "அருகிலுள்ள வேளாண் மையம் எங்குள்ளது?"
            ]
        elif intent == "fertilizer":
            reply = (
                f"🌱 **{c} பயிருக்கான உர மேலாண்மை:**\n\n"
                f"• அடியுரம்: ஏக்கருக்கு 5 டன் மக்கிய தொழு உரம் + டி.ஏ.பி 50 கிலோ + பொட்டாஷ் 25 கிலோ.\n"
                f"• 30 ஆம் நாள்: யூரியா 25 கிலோ மேலுரமாக இடவும். 19:19:19 உரம் 5 கிராம்/லிட்டர் தெளிக்கவும்."
            )
            suggestions = [
                f"{c} உரம் இடும் காலம்?",
                "ஜீவாமிர்தம் தயாரிப்பது எப்படி?",
                "வேளாண் விரிவாக்க மையம்"
            ]
        else:
            reply = (
                f"வணக்கம்! **{c}** பயிர் பாதுகாப்பு ஆலோசனை:\n\n"
                f"• **இயற்கை முறை:** {data['organic_spray']}.\n"
                f"• **இரசாயன முறை:** {data['chemical_spray']}.\n"
                f"• **பாசன முறை:** {data['water_tip']}."
            )
            suggestions = [
                f"{c} பூச்சி கட்டுப்பாடு எப்படி?",
                f"{c} மருந்து அளவு என்ன?",
                "உழவர் மையம் எங்குள்ளது?"
            ]

    # ------------------ MALAYALAM (മലയാളം) ------------------
    elif lang_code == "ml":
        if intent == "pest":
            reply = (
                f"🌾 **{c} വിളയിലെ കീടനിയന്ത്രണ മാർഗ്ഗങ്ങൾ:**\n\n"
                f"🔍 **പ്രധാന കീടങ്ങൾ:** {data['pests']}.\n\n"
                f"🌿 **ജൈവ നിയന്ത്രണം:**\n"
                f"• ഒരു ലിറ്റർ ചെറുചൂടുള്ള വെള്ളത്തിൽ **5 മി.ലി വേപ്പെണ്ണ (1500 ppm)**, 1 മി.ലി സോപ്പ് ലായനി ചേർത്ത് അതിരാവിലെ തളിക്കുക.\n"
                f"• ഏക്കറിന് 10-15 മഞ്ഞ, നീല പശക്കെണികൾ സ്ഥാപിക്കുക.\n\n"
                f"🧪 **രാസ നിയന്ത്രണം:**\n"
                f"• നീരൂറ്റിക്കുടിക്കുന്ന കീടങ്ങൾക്ക്: **ഇമിഡാക്ലോപ്രിഡ് 17.8% SL** (0.5 മി.ലി/ലിറ്റർ).\n"
                f"• കായ് തുരപ്പൻ പുഴുക്കൾക്ക്: **ക്ലോറാൻട്രാനിലിപ്രോൾ 18.5% SC** (0.3 മി.ലി/ലിറ്റർ)."
            )
            suggestions = [
                f"{c} വേപ്പെണ്ണ സ്പ്രേ അളവ്?",
                f"{c} വളപ്രയോഗം എങ്ങനെ?",
                "അടുത്തുള്ള കൃഷിഭവൻ എവിടെയാണ്?"
            ]
        elif intent == "symptom_yellow":
            reply = (
                f"🍂 **{c} ഇലകൾ മഞ്ഞനിറമാകാനുള്ള കാരണങ്ങളും പരിഹാരവും:**\n\n"
                f"• **നൈട്രജൻ കുറവ്:** താഴത്തെ ഇലകൾ മഞ്ഞനിറമായാൽ പോഷകക്കുറവാണ്.\n"
                f"• **പരിഹാരം:** NPK 19:19:19 വെള്ളത്തിൽ ലയിക്കുന്ന വളം (5 ഗ്രാം/ലിറ്റർ), സിങ്ക് സൾഫേറ്റ് (2 ഗ്രാം/ലിറ്റർ) ഇലകളിൽ തളിക്കുക.\n"
                f"• വേരുകളിൽ വെള്ളം കെട്ടിനിൽക്കാതെ ഡ്രെയിനേജ് ഉറപ്പാക്കുക."
            )
            suggestions = [
                f"{c} വളം ചെയ്യുന്ന സമയം?",
                "വേരുചീയലിന് മരുന്ന് എന്താണ്?",
                "വേപ്പെണ്ണ തയ്യാറാക്കുന്ന വിധം?"
            ]
        elif intent in ["symptom_spots", "symptom_mildew"]:
            reply = (
                f"🎯 **{c} ഇലപ്പുള്ളി, കുമിൾ രോഗങ്ങൾ (Blight / Spot):**\n\n"
                f"• **ജൈവ രീതി:** ട്രൈക്കോഡെർമ വിരിഡെ (10 ഗ്രാം/ലിറ്റർ) വേരുകളിൽ ഒഴിക്കുക.\n"
                f"• **രാസ രീതി:** **മാങ്കോസെബ് 75% WP** ലിറ്ററിന് 2.5 ഗ്രാം ചേർത്ത് രാവിലെ തളിക്കുക."
            )
            suggestions = [
                f"{c} മാങ്കോസെബ് അളവ് എത്ര?",
                "ജൈവ കീടനാശിനി ഏതാണ്?",
                "കൃഷിഭവൻ എവിടെയാണ്?"
            ]
        elif intent == "fertilizer":
            reply = (
                f"🌱 **{c} വിളയ്ക്കുള്ള സമഗ്ര വളപ്രയോഗം:**\n\n"
                f"• അടിവളം: ഏക്കറിന് 5 ടൺ ഉണങ്ങിയ ചാണകപ്പൊടി + ഡി.എ.പി 50 കി.ഗ്രാം + പൊട്ടാഷ് 25 കി.ഗ്രാം.\n"
                f"• വളർച്ചാ ഘട്ടത്തിൽ: യൂറിയ മേൽവളമായി നൽകുക. NPK 19:19:19 സ്പ്രേ ചെയ്യുക."
            )
            suggestions = [
                f"{c} വളം ഇടേണ്ട സമയം?",
                "ജീവാമൃതം ഉണ്ടാക്കുന്ന വിധം?",
                "കൃഷി കേന്ദ്രം"
            ]
        else:
            reply = (
                f"നമസ്കാരം! **{c}** വിള ആരോഗ്യ സംരക്ഷണ നിർദ്ദേശങ്ങൾ:\n\n"
                f"• **ജൈവ നിയന്ത്രണം:** {data['organic_spray']}.\n"
                f"• **രാസ നിയന്ത്രണം:** {data['chemical_spray']}.\n"
                f"• **നന രീതി:** {data['water_tip']}."
            )
            suggestions = [
                f"{c} കീടനിയന്ത്രണം എങ്ങനെ?",
                f"{c} മരുന്ന് അളവ് എത്ര?",
                "കൃഷിഭവൻ എവിടെയാണ്?"
            ]

    # ------------------ MARATHI (मराठी) ------------------
    elif lang_code == "mr":
        if intent == "pest":
            reply = (
                f"🌾 **{c} पिकातील कीड नियंत्रण सविस्तर माहिती:**\n\n"
                f"🔍 **प्रमुख कीटक:** {data['pests']}.\n\n"
                f"🌿 **सेंद्रिय उपाय:**\n"
                f"• प्रति लिटर पाण्यात **५ मिली निंबोळी अर्क (1500 ppm)** आणि १ मिली लिक्विड सोप मिसळून सकाळी फवारणी करा.\n"
                f"• एकरी १०-१५ पिवळे व निळे चिकट सापळे (Sticky Traps) लावा.\n\n"
                f"🧪 **रासायनिक उपाय:**\n"
                f"• रस शोषणाऱ्या किडींसाठी: **इमिडाक्लोप्रिड 17.8% SL** (०.५ मिली/लिटर).\n"
                f"• फळ/खोड किडींसाठी: **कोराजन (Chlorantraniliprole 18.5% SC)** (०.३ मिली/लिटर)."
            )
            suggestions = [
                f"{c} साठी निंबोळी तेल प्रमाण?",
                f"{c} खतांचे वेळापत्रक काय?",
                "जवळचे कृषी विज्ञान केंद्र कोठे आहे?"
            ]
        elif intent == "symptom_yellow":
            reply = (
                f"🍂 **{c} पाने पिवळी पडण्याची कारणे व उपाय:**\n\n"
                f"• **कारणे:** नत्राची (Nitrogen) कमतरता किंवा शेतात साचलेले पाणी.\n"
                f"• **उपाय:** पाण्यात विरघळणारे NPK 19:19:19 खत (५ ग्रॅम/लिटर) आणि झिंक सल्फेट (२ ग्रॅम/लिटर) फवारा.\n"
                f"• शेतातील अतिरिक्त पाण्याचा निचरा त्वरित करा."
            )
            suggestions = [
                f"{c} खतांची मात्रा किती द्यावी?",
                "मूळ कुज रोगावर उपाय काय?",
                "निंबोळी तेल कसे बनवावे?"
            ]
        elif intent in ["symptom_spots", "symptom_mildew"]:
            reply = (
                f"🎯 **{c} वरील करपा व पानावरील ठिपके (Blight / Spot):**\n\n"
                f"• **सेंद्रिय उपाय:** ट्रायकोडर्मा व्हिरिडी (१० ग्रॅम/लिटर) मुळाशी टाका व फवारा.\n"
                f"• **रासायनिक उपाय:** **मॅन्कोझेब 75% WP** २.۵ ग्रॅम प्रति लिटर पाण्यात मिसळून सकाळी फवारा."
            )
            suggestions = [
                f"{c} मॅन्कोझेब फवारणी प्रमाण?",
                "सेंद्रिय बुरशीनाशक कोणते?",
                "कृषी सेवा केंद्र"
            ]
        elif intent == "fertilizer":
            reply = (
                f"🌱 **{c} पिकासाठी खत व्यवस्थापन:**\n\n"
                f"• लागवडीच्या वेळी: एकरी ५ टन शेणखत + डीएपी ५० किलो + पोटॅश २५ किलो.\n"
                f"• वाढीच्या अवस्थेत: युरिया २५ किलो वरखत म्हणून द्या. 19:19:19 ची फवारणी करा."
            )
            suggestions = [
                f"{c} खत देण्याची वेळ?",
                "जीवामृत कसे तयार करावे?",
                "कृषी केंद्र"
            ]
        else:
            reply = (
                f"नमस्कार! **{c}** पीक संरक्षण सल्ला:\n\n"
                f"• **सेंद्रिय फवारणी:** {data['organic_spray']}.\n"
                f"• **रासायनिक फवारणी:** {data['chemical_spray']}.\n"
                f"• **पाणी व्यवस्थापन:** {data['water_tip']}."
            )
            suggestions = [
                f"{c} किडींचा बंदोबस्त कसा करावा?",
                f"{c} औषधाचे प्रमाण किती?",
                "कृषी विज्ञान केंद्र"
            ]

    # ------------------ GUJARATI (ગુજરાતી) ------------------
    elif lang_code == "gu":
        if intent == "pest":
            reply = (
                f"🌾 **{c} પાકમાં જીવાત નિયંત્રણની સંપૂર્ણ માહિતી:**\n\n"
                f"🔍 **મુખ્ય જીવાતો:** {data['pests']}.\n\n"
                f"🌿 **ઓર્ગેનિક નિયંત્રણ:**\n"
                f"• પ્રતિ લીટર પાણીમાં **૫ મિલી લીમડાનું તેલ (1500 ppm)** અને ૧ મિલી પ્રવાહી સાબુ મેળવીને સવારે છંટકાવ કરો.\n"
                f"• એકર દીઠ ૧૨-૧૫ પીળા અને વાદળી ચીકણા ટ્રેપ (Sticky Traps) લગાવો.\n\n"
                f"🧪 **રાસાયણિક નિયંત્રણ:**\n"
                f"• ચૂસિયા પ્રકારની જીવાતો માટે: **ઈમિડાક્લોપ્રિડ 17.8% SL** (૦.૫ મિલી/લીટર).\n"
                f"• ઈયળો માટે: **કોરાજન (Chlorantraniliprole 18.5% SC)** (૦.૩ મિલી/લીટર)."
            )
            suggestions = [
                f"{c} માટે લીમડાના તેલનું પ્રમાણ?",
                f"{c} ખાતરનું શિડ્યુલ શું છે?",
                "નજીકનું કેવીકે (KVK) ક્યાં છે?"
            ]
        elif intent == "symptom_yellow":
            reply = (
                f"🍂 **{c} પાંદડા પીળા પડવાના કારણો અને ઉપાય:**\n\n"
                f"• **કારણ:** નાઇટ્રોજનની ઉણપ અથવા જમીનમાં વધુ પડતો ભેજ/પાણીનો ભરાવો.\n"
                f"• **ઉપાય:** NPK 19:19:19 ખાતર (૫ ગ્રામ/લીટર) અને ઝિંક સલ્ફેટ (૨ ગ્રામ/લીટર) નો છંટકાવ કરો.\n"
                f"• ખેતરમાંથી વધારાના પાણીનો નિકાલ તાત્કાલિક કરો."
            )
            suggestions = [
                f"{c} ખાતર વ્યવસ્થાપન?",
                "મૂળના સડા માટે દવા?",
                "લીમડાનું તેલ કેવી રીતે વાપરવું?"
            ]
        else:
            reply = (
                f"નમસ્તે! **{c}** પાક સંરક્ષણ માર્ગદર્શન:\n\n"
                f"• **ઓર્ગેનિક ઉપચાર:** {data['organic_spray']}.\n"
                f"• **રાસાયણિક ઉપચાર:** {data['chemical_spray']}.\n"
                f"• **પિયત વ્યવસ્થા:** {data['water_tip']}."
            )
            suggestions = [
                f"{c} જીવાત નિયંત્રણ કેવી રીતે કરવું?",
                f"{c} દવાની માત્રા કેટલી?",
                "ખેડૂત સહાય કેન્દ્ર"
            ]

    # ------------------ PUNJABI (ਪੰਜਾਬੀ) ------------------
    elif lang_code == "pa":
        if intent == "pest":
            reply = (
                f"🌾 **{c} ਫ਼ਸਲ ਵਿੱਚ ਕੀੜਿਆਂ ਦੀ ਰੋਕਥਾਮ:**\n\n"
                f"🔍 **ਮੁੱਖ ਕੀੜੇ:** {data['pests']}.\n\n"
                f"🌿 **ਜੈਵਿਕ ਰੋਕਥਾਮ:**\n"
                f"• **5 ਮਿ.ਲੀ. ਨਿੰਮ ਦਾ ਤੇਲ (1500 ppm)** ਪ੍ਰਤੀ ਲੀਟਰ ਪਾਣੀ ਵਿੱਚ ਮਿਲਾ ਕੇ ਸਵੇਰੇ ਛਿੜਕਾਅ ਕਰੋ।\n"
                f"• ਪ੍ਰਤੀ ਏਕੜ 15 ਪੀਲੇ ਚਿਪਚਿਪੇ ਟਰੈਪ ਲਗਾਓ।\n\n"
                f"🧪 **ਰਸਾਇਣਕ ਰੋਕਥਾਮ:**\n"
                f"• ਰਸ ਚੂਸਣ ਵਾਲੇ ਕੀੜਿਆਂ ਲਈ: **ਇਮੀਡਾਕਲੋਪ੍ਰਿਡ 17.8% SL** (0.5 ਮਿ.ਲੀ./ਲੀਟਰ)।\n"
                f"• ਸੁੰਡੀ ਲਈ: **ਕੋਰਾਜਨ (Chlorantraniliprole 18.5% SC)** (0.3 ਮਿ.ਲੀ./ਲੀਟਰ)।"
            )
            suggestions = [
                f"{c} ਲਈ ਨਿੰਮ ਦੇ ਤੇਲ ਦੀ ਮਾਤਰਾ?",
                f"{c} ਲਈ ਖਾਦ ਦਾ ਸਮਾਂ?",
                "ਨੇੜਲਾ ਕ੍ਰਿਸ਼ੀ ਵਿਗਿਆਨ ਕੇਂਦਰ ਕਿੱਥੇ ਹੈ?"
            ]
        elif intent == "symptom_yellow":
            reply = (
                f"🍂 **{c} ਪੱਤੇ ਪੀਲੇ ਪੈਣ ਦੇ ਕਾਰਨ ਅਤੇ ਹੱਲ:**\n\n"
                f"• **ਕਾਰਨ:** ਨਾਈਟ੍ਰੋਜਨ ਦੀ ਘਾਟ ਜਾਂ ਖੇਤ ਵਿੱਚ ਪਾਣੀ ਖੜ੍ਹਾ ਹੋਣਾ।\n"
                f"• **ਹੱਲ:** ਘੁਲਣਸ਼ੀਲ NPK 19:19:19 (5 ਗ੍ਰਾਮ/ਲੀਟਰ) ਅਤੇ ਜ਼ਿੰਕ ਸਲਫੇਟ (2 ਗ੍ਰਾਮ/ਲੀਟਰ) ਦਾ ਛਿੜਕਾਅ ਕਰੋ।\n"
                f"• ਖੇਤ ਵਿੱਚੋਂ ਵਾਧੂ ਪਾਣੀ ਤੁਰੰਤ ਕੱਢੋ।"
            )
            suggestions = [
                f"{c} ਖਾਦ ਪ੍ਰਬੰਧਨ?",
                "ਜੜ੍ਹ ਗਲਣ ਦਾ ਇਲਾਜ?",
                "ਨਿੰਮ ਤੇਲ ਸਪਰੇਅ"
            ]
        else:
            reply = (
                f"ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ! **{c}** ਫ਼ਸਲ ਸੁਰੱਖਿਆ ਸਲਾਹ:\n\n"
                f"• **ਜੈਵਿਕ ਤਰੀਕਾ:** {data['organic_spray']}.\n"
                f"• **ਰਸਾਇਣਕ ਤਰੀਕਾ:** {data['chemical_spray']}.\n"
                f"• **ਸਿੰਚਾਈ ਪ੍ਰਬੰਧ:** {data['water_tip']}."
            )
            suggestions = [
                f"{c} ਕੀੜਿਆਂ ਦੀ ਰੋਕਥਾਮ?",
                f"{c} ਦਵਾਈ ਦੀ ਮਾਤਰਾ?",
                "ਕਿਸਾਨ ਸਹਾਇਤਾ ਕੇਂਦਰ"
            ]

    # ------------------ BENGALI (বাংলা) ------------------
    elif lang_code == "bn":
        if intent == "pest":
            reply = (
                f"🌾 **{c} ফসলে পোকা দমন ও প্রতিকার:**\n\n"
                f"🔍 **প্রধান ক্ষতিকর পোকা:** {data['pests']}.\n\n"
                f"🌿 **জৈব নিয়ন্ত্রণ:**\n"
                f"• প্রতি লিটার জলে **৫ মিলি নিম তেল (1500 ppm)** এবং ১ মিলি তরল সাবান মিশিয়ে সকালে স্প্রে করুন।\n"
                f"• একরে ১২-১৫টি হলুদ আঠালো ফাঁদ (Sticky Traps) স্থাপন করুন।\n\n"
                f"🧪 **রাসায়নিক নিয়ন্ত্রণ:**\n"
                f"• শোষক পোকার জন্য: **ইমিডাক্লোপ্রিড 17.8% SL** (০.৫ মিলি/লিটার)।\n"
                f"• ফল ও কাণ্ড ছিদ্রকারী পোকার জন্য: **কোরাজন (Chlorantraniliprole 18.5% SC)** (০.৩ মিলি/লিটার)।"
            )
            suggestions = [
                f"{c} এর নিম তেলের মাত্রা কত?",
                f"{c} সারের সময়সূচি কী?",
                "নিকটস্থ কৃষি বিজ্ঞান কেন্দ্র কোথায়?"
            ]
        elif intent == "symptom_yellow":
            reply = (
                f"🍂 **{c} পাতা হলুদ হয়ে যাওয়ার কারণ ও প্রতিকার:**\n\n"
                f"• **কারণ:** নাইট্রোজেনের ঘাটতি বা জমিতে অতিরিক্ত জল জমে থাকা।\n"
                f"• **প্রতিকার:** জলে দ্রবণীয় NPK 19:19:19 (৫ গ্রাম/লিটার) এবং জিঙ্ক সালফেট (২ গ্রাম/লিটার) স্প্রে করুন।\n"
                f"• জমি থেকে অতিরিক্ত জল নিষ্কাশনের ব্যবস্থা করুন।"
            )
            suggestions = [
                f"{c} সার প্রয়োগের নিয়ম?",
                "শিকড় পচা রোগের চিকিৎসা?",
                "পটাশ সারের প্রয়োজনীয়তা?"
            ]
        else:
            reply = (
                f"নমস্কার! **{c}** ফসল সুরক্ষার নির্দেশিকা:\n\n"
                f"• **জৈব পদ্ধতি:** {data['organic_spray']}.\n"
                f"• **রাসায়নিক পদ্ধতি:** {data['chemical_spray']}.\n"
                f"• **জল নিষ্কাশন:** {data['water_tip']}."
            )
            suggestions = [
                f"{c} রোগের প্রতিকার?",
                f"{c} ওষুধের সঠিক মাত্রা?",
                "নিকটস্থ কৃষি বিজ্ঞান কেন্দ্র"
            ]

    # ------------------ ODIA (ଓଡ଼ିଆ) ------------------
    elif lang_code == "or":
        if intent == "pest":
            reply = (
                f"🌾 **{c} ଫସଲରେ ପୋକ ନିୟନ୍ତ୍ରଣ ଓ ପ୍ରତିକାର:**\n\n"
                f"🔍 **ମୁଖ୍ୟ କ୍ଷତିକାରକ ପୋକ:** {data['pests']}.\n\n"
                f"🌿 **ଜୈବିକ ନିୟନ୍ତ୍ରଣ:**\n"
                f"• ପ୍ରତି ଲିଟର ପାଣିରେ **୫ ମିଲି ନିମ୍ବ ତେଲ (1500 ppm)** ଏବଂ ୧ ମିଲି ତରଳ ସାବୁନ ମିଶାଇ ସକାଳେ ସିଞ୍ଚନ କରନ୍ତୁ।\n"
                f"• ଏକର ପିଛା ୧୨-୧୫ଟି ହଳଦିଆ ଅଠାଳିଆ ଫାନ୍ଦ (Sticky Traps) ଲଗାନ୍ତୁ।\n\n"
                f"🧪 **ରାସାୟନିକ ନିୟନ୍ତ୍ରଣ:**\n"
                f"• ଶୋଷକ ପୋକ ପାଇଁ: **ଇମିଡାକ୍ଲୋପ୍ରିଡ୍ 17.8% SL** (୦.୫ ମିଲି/ଲିଟର)।\n"
                f"• କାଣ୍ଡ ବିନ୍ଧା ପୋକ ପାଇଁ: **କୋରାଜେନ୍ (Chlorantraniliprole 18.5% SC)** (୦.୩ ମିଲି/ଲିଟର)।"
            )
            suggestions = [
                f"{c} ନିମ୍ବ ତେଲର ମାତ୍ରା କେତେ?",
                f"{c} ଖତ ସାର ପ୍ରୟୋଗ ନିୟମ?",
                "କୃଷି ବିଜ୍ଞାନ କେନ୍ଦ୍ର"
            ]
        elif intent == "symptom_yellow":
            reply = (
                f"🍂 **{c} ପତ୍ର ହଳଦିଆ ପଡ଼ିବାର କାରଣ ଓ ପ୍ରତିକାର:**\n\n"
                f"• **କାରଣ:** ଯବକ୍ଷାରଜାନର ଅଭାବ କିମ୍ବା ଜମିରେ ଅତ୍ୟଧିକ ଜଳ ଜମି ରହିବା।\n"
                f"• **ପ୍ରତିକାର:** ପାଣିରେ ଦ୍ରବଣୀୟ NPK 19:19:19 (୫ ଗ୍ରାମ/ଲିଟର) ଏବଂ ଜିଙ୍କ ସଲଫେଟ୍ (୨ ଗ୍ରାମ/ଲିଟର) ସିଞ୍ଚନ କରନ୍ତୁ।\n"
                f"• ଜମିରୁ ଅତିରିକ୍ତ ଜଳ ନିଷ୍କାସନ ତୁରନ୍ତ କରନ୍ତୁ।"
            )
            suggestions = [
                f"{c} ସାର ପ୍ରୟୋଗ ସମୟ?",
                "ମୂଳ ସଢ଼ା ରୋଗ ପ୍ରତିକାର?",
                "ନିମ୍ବ ତେଲ ସ୍ପ୍ରେ"
            ]
        else:
            reply = (
                f"ନମସ୍କାର! **{c}** ଫସଲ ସୁରକ୍ଷା ପାଇଁ ପରାମର୍ଶ:\n\n"
                f"• **ଜୈବିକ ପଦ୍ଧତି:** {data['organic_spray']}.\n"
                f"• **ରାସାୟନିକ ପଦ୍ଧତି:** {data['chemical_spray']}.\n"
                f"• **ଜଳ ନିଷ୍କାସନ:** {data['water_tip']}."
            )
            suggestions = [
                f"{c} ପୋକ ଦମନ କିପରି କରିବେ?",
                f"{c} ଔଷଧର ସଠିକ୍ ମାତ୍ରା?",
                "କୃଷି ବିଜ୍ଞାନ କେନ୍ଦ୍ର"
            ]

    # ------------------ ASSAMESE (অসমীয়া) ------------------
    elif lang_code == "as":
        if intent == "pest":
            reply = (
                f"🌾 **{c} খেতিত কীট-পতংগ নিয়ন্ত্ৰণ আৰু প্ৰতিকাৰ:**\n\n"
                f"🔍 **প্ৰধান ক্ষতিকাৰক পোক:** {data['pests']}.\n\n"
                f"🌿 **জৈৱিক নিয়ন্ত্ৰণ:**\n"
                f"• প্ৰতি লিটাৰ পানীত **৫ মিলিলিটাৰ নিম তেল (1500 ppm)** আৰু ১ মিলি তৰল চাবোন মিহলাই পুৱা স্প্ৰে’ কৰক।\n"
                f"• একৰত ১২-১৫টা হালধীয়া আঠাযুক্ত ফান্দ (Sticky Traps) স্থাপন কৰক।\n\n"
                f"🧪 **ৰাসায়নিক নিয়ন্ত্ৰণ:**\n"
                f"• শোষক পোকৰ বাবে: **ইমিডাক্ল’প্ৰিড 17.8% SL** (০.৫ মিলিলিটাৰ/লিটাৰ)।\n"
                f"• ফল আৰু কাণ্ড বিন্ধোৱা পোকৰ বাবে: **ক’ৰাজেন (Chlorantraniliprole 18.5% SC)** (০.৩ মিলিলিটাৰ/লিটাৰ)।"
            )
            suggestions = [
                f"{c} খেতিত নিম তেলৰ মাত্ৰা?",
                f"{c} সাৰ প্ৰয়োগৰ সময়সূচী?",
                "কৃষি বিজ্ঞান কেন্দ্ৰ"
            ]
        elif intent == "symptom_yellow":
            reply = (
                f"🍂 **{c} পাত হালধীয়া হোৱাৰ কাৰণ আৰু প্ৰতিকাৰ:**\n\n"
                f"• **কাৰণ:** নাইট্ৰ’জেনৰ অভাৱ বা খেতিত অতিৰিক্ত পানী জমা হোৱা।\n"
                f"• **প্ৰতিকাৰ:** পানীত দ্ৰৱণীয় NPK 19:19:19 (৫ গ্ৰাম/লিটাৰ) আৰু জিংক ছালফেট (২ গ্ৰাম/লিটাৰ) স্প্ৰে’ কৰক।\n"
                f"• খেতিৰ পৰা অতিৰিক্ত পানী নিষ্কাশনৰ ব্যৱস্থা কৰক।"
            )
            suggestions = [
                f"{c} সাৰৰ নিয়ম?",
                "শিপা পচা ৰোগৰ চিকিৎসা?",
                "নিম তেল স্প্ৰে’"
            ]
        else:
            reply = (
                f"নমস্কাৰ! **{c}** শস্য সুৰক্ষাৰ বাবে পৰামৰ্শ:\n\n"
                f"• **জৈৱিক পদ্ধতি:** {data['organic_spray']}.\n"
                f"• **ৰাসায়নিক পদ্ধতি:** {data['chemical_spray']}.\n"
                f"• **পানী ব্যৱস্থাপনা:** {data['water_tip']}."
            )
            suggestions = [
                f"{c} পোক প্ৰতিৰোধ?",
                f"{c} ঔষধৰ সঠিক মাত্ৰা?",
                "কৃষি বিজ্ঞান কেন্দ্ৰ"
            ]

    # ------------------ URDU (اردو) ------------------
    elif lang_code == "ur":
        if intent == "pest":
            reply = (
                f"🌾 **{c} کی فصل میں کیڑوں کا تدارک اور علاج:**\n\n"
                f"🔍 **اہم نقصان دہ کیڑے:** {data['pests']}.\n\n"
                f"🌿 **نامیاتی علاج:**\n"
                f"• فی لیٹر پانی میں **5 ملی لیٹر نیم کا تیل (1500 ppm)** اور 1 ملی لیٹر صابن کا محلول ملا کر صبح کے وقت اسپرے کریں۔\n"
                f"• فی ایکڑ 12-15 پیلے چپکنے والے کارڈز لگائیں۔\n\n"
                f"🧪 **کیمیائی علاج:**\n"
                f"• رس چوسنے والے کیڑوں کے لیے: **امیڈاکلوپرڈ 17.8% SL** (0.5 ملی لیٹر/لیٹر)۔\n"
                f"• سنڈیوں کے لیے: **کوراجن (Chlorantraniliprole 18.5% SC)** (0.3 ملی لیٹر/لیٹر)۔"
            )
            suggestions = [
                f"{c} میں نیم کے تیل کی مقدار؟",
                f"{c} کھاد کا شیڈول؟",
                "قریبی زرعی دفتر"
            ]
        elif intent == "symptom_yellow":
            reply = (
                f"🍂 **{c} کے پتے پیلے ہونے کی وجوہات اور علاج:**\n\n"
                f"• **وجوہات:** نائٹروجن کی کمی یا کھیت میں زائد پانی جمع ہونا۔\n"
                f"• **علاج:** پانی میں حل پذیر NPK 19:19:19 (5 گرام/لیٹر) اور زنک سلفیٹ (2 گرام/لیٹر) کا اسپرے کریں۔\n"
                f"• کھیت سے اضافی پانی کی نکاسی فوری یقینی بنائیں۔"
            )
            suggestions = [
                f"{c} کے لیے کھاد کی مقدار؟",
                "جڑ گلنے کی دوا؟",
                "نیم کا تیل اسپرے"
            ]
        else:
            reply = (
                f"آداب! **{c}** کی فصل کے تحفظ سے متعلق مشورہ:\n\n"
                f"• **نامیاتی طریقہ:** {data['organic_spray']}.\n"
                f"• **کیمیائی طریقہ:** {data['chemical_spray']}.\n"
                f"• **آبپاشی کا طریقہ:** {data['water_tip']}."
            )
            suggestions = [
                f"{c} میں کیڑوں کا کنٹرول کیسے کریں؟",
                f"{c} کے لیے دوا کی درست مقدار؟",
                "زرعی امدادی مرکز"
            ]

    # ------------------ ENGLISH (Default) ------------------
    else:
        if intent == "pest":
            reply = (
                f"🌾 **Pest & Insect Management for {c}:**\n\n"
                f"🔍 **Primary Target Pests:** {data['pests']}.\n\n"
                f"🌿 **Organic / Biological Control:**\n"
                f"• Spray **Neem Oil 1500 ppm @ 5 ml/L** mixed with 1 ml liquid soap per liter of lukewarm water early morning.\n"
                f"• Install 12–15 yellow and blue sticky traps per acre for whiteflies and thrips.\n\n"
                f"🧪 **Targeted Chemical Control:**\n"
                f"• For sucking pests (whiteflies/aphids): **Imidacloprid 17.8% SL** @ 0.5 ml/L.\n"
                f"• For caterpillars/borers: **Chlorantraniliprole 18.5% SC (Coragen)** @ 0.3 ml/L or Emamectin Benzoate 5% SG @ 0.4 g/L.\n\n"
                f"⚠️ **Precaution:** Spray during cooler hours (6:00–9:00 AM or after 4:30 PM). Always wear gloves and mask."
            )
            suggestions = [
                f"How to prepare Neem Oil spray for {c}?",
                f"What is the fertilizer schedule for {c}?",
                "Find nearest Raitha Samparka Kendra / KVK"
            ]

        elif intent == "symptom_yellow":
            reply = (
                f"🍂 **Diagnosis & Remedy for Yellowing Leaves in {c}:**\n\n"
                f"🔍 **Probable Causes:**\n"
                f"1. **Nitrogen Deficiency:** Older lower leaves turn chlorotic/pale first.\n"
                f"2. **Waterlogging / Poor Drainage:** Roots suffocated by excess moisture cannot uptake nutrients, causing rapid yellowing.\n"
                f"3. **Viral Mosaic / Sap-sucking Insects:** Transmitted by whiteflies causing interveinal yellowing.\n\n"
                f"✅ **Actionable Treatment:**\n"
                f"• **Foliar Spray:** Dissolve 5 g of water-soluble **NPK 19:19:19** + 2 g Zinc Sulphate per liter of water and spray thoroughly.\n"
                f"• Clear furrows immediately to drain standing water from the root zone."
            )
            suggestions = [
                f"What fertilizer schedule is best for {c}?",
                f"How to cure root rot in {c}?",
                "Neem oil spray preparation guide"
            ]

        elif intent == "symptom_curl":
            reply = (
                f"🍃 **Leaf Curl Management in {c}:**\n\n"
                f"🔍 **Symptoms:** Leaf margins curl upwards into cups or twist downwards with stunted apical growth.\n"
                f"Cause: Sap-sucking thrips/mites (downward curl) or Whitefly-vectored Leaf Curl Virus (upward curl).\n\n"
                f"🌿 **Organic Steps:**\n"
                f"• Neem Oil 1500 ppm (5 ml/L) + fermented sour buttermilk spray (50 ml/L).\n"
                f"• Yellow sticky traps (15/acre) to trap whitefly vectors.\n\n"
                f"🧪 **Chemical Steps:**\n"
                f"• Diafenthiuron 50% WP @ 1.2 g/L OR Imidacloprid 17.8% SL @ 0.5 ml/L. Rogue out severely virus-infected plants."
            )
            suggestions = [
                f"Where to buy sticky traps for {c}?",
                "What is the exact chemical dosage?",
                "Nearest agricultural extension center"
            ]

        elif intent in ["symptom_spots", "symptom_mildew"]:
            reply = (
                f"🎯 **Leaf Spots & Blight Treatment for {c}:**\n\n"
                f"🔍 **Causal Pathogen:** {data['pathogen']}.\n\n"
                f"🌿 **Bio-Fungicide:**\n"
                f"• Trichoderma viride @ 10 g/L as root drench & foliar spray.\n\n"
                f"🧪 **Chemical Fungicide:**\n"
                f"• **Mancozeb 75% WP (Indofil M-45)** @ 2.5 g/L of water (500 g in 200 L water per acre).\n"
                f"• For severe progression: Azoxystrobin 18.2% + Difenoconazole 11.4% SC @ 1 ml/L."
            )
            suggestions = [
                f"What is the dosage of Mancozeb for {c}?",
                "What organic remedies work best?",
                "Where is the nearest Raitha Samparka Kendra?"
            ]

        elif intent == "symptom_wilt":
            reply = (
                f"🥀 **Wilt & Root Rot Protocol for {c}:**\n\n"
                f"🔍 **Symptoms:** Plants suddenly wilt despite adequate soil moisture; vascular bundle browning.\n\n"
                f"✅ **Immediate Action:**\n"
                f"1. **Soil Drenching:** Drench the soil around affected roots with **Copper Oxychloride 50% WP (COC)** @ 3 g/L of water.\n"
                f"2. Bio-Agent: Drench with Trichoderma harzianum @ 10 g/L.\n"
                f"3. Stop flood irrigation immediately; ensure prompt drainage."
            )
            suggestions = [
                "How to perform soil drenching properly?",
                f"Watering guide for {c}",
                "Nearest agricultural dealer"
            ]

        elif intent == "fertilizer":
            reply = (
                f"🌱 **Nutrient & Fertilizer Schedule for {c}:**\n\n"
                f"1. **Basal Dose:** Well-decomposed FYM (farmyard manure) 5–8 tons/acre + DAP 50 kg + MOP (Potash) 25 kg/acre.\n"
                f"2. **Vegetative Stage (30 Days):** Top dress Urea 25 kg/acre followed by foliar spray of **NPK 19:19:19 @ 5 g/L**.\n"
                f"3. **Flowering & Fruiting Stage:** Spray Potassium Nitrate (13:0:45) @ 5 g/L + Boron 20% @ 1 g/L to prevent flower drop.\n"
                f"4. Micronutrients: Zinc Sulphate @ 2 g/L if pale interveinal chlorosis appears."
            )
            suggestions = [
                f"When should I spray 19:19:19 on {c}?",
                "How to prepare Jeevamrutha at home?",
                "Are subsidized fertilizers available at RSK?"
            ]

        elif intent == "organic":
            reply = (
                f"🌿 **Certified Organic Practices for {c}:**\n\n"
                f"1. **Neem Oil Emulsion Formulation:**\n"
                f"• Take 1 liter of lukewarm water. Add 5 ml of Neem Oil (1500 ppm) and 1 ml of mild liquid soap. Shake vigorously until a milky emulsion forms. Spray early morning.\n\n"
                f"2. **Jeevamrutha Preparation:**\n"
                f"• Mix 10 kg native cow dung + 10 L cow urine + 2 kg jaggery + 2 kg gram flour + handful of fertile farm soil into 200 L water. Ferment for 48 hours stirring twice daily. Apply 200 L/acre through irrigation.\n\n"
                f"3. **Trichoderma viride:** 10 g/L as root drench to control soil-borne wilt pathogens."
            )
            suggestions = [
                f"Do I need chemical sprays for {c}?",
                "How often should Jeevamrutha be applied?",
                "Nearest organic seed & bio-agent center"
            ]

        elif intent == "chemical_dosage":
            reply = (
                f"🧪 **Recommended Chemical Formulations & Dosages for {c}:**\n\n"
                f"• **Fungicide (Blight/Spots):** Mancozeb 75% WP @ 2.5 g/L (500 g in 200 L water/acre).\n"
                f"• **Insecticide (Sucking Pests):** Imidacloprid 17.8% SL @ 0.5 ml/L (100 ml/acre).\n"
                f"• **Insecticide (Borers):** Chlorantraniliprole 18.5% SC @ 0.3 ml/L (60 ml/acre).\n\n"
                f"⚠️ **Safety Precautions:** Always wear rubber gloves, eye goggles, and face mask. Observe a mandatory 7-day pre-harvest waiting interval (PHI)."
            )
            suggestions = [
                f"What are the organic alternatives for {c}?",
                "What is the best time of day to spray?",
                "Locate authorized agrochemical dealers nearby"
            ]

        elif intent == "irrigation":
            reply = (
                f"💧 **Water & Irrigation Guidelines for {c}:**\n\n"
                f"• **Method:** {data['water_tip']}\n"
                f"• Avoid wetting leaves directly with sprinklers; damp foliage triggers fungal spore germination.\n"
                f"• Critical irrigation stages: flowering and fruit/grain development.\n"
                f"• Ensure clean drainage ditches to avert waterlogging during monsoon downpours."
            )
            suggestions = [
                f"How to set up drip fertigation for {c}?",
                "Symptoms of root rot from overwatering",
                "Nearest Raitha Samparka Kendra"
            ]

        elif intent == "dealers":
            reply = (
                f"🏛️ **Authorized Agricultural Input Centers & Subsidies:**\n\n"
                f"• You can procure certified seeds, subsidized bio-fertilizers, and registered agrochemicals at your nearest **Raitha Samparka Kendra (RSK)**, **Rythu Bharosa Kendra (RBK)**, or **Krishi Vigyan Kendra (KVK)**.\n"
                f"• Free Government Kisan Call Center: **1800-180-1551**.\n"
                f"• Use the **'Remedy Dealers'** tab in AgriScan to see authorized dealers mapped with phone numbers and live GPS distances."
            )
        elif intent == "symptom_drop":
            reply = (
                f"🌸 **Flower & Fruit Drop Prevention Protocol for {c}:**\n\n"
                f"🔍 **Causes:** High atmospheric heat, intermittent moisture stress, or micro-nutrient deficiency (Boron).\n\n"
                f"✅ **Recommended Corrective Action:**\n"
                f"• **Foliar Boron 20%:** Spray @ 1.5 g/L of water at the flower initiation stage.\n"
                f"• **Alpha Naphthyl Acetic Acid (Planofix):** Mix 1 ml per 4.5 liters of clean water and spray evenly over the canopy to arrest bud shedding immediately.\n"
                f"• Maintain uniform furrow soil moisture during peak bloom."
            )
            suggestions = [
                f"What fertilizer is best during flowering for {c}?",
                "What is the exact dosage of Boron spray?",
                "Locate nearest agriculture department center"
            ]

        elif intent in ["prevention", "prevent"]:
            reply = (
                f"🛡️ **Comprehensive Disease Prevention & Crop Hygiene for {c}:**\n\n"
                f"1. **Field Sanitation & Rotation:** Follow strict 3-year crop rotation. Rogue out diseased plants and burn crop residues to prevent soil spore build-up.\n"
                f"2. **Canopy & Moisture Control:** Avoid sprinkler irrigation on wet foliage. Ensure wide spacing (60 cm) for air circulation and sunlight penetration.\n"
                f"3. **Prophylactic Bio-Shield:** Treat seeds with Trichoderma viride (10 g/kg seed) before sowing. Set up 15 yellow sticky traps per acre.\n"
                f"4. **Preventive Sprays:** Apply preventative Neem Oil (1500 ppm @ 5 ml/L) every 14 days before disease symptoms appear."
            )
            suggestions = [
                f"How to treat seeds with Trichoderma for {c}?",
                f"What is the preventive Neem oil dosage?",
                "Nearest Raitha Samparka Kendra"
            ]

        elif intent == "conversational":
            reply = (
                f"Hello! I am your AgriScan Virtual Crop Doctor. I am here to help you protect and maximize your **{c}** harvest. "
                f"Ask me anything about leaf spots, pest attacks, exact chemical spray dosages, fertilizer schedules, or organic preparations. "
                f"You can type your question or use the voice chat button!"
            )
            suggestions = [
                f"Why are leaves turning yellow on my {c}?",
                f"What pest spray should I use for {c}?",
                "How to prepare Neem Oil spray?"
            ]

        else:
            reply = (
                f"Hello! Comprehensive crop health advisory for **{c}**:\n\n"
                f"• **Organic Protection:** {data['organic_spray']}.\n"
                f"• **Targeted Chemical Control:** {data['chemical_spray']}.\n"
                f"• **Water Management:** {data['water_tip']}.\n\n"
                f"Please tell me what specific symptoms you observe on your {c} (e.g. yellowing, curling, spots, or insects) so I can give you precise remedies!"
            )
            suggestions = [
                f"How to control pests in {c}?",
                f"What is the fertilizer dosage for {c}?",
                "How to prepare organic bio-pesticide?"
            ]

    return {
        "reply": reply,
        "crop": c,
        "suggestions": suggestions
    }


def detect_script_language(text: str) -> Optional[str]:
    """
    Detects Indian language script from Unicode characters.
    Ensures that when a user speaks or writes in their native script,
    the active language is automatically updated rather than falling back to English.
    """
    if not text:
        return None
    counts = {
        "te": 0, "kn": 0, "ta": 0, "ml": 0, "gu": 0,
        "pa": 0, "bn": 0, "or": 0, "ur": 0, "devanagari": 0
    }
    for char in text:
        cp = ord(char)
        if 0x0C00 <= cp <= 0x0C7F:
            counts["te"] += 1
        elif 0x0C80 <= cp <= 0x0CFF:
            counts["kn"] += 1
        elif 0x0B80 <= cp <= 0x0BFF:
            counts["ta"] += 1
        elif 0x0D00 <= cp <= 0x0D7F:
            counts["ml"] += 1
        elif 0x0A80 <= cp <= 0x0AFF:
            counts["gu"] += 1
        elif 0x0A00 <= cp <= 0x0A7F:
            counts["pa"] += 1
        elif 0x0980 <= cp <= 0x09FF:
            counts["bn"] += 1
        elif 0x0B00 <= cp <= 0x0B7F:
            counts["or"] += 1
        elif 0x0600 <= cp <= 0x06FF:
            counts["ur"] += 1
        elif 0x0900 <= cp <= 0x097F:
            counts["devanagari"] += 1

    max_lang = max(counts, key=counts.get)
    if counts[max_lang] >= 2:
        if max_lang == "devanagari":
            # Check for Marathi-specific markers vs Hindi
            if any(w in text for w in ["आहे", "नाही", "कसे", "करावे", "शेतकरी", "पिक", "औषध", "पाणी", "करा"]):
                return "mr"
            return "hi"
        if max_lang == "bn":
            # Check for Assamese-specific characters/words
            if "ৰ" in text or "ৱ" in text or any(w in text for w in ["কেনেদৰে", "কিদৰে", "কৃষক", "হয়", "নহয়"]):
                return "as"
            return "bn"
        return max_lang
    return None


SUPPORTED_LANGUAGES_META = {
    "te": {
        "name": "Telugu",
        "native": "తెలుగు",
        "keywords": ["telugu", "telgu", "తెలుగు", "తెలుగులో"],
        "confirm": "అవును! నేను తెలుగులో అనర్గళంగా మాట్లాడగలను. పంటల తెగుళ్లు, సేంద్రీయ మరియు రసాయన మందుల మోతాదు, ఎరువులు, ప్రభుత్వ పథకాలు లేదా ఏదైనా సాధారణ ప్రశ్నను నన్ను తెలుగులో అడగవచ్చు.",
        "ask_shift": "నేను తెలుగులోకి మారమంటారా? (Should I shift to Telugu?)",
        "shifted": "తప్పకుండా! ఇకపై నేను మీతో తెలుగులోనే మాట్లాడుతాను. మీ {crop} పంట రక్షణ, ఎరువుల మోతాదు లేదా ఏదైనా ఇతర ప్రశ్న అడగండి!",
        "suggestions": ["టమోటాలో ఆకులు పసుపు రంగు ఎందుకు?", "సేంద్రీయ వేప నూనె స్ప్రే ఎలా చేయాలి?", "ఎరువుల మోతాదు ఎంత?"]
    },
    "kn": {
        "name": "Kannada",
        "native": "ಕನ್ನಡ",
        "keywords": ["kannada", "kanada", "ಕನ್ನಡ", "ಕನ್ನಡದಲ್ಲಿ"],
        "confirm": "ಹೌದು! ನಾನು ಕನ್ನಡದಲ್ಲಿ ನಿರರ್ಗಳವಾಗಿ ಮಾತನಾಡಬಲ್ಲೆ. ಬೆಳೆ ರೋಗ ಪತ್ತೆ, ಕೀಟನಾಶಕ ಪ್ರಮಾಣ, ಸರ್ಕಾರದ ಕೃಷಿ ಯೋಜನೆಗಳು, ಗಣಿತ ಮತ್ತು ಯಾವುದೇ ಸಾಮಾನ್ಯ ಪ್ರಶ್ನೆಗೆ ಕನ್ನಡದಲ್ಲಿ ಉತ್ತರಿಸಬಲ್ಲೆ.",
        "ask_shift": "ನಾನು ಕನ್ನಡಕ್ಕೆ ಬದಲಾಯಿಸಲೇ? (Should I shift to Kannada?)",
        "shifted": "ಖಂಡಿತ! ಇನ್ನು ಮುಂದೆ ನಾನು ನಿಮ್ಮೊಂದಿಗೆ ಕನ್ನಡದಲ್ಲೇ ಮಾತನಾಡುತ್ತೇನೆ. ನಿಮ್ಮ {crop} ಬೆಳೆ ಕುರಿತು ಯಾವುದೇ ಪ್ರಶ್ನೆ ಕೇಳಿ!",
        "suggestions": ["ಎಲೆ ಹಳದಿಯಾಗಲು ಕಾರಣವೇನು?", "ಬೇವಿನ ಎಣ್ಣೆ ಸಿಂಪಡಣೆ ಹೇಗೆ?", "ರಸಗೊಬ್ಬರ ಪ್ರಮಾಣ ಎಷ್ಟು?"]
    },
    "hi": {
        "name": "Hindi",
        "native": "हिन्दी",
        "keywords": ["hindi", "हिंदी", "हिन्दी", "हिंदी में"],
        "confirm": "हाँ! मैं हिंदी बहुत अच्छी तरह से जानता हूँ। फसलों के रोग, कीटनाशक की सही मात्रा, खाद, सरकारी योजनाएं, गणित और विज्ञान जैसे किसी भी सवाल का जवाब मैं हिंदी में दे सकता हूँ।",
        "ask_shift": "क्या मैं हिंदी में शिफ्ट करूँ? (Should I shift to Hindi?)",
        "shifted": "बिल्कुल! अब से मैं आपसे हिंदी में ही बात करूँगा। अपनी {crop} फसल या किसी भी अन्य विषय पर प्रश्न पूछें!",
        "suggestions": ["पत्तियां पीली पड़ने का कारण?", "नीम तेल स्प्रे कैसे बनाएं?", "खाद का शेड्यूल क्या है?"]
    },
    "ta": {
        "name": "Tamil",
        "native": "தமிழ்",
        "keywords": ["tamil", "தமிழ்", "தமிழில்"],
        "confirm": "ஆம்! எனக்கு தமிழ் நன்றாகத் தெரியும். பயிர் பாதுகாப்பு, மருந்து தெளிக்கும் அளவு, உரம், அரசு திட்டங்கள், கணிதம் மற்றும் பொதுவான தகவல்களை தமிழில் வழங்க முடியும்.",
        "ask_shift": "நான் தமிழுக்கு மாறவா? (Should I shift to Tamil?)",
        "shifted": "நிச்சயமாக! இனி நான் உங்களுடன் தமிழிலேயே உரையாடுவேன். உங்கள் {crop} பயிர் குறித்து ஏதேனும் கேள்வி கேளுங்கள்!",
        "suggestions": ["இலை மஞ்சள் நிறத்திற்கு தீர்வு?", "வேப்பெண்ணெய் தயாரிப்பது எப்படி?", "உர அளவு என்ன?"]
    },
    "ml": {
        "name": "Malayalam",
        "native": "മലയാളം",
        "keywords": ["malayalam", "മലയാളം", "മലയാളത്തിൽ"],
        "confirm": "അതെ! എനിക്ക് മലയാളം നന്നായി അറിയാം. വിള രോഗങ്ങൾ, കീടനാശിനി അളവ്, ജൈവ പരിഹാരങ്ങൾ, വളപ്രയോഗം, സർക്കാർ സഹായങ്ങൾ എന്നിവയെക്കുറിച്ച് മലയാളത്തിൽ സംസാരിക്കാം.",
        "ask_shift": "ഞാൻ മലയാളത്തിലേക്ക് മാറണമോ? (Should I shift to Malayalam?)",
        "shifted": "തീർച്ചയായും! ഇനി മുതൽ ഞാൻ നിങ്ങളോട് മലയാളത്തിൽ സംസാരിക്കും. നിങ്ങളുടെ {crop} വിളയെക്കുറിച്ചുള്ള ചോദ്യങ്ങൾ ചോദിക്കാം!",
        "suggestions": ["ഇലകൾ മഞ്ഞനിറമാകുന്നത് എന്തുകൊണ്ട്?", "വേപ്പെണ്ണ സ്പ്രേ തയ്യാറാക്കുന്ന വിധം?", "വളപ്രയോഗത്തിന്റെ അളവ്?"]
    },
    "mr": {
        "name": "Marathi",
        "native": "मराठी",
        "keywords": ["marathi", "मराठी", "मराठीत"],
        "confirm": "हो! मला मराठी उत्तम प्रकारे येते. पिकांचे रोग, खतांचे वेळापत्रक, कीटकनाशकांचे प्रमाण, शासकीय योजना आणि कोणत्याही सामान्य प्रश्नांची उत्तरे मी मराठीत देऊ शकतो.",
        "ask_shift": "मी मराठीत शिफ्ट करू का? (Should I shift to Marathi?)",
        "shifted": "नक्कीच! आतापासून मी तुमच्याशी मराठीतच बोलेन. आपल्या {crop} पिकाबद्दल किंवा इतर कोणताही प्रश्न विचारा!",
        "suggestions": ["पाने पिवळी पडण्याची कारणे?", "सेंद्रिय निंबोळी तेल फवारणी कशी करावी?", "खतांची योग्य मात्रा काय आहे?"]
    },
    "gu": {
        "name": "Gujarati",
        "native": "ગુજરાતી",
        "keywords": ["gujarati", "ગુજરાતી", "ગુજરાતીમાં"],
        "confirm": "હા! મને ગુજરાતી ખૂબ સારી રીતે આવડે છે. પાકના રોગો, દવાની માત્રા, ખાતરનું આયોજન, સરકારી સહાય યોજનાઓ અને ગણિત-વિજ્ઞાન જેવા પ્રશ્નોના જવાબો હું ગુજરાતીમાં આપી શકું છું.",
        "ask_shift": "શું હું ગુજરાતીમાં શિફ્ટ કરું? (Should I shift to Gujarati?)",
        "shifted": "ચોક્કસ! હવેથી હું તમારી સાથે ગુજરાતીમાં જ વાત કરીશ. તમારા {crop} પાક વિશે અથવા અન્ય કોઈ પ્રશ્ન પૂછો!",
        "suggestions": ["પાંદડા પીળા પડવાના કારણો?", "લીમડાના તેલનો સ્પ્રે કેવી રીતે બનાવવો?", "ખાતરની માત્રા કેટલી?"]
    },
    "pa": {
        "name": "Punjabi",
        "native": "ਪੰਜਾਬੀ",
        "keywords": ["punjabi", "ਪੰਜਾਬੀ", "ਪੰਜਾਬੀ ਵਿੱਚ"],
        "confirm": "ਹਾਂ ਜੀ! ਮੈਨੂੰ ਪੰਜਾਬੀ ਬਹੁਤ ਚੰਗੀ ਤਰ੍ਹਾਂ ਆਉਂਦੀ ਹੈ। ਫ਼ਸਲਾਂ ਦੀਆਂ ਬਿਮਾਰੀਆਂ, ਕੀਟਨਾਸ਼ਕਾਂ ਦੀ ਸਹੀ ਮਾਤਰਾ, ਖਾਦ ਪ੍ਰਬੰਧਨ, ਸਰਕਾਰੀ ਸਕੀਮਾਂ ਅਤੇ ਆਮ ਸਵਾਲਾਂ ਦੇ ਜਵਾਬ ਮੈਂ ਪੰਜਾਬੀ ਵਿੱਚ ਦੇ ਸਕਦਾ ਹਾਂ।",
        "ask_shift": "ਕੀ ਮੈਂ ਪੰਜਾਬੀ ਵਿੱਚ ਸ਼ਿਫਟ ਕਰਾਂ? (Should I shift to Punjabi?)",
        "shifted": "ਜ਼ਰੂਰ! ਹੁਣ ਤੋਂ ਮੈਂ ਤੁਹਾਡੇ ਨਾਲ ਪੰਜਾਬੀ ਵਿੱਚ ਹੀ ਗੱਲ ਕਰਾਂਗਾ। ਆਪਣੀ {crop} ਫ਼ਸਲ ਬਾਰੇ ਕੋਈ ਵੀ ਸਵਾਲ ਪੁੱਛੋ!",
        "suggestions": ["ਪੱਤੇ ਪੀਲੇ ਹੋਣ ਦਾ ਕਾਰਨ?", "ਨਿੰਮ ਦੇ ਤੇਲ ਦਾ ਸਪਰੇਅ ਕਿਵੇਂ ਕਰੀਏ?", "ਖਾਦ ਦੀ ਸਹੀ ਮਾਤਰਾ?"]
    },
    "bn": {
        "name": "Bengali",
        "native": "বাংলা",
        "keywords": ["bengali", "bangla", "বাংলা", "বাংলায়"],
        "confirm": "হ্যাঁ! আমি বাংলায় সাবলীলভাবে কথা বলতে পারি। ফসলের রোগ নির্ণয়, ওষুধের সঠিক মাত্রা, সার প্রয়োগ, সরকারি প্রকল্প এবং যেকোনো সাধারণ প্রশ্নের উত্তর আমি বাংলায় দিতে পারি।",
        "ask_shift": "আমি কি বাংলায় শিফট করব? (Should I shift to Bengali?)",
        "shifted": "অবশ্যই! এখন থেকে আমি আপনার সাথে বাংলায় কথা বলব। আপনার {crop} ফসল বা যেকোনো বিষয়ে প্রশ্ন করুন!",
        "suggestions": ["পাতা হলুদ হয়ে যাওয়ার প্রতিকার?", "নিম তেলের স্প্রে কীভাবে তৈরি করবেন?", "সারের সঠিক মাত্রা কী?"]
    },
    "or": {
        "name": "Odia",
        "native": "ଓଡ଼ିଆ",
        "keywords": ["odia", "oriya", "ଓଡ଼ିଆ", "ଓଡ଼ିଆରେ"],
        "confirm": "ହଁ! ମୁଁ ଓଡ଼ିଆ ଭଲ ଭାବରେ ଜାଣିଛି। ଫସଲର ରୋଗ ନିୟନ୍ତ୍ରଣ, କୀଟନାଶକର ଠିକ୍ ମାତ୍ରା, ଖତ ସାର ପ୍ରୟୋଗ ଏବଂ ସରକାରୀ କୃଷି ଯୋଜନା ବିଷୟରେ ଓଡ଼ିଆରେ ସହାୟତା କରିପାରିବି।",
        "ask_shift": "ମୁଁ ଓଡ଼ିଆକୁ ଶିଫ୍ଟ କରିବି କି? (Should I shift to Odia?)",
        "shifted": "ନିଶ୍ଚୟ! ଏବେଠାରୁ ମୁଁ ଆପଣଙ୍କ ସହ ଓଡ଼ିଆରେ ହିଁ କଥାବାର୍ତ୍ତା କରିବି। ଆପଣଙ୍କର {crop} ଫସଲ ବିଷୟରେ କିଛି ବି ପଚାରନ୍ତୁ!",
        "suggestions": ["ପତ୍ର ହଳଦିଆ ପଡ଼ିବାର କାରଣ?", "ନିମ୍ବ ତେଲ ସ୍ପ୍ରେ କିପରି ପ୍ରସ୍ତୁତ କରିବେ?", "ସାରର ସଠିକ୍ ମାତ୍ରା କେତେ?"]
    },
    "as": {
        "name": "Assamese",
        "native": "অসমীয়া",
        "keywords": ["assamese", "asomiya", "অসমীয়া", "অসমীয়াত"],
        "confirm": "হয়! মই অসমীয়া ভালদৰে জানো। শস্যৰ ৰোগ প্ৰতিৰোধ, ঔষধৰ উপযুক্ত মাত্ৰা, জৈৱিক সাৰ প্ৰয়োগ আৰু চৰকাৰী আঁচনিসমূহৰ বিষয়ে মই অসমীয়াত সহায় কৰিব পাৰো।",
        "ask_shift": "মই অসমীয়ালৈ শ্বিফ্ট কৰিমনে? (Should I shift to Assamese?)",
        "shifted": "নিশ্চয়! এতিয়াৰ পৰা মই আপোনাৰ লগত অসমীয়াত কথা পাতিম। আপোনাৰ {crop} শস্যৰ বিষয়ে যিকোনো প্ৰশ্ন সোধক!",
        "suggestions": ["পাত হালধীয়া পৰাৰ কাৰণ কি?", "নিম তেলৰ স্প্ৰে কেনেকৈ প্ৰস্তুত কৰিব?", "সাৰ প্ৰয়োগৰ সঠিক মাত্ৰা?"]
    },
    "ur": {
        "name": "Urdu",
        "native": "اردو",
        "keywords": ["urdu", "اردو", "اردو میں"],
        "confirm": "جی ہاں! مجھے اردو بخوبی آتی ہے۔ فصلوں کے امراض، کیڑے مار ادویات کی درست مقدار، کھاد کا نظام الاوقات اور زرعی اسکیموں کے متعلق میں اردو میں مکمل رہنمائی کر سکتا ہوں۔",
        "ask_shift": "کیا میں اردو میں گفتگو شروع کروں؟ (Should I shift to Urdu?)",
        "shifted": "بالکل! اب سے میں آپ سے اردو میں ہی بات کروں گا۔ اپنی {crop} فصل کے متعلق کوئی بھی سوال پوچھیے!",
        "suggestions": ["پتے پیلے ہونے کی وجہ؟", "نیم کے تیل کا اسپرے کیسے بنائیں؟", "کھاد کی درست مقدار کیا ہے؟"]
    },
    "en": {
        "name": "English",
        "native": "English",
        "keywords": ["english", "eng"],
        "confirm": "Yes! I am fluent in English. I can help you with crop diagnosis, spray dosages, fertilizers, schemes, math, and any open-ended questions in English.",
        "ask_shift": "Should I continue in English?",
        "shifted": "Sure! I will assist you in English. Feel free to ask anything about your {crop} crop or general topics!",
        "suggestions": ["Why are leaves turning yellow?", "How to prepare Neem Oil spray?", "What is the fertilizer schedule?"]
    }
}


def handle_language_meta_or_switch(
    message: str,
    current_lang: str,
    crop: str,
    history: Optional[List[Dict[str, str]]] = None
) -> Optional[Dict[str, Any]]:
    """
    Detects user questions asking whether AgriScan AI knows a language,
    requests to shift/switch languages, and general language capability queries.
    Answers affirmatively and naturally asks if the user wants to shift to that language.
    """
    msg_raw = message.strip()
    msg_clean = msg_raw.lower()

    # 1. Check if user is asking to shift/switch language directly
    # e.g., "shift to telugu", "switch to hindi", "speak in kannada", "change language to tamil", "తెలుగుకు మారండి", "हिंदी में बात करो"
    is_shift_intent = any(k in msg_clean for k in [
        "shift to", "switch to", "change to", "speak in", "talk in", "answer in",
        "change language", "set language", "convert to", "language to",
        "మారండి", "మార్చండి", "మాట్లాడు", "చెప్పు", "బదలాయಿಸಿ", "ಮಾತನಾಡಿ", "ಹೇಳಿ",
        "में बात करो", "में बदलो", "में उत्तर", "में बोलो", "மாற்றுங்கள்", "பேசுங்கள்",
        "മാറ്റുക", "സംസാരിക്കുക", "बोला", "करा", "બોલો", "કરો", "ਵਿੱਚ ਬੋਲੋ",
        "কথা বলুন", "করুন", "କଥା ହୁଅନ୍ତୁ", "কথা পাতক", "میں بات کریں"
    ])

    for code, meta in SUPPORTED_LANGUAGES_META.items():
        if any(kw in msg_clean for kw in meta["keywords"]):
            if is_shift_intent:
                return {
                    "reply": meta["shifted"].replace("{crop}", crop),
                    "crop": crop,
                    "language": code,
                    "switch_language": code,
                    "provider": f"AgriScan Multilingual AI ({meta['name']})",
                    "suggestions": meta["suggestions"]
                }

    # 2. Check if user responded "yes" / "shift" after assistant asked "Should I shift to [language]?"
    is_yes = any(y == msg_clean or msg_clean.startswith(y + " ") or msg_clean.endswith(" " + y) for y in [
        "yes", "yeah", "yep", "sure", "ok", "yes please", "shift", "switch",
        "అవును", "సరే", "ಹೌದು", "ಸರಿ", "हाँ", "जरूर", "ठीक আছে", "ஆம்", "சரி",
        "അതെ", "ശരി", "हो", "नक्कीच", "હા", "બરાબર", "ਹਾਂ", "ਹਾਂਜੀ", "হ্যাঁ",
        "ହଁ", "ହଁ ଆଜ୍ଞା", "হয়", "নিশ্চয়", "جی ہاں", "ضرور"
    ])
    if is_yes and history:
        last_bot = next((h.get("text", "") for h in reversed(history) if h.get("sender") == "bot"), "")
        for code, meta in SUPPORTED_LANGUAGES_META.items():
            if meta["name"].lower() in last_bot.lower() or meta["native"] in last_bot:
                return {
                    "reply": meta["shifted"].replace("{crop}", crop),
                    "crop": crop,
                    "language": code,
                    "switch_language": code,
                    "provider": f"AgriScan Multilingual AI ({meta['name']})",
                    "suggestions": meta["suggestions"]
                }

    # 3. Check if user asks "do you know [language]?", "can you speak [language]?", "తెలుగు వచ్చా?", etc.
    is_know_lang_query = any(k in msg_clean for k in [
        "do you know", "do u know", "can you speak", "do you speak", "can you understand",
        "do you understand", "are you fluent in", "can you talk in", "are you able to speak",
        "వచ్చా", "తెలుసా", "మాట్లాడగలరా", "గೊತ್ತಾ", "ತಿಳಿಯುತ್ತಾ", "ಮಾತನಾಡುತ್ತೀರಾ",
        "आती है", "जानते हो", "जानते हैं", "बोल सकते", "தெரியுமா", "பேச முடியுமா",
        "അറിയാമോ", "സംസാരിക്കുമോ", "येते का", "बोलता येते", "આવડે છે", "બોલી શકો",
        "ਆਉਂਦੀ ਹੈ", "ਬੋਲ ਸਕਦੇ", "জানেন", "বলতে পারেন", "ଜାଣିଛ କି", "କହିପାରିବେ",
        "জানেনে", "কথা ক'ব পাৰেনে", "جانتے ہیں", "بول سکتے ہیں"
    ])

    if is_know_lang_query:
        # Check for specific language mentioned
        for code, meta in SUPPORTED_LANGUAGES_META.items():
            if any(kw in msg_clean for kw in meta["keywords"]):
                reply = (
                    f"Yes! I know **{meta['name']} ({meta['native']})** fluently.\n\n"
                    f"{meta['confirm']}\n\n"
                    f"👉 **{meta['ask_shift']}**"
                )
                suggestions = [
                    f"Shift to {meta['name']} ({meta['native']})",
                    f"Continue in {LANGUAGE_NAMES.get(current_lang, 'English')}"
                ]
                return {
                    "reply": reply,
                    "crop": crop,
                    "language": current_lang,
                    "provider": f"AgriScan Multilingual AI ({meta['name']})",
                    "suggestions": suggestions
                }

    # 4. Check if user asks general language capabilities
    # e.g., "what languages do you know", "which languages can you speak", "how many languages do you know", "do you know this language"
    is_general_lang_q = any(k in msg_clean for k in [
        "what languages", "which languages", "how many languages", "do you know languages",
        "do you know this language", "do u know this language", "do you know my language",
        "what all languages", "all languages", "languages you know", "languages do you speak",
        "భాషలు వచ్చా", "ఏ భాషలు తెలుసు", "ಯಾವ ಭಾಷೆಗಳು ಗೊತ್ತು", "ಯಾವ ಭಾಷೆ ಬರುತ್ತೆ",
        "कौन सी भाषाएं", "कितनी भाषाएं", "भाषाएं जानते हो", "என்னென்ன மொழிகள்",
        "ഏതൊക്കെ ഭാഷകൾ", "कोणत्या भाषा येतात", "કઈ કઈ ભાષાઓ", "ਕਿਹੜੀਆਂ ਭਾਸ਼ਾਵਾਂ",
        "কোন কোন ভাষা", "କେଉଁ ଭାଷା ଜାଣିଛ", "কি কি ভাষা জানা", "کون سی زبانیں"
    ])

    if is_general_lang_q or (is_know_lang_query and not any(kw in msg_clean for meta in SUPPORTED_LANGUAGES_META.values() for kw in meta["keywords"])):
        reply = (
            "Yes! I am a full-fledged multilingual Agricultural & General AI Assistant. "
            "I understand and converse fluently in **13 Indian languages**:\n\n"
            "1. 🌾 **Telugu (తెలుగు)**\n"
            "2. 🌾 **Kannada (ಕನ್ನಡ)**\n"
            "3. 🌾 **Hindi (हिन्दी)**\n"
            "4. 🌾 **Tamil (தமிழ்)**\n"
            "5. 🌾 **Malayalam (മലയാളം)**\n"
            "6. 🌾 **Marathi (मराठी)**\n"
            "7. 🌾 **Gujarati (ગુજરાતી)**\n"
            "8. 🌾 **Punjabi (ਪੰਜਾਬੀ)**\n"
            "9. 🌾 **Bengali (বাংলা)**\n"
            "10. 🌾 **Odia (ଓଡ଼ିଆ)**\n"
            "11. 🌾 **Assamese (অসমীয়া)**\n"
            "12. 🌾 **Urdu (اردو)**\n"
            "13. 🌾 **English**\n\n"
            "You can type or speak to me in any of these languages, and I will answer you directly in that language.\n\n"
            "👉 **Should I shift to any of these languages?**"
        )
        suggestions = [
            "Shift to Telugu (తెలుగు)",
            "Shift to Kannada (ಕನ್ನಡ)",
            "Shift to Hindi (हिन्दी)",
            "Shift to Tamil (தமிழ்)"
        ]
        return {
            "reply": reply,
            "crop": crop,
            "language": current_lang,
            "provider": "AgriScan Multilingual AI (13 Languages)",
            "suggestions": suggestions
        }

    return None



PHOTO_DIAGNOSIS_STRINGS = {
    "en": {
        "soil_surface_assessment": "🌱 **Visual Soil Surface Assessment:**",
        "provisional_texture": "• **Provisional Texture:**",
        "surface_condition": "• **Surface Condition:**",
        "observed_traits": "• **Observed Traits:**",
        "chemical_nutrients_note": "• **Chemical Nutrients (NPK / pH / EC):** Laboratory Soil Health Card test required. A camera cannot measure chemical nutrients.",
        "soil_mgmt_steps": "🌿 **Recommended Soil Management Steps:**",
        "top_recommended_crops": "🌾 **Top Recommended Crops for This Soil & Season:**",
        "foliage_health_check": "🌿 **Plant Foliage Health Check:**",
        "identified_crop": "• **Identified Crop:**",
        "condition": "• **Condition:**",
        "healthy_desc": "The crop foliage appears healthy and vigorous with no active foliar disease.",
        "pathology_assessment": "🔍 **Visual Crop Pathology Assessment:**",
        "suspected_condition": "• **Suspected Condition:**",
        "visible_symptoms": "• **Visible Symptoms:**",
        "low_risk_mgmt_steps": "🌿 **Recommended Low-Risk Management Steps:**",
        "provisional_disclaimer": "⚠️ *Visual AI assessment is provisional. Confirm in person with your local Raitha Samparka Kendra (RSK) or KVK agronomist before applying chemical sprays.*",
        "no_target_warning": "No plant leaf or agricultural soil was detected in the attached photo. Please attach a clear photo showing the crop foliage or field soil.",
        "grade_healthy": "Grade: 0/4 - Healthy",
        "visual_severity_prefix": "Visual Severity:",
        "sugg_spray": "What organic spray is best for {crop}?",
        "sugg_prevent": "How can I prevent this on {crop}?",
        "sugg_rsk": "Where is the nearest Raitha Samparka Kendra / KVK?"
    },
    "hi": {
        "soil_surface_assessment": "🌱 **दृश्य मृदा सतह मूल्यांकन:**",
        "provisional_texture": "• **अनंतिम बनावट:**",
        "surface_condition": "• **सतह की स्थिति:**",
        "observed_traits": "• **देखे गए लक्षण:**",
        "chemical_nutrients_note": "• **रासायनिक पोषक तत्व (NPK / pH / EC):** प्रयोगशाला मृदा स्वास्थ्य कार्ड परीक्षण आवश्यक है। कैमरा रासायनिक पोषक तत्वों को नहीं माप सकता।",
        "soil_mgmt_steps": "🌿 **अनुशंसित मृदा प्रबंधन उपाय:**",
        "top_recommended_crops": "🌾 **इस मिट्टी और मौसम के लिए शीर्ष अनुशंसित फसलें:**",
        "foliage_health_check": "🌿 **पौधे की पत्तियों का स्वास्थ्य परीक्षण:**",
        "identified_crop": "• **पहचानी गई फसल:**",
        "condition": "• **स्थिति:**",
        "healthy_desc": "फसल की पत्तियां स्वस्थ और मजबूत दिखती हैं, कोई सक्रिय पत्ती रोग नहीं है।",
        "pathology_assessment": "🔍 **दृश्य फसल रोग मूल्यांकन:**",
        "suspected_condition": "• **संभावित रोग/स्थिति:**",
        "visible_symptoms": "• **दिखाई देने वाले लक्षण:**",
        "low_risk_mgmt_steps": "🌿 **अनुशंसित कम जोखिम वाले प्रबंधन उपाय:**",
        "provisional_disclaimer": "⚠️ *दृश्य एआई मूल्यांकन अनंतिम है। रासायनिक छिड़काव से पहले अपने नजदीकी रायता संपर्क केंद्र (RSK) या केवीके कृषि विशेषज्ञ से पुष्टि करें।*",
        "no_target_warning": "संलग्न फोटो में कोई पौधे की पत्ती या कृषि मिट्टी नहीं मिली। कृपया स्पष्ट फोटो संलग्न करें।",
        "grade_healthy": "ग्रेड: 0/4 - स्वस्थ",
        "visual_severity_prefix": "दृश्य गंभीरता:",
        "sugg_spray": "{crop} के लिए सबसे अच्छा जैविक स्प्रे क्या है?",
        "sugg_prevent": "{crop} में इस रोग को कैसे रोकें?",
        "sugg_rsk": "नजदीकी रायता संपर्क केंद्र (RSK) / केवीके कहां है?"
    },
    "kn": {
        "soil_surface_assessment": "🌱 **ದೃಶ್ಯ ಮಣ್ಣಿನ ಮೇಲ್ಮೈ ಮೌಲ್ಯಮಾಪನ:**",
        "provisional_texture": "• **ತಾತ್ಕಾಲಿಕ ವಿನ್ಯಾಸ:**",
        "surface_condition": "• **ಮೇಲ್ಮೈ ಸ್ಥಿತಿ:**",
        "observed_traits": "• **ಗಮನಿಸಿದ ಗುಣಲಕ್ಷಣಗಳು:**",
        "chemical_nutrients_note": "• **ರಾಸಾಯನಿಕ ಪೋಷಕಾಂಶಗಳು (NPK / pH / EC):** ಪ್ರಯೋಗಾಲಯ ಮಣ್ಣು ಆರೋಗ್ಯ ಕಾರ್ಡ್ ಪರೀಕ್ಷೆ ಅಗತ್ಯವಿದೆ. ಕ್ಯಾಮೆರಾ ರಾಸಾಯನಿಕಗಳನ್ನು ಅಳೆಯಲು ಸಾಧ್ಯವಿಲ್ಲ.",
        "soil_mgmt_steps": "🌿 **ಶಿಫಾರಸು ಮಾಡಿದ ಮಣ್ಣಿನ ನಿರ್ವಹಣಾ ಕ್ರಮಗಳು:**",
        "top_recommended_crops": "🌾 **ಈ ಮಣ್ಣು ಮತ್ತು ಋತುವಿಗೆ ಪ್ರಮುಖ ಶಿಫಾರಸು ಮಾಡಿದ ಬೆಳೆಗಳು:**",
        "foliage_health_check": "🌿 **ಸಸ್ಯ ಎಲೆಗಳ ಆರೋಗ್ಯ ತಪಾಸಣೆ:**",
        "identified_crop": "• **ಗುರುತಿಸಲಾದ ಬೆಳೆ:**",
        "condition": "• **ಸ್ಥಿತಿ:**",
        "healthy_desc": "ಬೆಳೆಯ ಎಲೆಗಳು ಆರೋಗ್ಯಕರವಾಗಿ ಮತ್ತು ದೃಢವಾಗಿ ಕಂಡುಬರುತ್ತವೆ, ಯಾವುದೇ ರೋಗದ ಲಕ್ಷಣಗಳಿಲ್ಲ.",
        "pathology_assessment": "🔍 **ದೃಶ್ಯ ಬೆಳೆ ರೋಗ ಮೌಲ್ಯಮಾಪನ:**",
        "suspected_condition": "• **ಸಂಭಾವ್ಯ ಸ್ಥಿತಿ:**",
        "visible_symptoms": "• **ಗೋಚರಿಸುವ ಲಕ್ಷಣಗಳು:**",
        "low_risk_mgmt_steps": "🌿 **ಶಿಫಾರಸು ಮಾಡಿದ ಕಡಿಮೆ ಅಪಾಯದ ನಿರ್ವಹಣಾ ಕ್ರಮಗಳು:**",
        "provisional_disclaimer": "⚠️ *ದೃಶ್ಯ ಎಐ ಮೌಲ್ಯಮಾಪನವು ತಾತ್ಕಾಲಿಕವಾಗಿದೆ. ರಾಸಾಯನಿಕ ಸಿಂಪಡಿಸುವ ಮುನ್ನ ಹತ್ತಿರದ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ (RSK) ಅಥವಾ ಕೆವಿಕೆ ಕೃಷಿ ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ.*",
        "no_target_warning": "ಫೋಟೋದಲ್ಲಿ ಯಾವುದೇ ಸಸ್ಯದ ಎಲೆ ಅಥವಾ ಕೃಷಿ ಮಣ್ಣು ಕಂಡುಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ಸ್ಪಷ್ಟವಾದ ಫೋಟೋ ಲಗತ್ತಿಸಿ.",
        "grade_healthy": "ಶ್ರೇಣಿ: 0/4 - ಆರೋಗ್ಯಕರ",
        "visual_severity_prefix": "ದೃಶ್ಯ ತೀವ್ರತೆ:",
        "sugg_spray": "{crop} ಬೆಳೆಗೆ ಅತ್ಯುತ್ತಮ ಸಾವಯವ ಸಿಂಪಡಣೆ ಯಾವುದು?",
        "sugg_prevent": "{crop} ಬೆಳೆಯಲ್ಲಿ ಇದನ್ನು ತಡೆಗಟ್ಟುವುದು ಹೇಗೆ?",
        "sugg_rsk": "ಹತ್ತಿರದ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ (RSK) / ಕೆವಿಕೆ ಎಲ್ಲಿದೆ?"
    },
    "te": {
        "soil_surface_assessment": "🌱 **దృశ్య నేల ఉపరితల అంచనా:**",
        "provisional_texture": "• **తాత్కాలిక నిర్మాణం:**",
        "surface_condition": "• **ఉపరితల పరిస్థితి:**",
        "observed_traits": "• **గమనించిన లక్షణాలు:**",
        "chemical_nutrients_note": "• **రసాయన పోషకాలు (NPK / pH / EC):** ప్రయోగశాల నేల ఆరోగ్య కార్డు పరీక్ష అవసరం. కెమెరా రసాయనాలను కొలవలేదు.",
        "soil_mgmt_steps": "🌿 **సిఫార్సు చేసిన నేల యాజమాన్య పద్ధతులు:**",
        "top_recommended_crops": "🌾 **ఈ నేల మరియు కాలానికి సిఫార్సు చేసిన పంటలు:**",
        "foliage_health_check": "🌿 **మొక్కల ఆకుల ఆరోగ్య పరీక్ష:**",
        "identified_crop": "• **గుర్తించిన పంట:**",
        "condition": "• **పరిస్థితి:**",
        "healthy_desc": "పంట ఆకులు ఆరోగ్యంగా ఉన్నాయి, ఎటువంటి క్రియాశీల వ్యాధి లేదు.",
        "pathology_assessment": "🔍 **దృశ్య పంట వ్యాధి అంచనా:**",
        "suspected_condition": "• **అనుమానిత పరిస్థితి:**",
        "visible_symptoms": "• **కనిపించే లక్షణాలు:**",
        "low_risk_mgmt_steps": "🌿 **సిఫార్సు చేసిన తక్కువ ప్రమాద నిర్వహణ చర్యలు:**",
        "provisional_disclaimer": "⚠️ *దృశ్య AI అంచనా తాత్కాలికం. రసాయన పిచికారీ చేయడానికి ముందు మీ స్థానిక రైతు భరోసా కేంద్రం (RSK) లేదా KVK నిపుణులను సంప్రదించండి.*",
        "no_target_warning": "జోడించిన ఫోటోలో ఎటువంటి ఆకు లేదా వ్యవసాయ నేల గుర్తించబడలేదు.",
        "grade_healthy": "గ్రేడ్: 0/4 - ఆరోగ్యకరమైనది",
        "visual_severity_prefix": "దృశ్య తీవ్రత:",
        "sugg_spray": "{crop} పంటకు ఉత్తమ సేంద్రీయ స్ప్రే ఏది?",
        "sugg_prevent": "{crop} లో దీనిని ఎలా నివారించాలి?",
        "sugg_rsk": "సమీప రైతు భరోసా కేంద్రం (RSK) / KVK ఎక్కడ ఉంది?"
    },
    "ta": {
        "soil_surface_assessment": "🌱 **காட்சி மண் மேற்பரப்பு மதிப்பீடு:**",
        "provisional_texture": "• **தற்காலிக கட்டமைப்பு:**",
        "surface_condition": "• **மேற்பரப்பு நிலை:**",
        "observed_traits": "• **கவனிக்கப்பட்ட பண்புகள்:**",
        "chemical_nutrients_note": "• **இரசாயன ஊட்டச்சத்துக்கள் (NPK / pH / EC):** மண் பரிசோதனை அட்டை தேவைப்படுகிறது.",
        "soil_mgmt_steps": "🌿 **பரிந்துரைக்கப்பட்ட மண் மேலாண்மை நடவடிக்கைகள்:**",
        "top_recommended_crops": "🌾 **இந்த மண் மற்றும் பருவத்திற்கான சிறந்த பயிர்கள்:**",
        "foliage_health_check": "🌿 **பயிர் இலை சுகாதார பரிசோதனை:**",
        "identified_crop": "• **கண்டறியப்பட்ட பயிர்:**",
        "condition": "• **நிலை:**",
        "healthy_desc": "பயிரின் இலைகள் ஆரோக்கியமாகவும் பசுமையாகவும் உள்ளன.",
        "pathology_assessment": "🔍 **பயிர் நோய் காட்சி மதிப்பீடு:**",
        "suspected_condition": "• **சந்தேகிக்கப்படும் நிலை:**",
        "visible_symptoms": "• **தெரியும் அறிகுறிகள்:**",
        "low_risk_mgmt_steps": "🌿 **பரிந்துரைக்கப்பட்ட குறைந்த அபாய மேலாண்மை நடவடிக்கைகள்:**",
        "provisional_disclaimer": "⚠️ *காட்சி AI மதிப்பீடு தற்காலிகமானது. ரசாயன தெளிப்புக்கு முன் உழவர் தொடர்பு மையம் (RSK) அல்லது KVK நிபுணரை அணுகவும்.*",
        "no_target_warning": "இணைக்கப்பட்ட புகைப்படத்தில் பயிர் இலை அல்லது மண் கண்டறியப்படவில்லை.",
        "grade_healthy": "தரம்: 0/4 - ஆரோக்கியமானது",
        "visual_severity_prefix": "காட்சி தீவிரம்:",
        "sugg_spray": "{crop} பயிருக்கு சிறந்த இயற்கை தெளிப்பான் எது?",
        "sugg_prevent": "{crop} பயிரில் இதை எவ்வாறு தடுப்பது?",
        "sugg_rsk": "அருகிலுள்ள உழவர் தொடர்பு மையம் (RSK) / KVK எங்கே உள்ளது?"
    },
    "ml": {
        "soil_surface_assessment": "🌱 **മണ്ണ് ഉപരിതല ദൃശ്യ വിലയിരുത്തൽ:**",
        "provisional_texture": "• **താൽക്കാലിക ഘടന:**",
        "surface_condition": "• **ഉപരിതല അവസ്ഥ:**",
        "observed_traits": "• **നിരീക്ഷിച്ച സവിശേഷതകൾ:**",
        "chemical_nutrients_note": "• **രാസ പോഷകങ്ങൾ (NPK / pH / EC):** സോയിൽ ഹെൽത്ത് കാർഡ് പരിശോധന ആവശ്യമാണ്.",
        "soil_mgmt_steps": "🌿 **ശുപാർശ ചെയ്യുന്ന മണ്ണ് പരിപാലന നടപടികൾ:**",
        "top_recommended_crops": "🌾 **ഈ മണ്ണിനും സീസണിനും അനുയോജ്യമായ വിളകൾ:**",
        "foliage_health_check": "🌿 **ചെടിയുടെ ഇലകളുടെ ആരോഗ്യ പരിശോധന:**",
        "identified_crop": "• **തിരിച്ചറിഞ്ഞ വിള:**",
        "condition": "• **അവസ്ഥ:**",
        "healthy_desc": "വിളയുടെ ഇലകൾ ആരോഗ്യകരമായി കാണപ്പെടുന്നു, രോഗലക്ഷണങ്ങളില്ല.",
        "pathology_assessment": "🔍 **വിള രോഗ ദൃശ്യ വിലയിരുത്തൽ:**",
        "suspected_condition": "• **സാധ്യതാ രോഗാവസ്ഥ:**",
        "visible_symptoms": "• **ദൃശ്യ ലക്ഷണങ്ങൾ:**",
        "low_risk_mgmt_steps": "🌿 **ശുപാർശ ചെയ്യുന്ന കുറഞ്ഞ അപകടസാധ്യതയുള്ള പരിപാലന നടപടികൾ:**",
        "provisional_disclaimer": "⚠️ *ദൃശ്യ AI വിലയിരുത്തൽ താൽക്കാലികമാണ്. രാസ തളിക്കുന്നതിന് മുൻപ് കൃഷി ഭവൻ അല്ലെങ്കിൽ കെവികെ വിദഗ്ദ്ധരുമായി ബന്ധപ്പെടുക.*",
        "no_target_warning": "ഫോട്ടോയിൽ ചെടിയുടെ ഇലയോ മണ്ണോ കണ്ടെത്താനായില്ല.",
        "grade_healthy": "ഗ്രേഡ്: 0/4 - ആരോഗ്യമുള്ളത്",
        "visual_severity_prefix": "ദൃശ്യ തീവ്രത:",
        "sugg_spray": "{crop} വിളയ്ക്ക് ഏറ്റവും അനുയോജ്യമായ ജൈവ സ്പ്രേ ഏതാണ്?",
        "sugg_prevent": "{crop} വിളയിൽ ഇത് എങ്ങനെ തടയാം?",
        "sugg_rsk": "ഏറ്റവും അടുത്തുള്ള കൃഷി ഭവൻ / കെവികെ എവിടെയാണ്?"
    },
    "mr": {
        "soil_surface_assessment": "🌱 **दृश्य माती पृष्ठभाग मूल्यांकन:**",
        "provisional_texture": "• **तात्पुरती रचना:**",
        "surface_condition": "• **पृष्ठभाग स्थिती:**",
        "observed_traits": "• **निरीक्षण केलेली वैशिष्ट्ये:**",
        "chemical_nutrients_note": "• **रासायनिक पोषक घटक (NPK / pH / EC):** माती आरोग्य पत्रिका चाचणी आवश्यक आहे.",
        "soil_mgmt_steps": "🌿 **शिफारस केलेले माती व्यवस्थापन उपाय:**",
        "top_recommended_crops": "🌾 **या माती व हंगामासाठी शिफारस केलेली पिके:**",
        "foliage_health_check": "🌿 **पिकाच्या पानांची आरोग्य तपासणी:**",
        "identified_crop": "• **ओळखलेले पीक:**",
        "condition": "• **स्थिती:**",
        "healthy_desc": "पिकाची पाने निरोगी व जोमदार दिसत आहेत, कोणताही सक्रिय रोग नाही.",
        "pathology_assessment": "🔍 **दृश्य पीक रोग मूल्यांकन:**",
        "suspected_condition": "• **संभाव्य स्थिती:**",
        "visible_symptoms": "• **दिसणारी लक्षणे:**",
        "low_risk_mgmt_steps": "🌿 **शिफारस केलेल्या कमी जोखीम व्यवस्थापन उपाय:**",
        "provisional_disclaimer": "⚠️ *दृश्य एआय मूल्यांकन तात्पुरते आहे. रासायनिक फवारणीपूर्वी कृषी केंद्र (RSK) किंवा केव्हीके तज्ञांशी खात्री करा.*",
        "no_target_warning": "सोबत जोडलेल्या फोटोमध्ये पिकाचे पान किंवा माती आढळली नाही.",
        "grade_healthy": "श्रेणी: 0/4 - निरोगी",
        "visual_severity_prefix": "दृश्य तीव्रता:",
        "sugg_spray": "{crop} साठी सर्वोत्तम सेंद्रिय फवारणी कोणती आहे?",
        "sugg_prevent": "{crop} मध्ये याचा प्रतिबंध कसा करावा?",
        "sugg_rsk": "जवळचे कृषी विज्ञान केंद्र (KVK) / RSK कुठे आहे?"
    },
    "gu": {
        "soil_surface_assessment": "🌱 **દ્રશ્ય જમીન સપાટી મૂલ્યાંકન:**",
        "provisional_texture": "• **કામચલાઉ પોત:**",
        "surface_condition": "• **સપાટીની સ્થિતિ:**",
        "observed_traits": "• **જોવાયેલા લક્ષણો:**",
        "chemical_nutrients_note": "• **રાસાયણિક પોષક તત્વો (NPK / pH / EC):** લેબોરેટરી સોઈલ હેલ્થ કાર્ડ પરીક્ષણ જરૂરી છે.",
        "soil_mgmt_steps": "🌿 **ભલામણ કરેલ જમીન વ્યવસ્થાપન પગલાં:**",
        "top_recommended_crops": "🌾 **આ જમીન અને ઋતુ માટે મુખ્ય પાકો:**",
        "foliage_health_check": "🌿 **છોડના પાંદડાની આરોગ્ય ચકાસણી:**",
        "identified_crop": "• **ઓળખાયેલ પાક:**",
        "condition": "• **સ્થિતિ:**",
        "healthy_desc": "પાકના પાંદડા સ્વસ્થ અને મજબૂત દેખાય છે, કોઈ રોગ નથી.",
        "pathology_assessment": "🔍 **દ્રશ્ય પાક રોગ મૂલ્યાંકન:**",
        "suspected_condition": "• **સંભવિત સ્થિતિ:**",
        "visible_symptoms": "• **દેખાતા લક્ષણો:**",
        "low_risk_mgmt_steps": "🌿 **ભલામણ કરેલ ઓછાં જોખમી વ્યવસ્થાપન પગલાં:**",
        "provisional_disclaimer": "⚠️ *દ્રશ્ય એઆઈ મૂલ્યાંકન કામચલાઉ છે. રાસાયણિક છંટકાવ પહેલાં કૃષિ વિજ્ઞાન કેન્દ્ર (KVK) નો સંપર્ક કરો.*",
        "no_target_warning": "ફોટામાં છોડનું પાન અથવા ખેતરની જમીન મળી નથી.",
        "grade_healthy": "ગ્રેડ: 0/4 - સ્વસ્થ",
        "visual_severity_prefix": "દ્રશ્ય ગંભીરતા:",
        "sugg_spray": "{crop} માટે શ્રેષ્ઠ જૈવિક સ્પ્રે કયો છે?",
        "sugg_prevent": "{crop} માં આ રોગને કેવી રીતે અટકાવવો?",
        "sugg_rsk": "નજીકનું કૃષિ વિજ્ઞાન કેન્દ્ર (KVK) ક્યાં છે?"
    },
    "pa": {
        "soil_surface_assessment": "🌱 **ਦ੍ਰਿਸ਼ ਜ਼ਮੀਨ ਸਤ੍ਹਾ ਮੁਲਾਂਕਣ:**",
        "provisional_texture": "• **ਆਰਜ਼ੀ ਬਣਤਰ:**",
        "surface_condition": "• **ਸਤ੍ਹਾ ਦੀ ਸਥਿਤੀ:**",
        "observed_traits": "• **ਦੇਖੇ ਗਏ ਲੱਛਣ:**",
        "chemical_nutrients_note": "• **ਰਸਾਇਣਕ ਪੌਸ਼ਟਿਕ ਤੱਤ (NPK / pH / EC):** ਲੈਬ ਮਿੱਟੀ ਸਿਹਤ ਕਾਰਡ ਟੈਸਟ ਜ਼ਰੂਰੀ ਹੈ।",
        "soil_mgmt_steps": "🌿 **ਸਿਫਾਰਸ਼ ਕੀਤੇ ਮਿੱਟੀ ਪ੍ਰਬੰਧਨ ਕਦਮ:**",
        "top_recommended_crops": "🌾 **ਇਸ ਮਿੱਟੀ ਅਤੇ ਮੌਸਮ ਲਈ ਪ੍ਰਮੁੱਖ ਫਸਲਾਂ:**",
        "foliage_health_check": "🌿 **ਪੌਦੇ ਦੇ ਪੱਤਿਆਂ ਦੀ ਸਿਹਤ ਜਾਂਚ:**",
        "identified_crop": "• **ਪਛਾਣੀ ਗਈ ਫਸਲ:**",
        "condition": "• **ਸਥਿਤੀ:**",
        "healthy_desc": "ਫਸਲ ਦੇ ਪੱਤੇ ਸਿਹਤਮੰਦ ਅਤੇ ਮਜ਼ਬੂਤ ਦਿਖਾਈ ਦਿੰਦੇ ਹਨ, ਕੋਈ ਸਰਗਰਮ ਬਿਮਾਰੀ ਨਹੀਂ ਹੈ।",
        "pathology_assessment": "🔍 **ਦ੍ਰਿਸ਼ ਫਸਲ ਰੋਗ ਮੁਲਾਂਕਣ:**",
        "suspected_condition": "• **ਸ਼ੱਕੀ ਸਥਿਤੀ:**",
        "visible_symptoms": "• **ਦਿਖਾਈ ਦੇਣ ਵਾਲੇ ਲੱਛਣ:**",
        "low_risk_mgmt_steps": "🌿 **ਸਿਫਾਰਸ਼ ਕੀਤੇ ਘੱਟ ਜੋਖਮ ਵਾਲੇ ਪ੍ਰਬੰਧਨ ਕਦਮ:**",
        "provisional_disclaimer": "⚠️ *ਦ੍ਰਿਸ਼ AI ਮੁਲਾਂਕਣ ਆਰਜ਼ੀ ਹੈ। ਰਸਾਇਣਕ ਛਿੜਕਾਅ ਤੋਂ ਪਹਿਲਾਂ ਕੇਵੀਕੇ (KVK) ਮਾਹਿਰ ਨਾਲ ਪੁਸ਼ਟੀ ਕਰੋ।*",
        "no_target_warning": "ਫੋਟੋ ਵਿੱਚ ਕੋਈ ਪੌਦੇ ਦਾ ਪੱਤਾ ਜਾਂ ਖੇਤ ਦੀ ਮਿੱਟੀ ਨਹੀਂ ਮਿਲੀ।",
        "grade_healthy": "ਦਰਜਾ: 0/4 - ਸਿਹਤਮੰਦ",
        "visual_severity_prefix": "ਦ੍ਰਿਸ਼ ਗੰਭੀਰਤਾ:",
        "sugg_spray": "{crop} ਲਈ ਸਭ ਤੋਂ ਵਧੀਆ ਜੈਵਿਕ ਸਪਰੇਅ ਕਿਹੜਾ ਹੈ?",
        "sugg_prevent": "{crop} ਵਿੱਚ ਇਸਦੀ ਰੋਕਥਾਮ ਕਿਵੇਂ ਕਰੀਏ?",
        "sugg_rsk": "ਨੇੜਲਾ ਕੇਵੀਕੇ (KVK) / ਖੇਤੀਬਾੜੀ ਕੇਂਦਰ ਕਿੱਥੇ ਹੈ?"
    },
    "bn": {
        "soil_surface_assessment": "🌱 **দৃশ্যমান মাটির উপরিভাগ মূল্যায়ন:**",
        "provisional_texture": "• **অস্থায়ী টেক্সচার:**",
        "surface_condition": "• **উপরিভাগের অবস্থা:**",
        "observed_traits": "• **পর্যবেক্ষিত বৈশিষ্ট্য:**",
        "chemical_nutrients_note": "• **রাসায়নিক পুষ্টি উপাদান (NPK / pH / EC):** ল্যাবরেটরি মৃত্তিকা স্বাস্থ্য কার্ড পরীক্ষা প্রয়োজন।",
        "soil_mgmt_steps": "🌿 **সুপারিশকৃত মাটি ব্যবস্থাপনা পদক্ষেপ:**",
        "top_recommended_crops": "🌾 **এই মাটি ও মৌসুমের জন্য সেরা ফসল:**",
        "foliage_health_check": "🌿 **গাছের পাতার স্বাস্থ্য পরীক্ষা:**",
        "identified_crop": "• **শনাক্তকৃত ফসল:**",
        "condition": "• **অবস্থা:**",
        "healthy_desc": "ফসলের পাতা সুস্থ ও সতেজ দেখাচ্ছে, কোনো সক্রিয় রোগ নেই।",
        "pathology_assessment": "🔍 **দৃশ্যমান ফসল রোগ মূল্যায়ন:**",
        "suspected_condition": "• **সম্ভাব্য অবস্থা:**",
        "visible_symptoms": "• **দৃশ্যমান লক্ষণসমূহ:**",
        "low_risk_mgmt_steps": "🌿 **সুপারিশকৃত কম ঝুঁকিপূর্ণ ব্যবস্থাপনা পদক্ষেপ:**",
        "provisional_disclaimer": "⚠️ *দৃশ্যমান এআই মূল্যায়ন অস্থায়ী। রাসায়নিক স্প্রে করার আগে স্থানীয় কৃষি কেন্দ্র বা কেভিকে বিশেষজ্ঞের পরামর্শ নিন।*",
        "no_target_warning": "যুক্ত করা ছবিতে কোনো গাছের পাতা বা কৃষি জমি পাওয়া যায়নি।",
        "grade_healthy": "গ্রেড: 0/4 - সুস্থ",
        "visual_severity_prefix": "দৃশ্যমান তীব্রতা:",
        "sugg_spray": "{crop} এর জন্য সেরা জৈব স্প্রে কোনটি?",
        "sugg_prevent": "{crop} এ এটি কীভাবে প্রতিরোধ করবেন?",
        "sugg_rsk": "নিকটতম কৃষি বিজ্ঞান কেন্দ্র (KVK) কোথায় অবস্থিত?"
    },
    "or": {
        "soil_surface_assessment": "🌱 **ଦୃଶ୍ୟ ମାଟି ପୃଷ୍ଠଭାଗ ମୂଲ୍ୟାଙ୍କନ:**",
        "provisional_texture": "• **ଅସ୍ଥାୟୀ ଗଠନ:**",
        "surface_condition": "• **ପୃଷ୍ଠଭାଗ ସ୍ଥିତି:**",
        "observed_traits": "• **ଦେଖାଯାଇଥିବା ଲକ୍ଷଣ:**",
        "chemical_nutrients_note": "• **ରାସାୟନିକ ପୋଷକ ତତ୍ତ୍ୱ (NPK / pH / EC):** ମୃତ୍ତିକା ସ୍ୱାସ୍ଥ୍ୟ କାର୍ଡ ପରୀକ୍ଷା ଆବଶ୍ୟକ।",
        "soil_mgmt_steps": "🌿 **ପରାମର୍ଶିତ ମୃତ୍ତିକା ପରିଚାଳନା ପଦକ୍ଷେପ:**",
        "top_recommended_crops": "🌾 **ଏହି ମାଟି ଓ ଋତୁ ପାଇଁ ପ୍ରମୁଖ ଫସଲ:**",
        "foliage_health_check": "🌿 **ଗଛ ପତ୍ର ସ୍ୱାସ୍ଥ୍ୟ ପରୀକ୍ଷା:**",
        "identified_crop": "• **ଚିହ୍ନଟ ହୋଇଥିବା ଫସଲ:**",
        "condition": "• **ସ୍ଥିତି:**",
        "healthy_desc": "ଫସଲର ପତ୍ର ସୁସ୍ଥ ଓ ସତେଜ ଦେଖାଯାଉଛି, କୌଣସି ରୋଗ ନାହିଁ।",
        "pathology_assessment": "🔍 **ଦୃଶ୍ୟ ଫସଲ ରୋଗ ମୂଲ୍ୟାଙ୍କନ:**",
        "suspected_condition": "• **ସନ୍ଦେହଜନକ ସ୍ଥିତି:**",
        "visible_symptoms": "• **ଦୃଶ୍ୟମାନ ଲକ୍ଷଣ:**",
        "low_risk_mgmt_steps": "🌿 **ପରାମର୍ଶିତ କମ୍ ବିପଦ ପରିଚାଳନା ପଦକ୍ଷେପ:**",
        "provisional_disclaimer": "⚠️ *ଦୃଶ୍ୟ AI ମୂଲ୍ୟାଙ୍କନ ଅସ୍ଥାୟୀ। ରାସାୟନିକ ପ୍ରୟୋଗ ପୂର୍ବରୁ କୃଷି କେନ୍ଦ୍ର କିମ୍ବା KVK ବିଶେଷଜ୍ଞଙ୍କ ସହ ପରାମର୍ଶ କରନ୍ତୁ।*",
        "no_target_warning": "ଫଟୋରେ କୌଣସି ପତ୍ର କିମ୍ବା ଚାଷ ଜମି ମାଟି ମିଳିଲା ନାହିଁ।",
        "grade_healthy": "ଗ୍ରେଡ୍: 0/4 - ସୁସ୍ଥ",
        "visual_severity_prefix": "ଦୃଶ୍ୟ ଗମ୍ଭୀରତା:",
        "sugg_spray": "{crop} ପାଇଁ ସର୍ବୋତ୍ତମ ଜୈବିକ ସ୍ପ୍ରେ କ’ଣ?",
        "sugg_prevent": "{crop} ରେ ଏହାକୁ କିପରି ରୋକିବେ?",
        "sugg_rsk": "ନିକଟସ୍ଥ କୃଷି ବିଜ୍ଞାନ କେନ୍ଦ୍ର (KVK) କେଉଁଠାରେ ଅଛି?"
    },
    "as": {
        "soil_surface_assessment": "🌱 **দৃশ্যমান মাটিৰ পৃষ্ঠ মূল্যায়ন:**",
        "provisional_texture": "• **অস্থায়ী গঠন:**",
        "surface_condition": "• **পৃষ্ঠৰ অৱস্থা:**",
        "observed_traits": "• **পৰ্যবেক্ষিত লক্ষণসমূহ:**",
        "chemical_nutrients_note": "• **ৰাসায়নিক পুষ্টি উপাদান (NPK / pH / EC):** মৃত্তিকা স্বাস্থ্য কাৰ্ড পৰীক্ষাৰ প্ৰয়োজন।",
        "soil_mgmt_steps": "🌿 **পৰামৰ্শ দিয়া মাটি ব্যৱস্থাপনা পদক্ষেপ:**",
        "top_recommended_crops": "🌾 **এই মাটি আৰু ঋতুৰ বাবে শ্ৰেষ্ঠ শস্য:**",
        "foliage_health_check": "🌿 **উদ্ভিদৰ পাতৰ স্বাস্থ্য পৰীক্ষা:**",
        "identified_crop": "• **চিনাক্ত কৰা শস্য:**",
        "condition": "• **অৱস্থা:**",
        "healthy_desc": "শস্যৰ পাতবোৰ সুস্থ আৰু সতেজ দেখা গৈছে, কোনো সক্ৰিয় ৰোগ নাই।",
        "pathology_assessment": "🔍 **দৃশ্যমান শস্য ৰোগ মূল্যায়ন:**",
        "suspected_condition": "• **সম্ভাৱ্য অৱস্থা:**",
        "visible_symptoms": "• **দৃশ্যমান লক্ষণসমূহ:**",
        "low_risk_mgmt_steps": "🌿 **পৰামৰ্শ দিয়া কম বিপদাশংকাযুক্ত ব্যৱস্থাপনা পদক্ষেপসমূহ:**",
        "provisional_disclaimer": "⚠️ *দৃশ্যমান AI মূল্যায়ন অস্থায়ী। ৰাসায়নিক প্ৰয়োগৰ পূৰ্বে স্থানীয় কৃষি কেন্দ্ৰ বা KVK বিশেষজ্ঞৰ সৈতে নিশ্চিত কৰক।*",
        "no_target_warning": "সংলগ্ন ফটোত কোনো পাত বা কৃষি মাটি পোৱা নগ’ল।",
        "grade_healthy": "শ্ৰেণী: 0/4 - সুস্থ",
        "visual_severity_prefix": "দৃশ্যমান তীব্ৰতা:",
        "sugg_spray": "{crop}ৰ বাবে সৰ্বোত্তম জৈৱিক স্প্ৰে কি?",
        "sugg_prevent": "{crop}ত ইয়াক কেনেকৈ প্ৰতিৰোধ কৰিব?",
        "sugg_rsk": "ওচৰৰ কৃষি বিজ্ঞান কেন্দ্ৰ (KVK) ক’ত আছে?"
    },
    "ur": {
        "soil_surface_assessment": "🌱 **بصری مٹی کی سطح کا معائنہ:**",
        "provisional_texture": "• **عارضی ساخت:**",
        "surface_condition": "• **سطح کی حالت:**",
        "observed_traits": "• **مشاہدہ کی گئی خصوصیات:**",
        "chemical_nutrients_note": "• **کیمیائی غذائی اجزاء (NPK / pH / EC):** لیبارٹری مٹی ہیلتھ کارڈ ٹیسٹ درکار ہے۔ کیمرہ کیمیائی اجزاء نہیں ناپ سکتا۔",
        "soil_mgmt_steps": "🌿 **تجویز کردہ مٹی کے انتظامی اقدامات:**",
        "top_recommended_crops": "🌾 **اس مٹی اور موسم کے لیے بہترین فصلیں:**",
        "foliage_health_check": "🌿 **پودے کے پتوں کی صحت کا معائنہ:**",
        "identified_crop": "• **شناخت شدہ فصل:**",
        "condition": "• **حالت:**",
        "healthy_desc": "پودے کے پتے صحت مند نظر آتے ہیں، کوئی فعال بیماری نہیں ہے۔",
        "pathology_assessment": "🔍 **بصری فصل کی بیماری کا تخمینہ:**",
        "suspected_condition": "• **مشتبہ حالت:**",
        "visible_symptoms": "• **نمایاں علامات:**",
        "low_risk_mgmt_steps": "🌿 **تجویز کردہ کم خطرے کے انتظامی اقدامات:**",
        "provisional_disclaimer": "⚠️ *بصری AI تخمینہ عارضی ہے۔ کیمیائی اسپرے کرنے سے پہلے اپنے مقامی زرعی ماہر یا KVK سے تصدیق کریں۔*",
        "no_target_warning": "منسلک تصویر میں پودے کا پتہ یا زرعی مٹی نہیں ملی۔",
        "grade_healthy": "درجہ: 0/4 - صحت مند",
        "visual_severity_prefix": "بصری شدت:",
        "sugg_spray": "{crop} کے لیے بہترین نامیاتی اسپرے کون سا ہے؟",
        "sugg_prevent": "{crop} میں اس سے بچاؤ کیسے کریں؟",
        "sugg_rsk": "قریب ترین زرعی امدادی مرکز / KVK کہاں ہے؟"
    }
}


def generate_chat_llm(
    message: str,
    crop: str = "Tomato",
    lang_code: str = "en",
    history: Optional[List[Dict[str, str]]] = None,
    audio_base64: Optional[str] = None,
    image_base64: Optional[str] = None,
    scan_target: str = "leaf",
    diagnosis_context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Generates a natural, intelligent, multi-topic agronomist response in the user's selected language.
    Supports text questions, attached leaf/soil photos, multi-turn follow-ups retaining diagnosis context,
    and runs on local Ollama gemma3:4b (or Google Gemini if configured).
    """
    orig_lang = (lang_code or "en").lower().strip()
    lang_code = orig_lang

    # Auto-detect native script in user's query if present (prevents English fallback when user speaks in regional script)
    detected_script = detect_script_language(message)
    switch_lang_code = None
    if detected_script and detected_script != lang_code:
        lang_code = detected_script
        switch_lang_code = detected_script

    lang_name = LANGUAGE_NAMES.get(lang_code, "English")

    # Detect if user specifically mentioned another crop in the message
    active_crop = detect_crop_mention(message, crop)

    # 0a. Handle attached photo diagnosis (Multimodal Chat)
    if image_base64:
        raw_b64 = image_base64.strip()
        if "," in raw_b64:
            raw_b64 = raw_b64.split(",", 1)[1]
        try:
            img_bytes = base64.b64decode(raw_b64)
            from app.services.vision_diagnosis import analyze_vision
            vision_res = analyze_vision(
                image_bytes=img_bytes,
                crop_hint=active_crop,
                scan_target=scan_target,
                lang=lang_code
            )

            detected_crop_name = vision_res.crop_identification.name or active_crop
            condition_name = vision_res.diagnosis.label or "Visual Assessment"
            severity_str = vision_res.visual_severity_grade or vision_res.diagnosis.severity
            obs_text = " ".join(vision_res.image_observations) if vision_res.image_observations else ""
            cures = [s.action for s in vision_res.care.steps[:4]] if vision_res.care and vision_res.care.steps else (
                vision_res.care.immediate_steps[:3] if vision_res.care else []
            )
            cures_formatted = "\n".join([f"• {c}" for c in cures]) if cures else ""

            p_strs = PHOTO_DIAGNOSIS_STRINGS.get(lang_code, PHOTO_DIAGNOSIS_STRINGS.get("en"))

            if vision_res.status == "no_target":
                reply = vision_res.warning or p_strs.get("no_target_warning")
            elif vision_res.status == "unavailable":
                reply = (
                    f"AI diagnosis is not configured on this server. "
                    f"Selected crop: {detected_crop_name}. Please configure GEMINI_API_KEY or VISION_PROVIDER=local in backend/.env."
                )
            elif scan_target == "soil" or vision_res.scan_target == "soil":
                rec_text = ""
                if vision_res.soil and vision_res.soil.recommendations and vision_res.soil.recommendations.best_matches:
                    top_crops = [f"{b.localized_name} ({b.sowing_window})" for b in vision_res.soil.recommendations.best_matches[:4]]
                    rec_header = p_strs.get("top_recommended_crops")
                    rec_text = f"\n\n{rec_header}\n" + "\n".join([f"• {c}" for c in top_crops])

                texture_info = f"{p_strs.get('provisional_texture')} {vision_res.soil.provisional_texture}\n" if vision_res.soil and vision_res.soil.provisional_texture else ""
                reply = (
                    f"{p_strs.get('soil_surface_assessment')}\n\n"
                    f"{texture_info}"
                    f"{p_strs.get('surface_condition')} {vision_res.soil.visible_condition if vision_res.soil else 'Surface examination completed.'}\n"
                    f"{p_strs.get('observed_traits')} {obs_text or 'Visual surface examination completed.'}\n"
                    f"{p_strs.get('chemical_nutrients_note')}\n\n"
                    f"{p_strs.get('soil_mgmt_steps')}\n{cures_formatted}"
                    f"{rec_text}"
                )
            else:
                is_healthy = vision_res.diagnosis.category == "healthy" or "healthy" in condition_name.lower()
                if is_healthy:
                    reply = (
                        f"{p_strs.get('foliage_health_check')}\n\n"
                        f"{p_strs.get('identified_crop')} {detected_crop_name}\n"
                        f"{p_strs.get('condition')} {condition_name} ({p_strs.get('grade_healthy')})\n"
                        f"{p_strs.get('observed_traits')} {obs_text}\n\n"
                        f"{p_strs.get('healthy_desc')}"
                    )
                else:
                    reply = (
                        f"{p_strs.get('pathology_assessment')}\n\n"
                        f"{p_strs.get('identified_crop')} {detected_crop_name}\n"
                        f"{p_strs.get('suspected_condition')} {condition_name} ({p_strs.get('visual_severity_prefix')} {severity_str})\n"
                        f"{p_strs.get('visible_symptoms')} {obs_text}\n\n"
                        f"{p_strs.get('low_risk_mgmt_steps')}\n{cures_formatted}\n\n"
                        f"{p_strs.get('provisional_disclaimer')}"
                    )

            sugg1 = p_strs.get("sugg_spray", "").format(crop=detected_crop_name)
            sugg2 = p_strs.get("sugg_prevent", "").format(crop=detected_crop_name)
            sugg3 = p_strs.get("sugg_rsk", "")

            return {
                "reply": reply,
                "crop": detected_crop_name,
                "language": lang_code,
                "provider": vision_res.provider,
                "suggestions": [sugg1, sugg2, sugg3],
                "diagnosis_result": vision_res,
                "scan_target": scan_target
            }
        except Exception as e:
            logger.warning(f"Error analyzing attached chat photo: {e}")

    # 0b. Check for Language Meta-Questions & Language Shift Requests
    lang_meta = handle_language_meta_or_switch(message, lang_code, active_crop, history)
    if lang_meta:
        return lang_meta

    # 0c. Handle non-plant / face / camera object feedback cleanly in Chat
    msg_low = (message or "").lower()
    if any(p in msg_low for p in [
        "my face", "not a plant", "i am not a plant", "i am human", "human face",
        "telling i am", "detecting my face", "this is a pen", "this is a phone", "not plant"
    ]):
        NON_PLANT_CHAT_REPLIES = {
            "kn": "ಕ್ಷಮಿಸಿ! ಅಗ್ರಿಸ್ಕ್ಯಾನ್ ಕೇವಲ ಬೆಳೆ ಎಲೆಗಳು ಮತ್ತು ಕೃಷಿ ಮಣ್ಣನ್ನು ಮಾತ್ರ ಪರೀಕ್ಷಿಸಲು ವಿನ್ಯಾಸಗೊಳಿಸಲಾಗಿದೆ. ಮಾನವನ ಮುಖ, ಕೈಗಳು ಅಥವಾ ಪೆನ್/ಗೋಡೆಯಂತಹ ವಸ್ತುಗಳಿಗೆ ಯಾವುದೇ ಸಸ್ಯ ರೋಗ ಅಥವಾ ಔಷಧಿ ಅನ್ವಯಿಸುವುದಿಲ್ಲ. ದಯವಿಟ್ಟು ವೀಡಿಯೊ ಕರೆಯಲ್ಲಿ ಕ್ಯಾಮರಾವನ್ನು ನೇರವಾಗಿ ನಿಜವಾದ ಬೆಳೆಯ ಎಲೆಯ ಮುಂದೆ ಹಿಡಿಯಿರಿ.",
            "te": "క్షమించండి! అగ్రిస్కాన్ కేవలం పంట ఆకులు మరియు వ్యవసాయ నేలను మాత్రమే పరీక్షించడానికి రూపొందించబడింది. మనిషి ముఖం, చేతులు లేదా పెన్/గోడ వంటి వస్తువులకు ఎలాంటి మొక్కల వ్యాధి లేదా మందు వర్తించదు. దయచేసి వీడియో కాల్‌లో కెమెరాను నేరుగా నిజమైన పంట ఆకు ఎదురుగా ఉంచండి.",
            "hi": "क्षमा करें! एग्रीस्कैन केवल फसल की पत्तियों और खेत की मिट्टी की जांच करने के लिए बनाया गया है। इंसान के चेहरे, हाथ या पेन/दीवार जैसी वस्तुओं पर कोई पौधे का रोग या दवा लागू नहीं होती। कृपया वीडियो कॉल में कैमरे को सीधे असली पौधे की पत्ती के सामने रखें।",
            "ta": "மன்னிக்கவும்! அக்ரிஸ்கேன் பயிர் இலைகள் மற்றும் மண்ணை மட்டுமே பரிசோதிக்க உருவாக்கப்பட்டது. மனித முகம் அல்லது பிற பொருட்களுக்கு எந்த தாவர மருந்தும் தேவையில்லை. வீடியோ அழைப்பில் கேமராவை நேரடியாக செடியின் இலையின் முன் காட்டவும்.",
            "ml": "ക്ഷമിക്കുക! അഗ്രിസ്കാൻ വിള ഇലകളും മണ്ണും പരിശോധിക്കാൻ മാത്രമാണ് രൂപകൽപ്പന ചെയ്തിരിക്കുന്നത്. മനുഷ്യന്റെ മുഖത്തിനോ മറ്റ് വസ്തുക്കൾക്കോ സസ്യ രോഗങ്ങളോ മരുന്നുകളോ ആവശ്യമില്ല.",
            "mr": "क्षमस्व! अॅग्रिस्कॅन केवळ पिकांची पाने आणि शेतातील माती तपासण्यासाठी तयार केले आहे. माणसाच्या चेहऱ्यावर किंवा वस्तूंवर कोणतेही झाडांचे रोग लागू होत नाहीत.",
            "gu": "માફ કરશો! એગ્રીસ્કેન માત્ર પાકના પાંદડા અને ખેતરની માટીની તપાસ માટે બનાવવામાં આવ્યું છે. માનવ ચહેરા કે અન્ય વસ્તુઓ પર છોડના રોગ લાગુ પડતા નથી.",
            "pa": "ਮਾਫ ਕਰਨਾ! ਐਗਰੀਸਕੈਨ ਸਿਰਫ ਫਸਲ ਦੇ ਪੱਤਿਆਂ ਅਤੇ ਖੇਤ ਦੀ ਮਿੱਟੀ ਦੀ ਜਾਂਚ ਲਈ ਬਣਾਇਆ ਗਿਆ ਹੈ। ਇਨਸਾਨੀ ਚਿਹਰੇ 'ਤੇ ਕੋਈ ਪੌਦਿਆਂ ਦੀ ਦਵਾਈ ਲਾਗੂ ਨਹੀਂ ਹੁੰਦੀ।",
            "bn": "দুঃখিত! অ্যাগ্রিস্ক্যান শুধুমাত্র ফসলের পাতা এবং কৃষি মাটি পরীক্ষার জন্য ডিজাইন করা হয়েছে। মানুষের মুখ বা জড় বস্তুর জন্য কোনো উদ্ভিদের চিকিৎসা প্রযোজ্য নয়।",
            "or": "କ୍ଷମା କରନ୍ତୁ! ଏଗ୍ରିସ୍କାନ୍ କେବଳ ଫସଲ ପତ୍ର ଏବଂ ମାଟି ପରୀକ୍ଷା ପାଇଁ ଡିଜାଇନ୍ କରାଯାଇଛି। ମଣିଷ ମୁହଁ କିମ୍ବା ବସ୍ତୁ ଉପରେ କୌଣସି ଗଛର ରୋଗ ଲାଗୁ ହୁଏ ନାହିଁ।",
            "as": "ক্ষমা কৰিব! এগ্ৰিস্কেন কেৱল শস্যৰ পাত আৰু কৃষি মাটি পৰীক্ষাৰ বাবে তৈয়াৰ কৰা হৈছে। মানুহৰ মুখ বা কোনো বস্তুৰ বাবে উদ্ভিদৰ ঔষধ প্ৰযোজ্য নহয়।",
            "ur": "معذرت! ایگری اسکین صرف فصل کے پتوں اور زرعی مٹی کے معائنے کے لیے بنایا گیا ہے۔ انسانی چہرے پر پودوں کا کوئی علاج لاگو نہیں ہوتا۔",
            "en": "I understand — human faces, hands, and everyday objects like pens, desks, or walls are NOT plants and should never be given a crop disease diagnosis or treatment. AgriScan only diagnoses genuine plant leaves (and agricultural soil when Soil Scan is selected). Please point your camera directly at a green crop leaf in bright light during a scan or video call."
        }
        return {
            "reply": NON_PLANT_CHAT_REPLIES.get(lang_code, NON_PLANT_CHAT_REPLIES["en"]),
            "crop": active_crop,
            "language": lang_code,
            "provider": f"AgriScan Vision Safety ({lang_name})",
            "suggestions": [
                f"What symptoms indicate {active_crop} disease?",
                "How should I position a leaf in the camera?"
            ]
        }

    # 1. Local Ollama LLM provider (gemma3:4b)
    if getattr(settings, "VISION_PROVIDER", "gemini").lower() == "local":
        ollama_url = getattr(settings, "LOCAL_VISION_URL", "http://127.0.0.1:11434/api/generate")
        ollama_model = getattr(settings, "LOCAL_VISION_MODEL", "gemma3:4b")
        try:
            prompt_parts = [
                f"You are AgriScan AI, a trusted agricultural expert and AI crop doctor speaking warmly with an Indian farmer.",
                f"Active Crop: {active_crop}.",
                f"CRITICAL REQUIREMENT: You MUST respond EXCLUSIVELY in the native script of {lang_name} ({lang_code}).",
                f"NATURAL HUMAN TONE: Speak like a real, helpful human agronomist in the farmer's mother tongue.",
                f"Keep your response concise, helpful, and culturally respectful (3-5 sentences).",
                f"Provide actionable organic and cultural guidance. Distinguish organic measures from chemical controls.",
            ]
            if diagnosis_context:
                if diagnosis_context.get("scan_target") == "soil" or diagnosis_context.get("soil"):
                    soil_data = diagnosis_context.get("soil", {})
                    ctx_texture = soil_data.get("provisional_texture") or "Loamy"
                    ctx_obs = soil_data.get("visible_condition") or "Soil surface checked"
                    rec_crops = [b.get("localized_name") or b.get("crop_name") for b in soil_data.get("recommendations", {}).get("best_matches", [])[:3]]
                    crops_str = ", ".join(rec_crops) if rec_crops else "Chickpea, Wheat, Ragi"
                    prompt_parts.append(
                        f"RECENT SOIL SCAN CONTEXT: The farmer previously scanned field soil. Provisional texture: {ctx_texture}. "
                        f"Surface condition: {ctx_obs}. Top recommended crops: {crops_str}. "
                        f"Answer the farmer's question regarding crop suitability, soil health, drainage, or organic amendments."
                    )
                else:
                    ctx_crop = diagnosis_context.get("crop") or diagnosis_context.get("detected_crop") or active_crop
                    ctx_disease = diagnosis_context.get("disease_name") or diagnosis_context.get("diagnosis", {}).get("label") or "Foliar Condition"
                    ctx_sev = diagnosis_context.get("visual_severity_grade") or diagnosis_context.get("severity") or "Provisional"
                    prompt_parts.append(
                        f"RECENT DIAGNOSIS CONTEXT: The farmer previously scanned {ctx_crop} showing suspected {ctx_disease} (Visual Severity: {ctx_sev}). Answer follow-up questions in relation to this diagnosis."
                    )

            if history:
                prev_text = "\n".join([f"{h.get('sender', 'user')}: {h.get('text', '')}" for h in history[-3:]])
                prompt_parts.append(f"Recent Conversation:\n{prev_text}")

            prompt_parts.append(f"Farmer Query: {message}\n\nAgriScan AI ({lang_name}):")
            full_prompt = "\n\n".join(prompt_parts)

            ollama_payload = {
                "model": ollama_model,
                "prompt": full_prompt,
                "stream": False,
                "keep_alive": "15m",
                "options": {
                    "num_predict": 250,
                    "temperature": 0.3
                }
            }
            req = urllib.request.Request(
                ollama_url,
                data=json.dumps(ollama_payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "User-Agent": "AgriScan-Chat/1.0"}
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                if resp.status == 200:
                    ollama_res = json.loads(resp.read().decode("utf-8"))
                    gen_text = (ollama_res.get("response") or "").strip()
                    if gen_text:
                        res_payload = {
                            "reply": gen_text,
                            "crop": active_crop,
                            "language": lang_code,
                            "provider": f"Local AI ({ollama_model})",
                            "suggestions": [
                                f"How to prepare organic spray for {active_crop}?",
                                f"What is the fertilizer schedule for {active_crop}?",
                                "Where is the nearest RSK / KVK?"
                            ]
                        }
                        if switch_lang_code:
                            res_payload["switch_language"] = switch_lang_code
                        return res_payload
        except Exception as e:
            logger.warning(f"Local Ollama chat generation skipped or timed out ({e}), falling back to agronomist engine")

    # 1b. Real Google Gemini LLM API Call (if key is configured on server)
    if genai_client and active_gemini_key:
        try:
            model = genai_client.GenerativeModel(settings.LLM_MODEL)
            system_prompt = (
                f"You are AgriScan AI, a trusted, world-class agricultural expert and AI crop doctor speaking warmly with a farmer. "
                f"Active Crop: {active_crop}. "
                f"CRITICAL REQUIREMENT: You MUST respond EXCLUSIVELY in the native script of {lang_name} "
                f"(e.g., if Telugu, write natural, fluent Telugu script తెలుగు; if Kannada, Kannada script ಕನ್ನಡ; if Hindi, Devanagari हिन्दी; if Tamil, தமிழ் script). "
                f"NATURAL HUMAN TONE: Speak like a real, helpful human agronomist in the farmer's mother tongue. "
                f"Use natural idioms and polite, respectful phrasing (e.g. respectful greetings like నమస్కారం, ನಮಸ್ಕಾರ, नमस्ते, வணக்கம்). "
                f"Avoid robotic, stiff, or literal machine-translated English phrases. "
                f"GENERAL LLM CAPABILITIES: Answer WHATEVER the customer asks — exactly like a general LLM (ChatGPT/Gemini). "
                f"If the user asks an agricultural or plant pathology question, provide actionable diagnosis, certified organic remedies, chemical dosages per liter, and safety precautions in clear native terms. "
                f"If the user asks about ANY OTHER TOPIC (mathematics, science, government schemes, weather, daily life, general questions), answer thoroughly, accurately, and naturally in their chosen language."
            )

            chat_context = system_prompt + f"\n\nActive Crop: {active_crop}\nFarmer Query: {message}"
            if diagnosis_context:
                ctx_crop = diagnosis_context.get("crop") or active_crop
                ctx_disease = diagnosis_context.get("disease_name") or "Foliar Condition"
                chat_context = f"{system_prompt}\n\nRecent Diagnosis Context:\nCrop: {ctx_crop}, Suspected: {ctx_disease}\n\nFarmer Query: {message}"
            elif history:
                prev_text = "\n".join([f"{h.get('sender', 'user')}: {h.get('text', '')}" for h in history[-4:]])
                chat_context = f"{system_prompt}\n\nRecent Conversation Context:\n{prev_text}\n\nFarmer Query: {message}"

            response = model.generate_content(chat_context)
            reply_text = response.text.strip()

            # Dynamic suggestions based on active crop
            suggestions = [
                f"How to prepare organic spray for {active_crop}?",
                f"What is the exact fertilizer dosage for {active_crop}?",
                "Where is the nearest Raitha Samparka Kendra / KVK?"
            ]

            res_payload = {
                "reply": reply_text,
                "crop": active_crop,
                "language": lang_code,
                "provider": "Google Gemini 1.5 Flash",
                "suggestions": suggestions
            }
            if switch_lang_code:
                res_payload["switch_language"] = switch_lang_code
            return res_payload
        except Exception as e:
            logger.warning(f"Gemini API call failed, seamlessly falling back to localized agronomist engine: {e}")

    # 2. Mathematical Calculations & Land Acreage Conversions
    math_ans = try_solve_math(message, lang_code)
    if math_ans:
        res_payload = {
            "reply": math_ans,
            "crop": active_crop,
            "language": lang_code,
            "provider": f"AgriScan Universal Calculator ({lang_name})",
            "suggestions": ["Convert 2.5 Hectares to Acres", "What is 15% of 8500?", "Calculate spray dosage for 1 acre"]
        }
        if switch_lang_code:
            res_payload["switch_language"] = switch_lang_code
        return res_payload

    # 3. Targeted Agricultural Pathology & Agronomic Intent Check
    msg_lower = message.lower().strip()
    intent = classify_query_intent(msg_lower)

    # If the user is asking about specific disease symptoms, pests, fertilizers, dosages, or irrigation:
    if intent not in ["general_advice", "conversational"]:
        result = build_expert_response(active_crop, intent, lang_code)
        res_payload = {
            "reply": result["reply"],
            "crop": active_crop,
            "language": lang_code,
            "provider": f"AgriScan Trained Agro-Doctor ({lang_name})",
            "suggestions": result["suggestions"]
        }
        if switch_lang_code:
            res_payload["switch_language"] = switch_lang_code
        return res_payload

    # 4. Universal General LLM Engine (Answers ANY other question, scheme, science, general knowledge, templates, chit-chat)
    gen_result = synthesize_general_llm_answer(message, active_crop, lang_code)
    res_payload = {
        "reply": gen_result["reply"],
        "crop": active_crop,
        "language": lang_code,
        "provider": f"AgriScan Universal LLM ({lang_name})",
        "suggestions": gen_result.get("suggestions", [])
    }
    if switch_lang_code:
        res_payload["switch_language"] = switch_lang_code
    return res_payload


def analyze_video_frame_multimodal(*args, **kwargs):
    from app.ai_chat_and_video.video_call_service import analyze_video_frame_multimodal as _fn
    return _fn(*args, **kwargs)
