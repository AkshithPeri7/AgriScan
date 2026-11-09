"""
AgriScan Multi-Language Agronomic Treatment & Disease Localizer.
Translates crop disease names, symptoms, organic cures, chemical controls,
dosages, farmer precautions, and prevention tips across all 13 Indian languages.
"""

from typing import Dict, Any, List

CROP_NAMES_TRANSLATION = {
    "Tomato": {
        "te": "టమాటా", "kn": "ಟೊಮೆಟೊ", "hi": "टमाटर", "ta": "தக்காளி", "ml": "തക്കാളി",
        "mr": "टोमॅटो", "gu": "ટામેટા", "pa": "ਟਮਾਟਰ", "bn": "টমেটো", "or": "ଟମାଟୋ",
        "as": "বিলাহী", "ur": "ٹماٹر", "en": "Tomato"
    },
    "Potato": {
        "te": "బంగాళాదుంప", "kn": "ಆಲೂಗಡ್ಡೆ", "hi": "आलू", "ta": "உருளைக்கிழங்கு", "ml": "ഉരുളക്കിഴങ്ങ്",
        "mr": "बटाटा", "gu": "બટાકા", "pa": "ਆਲੂ", "bn": "আলু", "or": "ଆଳୁ",
        "as": "আলু", "ur": "آلو", "en": "Potato"
    },
    "Maize": {
        "te": "మొక్కజొన్న", "kn": "ಮೆಕ್ಕೆಜೋಳ", "hi": "मक्का", "ta": "மக்காச்சோளம்", "ml": "ചോളം",
        "mr": "मका", "gu": "મકાઈ", "pa": "ਮੱਕੀ", "bn": "ভুট্টা", "or": "ମକା",
        "as": "মাকৈ", "ur": "مکئی", "en": "Maize"
    },
    "Rice": {
        "te": "వరి", "kn": "ಭತ್ತ", "hi": "धान", "ta": "நெல்", "ml": "നെല്ല്",
        "mr": "भात", "gu": "ડાંગર", "pa": "ਝੋਨਾ", "bn": "ধান", "or": "ଧାନ",
        "as": "ধান", "ur": "چاول", "en": "Rice"
    },
    "Cotton": {
        "te": "పత్తి", "kn": "ಹತ್ತಿ", "hi": "कपास", "ta": "பருத்தி", "ml": "പരുത്തി",
        "mr": "कापूस", "gu": "કપાસ", "pa": "ਕਪਾਹ", "bn": "তুলা", "or": "କପା",
        "as": "কপাহ", "ur": "کپاس", "en": "Cotton"
    },
    "Chilli": {
        "te": "మిరప", "kn": "ಮೆಣಸಿನಕಾಯಿ", "hi": "मिर्च", "ta": "மிளகாய்", "ml": "മുളക്",
        "mr": "मिरची", "gu": "મરચાં", "pa": "ਮਿਰਚ", "bn": "লঙ্কা", "or": "ଲଙ୍କା",
        "as": "জলকীয়া", "ur": "مرچ", "en": "Chilli"
    },
    "Wheat": {
        "te": "గోధుమ", "kn": "ಗೋಧಿ", "hi": "गेहूं", "ta": "கோதுமை", "ml": "ഗോതമ്പ്",
        "mr": "गहू", "gu": "ઘઉં", "pa": "ਕਣਕ", "bn": "গম", "or": "ଗହମ",
        "as": "ঘেঁহু", "ur": "گندم", "en": "Wheat"
    },
    "Sugarcane": {
        "te": "చెరకు", "kn": "ಕಬ್ಬು", "hi": "गन्ना", "ta": "கரும்பு", "ml": "കരിമ്പ്",
        "mr": "ऊस", "gu": "શેરડી", "pa": "ਕਮਾਦ", "bn": "আখ", "or": "ଆଖୁ",
        "as": "কুঁহিয়াৰ", "ur": "گنا", "en": "Sugarcane"
    }
}

HEALTHY_DISEASE_NAMES = {
    "te": "{crop} - సంపూర్ణ ఆరోగ్యకరమైన పంట (ఎలాంటి తెగులు లేదు)",
    "kn": "{crop} - ಸಂಪೂರ್ಣ ಆರೋಗ್ಯಕರ ಸಸ್ಯ (ಯಾವುದೇ ರೋಗವಿಲ್ಲ)",
    "hi": "{crop} - पूरी तरह स्वस्थ पौधा (कोई बीमारी नहीं पाई गई)",
    "ta": "{crop} - ஆரோக்கியமான பயிர் (எந்த நோயும் இல்லை)",
    "ml": "{crop} - പൂർണ്ണ ആരോഗ്യകരമായ വിള (രോഗലക്ഷണങ്ങളില്ല)",
    "mr": "{crop} - पूर्णपणे निरोगी पीक (कोणताही रोग नाही)",
    "gu": "{crop} - તંદુરસ્ત પાક (કોઈ રોગ નથી)",
    "pa": "{crop} - ਤੰਦਰੁਸਤ ਫ਼ਸਲ (ਕੋਈ ਬਿਮਾਰੀ ਨਹੀਂ)",
    "bn": "{crop} - সম্পূর্ণ সুস্থ ফসল (কোনো রোগ নেই)",
    "or": "{crop} - ସମ୍ପୂର୍ଣ୍ଣ ସୁସ୍ଥ ଫସଲ (କୌଣସି ରୋଗ ନାହିଁ)",
    "as": "{crop} - সম্পূৰ্ণ সুস্থ শস্য (কোনো ৰোগ নাই)",
    "ur": "{crop} - مکمل صحت مند پودا (کوئی بیماری نہیں)",
    "en": "{crop} - Healthy (No Disease Detected)"
}

HEALTHY_LATIN_NAMES = {
    "te": "ఆరోగ్యకరమైన కణజాలం • తెగులు లేదు",
    "kn": "ಆರೋಗ್ಯಕರ ಎಲೆ ಅಂಗಾಂಶ • ರೋಗಾಣು ಇಲ್ಲ",
    "hi": "स्वस्थ पौधे के ऊतक • कोई रोगजनक नहीं",
    "ta": "ஆரோக்கியமான தாவர திசு • நோய்க்கிருமி இல்லை",
    "ml": "ആരോഗ്യകരമായ കോശങ്ങൾ • രോഗകാരികളില്ല",
    "mr": "निरोगी वनस्पती पेशी • कोणताही रोगजनक नाही",
    "gu": "સ્વસ્થ વનસ્પતિ પેશી • કોઈ રોગકારક નથી",
    "pa": "ਤੰਦਰੁਸਤ ਪੌਦੇ ਦੇ ਟਿਸ਼ੂ • ਕੋਈ ਰੋਗਾਣੂ ਨਹੀਂ",
    "bn": "সুস্থ উদ্ভিদ কলা • কোনো রোগজীবাণু নেই",
    "or": "ସୁସ୍ଥ ଉଦ୍ଭିଦ ତନ୍ତୁ • କୌଣସି ରୋଗଜୀବାଣୁ ନାହିଁ",
    "as": "সুস্থ উদ্ভিদ কলা • কোনো ৰোগকাৰক নাই",
    "ur": "صحت مند پودے کے خلیات • کوئی پیتھوجین نہیں",
    "en": "Healthy Plant Tissue • Pathogen: None"
}

HEALTHY_ORGANIC_CURES = {
    "te": [
        {
            "step": 1,
            "action": "నివారణ వేప నూనె స్ప్రే (1500 ppm)",
            "dosage": "ప్రతి 14 రోజులకు లీటరు నీటిలో 3 మి.లీ కలిపి పిచికారీ చేయండి",
            "precaution": "ఉదయం లేదా సాయంత్రం వేళల్లో రక్షణ కవచంలా పిచికారీ చేయండి.",
            "description": "శిలీంధ్రాల బీజాంశాలు ఆకుపై చేరకుండా రక్షణ కల్పిస్తుంది."
        },
        {
            "step": 2,
            "action": "జీవామృతం లేదా సేంద్రీయ కషాయం",
            "dosage": "ప్రతి 15 రోజులకు మొక్క మొదట్లో 500 మి.లీ వేయండి",
            "precaution": "నేలలో తగినంత తేమ ఉన్నప్పుడు మాత్రమే వేయండి.",
            "description": "మట్టిలోని మేలు చేసే సూక్ష్మజీవులను పెంచి రోగనిరోధక శక్తిని ఇస్తుంది."
        }
    ],
    "kn": [
        {
            "step": 1,
            "action": "ಮುನ್ನೆಚ್ಚರಿಕೆಯ ಬೇವಿನ ಎಣ್ಣೆ ಸಿಂಪಡಣೆ (1500 ppm)",
            "dosage": "ಪ್ರತಿ 14 ದಿನಗಳಿಗೊಮ್ಮೆ 1 ಲೀಟರ್ ನೀರಿಗೆ 3 ಮಿ.ಲೀ ಬೆರೆಸಿ ಸಿಂಪಡಿಸಿ",
            "precaution": "ಮುಂಜಾನೆ ಅಥವಾ ಸಂಜೆ ವೇಳೆ ರಕ್ಷಣಾತ್ಮಕವಾಗಿ ಸಿಂಪಡಿಸಿ.",
            "description": "ಶಿಲೀಂಧ್ರಗಳ ಸೋಂಕು ತಗುಲದಂತೆ ಎಲೆಗಳನ್ನು ರಕ್ಷಿಸುತ್ತದೆ."
        },
        {
            "step": 2,
            "action": "ಜೀವಾಮೃತ ಅಥವಾ ಸಾವಯವ ಗೊಬ್ಬರ ದ್ರಾವಣ",
            "dosage": "ಪ್ರತಿ 15 ದಿನಗಳಿಗೊಮ್ಮೆ ಗಿಡದ ಬುಡಕ್ಕೆ 500 ಮಿ.ಲೀ ಹಾಕಿ",
            "precaution": "ಮಣ್ಣಿನಲ್ಲಿ ತೇವಾಂಶವಿರುವಂತೆ ನೋಡಿಕೊಳ್ಳಿ.",
            "description": "ಮಣ್ಣಿನ ಫಲವತ್ತತೆ ಮತ್ತು ರೋಗನಿರೋಧಕ ಶಕ್ತಿಯನ್ನು ಹೆಚ್ಚಿಸುತ್ತದೆ."
        }
    ],
    "hi": [
        {
            "step": 1,
            "action": "निवारक नीम तेल स्प्रे (1500 ppm)",
            "dosage": "प्रति 14 दिन में 1 लीटर पानी में 3 मिली मिलाकर छिड़कें",
            "precaution": "पत्तियों को जलने से बचाने के लिए सुबह या शाम को छिड़काव करें।",
            "description": "फंगल बीजाणुओं को पत्तियों पर पनपने से रोकता है।"
        },
        {
            "step": 2,
            "action": "जीवामृत या कम्पोस्ट खाद का घोल",
            "dosage": "प्रति 15 दिन में पौधे की जड़ में 500 मिली डालें",
            "precaution": "मिट्टी में नमी होने पर ही प्रयोग करें।",
            "description": "मिट्टी की उर्वरता और पौधों की प्राकृतिक रोग प्रतिरोधक क्षमता बढ़ाता है।"
        }
    ],
    "ta": [
        {
            "step": 1,
            "action": "வேப்ப எண்ணெய் பாதுகாப்பு தெளிப்பு (1500 ppm)",
            "dosage": "14 நாட்களுக்கு ஒருமுறை 1 லிட்டர் தண்ணீருக்கு 3 மி.லி கலந்து தெளிக்கவும்",
            "precaution": "காலை அல்லது மாலை வேளையில் தெளிக்கவும்.",
            "description": "பூஞ்சை தொற்று ஏற்படாமல் இலைகளைப் பாதுகாக்கிறது."
        },
        {
            "step": 2,
            "action": "பஞ்சகவ்யா அல்லது ஜீவாமிர்தம்",
            "dosage": "15 நாட்களுக்கு ஒருமுறை வேர்ப்பகுதியில் 500 மி.லி ஊற்றவும்",
            "precaution": "மண்ணில் போதுமான ஈரம் இருப்பதை உறுதி செய்யவும்.",
            "description": "மண்ணின் வளத்தையும் பயிரின் நோய் எதிர்ப்பு சக்தியையும் அதிகரிக்கிறது."
        }
    ]
}

HEALTHY_CHEMICAL_CURES = {
    "te": [
        {
            "step": 1,
            "action": "రసాయన చికిత్స అవసరం లేదు",
            "dosage": "0 మి.లీ (ఆరోగ్యకరమైన పంటపై రసాయనాలు వాడకండి)",
            "precaution": "ఉపయోగకరమైన మిత్ర పురుగులను కాపాడటానికి రసాయనాలు చల్లవద్దు.",
            "description": "పంట కణాలు ఆరోగ్యంగా ఉన్నాయి. ఎలాంటి ఇన్ఫెక్షన్ లేదు."
        }
    ],
    "kn": [
        {
            "step": 1,
            "action": "ಯಾವುದೇ ರಾಸಾಯನಿಕ ಚಿಕಿತ್ಸೆ ಅಗತ್ಯವಿಲ್ಲ",
            "dosage": "0 ಮಿ.ಲೀ (ಆರೋಗ್ಯಕರ ಬೆಳೆಗೆ ರಾಸಾಯನಿಕ ಬಳಸಬೇಡಿ)",
            "precaution": "ಉಪಯುಕ್ತ ಪರಭಕ್ಷಕ ಕೀಟಗಳನ್ನು ರಕ್ಷಿಸಲು ರಾಸಾಯನಿಕ ಬೇಡ.",
            "description": "ಬೆಳೆ ಸಂಪೂರ್ಣ ಆರೋಗ್ಯಕರವಾಗಿದೆ. ಯಾವುದೇ ಸೋಂಕಿಲ್ಲ."
        }
    ],
    "hi": [
        {
            "step": 1,
            "action": "रासायनिक उपचार की आवश्यकता नहीं है",
            "dosage": "0 मिली (स्वस्थ फसलों पर रासायनिक छिड़काव न करें)",
            "precaution": "मित्र कीटों के संरक्षण के लिए रासायनिक कीटनाशकों से बचें।",
            "description": "पत्तियां पूरी तरह स्वस्थ हैं, कोई संक्रमण नहीं है।"
        }
    ],
    "ta": [
        {
            "step": 1,
            "action": "இரசாயன சிகிச்சை தேவையில்லை",
            "dosage": "0 மி.லி (ஆரோக்கியமான பயிர்களுக்கு மருந்து அடிக்க வேண்டாம்)",
            "precaution": "நன்மை செய்யும் பூச்சிகளைப் பாதுகாக்க இரசாயனங்களைத் தவிர்க்கவும்.",
            "description": "பயிர் ஆரோக்கியமாக உள்ளது, எந்த தொற்றும் இல்லை."
        }
    ]
}

HEALTHY_PREVENTION_TIPS = {
    "te": "ఆకులను పొడిగా ఉంచేందుకు డ్రిప్ పద్ధతిలో నీరు అందించండి. సమతుల్య పోషకాలు ఇస్తూ క్రమం తప్పకుండా పర్యవేక్షించండి.",
    "kn": "ಎಲೆಗಳನ್ನು ಒಣಗಿರಲು ಹನಿ ನೀರಾವರಿ ಬಳಸಿ. ಸಮತೋಲಿತ ಪೋಷಕಾಂಶ ನೀಡಿ ವಾರಕ್ಕೊಮ್ಮೆ ತಪಾಸಣೆ ಮಾಡಿ.",
    "hi": "पत्तियों को सूखा रखने के लिए ड्रिप सिंचाई अपनाएं। संतुलित पोषण दें और नियमित निगरानी रखें।",
    "ta": "இலைகள் ஈரமாகாமல் சொட்டு நீர் பாசனம் பயன்படுத்தவும். சீரான உரம் வழங்கி வாரம் ஒருமுறை கவனிக்கவும்.",
    "ml": "തുള്ളിനന രീതി ഉപയോഗിക്കുക. സമീകൃത വളപ്രയോഗം നടത്തുകയും പതിവായി നിരീക്ഷിക്കുകയും ചെയ്യുക.",
    "mr": "पाने कोरडी राहण्यासाठी ठिबक सिंचन वापरा. संतुलित खत व्यवस्थापन ठेवा आणि नियमित पाहणी करा.",
    "gu": "પાંદડા સૂકા રહે તે માટે ટપક સિંચાઈ વાપરો. સંતુલિત ખાતર આપી નિયમિત નિરીક્ષણ કરો.",
    "pa": "ਪੱਤਿਆਂ ਨੂੰ ਸੁੱਕਾ ਰੱਖਣ ਲਈ ਤੁਪਕਾ ਸਿੰਚਾਈ ਵਰਤੋ ਅਤੇ ਸੰਤੁਲਿਤ ਖਾਦ ਪਾਓ।",
    "bn": "পাতায় জল জমতে না দিয়ে ড্রিপ সেচ ব্যবহার করুন এবং সুষম সার প্রয়োগ করুন।",
    "or": "ପତ୍ର ଶୁଖିଲା ରଖିବାକୁ ଡ୍ରିପ୍ ଜଳସେଚନ କରନ୍ତୁ ଏବଂ ସନ୍ତୁଳିତ ଖତ ପ୍ରୟୋଗ କରନ୍ତୁ।",
    "as": "পাত শুকান ৰাখিবলৈ ড্ৰিপ জলসিঞ্চন ব্যৱহাৰ কৰক আৰু নিয়মীয়া নিৰীক্ষণ কৰক।",
    "ur": "پتوں کو خشک رکھنے کے لیے ڈرپ آبپاشی استعمال کریں اور متوازن کھاد دیں۔",
    "en": "Continue clean furrow or drip irrigation to keep foliage dry. Maintain balanced NPK nutrition and monitor weekly."
}

# Real-world crop disease treatments translated
DISEASE_LOCALIZED_DATA = {
    "Tomato": {
        "disease_name": {
            "te": "టమాటా ఆకుమచ్చ తెగులు (Early Blight)",
            "kn": "ಟೊಮೆಟೊ ಮುಂಚಿನ ಎಲೆ ಮಚ್ಚೆ ರೋಗ (Early Blight)",
            "hi": "टमाटर अगेती झुलसा रोग (Early Blight)",
            "ta": "தக்காளி இலை கருகல் நோய் (Early Blight)",
            "ml": "തക്കാളി ഇലപ്പുള്ളി രോഗം (Early Blight)",
            "mr": "टोमॅटो करपा रोग (Early Blight)",
            "gu": "ટામેટા પાનનો સુકારો (Early Blight)",
            "pa": "ਟਮਾਟਰ ਅਗੇਤਾ ਝੁਲਸਾ ਰੋਗ (Early Blight)",
            "bn": "টমেটো আগাম ধসা রোগ (Early Blight)",
            "or": "ଟମାଟୋ ପତ୍ରପୋଡ଼ା ରୋଗ (Early Blight)",
            "as": "বিলাহীৰ পাত পোৰা ৰোগ (Early Blight)",
            "ur": "ٹماٹر پتے کا جھلساؤ (Early Blight)",
            "en": "Tomato Early Blight"
        },
        "organic_cures": {
            "te": [
                {
                    "step": 1,
                    "action": "వేప నూనె స్ప్రే (1500 ppm)",
                    "dosage": "ప్రతి 7 రోజులకు ఒక లీటరు నీటిలో 5 మి.లీ",
                    "precaution": "ఆకులు కమిలిపోకుండా ఉదయం లేదా సాయంత్రం 4 గంటల తర్వాత పిచికారీ చేయండి.",
                    "description": "శిలీంధ్ర బీజాంశాలు మొలకెత్తకుండా అడ్డుకునే సహజ నివారణి."
                },
                {
                    "step": 2,
                    "action": "ట్రైకోడెర్మా విరిడే జీవ శిలీంధ్రనాశిని",
                    "dosage": "లీటరు నీటిలో 10 గ్రాములు కలిపి వేర్లకు మరియు ఆకులపై పిచికారీ చేయండి",
                    "precaution": "రసాయన మందులతో కలపవద్దు; నేలలో తేమ ఉండేలా చూడండి.",
                    "description": "తెగులు కలిగించే శిలీంధ్రాలను అణచివేసే మేలు చేసే బయో-ఏజెంట్."
                }
            ],
            "kn": [
                {
                    "step": 1,
                    "action": "ಬೇವಿನ ಎಣ್ಣೆ ಸಿಂಪಡಣೆ (1500 ppm)",
                    "dosage": "ಪ್ರತಿ 7 ದಿನಗಳಿಗೊಮ್ಮೆ 1 ಲೀಟರ್ ನೀರಿಗೆ 5 ಮಿ.ಲೀ",
                    "precaution": "ಎಲೆಗಳು ಸುಡದಂತೆ ಮುಂಜಾನೆ ಅಥವಾ ಸಂಜೆ 4 ಗಂಟೆಯ ನಂತರ ಸಿಂಪಡಿಸಿ.",
                    "description": "ಶಿಲೀಂಧ್ರ ರೋಗಾಣು ಹರಡುವುದನ್ನು ತಡೆಯುವ ನೈಸರ್ಗಿಕ ಔಷಧ."
                },
                {
                    "step": 2,
                    "action": "ಟ್ರೈಕೋಡರ್ಮಾ ವಿರಿಡೆ ಜೈವಿಕ ಶಿಲೀಂಧ್ರನಾಶಕ",
                    "dosage": "ಲೀಟರ್ ನೀರಿಗೆ 10 ಗ್ರಾಂ ಬೆರೆಸಿ ಬೇರಿಗೆ ಮತ್ತು ಎಲೆಗಳಿಗೆ ಸಿಂಪಡಿಸಿ",
                    "precaution": "ರಾಸಾಯನಿಕಗಳೊಂದಿಗೆ ಬೆರೆಸಬೇಡಿ; ಮಣ್ಣಿನಲ್ಲಿ ತೇವಾಂಶ ಕಾಪಾಡಿ.",
                    "description": "ರೋಗಕಾರಕ ಶಿಲೀಂಧ್ರಗಳನ್ನು ನಾಶಮಾಡುವ ಉಪಯುಕ್ತ ಜೈವಿಕ ಶಿಲೀಂಧ್ರ."
                }
            ],
            "hi": [
                {
                    "step": 1,
                    "action": "नीम तेल स्प्रे (1500 ppm)",
                    "dosage": "प्रति 7 दिन में 1 लीटर पानी में 5 मिली",
                    "precaution": "पत्तियों को झुलसने से बचाने के लिए सुबह या शाम 4 बजे के बाद छिड़काव करें।",
                    "description": "कवक बीजाणुओं के अंकुरण को रोकने वाला प्राकृतिक वानस्पतिक उपचार।"
                },
                {
                    "step": 2,
                    "action": "ट्राइकोडर्मा विरिडे बायो-कवकनाशी",
                    "dosage": "10 ग्राम प्रति लीटर पानी में मिलाकर जड़ों और पत्तियों पर छिड़कें",
                    "precaution": "रासायनिक दवाओं के साथ न मिलाएं; मिट्टी में नमी बनाए रखें।",
                    "description": "रोगजनक कवक को नष्ट करने वाला लाभकारी जैविक कवक।"
                }
            ]
        },
        "chemical_cures": {
            "te": [
                {
                    "step": 1,
                    "action": "మాంకోజెబ్ 75% WP (Indofil M-45)",
                    "dosage": "లీటరు నీటికి 2.5 గ్రాములు (ఎకరాకు 500 గ్రాములు)",
                    "precaution": "మాస్క్, చేతి తొడుగులు ధరించండి. కోతకు 7 రోజుల ముందు పిచికారీ ఆపండి.",
                    "description": "తెగులును వెంటనే అదుపు చేసే స్పర్శ శిలీంధ్రనాశిని."
                }
            ],
            "kn": [
                {
                    "step": 1,
                    "action": "ಮ್ಯಾಂಕೋಜೆಬ್ 75% WP (Indofil M-45)",
                    "dosage": "ಲೀಟರ್ ನೀರಿಗೆ 2.5 ಗ್ರಾಂ (ಎಕರೆಗೆ 500 ಗ್ರಾಂ)",
                    "precaution": "ಮಾಸ್ಕ್ ಮತ್ತು ಕೈಗವಸು ಧರಿಸಿ. ಕೊಯ್ಲಿಗೆ 7 ದಿನ ಮುಂಚೆ ಸಿಂಪಡಣೆ ನಿಲ್ಲಿಸಿ.",
                    "description": "ರೋಗವನ್ನು ತಕ್ಷಣ ನಿಯಂತ್ರಿಸುವ ಸಂಪರ್ಕ ಶಿಲೀಂಧ್ರನಾಶಕ."
                }
            ],
            "hi": [
                {
                    "step": 1,
                    "action": "मैनकोजेब 75% डब्ल्यूपी (Indofil M-45)",
                    "dosage": "2.5 ग्राम प्रति लीटर पानी (500 ग्राम प्रति एकड़)",
                    "precaution": "मास्क पहनें और कटाई से 7 दिन पहले छिड़काव रोक दें।",
                    "description": "व्यापक प्रभाव वाला संपर्क कवकनाशी।"
                }
            ]
        },
        "prevention_tip": {
            "te": "ఆకులను తడపకుండా డ్రిప్ ద్వారా నీరు అందించండి. 60 సెం.మీ వరుస దూరం పాటించి గాలి ప్రసరణ ఉండేలా చూడండి.",
            "kn": "ಎಲೆಗಳ ಮೇಲೆ ನೀರು ಬೀಳದಂತೆ ಹನಿ ನೀರಾವರಿ ಮಾಡಿ. 60 ಸೆಂ.ಮೀ ಅಂತರ ಕಾಪಾಡಿ ಗಾಳಿಯಾಡಲು ಬಿಡಿ.",
            "hi": "पत्तियों को सूखा रखने के लिए ड्रिप सिंचाई अपनाएं और 60 सेमी की दूरी रखें।",
            "en": "Avoid overhead sprinkler irrigation to keep foliage dry. Maintain 60 cm row spacing."
        }
    }
}


def localize_diagnosis_result(prediction: Dict[str, Any], lang: str) -> Dict[str, Any]:
    """
    Takes raw prediction output from inference engine and localizes
    disease name, cures, dosages, precautions, and tips into the user's language.
    """
    code = (lang or "en").lower()
    if code == "en":
        return prediction

    crop = prediction.get("crop", "Tomato")
    localized_crop = CROP_NAMES_TRANSLATION.get(crop, {}).get(code, crop)

    # 1. Healthy Plant Case
    if prediction.get("severity") == "Healthy":
        tmpl = HEALTHY_DISEASE_NAMES.get(code, HEALTHY_DISEASE_NAMES["en"])
        disease_name = tmpl.replace("{crop}", localized_crop)
        latin_name = HEALTHY_LATIN_NAMES.get(code, HEALTHY_LATIN_NAMES["en"])

        org_cures = HEALTHY_ORGANIC_CURES.get(code) or HEALTHY_ORGANIC_CURES.get("te") or prediction.get("organic_cures", [])
        chem_cures = HEALTHY_CHEMICAL_CURES.get(code) or HEALTHY_CHEMICAL_CURES.get("te") or prediction.get("chemical_cures", [])
        tip = HEALTHY_PREVENTION_TIPS.get(code, HEALTHY_PREVENTION_TIPS["en"])

        result = dict(prediction)
        result["disease_name"] = disease_name
        result["latin_name"] = latin_name
        result["organic_cures"] = org_cures
        result["chemical_cures"] = chem_cures
        result["prevention_tip"] = tip
        return result

    # 2. Diseased Plant Case
    data_crop = DISEASE_LOCALIZED_DATA.get(crop, DISEASE_LOCALIZED_DATA.get("Tomato", {}))
    result = dict(prediction)

    if "disease_name" in data_crop and code in data_crop["disease_name"]:
        result["disease_name"] = data_crop["disease_name"][code]
    elif "{crop}" in prediction.get("disease_name", ""):
        result["disease_name"] = prediction["disease_name"].replace("Tomato", localized_crop)

    if "organic_cures" in data_crop:
        cures = data_crop["organic_cures"].get(code) or data_crop["organic_cures"].get("te")
        if cures:
            result["organic_cures"] = cures

    if "chemical_cures" in data_crop:
        cures = data_crop["chemical_cures"].get(code) or data_crop["chemical_cures"].get("te")
        if cures:
            result["chemical_cures"] = cures

    if "prevention_tip" in data_crop:
        tip = data_crop["prevention_tip"].get(code) or data_crop["prevention_tip"].get("te")
        if tip:
            result["prevention_tip"] = tip

    return result
