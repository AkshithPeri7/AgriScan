import logging
from typing import Optional, List
from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel
from app.i18n.schemes_i18n import localize_scheme, localize_categories

router = APIRouter(prefix="/schemes", tags=["schemes"])
logger = logging.getLogger("agriscan.schemes")

class SchemeDetail(BaseModel):
    id: str
    name: str
    hindi_name: str
    category: str  # 'sprayer', 'irrigation', 'relief', 'machinery', 'organic', 'credit'
    category_label: str
    subsidy_amount: str
    subsidy_percentage: str
    eligibility: str
    beneficiaries: List[str]
    description: str
    key_benefits: List[str]
    required_documents: List[str]
    how_to_apply_online: str
    how_to_apply_offline: str
    official_portal_url: str
    helpline_number: str
    state_scope: str

class SchemesListResponse(BaseModel):
    count: int
    schemes: List[SchemeDetail]

SCHEMES_DATABASE: List[dict] = [
    {
        "id": "pm-kisan",
        "name": "PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)",
        "hindi_name": "प्रधानमंत्री किसान सम्मान निधि योजना",
        "category": "relief",
        "category_label": "Financial Relief & DBT",
        "subsidy_amount": "₹6,000 per year (3 equal payments of ₹2,000)",
        "subsidy_percentage": "100% Direct Cash Transfer (DBT)",
        "eligibility": "All landholding farmer families with cultivable land in their name. Institutional landholders and income tax payers are excluded.",
        "beneficiaries": ["Small Farmers", "Marginal Farmers", "Women Farmers", "Tenant Farmers (in select states)"],
        "description": "Central Sector Scheme providing income support of ₹6,000 annually to all farmer families across India to supplement domestic needs and farm input costs like fertilizers and seeds.",
        "key_benefits": [
            "₹6,000 credited directly into Aadhaar-linked bank accounts annually",
            "Zero middleman intervention via Direct Benefit Transfer (DBT)",
            "Funds released in three 4-monthly cycles (April-July, August-November, December-March)"
        ],
        "required_documents": [
            "Aadhaar Card (Mandatory)",
            "Land ownership record (Pahani / RTC / 7/12 record / RoR)",
            "Bank Passbook with active IFSC and NPCI Aadhaar-seeded account",
            "Mobile number linked to Aadhaar"
        ],
        "how_to_apply_online": "Visit the official PM-KISAN portal (pmkisan.gov.in) -> Click 'New Farmer Registration' -> Enter Aadhaar and land details.",
        "how_to_apply_offline": "Visit your nearest Common Service Centre (CSC), Grama One, or Raitha Samparka Kendra (RSK) with your land RTC and Aadhaar card.",
        "official_portal_url": "https://pmkisan.gov.in",
        "helpline_number": "155261 / 1800-115-526 (PM-KISAN Toll Free)",
        "state_scope": "All-India"
    },
    {
        "id": "smam-sprayers",
        "name": "SMAM — Agricultural Sprayer & Mechanization Subsidy",
        "hindi_name": "कृषि यंत्रीकरण उप-मिशन (स्प्रेयर एवं कृषि उपकरण)",
        "category": "sprayer",
        "category_label": "Crop Protection & Sprayers",
        "subsidy_amount": "Up to ₹3,000 to ₹10,000 on battery sprayers; up to ₹50,000 on power sprayers",
        "subsidy_percentage": "40% to 50% for General; up to 50% to 60% for SC/ST/Small/Women Farmers",
        "eligibility": "Farmers owning agricultural land. Must purchase equipment from government-empanelled manufacturers and certified agro-dealers.",
        "beneficiaries": ["Small & Marginal Farmers", "SC/ST Farmers", "Women Farmers", "Farmer Producer Organizations (FPOs)"],
        "description": "Sub-Mission on Agricultural Mechanization provides heavy capital subsidies on battery knapsack sprayers, tractor-mounted boom sprayers, power weeders, and mist blowers to reduce pest management labor costs.",
        "key_benefits": [
            "50% to 60% subsidy on 16L/18L 12V Battery Sprayers and 2-Stroke Power Sprayers",
            "Protects crops efficiently with uniform micron droplet spray patterns",
            "Subsidized custom hiring centers (CHCs) for tractor sprayers with 80% capital assistance"
        ],
        "required_documents": [
            "Aadhaar Card",
            "Land record (Pahani / RTC / Khata certificate)",
            "Caste Certificate (for SC/ST higher subsidy entitlement)",
            "Bank Passbook copy",
            "Dealer quotation with GSTIN from registered agricultural machinery dealer"
        ],
        "how_to_apply_online": "Register on the National SMAM Portal (agrimachinery.nic.in) or state portals (e.g. FRUITS Karnataka / MahaDBT Maharashtra) under Farm Equipment subsidy.",
        "how_to_apply_offline": "Submit application to the Taluk Assistant Director of Agriculture (ADA) or Raitha Samparka Kendra (RSK).",
        "official_portal_url": "https://agrimachinery.nic.in",
        "helpline_number": "1800-180-1551 (Kisan Call Centre)",
        "state_scope": "All-India"
    },
    {
        "id": "pmksy-drip-irrigation",
        "name": "PMKSY (Per Drop More Crop) — Micro-Irrigation Subsidy",
        "hindi_name": "प्रधानमंत्री कृषि सिंचाई योजना (सूक्ष्म सिंचाई - ड्रिप / स्प्रिंकलर)",
        "category": "irrigation",
        "category_label": "Drip Irrigation & Water",
        "subsidy_amount": "Up to ₹45,000 to ₹60,000 per hectare for micro-irrigation installation",
        "subsidy_percentage": "55% for General Farmers; up to 90% for SC/ST and Small/Marginal Farmers",
        "eligibility": "Farmers with an assured water source (borewell, open well, canal, or farm pond) with valid landholding.",
        "beneficiaries": ["Small Farmers (< 2 ha)", "Marginal Farmers (< 1 ha)", "Large Landholders", "Horticulture Growers"],
        "description": "Subsidizes inline drip irrigation systems, rain guns, and micro-sprinklers. Saves up to 50% irrigation water, halves electricity consumption, and boosts crop yield by up to 40% through fertigation.",
        "key_benefits": [
            "Up to 90% subsidy in Karnataka, Gujarat, Tamil Nadu & Andhra Pradesh for small farmers",
            "Complete installation including lateral tubes, emitters, screen filters, venturi injector, and ball valves",
            "3-year free maintenance and manufacturer warranty"
        ],
        "required_documents": [
            "Aadhaar Card",
            "Land RTC / 7/12 extract showing water source",
            "Borewell / Well electric connection bill or certificate from Gram Panchayat",
            "Passport-size photo & cancelled cheque"
        ],
        "how_to_apply_online": "Apply through your State Horticulture / Agriculture Micro-Irrigation portal (e.g. Karnataka FRUITS / MIP Gujarat / HORTNET).",
        "how_to_apply_offline": "Approach the District Senior Assistant Director of Horticulture (SADH) or RSK field office.",
        "official_portal_url": "https://pmksy.gov.in",
        "helpline_number": "011-23381012 / 1800-180-1551",
        "state_scope": "All-India"
    },
    {
        "id": "pmfby-crop-insurance",
        "name": "PMFBY (Pradhan Mantri Fasal Bima Yojana)",
        "hindi_name": "प्रधानमंत्री फसल बीमा योजना (फसल बीमा)",
        "category": "relief",
        "category_label": "Crop Insurance & Disaster Relief",
        "subsidy_amount": "Full Sum Insured coverage up to ₹50,000 - ₹1,20,000 per hectare based on crop",
        "subsidy_percentage": "Government subsidizes up to 90% of insurance premium",
        "eligibility": "All farmers growing notified food, oilseed, or horticultural crops in notified areas (both loanee and non-loanee farmers).",
        "beneficiaries": ["Loanee Farmers", "Non-loanee Farmers", "Sharecroppers", "Tenant Cultivators"],
        "description": "Comprehensive yield protection against unseasonal rains, drought, floods, pest outbreaks, localized hailstorms, and post-harvest cyclone losses with seamless digital claims settlement.",
        "key_benefits": [
            "Farmers pay nominal premium: Only 2% for Kharif, 1.5% for Rabi, and 5% for Annual Commercial/Horticulture crops",
            "Mid-season adversity compensation for prolonged dry spells or severe crop epidemics",
            "Direct satellite-based claim calculation and settlement into farmer bank accounts"
        ],
        "required_documents": [
            "Aadhaar Card",
            "Land RTC / Sowing Certificate signed by Village Accountant / Revenue Officer",
            "Bank passbook",
            "Sowing declaration showing crop variety and acreage"
        ],
        "how_to_apply_online": "Apply on the National Crop Insurance Portal (pmfby.gov.in) before the cutoff date (typically July 31 for Kharif, Dec 31 for Rabi).",
        "how_to_apply_offline": "Enroll via your bank branch where you have a Kisan Credit Card, or at nearest CSC Centre / RSK.",
        "official_portal_url": "https://pmfby.gov.in",
        "helpline_number": "14447 (PMFBY Direct Toll-Free Helpline)",
        "state_scope": "All-India"
    },
    {
        "id": "kcc-loan",
        "name": "Kisan Credit Card (KCC) — 4% Concessional Agri Credit",
        "hindi_name": "किसान क्रेडिट कार्ड (सस्ती ब्याज दर ऋण योजना)",
        "category": "credit",
        "category_label": "Agri Credit & Loans",
        "subsidy_amount": "Credit limit up to ₹3,00,000 at concessional 4% per annum interest rate",
        "subsidy_percentage": "3% Prompt Repayment Incentive (Effective interest rate reduced to 4%)",
        "eligibility": "All farmers, individual/joint cultivators, tenant farmers, self-help groups, and animal husbandry/fishery farmers.",
        "beneficiaries": ["Owner Cultivators", "Tenant Farmers", "Oral Lessees", "Dairy & Poultry Farmers"],
        "description": "Provides flexible, revolving crop production credit for seeds, fertilizers, pesticides, diesel, and labor at India's lowest institutional interest rate.",
        "key_benefits": [
            "Collateral-free loan up to ₹1.60 Lakh (extendable to ₹3 Lakh with simple land hypothecation)",
            "Atm-cum-debit card issued to withdraw cash directly at rural ATMs and pesticide shops",
            "Built-in accidental insurance coverage up to ₹50,000"
        ],
        "required_documents": [
            "Duly filled KCC application form",
            "Aadhaar Card & PAN Card",
            "Landholding document (RTC / Record of Rights) verified by revenue authorities",
            "No-dues certificate from other commercial banks"
        ],
        "how_to_apply_online": "Apply through your bank's net banking portal (SBI YONO Krishi / Bank of Baroda KCC / Canara Bank).",
        "how_to_apply_offline": "Walk into your nearest nationalized, cooperative, or Regional Rural Bank (RRB) branch with land documents.",
        "official_portal_url": "https://www.myscheme.gov.in/schemes/kcc",
        "helpline_number": "1800-11-2211 (SBI Kisan Helpline) / 1800-180-1551",
        "state_scope": "All-India"
    },
    {
        "id": "soil-health-card",
        "name": "Soil Health Card (SHC) — Free Soil Testing & Nutrient Subsidy",
        "hindi_name": "मृदा स्वास्थ्य कार्ड योजना (मुफ्त मिट्टी परीक्षण)",
        "category": "organic",
        "category_label": "Soil Health & Nutrients",
        "subsidy_amount": "100% Free laboratory soil chemical testing (valued at ₹1,500/sample)",
        "subsidy_percentage": "100% Fully Central Government Funded",
        "eligibility": "All farming landholders across India.",
        "beneficiaries": ["All Cultivators", "Horticulturists", "Vegetable Growers"],
        "description": "Scientific soil nutrient evaluation testing 12 critical parameters: N, P, K, Sulphur, Zinc, Iron, Copper, Manganese, Boron, pH, Electrical Conductivity, and Organic Carbon to prevent fertilizer overuse and cut cultivation costs by 20%.",
        "key_benefits": [
            "Tailored crop-specific NPK and micronutrient dosage prescriptions for each acre",
            "Prevents soil salinity and chemical degradation from excessive urea usage",
            "Renewed every 2 years with digital tracking card"
        ],
        "required_documents": [
            "Land RTC details (Survey Number & Hissa Number)",
            "Aadhaar Card",
            "Soil sample taken from 0-15cm depth using V-shape spade method"
        ],
        "how_to_apply_online": "Track status and download digital Soil Health Card from soilhealth.dac.gov.in using your Survey Number.",
        "how_to_apply_offline": "Hand over dry soil sample (500g) in a clean cloth bag to the RSK or Soil Testing Laboratory (STL) at your district Krishi Vigyan Kendra (KVK).",
        "official_portal_url": "https://soilhealth.dac.gov.in",
        "helpline_number": "011-24305591 / 1800-180-1551",
        "state_scope": "All-India"
    },
    {
        "id": "pkvy-organic-farming",
        "name": "PKVY (Paramparagat Krishi Vikas Yojana) — Organic Input Subsidy",
        "hindi_name": "परम्परागत कृषि विकास योजना (जैविक खेती प्रोत्साहन)",
        "category": "organic",
        "category_label": "Organic & Soil Health",
        "subsidy_amount": "₹50,000 per hectare over a period of 3 years",
        "subsidy_percentage": "₹31,000/ha direct financial aid for organic inputs + ₹19,000/ha for certification & marketing",
        "eligibility": "Farmers willing to adopt organic farming in clusters of 20 or more hectares (group of 20-50 farmers).",
        "beneficiaries": ["Farmer Groups", "FPOs", "Natural Farming Cultivators"],
        "description": "Encourages adoption of eco-friendly, chemical-free organic farming practices using Panchagavya, Jeevamrutha, vermicompost, botanical bio-pesticides, and PGS-India green certification.",
        "key_benefits": [
            "₹31,000/ha paid directly for bio-fertilizers, vermicompost units, neem extracts, and green manure seeds",
            "Free PGS-India Organic Certification recognized for export markets",
            "Premium pricing support at regional Jaivik Kheti organic markets"
        ],
        "required_documents": [
            "Aadhaar Card",
            "Land RTC / Revenue documents",
            "Group formation resolution & Bank passbook of cluster group / individual"
        ],
        "how_to_apply_online": "Register cluster on the Jaivik Kheti Portal (jaivikkheti.in) or PGS-India Portal.",
        "how_to_apply_offline": "Contact the District Organic Farming Officer or RSK Agricultural Officer.",
        "official_portal_url": "https://jaivikkheti.in",
        "helpline_number": "1800-180-1551",
        "state_scope": "All-India"
    },
    {
        "id": "krishi-bhagya-karnataka",
        "name": "Krishi Bhagya — Farm Pond & Diesel Pump Set Subsidy",
        "hindi_name": "कृषि भाग्य योजना (खेत तालाब एवं कृषि पंपसेट सब्सिडी)",
        "category": "irrigation",
        "category_label": "Drip Irrigation & Water",
        "subsidy_amount": "Up to ₹1,50,000 to ₹1,75,000 package for farm pond + polythene lining + pump",
        "subsidy_percentage": "80% for General Farmers; 90% for SC/ST Farmers",
        "eligibility": "Dryland farmers in rainfed agricultural regions with landholdings between 1 to 5 acres.",
        "beneficiaries": ["Rainfed Farmers", "Dryland Cultivators", "SC/ST Farmers"],
        "description": "Flagship scheme providing on-farm rainwater harvesting ponds (Krishi Honda), high-density UV polyethylene lining to prevent seepage, diesel/solar pump sets, and micro-sprinklers to save standing crops during critical dry spells.",
        "key_benefits": [
            "Guarantees protective life-saving irrigation during rainfall dry spells (saving 1-2 crop harvests)",
            "Includes heavy fencing package to prevent accidents around water storage",
            "Supports horticulture, floriculture, and seasonal cash crops in rain-starved zones"
        ],
        "required_documents": [
            "FRUITS ID (Farmer Registration ID)",
            "Aadhaar Card",
            "Land RTC (Pahani) showing dryland status",
            "Bank passbook copy with NPCI seeding"
        ],
        "how_to_apply_online": "Apply via Karnataka FRUITS portal (fruits.karnataka.gov.in) using your 8-digit FID.",
        "how_to_apply_offline": "Submit application at your nearest Raitha Samparka Kendra (RSK) or Taluk Agriculture Office.",
        "official_portal_url": "https://fruits.karnataka.gov.in",
        "helpline_number": "080-22212861 / 1800-425-3553 (Karnataka Agri Helpline)",
        "state_scope": "Karnataka & Rainfed States"
    },
    {
        "id": "tractor-subsidy-machinery",
        "name": "Subsidized Mini-Tractors & Rotavators (Farm Mechanization)",
        "hindi_name": "ट्रैक्टर एवं रोटावेटर सरकारी अनुदान योजना",
        "category": "machinery",
        "category_label": "Farm Machinery & Mechanization",
        "subsidy_amount": "Up to ₹1,00,000 on 4WD Mini-Tractors (up to 20HP); ₹35,000 on rotavators",
        "subsidy_percentage": "40% to 50% for SC/ST/Women/Small Farmers; 40% for General",
        "eligibility": "Farmers who have not received tractor subsidy in the last 7 years. Must possess valid landholding in their name.",
        "beneficiaries": ["Small Landholders", "Women Farmers", "SC/ST Farmers"],
        "description": "Helps farmers mechanize ploughing, sowing, intercultural weeding, and transport. Mini-tractors maneuver smoothly between closely-spaced crop rows (sugarcane, tomato, cotton).",
        "key_benefits": [
            "₹75,000 to ₹1,00,000 back-ended subsidy credited straight to bank account after inspection",
            "Drastically lowers dependency on manual bullock pairs and scarce farm labor",
            "Allows custom-hiring income generation by leasing to neighboring farms"
        ],
        "required_documents": [
            "Aadhaar Card",
            "Land RTC & Khata certificate",
            "Driving license / Tractor operator certificate (can be family member)",
            "Proforma Invoice from authorized dealership"
        ],
        "how_to_apply_online": "Apply on the State Farm Mechanization Portal / FRUITS / MahaDBT.",
        "how_to_apply_offline": "Submit application to the Assistant Executive Engineer (Agricultural Engineering) at District Joint Director of Agriculture office.",
        "official_portal_url": "https://agrimachinery.nic.in",
        "helpline_number": "1800-180-1551",
        "state_scope": "All-India"
    }
]

SCHEME_CATEGORY_LABELS: dict = {
    "sprayer": {
        "en": "Crop Protection & Sprayers",
        "hi": "फसल सुरक्षा एवं स्प्रेयर",
        "kn": "ಬೆಳೆ ಸಂರಕ್ಷಣೆ ಮತ್ತು ಸಿಂಪಡಕಗಳು",
        "te": "పంట రక్షణ మరియు స్ప్రేయర్లు",
        "ta": "பயிர் பாதுகாப்பு மற்றும் தெளிப்பான்கள்",
        "ml": "വിള സംരക്ഷണവും സ്പ്രേയറുകളും",
        "mr": "पीक संरक्षण आणि फवारणी यंत्रे",
        "gu": "પાક સંરક્ષણ અને સ્પ્રેયર",
        "pa": "ਫਸਲ ਸੁਰੱਖਿਆ ਅਤੇ ਸਪ੍ਰੇਅਰ",
        "bn": "ফসল সুরক্ষা ও স্প্রেয়ার",
        "or": "ଫସଲ ସୁରକ୍ଷା ଏବଂ ସ୍ପ୍ରେୟାର୍",
        "as": "শস্য সুৰক্ষা আৰু স্প্ৰেয়াৰ",
        "ur": "فصل کا تحفظ اور اسپرے مشین"
    },
    "irrigation": {
        "en": "Drip Irrigation & Water",
        "hi": "ड्रिप सिंचाई एवं जल प्रबंधन",
        "kn": "ಹನಿ ನೀರಾವರಿ ಮತ್ತು ಜಲ ನಿರ್ವಹಣೆ",
        "te": "బిందు సేద్యం మరియు నీటి నిర్వహణ",
        "ta": "சொட்டு நீர் பாசனம் மற்றும் நீர் மேலாண்மை",
        "ml": "തുള്ളി നനയും ജല പരിപാലനവും",
        "mr": "ठिबक सिंचन आणि पाणी व्यवस्थापन",
        "gu": "ટપક સિંચાઈ અને જળ વ્યવસ્થાપન",
        "pa": "ਤੁਪਕਾ ਸਿੰਚਾਈ ਅਤੇ ਜਲ ਪ੍ਰਬੰਧਨ",
        "bn": "ড্রিপ সেচ এবং জল ব্যবস্থাপনা",
        "or": "ବୁନ୍ଦା ଜଳସେଚନ ଏବଂ ଜଳ ପରିଚାଳନା",
        "as": "টোপাল জলসিঞ্চন আৰু পানী ব্যৱস্থাপনা",
        "ur": "ڈرپ اریگیشن اور واٹر مینجمنٹ"
    },
    "relief": {
        "en": "Direct Benefit Transfer (DBT)",
        "hi": "प्रत्यक्ष लाभ अंतरण (डीबीटी)",
        "kn": "ನೇರ ನಗದು ವರ್ಗಾವಣೆ (ಡಿಬಿಟಿ)",
        "te": "ప్రత్యక్ష నగదు బదిలీ (డీబీటీ)",
        "ta": "நேரடி பலன் பரிமாற்றம் (DBT)",
        "ml": "നേരിട്ടുള്ള ധനസഹായം (ഡി.ബി.ടി)",
        "mr": "थेट लाभ हस्तांतरण (डीबीटी)",
        "gu": "પ્રત્યક્ષ લાભ ટ્રાન્સફર (DBT)",
        "pa": "ਸਿੱਧਾ ਲਾਭ ਤਬਾਦਲਾ (DBT)",
        "bn": "সরাসরি সুবিধা হস্তান্তর (DBT)",
        "or": "ପ୍ରତ୍ୟକ୍ଷ ଲାଭ ହସ୍ତାନ୍ତରଣ (DBT)",
        "as": "প্ৰত্যক্ষ লাভ হস্তান্তৰ (DBT)",
        "ur": "براہ راست بینفٹ ٹرانسفر (DBT)"
    },
    "machinery": {
        "en": "Farm Mechanization & Tractors",
        "hi": "कृषि यंत्रीकरण एवं ट्रैक्टर",
        "kn": "ಕೃಷಿ ಯಂತ್ರೋಪಕರಣ ಮತ್ತು ಟ್ರ್ಯಾಕ್ಟರ್‌ಗಳು",
        "te": "వ్యవసాయ యాంత్రీకరణ మరియు ట్రాక్టర్లు",
        "ta": "விவசாய இயந்திரமயமாக்கல் மற்றும் டிராக்டர்கள்",
        "ml": "കാർഷിക യന്ത്രവൽക്കരണവും ട്രാക്ടറുകളും",
        "mr": "शेती यांत्रिकीकरण आणि ट्रॅक्टर",
        "gu": "કૃષિ યાંત્રિકીકરણ અને ટ્રેક્ટર",
        "pa": "ਖੇਤੀ ਮਸ਼ੀਨੀਕਰਨ ਅਤੇ ਟਰੈਕਟਰ",
        "bn": "কৃষি যান্ত্রিকীকরণ এবং ট্রাক্টর",
        "or": "କୃଷି ଯାନ୍ତ୍ରିକୀକରଣ ଏବଂ ଟ୍ରାକ୍ଟର",
        "as": "কৃষি যান্ত্ৰিকীকৰণ আৰু ট্ৰেক্টৰ",
        "ur": "زرعی مشینری اور ٹریکٹر"
    },
    "organic": {
        "en": "Organic & Soil Health",
        "hi": "जैविक खेती एवं मृदा स्वास्थ्य",
        "kn": "ಸಾವಯವ ಕೃಷಿ ಮತ್ತು ಮಣ್ಣಿನ ಆರೋಗ್ಯ",
        "te": "సేంద్రీయ వ్యవసాయం మరియు నేల ఆరోగ్యం",
        "ta": "இயற்கை விவசாயம் மற்றும் மண் வளம்",
        "ml": "ജൈവകൃഷിയും മണ്ണ് ആരോഗ്യവും",
        "mr": "सेंद्रिय शेती आणि मातीचे आरोग्य",
        "gu": "જૈવિક ખેતી અને જમીન આરોગ્ય",
        "pa": "ਜੈਵਿਕ ਖੇਤੀ ਅਤੇ ਮਿੱਟੀ ਦੀ ਸਿਹਤ",
        "bn": "জৈব চাষ এবং মাটির স্বাস্থ্য",
        "or": "ଜୈବିକ କୃଷି ଏବଂ ମୃତ୍ତିକା ସ୍ୱାସ୍ଥ୍ୟ",
        "as": "জৈৱিক কৃষি আৰু মাটিৰ স্বাস্থ্য",
        "ur": "نامیاتی کاشتکاری اور مٹی کی صحت"
    },
    "credit": {
        "en": "Low-Interest Agri Loans (KCC)",
        "hi": "रियायती कृषि ऋण (केसीसी)",
        "kn": "ರಿಯಾಯಿತಿ ಕೃಷಿ ಸಾಲ (ಕೆಸಿಸಿ)",
        "te": "రాయితీ వ్యవసాయ రుణాలు (కేసీసీ)",
        "ta": "குறைந்த வட்டி விவசாய கடன் (KCC)",
        "ml": "കുറഞ്ഞ പലിശ കാർഷിക വായ്പ (കെ.സി.സി)",
        "mr": "सवलतीचे कृषी कर्ज (केसीसी)",
        "gu": "રાહત દરે કૃષિ ધિરાણ (KCC)",
        "pa": "ਰਿਆਇਤੀ ਖੇਤੀ ਕਰਜ਼ਾ (KCC)",
        "bn": "স্বল্প সুদে কৃষি ঋণ (KCC)",
        "or": "ରିହାତି କୃଷି ଋଣ (KCC)",
        "as": "ৰেহাইযুক্ত কৃষি ঋণ (KCC)",
        "ur": "رعایتی زرعی قرض (KCC)"
    }
}

SCHEME_REGIONAL_TITLES: dict = {
    "pm-kisan": {
        "en": "Pradhan Mantri Kisan Samman Nidhi",
        "hi": "प्रधानमंत्री किसान सम्मान निधि योजना",
        "kn": "ಪ್ರಧಾನ ಮಂತ್ರಿ ಕಿಸಾನ್ ಸಮ್ಮಾನ್ ನಿಧಿ ಯೋಜನೆ",
        "te": "ప్రధాన మంత్రి కిసాన్ సమ్మాన్ నిధి యోజన",
        "ta": "பிரதமர் கிசான் சம்மான் நிதி திட்டம்",
        "ml": "പ്രധാൻ മന്ത്രി കിസാൻ സമ്മാൻ നിധി",
        "mr": "प्रधानमंत्री किसान सन्मान निधी योजना",
        "gu": "પ્રધાનમંત્રી કિસાન સન્માન નિધિ યોજના",
        "pa": "ਪ੍ਰਧਾਨ ਮੰਤਰੀ ਕਿਸਾਨ ਸੰਮਾਨ ਨਿਧੀ ਯੋਜਨਾ",
        "bn": "প্রধানমন্ত্রী কিষাণ সম্মান নিধি যোজনা",
        "or": "ପ୍ରଧାନମନ୍ତ୍ରୀ କିଷାନ ସମ୍ମାନ ନିଧି ଯୋଜନା",
        "as": "প্ৰধানমন্ত্ৰী কিষাণ সন্মান নিধি যোজনা",
        "ur": "وزیر اعظم کسان سمان ندھی یوجنا"
    },
    "smam-sprayers": {
        "en": "SMAM — Agricultural Sprayer & Mechanization Subsidy",
        "hi": "कृषि यंत्रीकरण उप-मिशन (स्प्रेयर एवं कृषि उपकरण)",
        "kn": "ಕೃಷಿ ಯಂತ್ರೋಪಕರಣ ಉಪ-ಮಿಷನ್ (ಸ್ಪ್ರೇಯರ್ ಮತ್ತು ಸಲಕರಣೆ ಸಬ್ಸಿಡಿ)",
        "te": "వ్యవసాయ యాంత్రీకరణ సబ్-మిషన్ (స్ప్రేయర్ మరియు పరికరాల సబ్సిడీ)",
        "ta": "விவசாய இயந்திரமயமாக்கல் துணை இயக்கம் (தெளிப்பான் மானியம்)",
        "ml": "കാർഷിക യന്ത്രവൽക്കരണ ഉപ-ദൗത്യം (സ്പ്രേയർ സബ്‌സിഡി)",
        "mr": "कृषी यांत्रिकीकरण उप-अभियान (फवारणी यंत्र अनुदान)",
        "gu": "કૃષિ યાંત્રિકીકરણ સબ-મિશન (સ્પ્રેયર સબસિડી)",
        "pa": "ਖੇਤੀ ਮਸ਼ੀਨੀਕਰਨ ਸਬ-ਮਿਸ਼ਨ (ਸਪ੍ਰੇਅਰ ਸਬਸਿਡੀ)",
        "bn": "কৃষি যান্ত্রিকীকরণ সাব-মিশন (স্প্রেয়ার ভর্তুকি)",
        "or": "କୃଷି ଯାନ୍ତ୍ରିକୀକରଣ ଉପ-ମିଶନ (ସ୍ପ୍ରେୟାର ସବସିଡି)",
        "as": "কৃষি যান্ত্ৰিকীকৰণ উপ-মিছন (স্প্ৰেয়াৰ ৰাজসাহায্য)",
        "ur": "زرعی مشینری سب مشن (اسپرے مشین سبسڈی)"
    },
    "pmksy-drip-irrigation": {
        "en": "PMKSY (Per Drop More Crop) — Micro-Irrigation Subsidy",
        "hi": "प्रधानमंत्री कृषि सिंचाई योजना (सूक्ष्म सिंचाई - ड्रिप / स्प्रिंकलर)",
        "kn": "ಪ್ರಧಾನ ಮಂತ್ರಿ ಕೃಷಿ ಸಿಂಚಾಯಿ ಯೋಜನೆ (ಹನಿ / ತುಂತುರು ನೀರಾವರಿ ಸಬ್ಸಿಡಿ)",
        "te": "ప్రధాన మంత్రి కృషి సించాయి యోజన (బిందు సేద్యం రాయితీ)",
        "ta": "பிரதமர் கிருஷி சிஞ்சாயி திட்டம் (சொட்டு நீர் பாசன மானியம்)",
        "ml": "പ്രധാൻ മന്ത്രി കൃഷി സിഞ്ചായി യോജന (തുള്ളി നന സബ്‌സിഡി)",
        "mr": "प्रधानमंत्री कृषी सिंचाई योजना (ठिबक सिंचन अनुदान)",
        "gu": "પ્રધાનમંત્રી કૃષિ સિંચાઈ યોજના (ટપક પદ્ધતિ સબસિડી)",
        "pa": "ਪ੍ਰਧਾਨ ਮੰਤਰੀ ਕ੍ਰਿਸ਼ੀ ਸਿੰਚਾਈ ਯੋਜਨਾ (ਤੁਪਕਾ ਸਿੰਚਾਈ ਸਬਸਿਡੀ)",
        "bn": "প্রধানমন্ত্রী কৃষি সেচ যোজনা (ড্রিপ সেচ ভর্তুকি)",
        "or": "ପ୍ରଧାନମନ୍ତ୍ରୀ କୃଷି ସିଞ୍ଚାଇ ଯୋଜନା (ବୁନ୍ଦା ଜଳସେଚନ ରିହାତି)",
        "as": "প্ৰধানমন্ত্ৰী কৃষি সিঞ্চায়ী যোজনা (টোপাল জলসিঞ্চন ৰাজসাহায্য)",
        "ur": "وزیر اعظم زرعی آبپاشی یوجنا (ڈرپ اریگیشن سبسڈی)"
    },
    "pmfby-crop-insurance": {
        "en": "PMFBY — Pradhan Mantri Fasal Bima Yojana",
        "hi": "प्रधानमंत्री फसल बीमा योजना",
        "kn": "ಪ್ರಧಾನ ಮಂತ್ರಿ ಫಸಲ್ ಬಿಮಾ ಯೋಜನೆ (ಬೆಳೆ ವಿಮೆ)",
        "te": "ప్రధాన మంత్రి ఫసల్ బీమా యోజన (పంటల బీమా)",
        "ta": "பிரதமர் பயிர் காப்பீட்டுத் திட்டம் (PMFBY)",
        "ml": "പ്രധാൻ മന്ത്രി ഫസൽ ബീമാ യോജന (വിള ഇൻഷുറൻസ്)",
        "mr": "प्रधानमंत्री पीक विमा योजना (पीएमएफबीवाय)",
        "gu": "પ્રધાનમંત્રી પાક વીમા યોજના",
        "pa": "ਪ੍ਰਧਾਨ ਮੰਤਰੀ ਫਸਲ ਬੀਮਾ ਯੋਜਨਾ",
        "bn": "প্রধানমন্ত্রী ফসল বিমা যোজনা",
        "or": "ପ୍ରଧାନମନ୍ତ୍ରୀ ଫସଲ ବୀମା ଯୋଜନା",
        "as": "প্ৰধানমন্ত্ৰী ফচল বীমা যোজনা",
        "ur": "وزیر اعظم فصل بیمہ یوجنا"
    },
    "kcc-loan": {
        "en": "Kisan Credit Card (KCC) — 4% Concessional Credit",
        "hi": "किसान क्रेडिट कार्ड (केसीसी) - 4% रियायती कृषि ऋण",
        "kn": "ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್ (ಕೆಸಿಸಿ) - 4% ರಿಯಾಯಿತಿ ಕೃಷಿ ಸಾಲ",
        "te": "కిసాన్ క్రెడిట్ కార్డు (కేసీసీ) - 4% రాయితీ పంట రుణం",
        "ta": "கிசான் கிரெடிட் கார்டு (KCC) - 4% வட்டி மானியக் கடன்",
        "ml": "കിസാൻ ക്രെഡിറ്റ് കാർഡ് (കെ.സി.സി) - 4% കാർഷിക വായ്പ",
        "mr": "किसान क्रेडिट कार्ड (केसीसी) - 4% सवलतीचे पीक कर्ज",
        "gu": "કિસાન ક્રેડિટ કાર્ડ (KCC) - 4% રાહત દરે કૃષિ ધિરાણ",
        "pa": "ਕਿਸਾਨ ਕ੍ਰੈਡਿਟ ਕਾਰਡ (KCC) - 4% ਰਿਆਇਤੀ ਕਰਜ਼ਾ",
        "bn": "কিষাণ ক্রেডিট কার্ড (KCC) - 4% স্বল্প সুদের ঋণ",
        "or": "କିଷାନ କ୍ରେଡିଟ୍ କାର୍ଡ (KCC) - 4% ରିହାତି କୃଷି ଋଣ",
        "as": "কিষাণ ক্ৰেডিট কাৰ্ড (KCC) - 4% ৰেহাইযুক্ত ঋণ",
        "ur": "کسان کریڈٹ کارڈ (KCC) - 4 فیصد رعایتی قرض"
    },
    "soil-health-card": {
        "en": "Soil Health Card — Free Soil Testing",
        "hi": "मृदा स्वास्थ्य कार्ड योजना (निःशुल्क मिट्टी परीक्षण)",
        "kn": "ಮಣ್ಣು ಆರೋಗ್ಯ ಕಾರ್ಡ್ ಯೋಜನೆ (ಉಚಿತ ಮಣ್ಣು ಪರೀಕ್ಷೆ)",
        "te": "నేల ఆరోగ్య కార్డు పథకం (ఉచిత భూసార పరీక్ష)",
        "ta": "மண் வள அட்டைத் திட்டம் (இலவச மண் பரிசோதனை)",
        "ml": "സോയിൽ ഹെൽത്ത് കാർഡ് പദ്ധതി (സൗജന്യ മണ്ണു പരിശോധന)",
        "mr": "मृदा आरोग्य पत्रिका योजना (मोफत माती परीक्षण)",
        "gu": "સોઇલ હેલ્થ કાર્ડ યોજના (મફત જમીન ચકાસણી)",
        "pa": "ਸੋਇਲ ਹੈਲਥ ਕਾਰਡ ਸਕੀਮ (ਮੁਫ਼ਤ ਮਿੱਟੀ ਟੈਸਟਿੰਗ)",
        "bn": "মৃত্তিকা স্বাস্থ্য কার্ড যোজনা (বিনামূল্যে মাটি পরীক্ষা)",
        "or": "ମୃତ୍ତିକା ସ୍ୱାସ୍ଥ୍ୟ କାର୍ଡ ଯୋଜନା (ମାଗଣା ମାଟି ପରୀକ୍ଷା)",
        "as": "মাটিৰ স্বাস্থ্য কাৰ্ড আঁচনি (বিনামূলীয়া মাটি পৰীক্ষা)",
        "ur": "سائل ہیلتھ کارڈ اسکیم (مفت مٹی کی جانچ)"
    },
    "pkvy-organic-farming": {
        "en": "PKVY — Paramparagat Krishi Vikas Yojana",
        "hi": "परम्परागत कृषि विकास योजना (जैविक खेती सहायता)",
        "kn": "ಪರಂಪರಾಗತ್ ಕೃಷಿ ವಿಕಾಸ ಯೋಜನೆ (ಸಾವಯವ ಕೃಷಿ ಪ್ರೋತ್ಸಾಹ)",
        "te": "పరంపరాగత్ కృషి వికాస్ యోజన (సేంద్రీయ వ్యవసాయం)",
        "ta": "பாரம்பரிய வேளாண்மை வளர்ச்சி திட்டம் (PKVY)",
        "ml": "പരമ്പരാഗത കൃഷി വികാസ് യോജന (ജൈവകൃഷി)",
        "mr": "परंपरागत कृषी विकास योजना (सेंद्रिय शेती प्रोत्साहन)",
        "gu": "પરંપરાગત કૃષિ વિકાસ યોજના (જૈવિક ખેતી)",
        "pa": "ਪਰੰਪਰਾਗਤ ਕ੍ਰਿਸ਼ੀ ਵਿਕਾਸ ਯੋਜਨਾ (ਜੈਵਿਕ ਖੇਤੀ)",
        "bn": "পরম্পরাগত কৃষি বিকাশ যোজনা (জৈব চাষ)",
        "or": "ପରମ୍ପରାଗତ କୃଷି ବିକାଶ ଯୋଜନା (ଜୈବିକ କୃଷି)",
        "as": "পৰম্পৰাগত কৃষি বিকাশ যোজনা (জৈৱিক কৃষি)",
        "ur": "پرمپراگت کرشی وکاس یوجنا (نامیاتی کاشتکاری)"
    },
    "krishi-bhagya-karnataka": {
        "en": "Krishi Bhagya — Farm Pond & Pump Subsidy",
        "hi": "कृषि भाग्य योजना (खेत तालाब एवं डीजल पंप सेट अनुदान)",
        "kn": "ಕೃಷಿ ಭಾಗ್ಯ ಯೋಜನೆ (ಕೃಷಿ ಹೊಂಡ ಮತ್ತು ಡೀಸೆಲ್ ಪಂಪ್ ಸಬ್ಸಿಡಿ)",
        "te": "కృషి భాగ్య పథకం (వ్యవసాయ కుంట మరియు పంప్ సెట్ రాయితీ)",
        "ta": "கிருஷி பாக்யா திட்டம் (பண்ணைக் குட்டை மானியம்)",
        "ml": "കൃഷി ഭാഗ്യ പദ്ധതി (കുളവും പമ്പ് സെറ്റ് സബ്‌സിഡിയും)",
        "mr": "कृषी भाग्य योजना (शेततळे आणि पंप अनुदान)",
        "gu": "કૃષિ ભાગ્ય યોજના (ખેત તલાવડી સબસિડી)",
        "pa": "ਕ੍ਰਿਸ਼ੀ ਭਾਗਿਆ ਸਕੀਮ (ਖੇਤ ਛੱਪੜ ਅਤੇ ਪੰਪ ਸਬਸਿਡੀ)",
        "bn": "কৃষি ভাগ্য যোজনা (ফার্ম পুকুর এবং পাম্প ভর্তুকি)",
        "or": "କୃଷି ଭାଗ୍ୟ ଯୋଜନା (ପୋଖରୀ ଏବଂ ପମ୍ପ ସବସିଡି)",
        "as": "কৃষি ভাগ্য আঁচনি (কৃষি পুখুৰী আৰু পাম্প ৰাজসাহায্য)",
        "ur": "کرشی بھاگیہ اسکیم (فارم پاؤنڈ اور پمپ سبسڈی)"
    },
    "tractor-subsidy-machinery": {
        "en": "Farm Mechanization — Mini-Tractor & Rotavator Subsidy",
        "hi": "कृषि यंत्रीकरण अनुदान (मिनी-ट्रैक्टर एवं रोटावेटर)",
        "kn": "ಕೃಷಿ ಯಂತ್ರೋಪಕರಣ ಸಬ್ಸಿಡಿ (ಮಿನಿ ಟ್ರ್ಯಾಕ್ಟರ್ ಮತ್ತು ರೋಟಾವೇಟರ್)",
        "te": "వ్యవసాయ యాంత్రీకరణ రాయితీ (మినీ ట్రాక్టర్లు & రోటవేటర్లు)",
        "ta": "விவசாய இயந்திர மானியம் (மினி டிராக்டர் மற்றும் சுழற்கலப்பை)",
        "ml": "കാർഷിക യന്ത്രവൽക്കരണ സബ്‌സിഡി (മിനി ട്രാക്ടർ)",
        "mr": "कृषी यांत्रिकीकरण अनुदान (मिनी ट्रॅक्टर आणि रोटाव्हेटर)",
        "gu": "કૃષિ યાંત્રિકીકરણ સબસિડી (મિની ટ્રેક્ટર અને રોટાવેટર)",
        "pa": "ਖੇਤੀ ਮਸ਼ੀਨੀਕਰਨ ਸਬਸਿਡੀ (ਮਿੰਨੀ ਟਰੈਕਟਰ ਅਤੇ ਰੋਟਾਵੇਟਰ)",
        "bn": "কৃষি যান্ত্রিকীকরণ ভর্তুকি (মিনি ট্রাক্টর এবং রোটাভেটর)",
        "or": "କୃଷି ଯାନ୍ତ୍ରିକୀକରଣ ସବସିଡି (ମିନି ଟ୍ରାକ୍ଟର ଏବଂ ରୋଟାଭେଟର)",
        "as": "কৃষি যান্ত্ৰিকীকৰণ ৰাজসাহায্য (মিনি ট্ৰেক্টৰ আৰু ৰোটাভেটৰ)",
        "ur": "زرعی مشینری سبسڈی (منی ٹریکٹر اور روٹاویٹر)"
    }
}

@router.get("", response_model=SchemesListResponse)
def list_schemes(
    category: Optional[str] = Query(None, description="Filter by category (sprayer, irrigation, relief, machinery, organic, credit)"),
    q: Optional[str] = Query(None, description="Search query for scheme name or keyword"),
    state: Optional[str] = Query(None, description="State filter (All-India, Karnataka, etc.)"),
    lang: Optional[str] = Query("en", description="Language code")
):
    """
    Returns filtered list of government agricultural welfare schemes and subsidies.
    """
    results = SCHEMES_DATABASE

    if category and category.lower() != "all":
        results = [s for s in results if s["category"].lower() == category.lower()]

    if state and state.lower() != "all":
        results = [s for s in results if state.lower() in s["state_scope"].lower() or "all-india" in s["state_scope"].lower()]

    if q:
        query_str = q.lower().strip()
        results = [
            s for s in results
            if query_str in s["name"].lower()
            or query_str in s["hindi_name"].lower()
            or query_str in s["description"].lower()
            or query_str in s["subsidy_amount"].lower()
            or any(query_str in ben.lower() for ben in s["beneficiaries"])
        ]

    # Localize regional titles, category labels, and full details if language is provided
    code = (lang or "en").lower().strip()
    if code != "en":
        localized_results = []
        for s in results:
            item = localize_scheme(s, code)
            sid = item.get("id")
            if sid in SCHEME_REGIONAL_TITLES and code in SCHEME_REGIONAL_TITLES[sid]:
                item["hindi_name"] = SCHEME_REGIONAL_TITLES[sid][code]
            scat = item.get("category")
            if scat in SCHEME_CATEGORY_LABELS and code in SCHEME_CATEGORY_LABELS[scat]:
                item["category_label"] = SCHEME_CATEGORY_LABELS[scat][code]
            localized_results.append(item)
        results = localized_results

    return {
        "count": len(results),
        "schemes": results
    }

@router.get("/categories")
def get_categories(lang: Optional[str] = Query("en", description="Language code")):
    """
    Returns standard scheme category groupings localized into selected language.
    """
    base_cats = [
        {"id": "all", "label": "All Schemes & Subsidies", "icon": "🏛️"},
        {"id": "sprayer", "label": "Crop Protection & Sprayers", "icon": "🧪"},
        {"id": "irrigation", "label": "Drip Irrigation & Water", "icon": "💧"},
        {"id": "relief", "label": "Direct Benefit Transfer (DBT)", "icon": "🌾"},
        {"id": "machinery", "label": "Farm Mechanization & Tractors", "icon": "🚜"},
        {"id": "organic", "label": "Organic & Soil Health", "icon": "🌱"},
        {"id": "credit", "label": "Low-Interest Agri Loans (KCC)", "icon": "💳"}
    ]
    return localize_categories(base_cats, lang or "en")

@router.get("/{scheme_id}")
def get_scheme_by_id(scheme_id: str, lang: Optional[str] = Query("en", description="Language code")):
    """
    Returns complete details of a specific government scheme by ID.
    """
    code = (lang or "en").lower().strip()
    for s in SCHEMES_DATABASE:
        if s["id"] == scheme_id:
            item = localize_scheme(s, code) if code != "en" else dict(s)
            if code != "en":
                if scheme_id in SCHEME_REGIONAL_TITLES and code in SCHEME_REGIONAL_TITLES[scheme_id]:
                    item["hindi_name"] = SCHEME_REGIONAL_TITLES[scheme_id][code]
                scat = item.get("category")
                if scat in SCHEME_CATEGORY_LABELS and code in SCHEME_CATEGORY_LABELS[scat]:
                    item["category_label"] = SCHEME_CATEGORY_LABELS[scat][code]
            return item
    raise HTTPException(status_code=404, detail="Government scheme not found")
