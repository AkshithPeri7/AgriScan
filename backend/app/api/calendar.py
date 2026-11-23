import logging
from typing import Optional, List
from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/calendar", tags=["calendar"])
logger = logging.getLogger("agriscan.calendar")

class DosageCalculationRequest(BaseModel):
    crop: str = "Tomato"
    acres: float = 1.0
    stage_id: str = "vegetative"  # 'nursery', 'vegetative', 'flowering', 'fruiting', 'maturity'
    method: str = "drip"  # 'drip', 'foliar', 'soil'

CROP_GROWTH_STAGES = {
    "Tomato": [
        {
            "id": "nursery",
            "name": "Nursery & Seedling Establishment",
            "das_range": "0 – 25 DAS",
            "icon": "🌱",
            "water_need": "15 – 20 mm / week (Light misting)",
            "description": "Radicle emergence, cotyledon expansion, and primary root anchoring in seedling pro-trays or raised nursery beds.",
            "major_pests": "Damping-off (Pythium), Cutworms, Whitefly nymphs",
            "target_npk": "High Phosphorus for rapid root elongation (1:2:1 ratio)",
            "primary_fertilizer": "12:61:0 (Mono Ammonium Phosphate) or 19:19:19",
            "dose_per_acre_drip": "2.5 kg / acre / week",
            "dose_foliar": "2.5 g / Liter water",
            "micronutrient": "Trichoderma harzianum soil drench (5 g/L) + Humic Acid (2 ml/L)"
        },
        {
            "id": "vegetative",
            "name": "Active Vegetative Growth & Branching",
            "das_range": "26 – 50 DAS",
            "icon": "🌿",
            "water_need": "30 – 35 mm / week",
            "description": "Rapid stem elongation, robust foliage development, tertiary shoot branching, and chlorophyll buildup.",
            "major_pests": "Early Blight (Alternaria), Leaf Miner, Aphids, Thrips",
            "target_npk": "Balanced High Nitrogen with Magnesium for photosynthesis",
            "primary_fertilizer": "19:19:19 + Urea (Foliar 1%)",
            "dose_per_acre_drip": "4.0 kg / acre / week",
            "dose_foliar": "4.0 g / Liter water",
            "micronutrient": "Chelated Zinc (EDTA Zn 12% @ 1 g/L) + Magnesium Sulfate (4 g/L)"
        },
        {
            "id": "flowering",
            "name": "Flowering & Fruit Setting",
            "das_range": "51 – 75 DAS",
            "icon": "🌸",
            "water_need": "40 – 45 mm / week (Critical stage: avoid moisture stress)",
            "description": "Floral bud initiation, anthesis, bumblebee/wind pollination, and embryo fertilization.",
            "major_pests": "Flower drop, Bacterial Canker, Thrips, Tomato Pinworm (Tuta absoluta)",
            "target_npk": "High Phosphorus & Potash (0:52:34) to boost flower count and prevent abscission",
            "primary_fertilizer": "0:52:34 (Mono Potassium Phosphate)",
            "dose_per_acre_drip": "5.0 kg / acre / week",
            "dose_foliar": "4.5 g / Liter water",
            "micronutrient": "Boron 20% (Disodium Octaborate @ 1 g/L) + Seaweed Extract (2 ml/L)"
        },
        {
            "id": "fruiting",
            "name": "Fruit Bulking, Sizing & Ripening",
            "das_range": "76 – 110 DAS",
            "icon": "🍅",
            "water_need": "35 – 40 mm / week (Consistent irrigation prevents fruit cracking)",
            "description": "Cell enlargement, carotenoid/lycopene pigment synthesis, solid soluble sugar buildup, and calyx maturity.",
            "major_pests": "Tomato Fruit Borer (Helicoverpa), Late Blight, Blossom End Rot",
            "target_npk": "High Potash (13:0:45) + Calcium for fruit wall toughness and shelf life",
            "primary_fertilizer": "13:0:45 (Multi-K Potassium Nitrate)",
            "dose_per_acre_drip": "6.0 kg / acre / week",
            "dose_foliar": "5.0 g / Liter water",
            "micronutrient": "Calcium Nitrate (Water Soluble Ca @ 3 g/L) to prevent Blossom End Rot"
        },
        {
            "id": "maturity",
            "name": "Final Harvest & Post-Pick Flush",
            "das_range": "111 – 135 DAS",
            "icon": "🧺",
            "water_need": "20 – 25 mm / week (Gradually reduce)",
            "description": "Multiple picking flushes (every 3-4 days), breaker stage grading, and market dispatch.",
            "major_pests": "Anthracnose fruit rot, Post-harvest mold",
            "target_npk": "Zero Nitrogen to maintain firmness; light 0:0:50 Potash for uniform color",
            "primary_fertilizer": "0:0:50 (Sulfate of Potash)",
            "dose_per_acre_drip": "3.0 kg / acre / week",
            "dose_foliar": "3.0 g / Liter water",
            "micronutrient": "Stop chemical foliar sprays 7 days before picking to observe pre-harvest interval (PHI)"
        }
    ],
    "Potato": [
        {
            "id": "nursery",
            "name": "Sprouting & Emergence",
            "das_range": "0 – 20 DAS",
            "icon": "🥔",
            "water_need": "20 mm / week",
            "description": "Sprout emergence from seed tubers, stolon root initialization.",
            "major_pests": "Rhizoctonia Black Scurf, Cutworms",
            "target_npk": "Basal DAP + Trichoderma seed tuber dip",
            "primary_fertilizer": "12:61:0 + Well decomposed FYM",
            "dose_per_acre_drip": "3.0 kg / acre",
            "dose_foliar": "3.0 g / L",
            "micronutrient": "Carbendazim or Trichoderma tuber treatment"
        },
        {
            "id": "vegetative",
            "name": "Canopy Development & Earthing-Up",
            "das_range": "21 – 45 DAS",
            "icon": "🌿",
            "water_need": "35 mm / week",
            "description": "Leaf canopy covers inter-row beds; critical earthing-up period.",
            "major_pests": "Early Blight, Aphids, Potato Tuber Moth",
            "target_npk": "19:19:19 + Urea",
            "primary_fertilizer": "19:19:19 Complex",
            "dose_per_acre_drip": "5.0 kg / acre",
            "dose_foliar": "4.0 g / L",
            "micronutrient": "Zinc Sulfate 21% @ 10 kg/acre basal or 2 g/L foliar"
        },
        {
            "id": "fruiting",
            "name": "Tuber Initiation & Bulking",
            "das_range": "46 – 80 DAS",
            "icon": "🥔",
            "water_need": "45 mm / week (Maintain constant soil moisture)",
            "description": "Hooking stolons swell into tubers; rapid dry matter accumulation.",
            "major_pests": "Late Blight (Phytophthora), Common Scab",
            "target_npk": "High Potash (0:0:50 or 13:0:45) for tuber size & starch",
            "primary_fertilizer": "0:0:50 (Sulfate of Potash) + Boron",
            "dose_per_acre_drip": "7.0 kg / acre",
            "dose_foliar": "5.0 g / L",
            "micronutrient": "Boron 20% @ 1 g/L + Calcium Nitrate @ 2.5 g/L"
        },
        {
            "id": "maturity",
            "name": "Haulm Cutting & Skin Hardening",
            "das_range": "81 – 105 DAS",
            "icon": "🧺",
            "water_need": "Stop irrigation 10-12 days before harvest",
            "description": "Cut foliage (dehaulming) to allow tuber skins to harden and prevent bruising.",
            "major_pests": "Bacterial Soft Rot",
            "target_npk": "No fertilizer application",
            "primary_fertilizer": "Cure in shade for 7 days post harvest",
            "dose_per_acre_drip": "0 kg",
            "dose_foliar": "None",
            "micronutrient": "Store in well-ventilated dry crates"
        }
    ],
    "Maize": [
        {
            "id": "nursery",
            "name": "Germination & Knee-High Stage",
            "das_range": "0 – 30 DAS",
            "icon": "🌽",
            "water_need": "25 mm / week",
            "description": "Six-leaf stage and primary root system development.",
            "major_pests": "Fall Armyworm (Spodoptera frugiperda), Stem Borer",
            "target_npk": "Basal DAP 50 kg/acre + Zinc Sulfate",
            "primary_fertilizer": "19:19:19 or DAP",
            "dose_per_acre_drip": "4.0 kg / acre",
            "dose_foliar": "3.5 g / L",
            "micronutrient": "Zinc Sulfate 21% (Zinc deficiency causes white bud)"
        },
        {
            "id": "flowering",
            "name": "Tasseling & Silking Stage",
            "das_range": "31 – 65 DAS",
            "icon": "🌾",
            "water_need": "50 mm / week (Peak water consumption)",
            "description": "Tassel sheds pollen and moist silk emerges for ear pollination.",
            "major_pests": "Turcicum Leaf Blight, Fall Armyworm in cob",
            "target_npk": "Urea top-dress + Potash (MOP)",
            "primary_fertilizer": "13:0:45 + Urea split",
            "dose_per_acre_drip": "6.0 kg / acre",
            "dose_foliar": "4.5 g / L",
            "micronutrient": "Boron 20% @ 1 g/L to enhance grain setting along cob length"
        },
        {
            "id": "fruiting",
            "name": "Grain Filling & Dough Stage",
            "das_range": "66 – 95 DAS",
            "icon": "🌽",
            "water_need": "35 mm / week",
            "description": "Milky fluid in kernels hardens into starch and protein.",
            "major_pests": "Cob Rot, Rust",
            "target_npk": "0:0:50 Potash for grain weight and test weight",
            "primary_fertilizer": "0:0:50 Sulfate of Potash",
            "dose_per_acre_drip": "4.5 kg / acre",
            "dose_foliar": "4.0 g / L",
            "micronutrient": "Foliar Potash spray ensures full tip filling without bald cobs"
        }
    ]
}

# Generic fallback stages for other crops
GENERIC_STAGES = [
    {
        "id": "nursery",
        "name": "Germination & Seedling Establishment",
        "das_range": "0 – 25 DAS",
        "icon": "🌱",
        "water_need": "20 mm / week",
        "description": "Early emergence and root anchoring.",
        "major_pests": "Damping-off, Early sucking pests",
        "target_npk": "Balanced NPK + Root promoter",
        "primary_fertilizer": "19:19:19 (Water Soluble NPK)",
        "dose_per_acre_drip": "3.0 kg / acre",
        "dose_foliar": "3.0 g / L",
        "micronutrient": "Humic acid + Trichoderma bio-drench"
    },
    {
        "id": "vegetative",
        "name": "Vegetative Growth & Canopy Formation",
        "das_range": "26 – 50 DAS",
        "icon": "🌿",
        "water_need": "35 mm / week",
        "description": "Active tillering, leaf formation, and stem expansion.",
        "major_pests": "Foliar leaf spots, Caterpillars",
        "target_npk": "Nitrogen dominant for lush green growth",
        "primary_fertilizer": "19:19:19 + Urea",
        "dose_per_acre_drip": "4.5 kg / acre",
        "dose_foliar": "4.0 g / L",
        "micronutrient": "Chelated Zinc + Magnesium Sulfate"
    },
    {
        "id": "flowering",
        "name": "Flowering & Grain / Fruit Setting",
        "das_range": "51 – 80 DAS",
        "icon": "🌸",
        "water_need": "45 mm / week (Do not allow moisture stress)",
        "description": "Pollen shed, fruit set, and panicle emergence.",
        "major_pests": "Borer pests, Blight pathogens",
        "target_npk": "Phosphorus and Potash boost (0:52:34)",
        "primary_fertilizer": "0:52:34 (MKP)",
        "dose_per_acre_drip": "5.0 kg / acre",
        "dose_foliar": "4.0 g / L",
        "micronutrient": "Boron 20% for flower retention"
    },
    {
        "id": "fruiting",
        "name": "Maturation & Harvest Readiness",
        "das_range": "81 – 120 DAS",
        "icon": "🌾",
        "water_need": "25 mm / week",
        "description": "Final ripening, grain hardening, or pod filling.",
        "major_pests": "Storage pests, Fruit rots",
        "target_npk": "Potassium dominant for grain weight",
        "primary_fertilizer": "13:0:45 or 0:0:50",
        "dose_per_acre_drip": "4.0 kg / acre",
        "dose_foliar": "4.0 g / L",
        "micronutrient": "Stop sprays 10 days before harvest"
    }
]

GROWTH_STAGES_I18N = {
    "nursery": {
        "en": "Nursery & Seedling Establishment", "kn": "ಸಸಿಮಡಿ ಮತ್ತು ಸಸಿ ನಾಟಿ ಹಂತ", "te": "నారుమడి మరియు మొలకల దశ",
        "hi": "नर्सरी और पौध स्थापना अवस्था", "ta": "நாற்றங்கால் மற்றும் நடவு நிலை", "ml": "നഴ്സറിയും തൈ നടീലും",
        "mr": "रोपवाटिका आणि पुनर्लागवड अवस्था", "gu": "ધરૂવાડિયું અને ફેરરોપણી તબક્કો", "pa": "ਨਰਸਰੀ ਅਤੇ ਪਨੀਰੀ ਲਗਾਉਣ ਦਾ ਪੜਾਅ",
        "bn": "বীজতলা ও চারা রোপণ পর্যায়", "or": "ତଳିଘା ଏବଂ ଚାରା ରୋପଣ ପର୍ଯ୍ୟାୟ", "as": "বীজতলা আৰু পুলಿ ৰোপণৰ পৰ্যায়",
        "ur": "نرسری اور پود کی منتقلی کا مرحلہ"
    },
    "vegetative": {
        "en": "Active Vegetative Growth", "kn": "ಚುರುಕಾದ ಸಸ್ಯಕ ಬೆಳವಣಿಗೆಯ ಹಂತ", "te": "చురుకైన శాఖీయ పెరుగుదల దశ",
        "hi": "सक्रिय वानस्पतिक वृद्धि अवस्था", "ta": "தீவிர தாவர வளர்ச்சி நிலை", "ml": "തീവ്ര വളർച്ചാ ഘട്ടം",
        "mr": "शाकीय वाढीची अवस्था", "gu": "વાનસ્પતિક વૃદ્ધિનો તબક્કો", "pa": "ਬਨਸਪਤੀ ਵਾਧੇ ਦਾ ਪੜਾਅ",
        "bn": "অঙ্গজ বৃদ্ধি পর্যায়", "or": "ଶାଖା ପ୍ରଶାଖା ବୃଦ୍ଧି ପର୍ଯ୍ୟାୟ", "as": "অঙ্গজ বৃদ্ধিৰ পৰ্যায়",
        "ur": "بڑھوتری کا فعال مرحلہ"
    },
    "flowering": {
        "en": "Flowering & Fruit Setting", "kn": "ಹೂವಾಡುವ ಮತ್ತು ಕಾಯಿ ಕಟ್ಟುವ ಹಂತ", "te": "పూత మరియు పిందె కట్టే దశ",
        "hi": "फूल और फल लगने की अवस्था", "ta": "பூக்கும் மற்றும் காய் பிடிக்கும் நிலை", "ml": "പൂവിടലും കായ്പിടുത്തവും",
        "mr": "फुलोरा आणि फळधारणा अवस्था", "gu": "ફૂલ અને ફળ બેસવાનો તબક્કો", "pa": "ਫੁੱਲ ਅਤੇ ਫਲ ਬਣਨ ਦਾ ਪੜਾਅ",
        "bn": "ফুল ও ফল ধরার পর্যায়", "or": "ଫୁଲ ଏବଂ ଫଳ ଧରିବା ପର୍ଯ୍ୟାୟ", "as": "ফুল আৰু ফল ধৰাৰ পৰ্যায়",
        "ur": "پھول اور پھل لگنے کا مرحلہ"
    },
    "fruiting": {
        "en": "Fruit Bulking & Maturation", "kn": "ಕಾಯಿ ಬೆಳೆಯುವ ಮತ್ತು ಮಾಗುವ ಹಂತ", "te": "కాయ ఎదుగుదల మరియు పరిపక్వత దశ",
        "hi": "फल विकास और परिपक्वता अवस्था", "ta": "காய் பெருக்கம் மற்றும் முதிர்ச்சி நிலை", "ml": "കായ്കളുടെ വളർച്ചയും വിളവും",
        "mr": "फळ वाढ आणि पक्वता अवस्था", "gu": "ફળ વિકાસ અને પાકવાનો તબક્કો", "pa": "ਫਲ ਦੇ ਵਾਧੇ ਅਤੇ ਪੱਕਣ ਦਾ ਪੜਾਅ",
        "bn": "ফল বৃদ্ধি ও পরিপক্কতা পর্যায়", "or": "ଫଳ ବୃଦ୍ଧି ଏବଂ ପରିପକ୍ୱତା ପର୍ଯ୍ୟାୟ", "as": "ফল বৃদ্ধি আৰু পকাৰ পৰ্যায়",
        "ur": "پھل کا حجم اور پختگی کا مرحلہ"
    },
    "maturity": {
        "en": "Final Harvest & Maturation", "kn": "ಅಂತಿಮ ಕೊಯ್ಲು ಮತ್ತು ಹಣ್ಣಾಗುವಿಕೆ", "te": "తుది కోత మరియు పరిపక్వత",
        "hi": "अंतिम कटाई और परिपक्वता", "ta": "இறுதி அறுவடை மற்றும் முதிர்ச்சி", "ml": "വിളവെടുപ്പ് ഘട്ടം",
        "mr": "अंतिम काढणी आणि परिपक्वता", "gu": "છેલ્લી લણણી અને પરિપક્વતા", "pa": "ਆਖਰੀ ਵਾਢੀ ਅਤੇ ਪੱਕਣਾ",
        "bn": "চূড়ান্ত ফসল সংগ্রহ ও পরিপক্কতা", "or": "ଚୂଡ଼ାନ୍ତ ଅମଳ ଏବଂ ପରିପକ୍ୱତା", "as": "চূড়ান্ত শস্য চপোৱা আৰু পূৰঠ হোৱা",
        "ur": "حتمی کٹائی اور پختگی"
    }
}

@router.get("/stages")
def get_growth_stages(
    crop: str = Query("Tomato", description="Crop name"),
    lang: Optional[str] = Query("en", description="Language code")
):
    """
    Returns the stage-by-stage growth timeline and agronomic milestones for a crop with optional language localization.
    """
    crop_clean = crop.capitalize()
    stages = CROP_GROWTH_STAGES.get(crop_clean, GENERIC_STAGES)
    code = (lang or "en").lower().strip()

    if code == "en":
        return {
            "crop": crop_clean,
            "stages_count": len(stages),
            "stages": stages
        }

    localized_stages = []
    for s in stages:
        stage_copy = dict(s)
        stage_id = s.get("id", "")
        if stage_id in GROWTH_STAGES_I18N and code in GROWTH_STAGES_I18N[stage_id]:
            stage_copy["name"] = GROWTH_STAGES_I18N[stage_id][code]
        localized_stages.append(stage_copy)

    return {
        "crop": crop_clean,
        "stages_count": len(localized_stages),
        "stages": localized_stages
    }

@router.post("/calculate-dosage")
def calculate_fertilizer_dosage(req: DosageCalculationRequest):
    """
    Calculates exact fertilizer weights, dilution volumes, and tank mixing instructions
    scaled dynamically to farmer's field size in acres or hectares.
    """
    crop_clean = req.crop.capitalize()
    stages = CROP_GROWTH_STAGES.get(crop_clean, GENERIC_STAGES)
    
    # Locate requested stage
    stage_match = next((s for s in stages if s["id"] == req.stage_id), stages[0])
    
    acres = max(0.1, float(req.acres))
    
    # Base multipliers per acre
    if req.stage_id == "nursery":
        npk_kg = round(2.5 * acres, 2)
        micronutrient_g = round(250 * acres, 1)
        urea_kg = round(1.0 * acres, 2)
        water_liters = round(120 * acres)
        primary_name = "12:61:0 or 19:19:19 Root Elongation Starter"
        schedule_tip = "Split into 2 applications per week. Ensure soil is moist before fertigation."
    elif req.stage_id == "vegetative":
        npk_kg = round(4.5 * acres, 2)
        micronutrient_g = round(500 * acres, 1)
        urea_kg = round(3.5 * acres, 2)
        water_liters = round(150 * acres)
        primary_name = "19:19:19 Balanced Foliar Complex + Urea"
        schedule_tip = "Apply in 2 split doses: Monday & Thursday. Do not spray during peak midday heat."
    elif req.stage_id == "flowering":
        npk_kg = round(5.0 * acres, 2)
        micronutrient_g = round(400 * acres, 1)
        urea_kg = round(1.5 * acres, 2)
        water_liters = round(180 * acres)
        primary_name = "0:52:34 (MKP) + Boron 20% Bloom Enhancer"
        schedule_tip = "Spray early morning (7:00 AM - 9:30 AM) when pollinators are active. Prevents flower drop."
    elif req.stage_id == "fruiting":
        npk_kg = round(6.0 * acres, 2)
        micronutrient_g = round(600 * acres, 1)
        urea_kg = round(2.0 * acres, 2)
        water_liters = round(200 * acres)
        primary_name = "13:0:45 (Potassium Nitrate Multi-K) + Calcium Nitrate"
        schedule_tip = "Maintain steady moisture to avoid fruit splitting. Calcium nitrate strengthens cell walls."
    else:  # maturity
        npk_kg = round(3.0 * acres, 2)
        micronutrient_g = 0
        urea_kg = 0
        water_liters = round(150 * acres)
        primary_name = "0:0:50 (SOP Sulfate of Potash)"
        schedule_tip = "Withhold all nitrogen to avoid watery fruit. Stop all chemical sprays 7-10 days prior to picking."

    # Method adjustments
    if req.method == "foliar":
        spray_tanks_16L = max(1, round(water_liters / 16))
        dosage_per_tank_16L = f"{round((npk_kg * 1000) / spray_tanks_16L)} grams per 16L knapsack sprayer"
        application_instructions = (
            f"Dissolve in clean neutral water. Requires approximately {spray_tanks_16L} knapsack spray pumps (16L each) "
            f"to cover your {acres} acre field with fine misting nozzles."
        )
    elif req.method == "drip":
        dosage_per_tank_16L = "Direct Drip Fertigation via Venturi Injector (1:100 ratio)"
        application_instructions = (
            f"Pre-dissolve {npk_kg} kg fertilizer in 50L plastic drum. Inject slowly through the venturi system over 30 minutes "
            f"after running clean irrigation water for the first 15 minutes."
        )
    else:  # soil
        dosage_per_tank_16L = "Soil Ring Placement / Basal Broadcast"
        application_instructions = (
            f"Broadcast {npk_kg} kg evenly in a ring 10cm away from the crop stem. Irrigate immediately after application."
        )

    return {
        "crop": crop_clean,
        "acres": acres,
        "stage_id": req.stage_id,
        "stage_name": stage_match["name"],
        "stage_icon": stage_match["icon"],
        "method": req.method,
        "primary_fertilizer_name": primary_name,
        "recommendation": "Indicative Stage Guidance Only — Soil Health Card test required for customized field fertilizer quantities.",
        "calculated_quantity": f"{npk_kg} kg {primary_name} (Indicative stage estimate)",
        "calculated_quantities": {
            "primary_npk_kg": npk_kg,
            "urea_supplement_kg": urea_kg,
            "micronutrients_grams": micronutrient_g,
            "water_liters": water_liters
        },
        "dosage_per_16L_tank": dosage_per_tank_16L,
        "schedule_tip": schedule_tip,
        "application_instructions": application_instructions,
        "pests_to_scout": stage_match["major_pests"],
        "is_indicative_only": True,
        "soil_test_notice": (
            "SAFETY NOTICE: Stage dosages are general benchmark estimates only. "
            "A laboratory Soil Health Card test is required to evaluate actual soil baseline NPK, pH, and electrical conductivity "
            "before purchasing or broadcasting chemical fertilizers. Consult your local RSK or KVK agronomist."
        ),
        "scientific_source": "ICAR-IIHR General Crop Stage Guidelines (Non-customized benchmark)"
    }
