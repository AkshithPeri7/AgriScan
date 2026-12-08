"""
AgriScan Centralized Crop Registry
Single source of truth for crops supported across Dashboard, AI Vision Scan,
Agronomist Chat, AI Video Call, Growth Calendar, and Soil Crop Planner.

Maintains explicit distinction between:
- dedicated_reference (8 Dashboard crops with deep morphology & condition checklists)
- extended_reference (Additional AgriScan Crop Planner / seasonal crops with general guidance)
- general_visual (Other cultivated crops/plants identified honestly without forcing tomato)
"""

from typing import Dict, Any, List, Optional

CORE_DASHBOARD_CROPS: List[str] = [
    "Tomato",
    "Potato",
    "Maize",
    "Rice",
    "Cotton",
    "Chilli",
    "Wheat",
    "Sugarcane",
]

CROP_REGISTRY: Dict[str, Dict[str, Any]] = {
    "Tomato": {
        "id": "tomato",
        "canonical_name": "Tomato",
        "display_name": "Tomato",
        "scientific_name": "Solanum lycopersicum",
        "family": "Solanaceae",
        "icon": "🍅",
        "is_dashboard_crop": True,
        "support_tier": "dedicated_reference",
        "morphology_summary": (
            "Odd-pinnate compound deeply toothed/serrated leaflets with fine glandular trichomes, "
            "pointed terminal lobes, thinner ridged margins than potato."
        ),
        "common_conditions": [
            "Healthy Foliage",
            "Early Blight",
            "Late Blight",
            "Septoria Leaf Spot",
            "Target Spot",
            "Leaf Curl",
            "Bacterial Spot",
            "Powdery Mildew",
        ],
        "reference_sources": ["PlantVillage", "ICAR-IIHR", "TNAU Agritech"],
        "supported_plant_parts": ["leaf", "stem", "fruit"],
        "condition_differentials": [
            {
                "condition": "Early Blight (Alternaria solani)",
                "plant_parts": ["leaf", "stem", "fruit"],
                "visible_symptoms": "Larger dark-brown irregular to circular spots (5-15 mm) often with faint concentric target rings and a distinct bright yellow chlorotic halo, typically starting on older lower leaves.",
                "similar_conditions": ["Septoria Leaf Spot", "Target Spot", "Bacterial Spot"],
                "single_image_sufficient": False,
                "additional_observations": "Check whether lesions occur on lower older leaves and inspect upper leaf undersides for white mold (Late Blight).",
                "cultural_care": "Prune infected lower foliage, mulch beds against soil splash, water at root zone only.",
            },
            {
                "condition": "Septoria Leaf Spot (Septoria lycopersici)",
                "plant_parts": ["leaf", "stem"],
                "visible_symptoms": "Many small uniform circular spots (1-3 mm) with pale tan/ash-grey centers and sharp dark borders, usually lacking large yellow halos or target rings.",
                "similar_conditions": ["Early Blight", "Bacterial Speck"],
                "single_image_sufficient": False,
                "additional_observations": "Check spot diameter (<3 mm with grey center vs >5 mm bullseye halo) and lower canopy splash history.",
                "cultural_care": "Remove spotted lower leaves, disinfect stakes/shears, avoid overhead irrigation.",
            },
            {
                "condition": "Late Blight (Phytophthora infestans)",
                "plant_parts": ["leaf", "stem", "fruit"],
                "visible_symptoms": "Rapidly expanding irregular greyish-green water-soaked blotches turning dark brown-black, with pale white downy growth on underside during cool wet weather.",
                "similar_conditions": ["Early Blight", "Bacterial Canker"],
                "single_image_sufficient": False,
                "additional_observations": "Check leaf underside for whitish mildew margin and dark greasy stem lesions.",
                "cultural_care": "Remove and bag affected plants immediately, ensure ridge drainage, consult RSK urgently.",
            },
            {
                "condition": "Powdery Mildew (Leveillula taurica / Oidium neolycopersici)",
                "plant_parts": ["leaf"],
                "visible_symptoms": "Talcum-like white or pale-grey powdery patches on upper or lower leaf surfaces, sometimes paired with faint yellow halos or curling older leaves.",
                "similar_conditions": ["Surface Dust / Chemical Spray Residue", "Whitefly Wax / Mite Webbing", "Downy Mildew"],
                "single_image_sufficient": False,
                "additional_observations": "Gently rub a dry cotton swab or water drop on a patch: chalky field dust/spray wipes off completely while powdery mildew leaves mycelium/yellowing.",
                "cultural_care": "Prune heavily coated lower leaves without shaking dry spores, avoid excess nitrogen, improve airflow, confirm with RSK before wettable sulphur 80% WP (2 g/L).",
            },
            {
                "condition": "Sucking Pest / Leaf Curl Complex",
                "plant_parts": ["leaf", "shoot"],
                "visible_symptoms": "Upward or downward leaf curling, crinkling, vein yellowing, or puckering without brown fungal spots.",
                "similar_conditions": ["Tomato Yellow Leaf Curl Virus", "Mite/Aphid Injury", "Herbicide Drift"],
                "single_image_sufficient": False,
                "additional_observations": "Check young shoot tips and leaf undersides for whiteflies, aphids, or thrips.",
                "cultural_care": "Install yellow sticky traps, apply Neem Oil 1500 ppm underside, rogue severely stunted shoots.",
            },
        ],
        "field_inspection_step": (
            "Inspect neighboring Solanaceous plants (tomato, potato, chilli, brinjal) within 24–48 hours "
            "and remove severely infected lower leaves away from drainage channels."
        ),
        "aliases": [
            "tomato", "solanum lycopersicum", "tamatar", "टमाटर", "ಟೊಮೆಟೊ", "ಟೊಮೇಟೊ",
            "టమాటా", "టమోటా", "தக்காளி", "തക്കാളി", "टोमॅटो", "ટામેટા", "ਟਮਾਟਰ",
            "টমেটো", "ଟମାଟୋ", "বিলাহী", "ٹماٹر"
        ],
        "agro_guidance": {
            "disease": "Tomato Early Blight, Late Blight & Leaf Curl",
            "pathogen": "Alternaria solani / Phytophthora infestans / Begomovirus",
            "pests": "Fruit borer, Whiteflies, Aphids, Tuta absoluta leaf miner",
            "organic_spray": "Neem Oil 1500 ppm @ 5 ml/L + insecticidal soap OR Bacillus subtilis / Trichoderma bio-spray",
            "chemical_spray": "Consult RSK/KVK before spraying; common vetted options include Mancozeb 75% WP @ 2.5 g/L or vector control for whitefly.",
            "fertilizer": "NPK 19:19:19 @ 5 g/L foliar spray; Calcium nitrate @ 2 g/L during fruiting to curb blossom-end rot.",
            "water_tip": "Use root-zone drip/furrow irrigation instead of wetting tomato canopy overhead.",
        },
    },
    "Potato": {
        "id": "potato",
        "canonical_name": "Potato",
        "display_name": "Potato",
        "scientific_name": "Solanum tuberosum",
        "family": "Solanaceae",
        "icon": "🥔",
        "is_dashboard_crop": True,
        "support_tier": "dedicated_reference",
        "morphology_summary": (
            "Interrupted pinnately compound leaves with smooth-margined (entire) oval-cordate dull-green leaflets "
            "and smaller folioles interspersed between primary pairs (unlike tomato's sharply serrated margins)."
        ),
        "common_conditions": [
            "Healthy Foliage",
            "Potato Late Blight",
            "Potato Early Blight",
            "Early Blight",
            "Late Blight",
            "Black Scurf / Stem Canker",
        ],
        "reference_sources": ["PlantVillage", "ICAR-CPRI Shimla", "UAS Bangalore"],
        "supported_plant_parts": ["leaf", "stem", "tuber"],
        "condition_differentials": [
            {
                "condition": "Potato Late Blight (Phytophthora infestans)",
                "plant_parts": ["leaf", "stem"],
                "visible_symptoms": "Dark olive-green to black water-soaked spreading lesions at leaflet tips/margins with pale chlorotic halo or white underside mildew.",
                "similar_conditions": ["Potato Early Blight", "Frost / Waterlogging Injury"],
                "single_image_sufficient": False,
                "additional_observations": "Check leaf underside in morning dew for whitish spore ring and darkened stem streaks.",
                "cultural_care": "Remove heavily blighted foliage, avoid excess furrow moisture, consult RSK/KVK immediately.",
            },
            {
                "condition": "Potato Early Blight (Alternaria solani)",
                "plant_parts": ["leaf"],
                "visible_symptoms": "Dry dark-brown angular to oval spots constrained partly by veins, showing concentric rings on older lower leaflets.",
                "similar_conditions": ["Potato Late Blight", "Potassium Deficiency Marginal Scorch"],
                "single_image_sufficient": False,
                "additional_observations": "Check whether lesions are dry concentric rings on mature lower leaves vs wet water-soaked tips.",
                "cultural_care": "Maintain balanced nutrition, avoid overhead wetting, prune heavily spotted basal foliage.",
            },
            {
                "condition": "Potato Leaf Roll Virus / Viral & Nutrient Curling",
                "plant_parts": ["leaf", "whole_plant"],
                "visible_symptoms": "Upward rolling/cupping of leaflets with pale yellowing or marginal chlorosis, crisp leathery texture, and absence of dark brown fungal target spots.",
                "similar_conditions": ["Nitrogen / Magnesium Deficiency", "Aphid / Psyllid Yellowing", "Waterlogging Stress"],
                "single_image_sufficient": False,
                "additional_observations": "Check lower leaf undersides for aphids, soil moisture for root saturation, and crisp rolling on upper vs lower leaves.",
                "cultural_care": "Rogue infected plants, use certified virus-free seed tubers next season, control aphid vectors with Neem Oil 1500 ppm.",
            },
        ],
        "field_inspection_step": (
            "Check ridge bases and neighboring potato/tomato hills early morning when cool dew highlights water-soaked late blight rings."
        ),
        "aliases": [
            "potato", "solanum tuberosum", "aloo", "alu", "आलू", "ಆಲೂಗಡ್ಡೆ",
            "బంగాళాదుంప", "ఆలుగడ్డ", "ఆలూ", "உருளைக்கிழங்கு", "ഉരുളക്കിഴങ്ങ്",
            "बटाटा", "બટાકા", "ਆਲੂ", "আলু", "ଆଳু", "আলু", "آلو"
        ],
        "agro_guidance": {
            "disease": "Potato Late Blight & Early Blight",
            "pathogen": "Phytophthora infestans / Alternaria solani",
            "pests": "Aphids (virus vectors), Potato tuber moth, Cutworms",
            "organic_spray": "Bordeaux Mixture 1% OR Trichoderma viride 10 g/L preventive foliar wash",
            "chemical_spray": "Consult RSK/KVK; confirmed late blight typically requires Metalaxyl + Mancozeb per label after inspection.",
            "fertilizer": "Well-rotted FYM 10 t/acre + NPK 12:32:16 @ 50 kg/acre basal; earth up hills at 30 days.",
            "water_tip": "Avoid stagnant water inside furrow ridges; excess soil humidity triggers rapid tuber rot.",
        },
    },
    "Maize": {
        "id": "maize",
        "canonical_name": "Maize",
        "display_name": "Maize",
        "scientific_name": "Zea mays",
        "family": "Poaceae",
        "icon": "🌽",
        "is_dashboard_crop": True,
        "support_tier": "dedicated_reference",
        "morphology_summary": (
            "Broad, long arching monocot grass blades (5–10 cm wide) with prominent stout pale central midrib, "
            "parallel veins, and undulating margins."
        ),
        "common_conditions": [
            "Healthy Foliage",
            "Northern Corn Leaf Blight",
            "Common Rust",
            "Gray Leaf Spot",
            "Turcicum Leaf Blight",
            "Fall Armyworm Damage",
        ],
        "reference_sources": ["PlantVillage", "ICAR-IIMR", "CIMMYT Maize Doctor"],
        "supported_plant_parts": ["leaf", "whorl", "stalk", "cob"],
        "condition_differentials": [
            {
                "condition": "Turcicum / Southern Corn Leaf Blight",
                "plant_parts": ["leaf"],
                "visible_symptoms": "Distinct tan, straw-colored or greyish-brown elongated cigar-shaped or parallel-sided necrotic lesions along leaf blades that coalesce into blighted dry bands, often starting on lower leaves while adjacent blades stay partially green.",
                "similar_conditions": ["Water / Drought Stress", "Northern Corn Leaf Blight", "Nitrogen Deficiency"],
                "single_image_sufficient": False,
                "additional_observations": "Distinguish discrete elongated tan/brown lesions with borders (Fungal Blight) from uniform upward V-rolling without discrete spots (Drought Stress).",
                "cultural_care": "Clear infected lower leaves after harvest, avoid dense canopy shading, consult RSK if upper ear-leaf blight spreads.",
            },
            {
                "condition": "Water / Drought Stress",
                "plant_parts": ["leaf", "whole_plant"],
                "visible_symptoms": "Uniform dull grey-green wilting and inward longitudinal upward rolling of blades during midday heat, without discrete dark-bordered lesions.",
                "similar_conditions": ["Southern Corn Leaf Blight", "Root Grub / Stalk Rot"],
                "single_image_sufficient": False,
                "additional_observations": "Check root zone soil moisture at 10 cm depth and morning leaf recovery.",
                "cultural_care": "Schedule furrow irrigation at knee-high and tasseling stages; apply inter-row organic mulch.",
            },
            {
                "condition": "Fall Armyworm / Stem Borer Feeding Damage",
                "plant_parts": ["leaf", "whorl", "stalk"],
                "visible_symptoms": "Ragged windowpane holes, chewed leaf margins, and coarse sawdust-like frass inside central leaf whorls.",
                "similar_conditions": ["Physical Wind Tear", "Leaf Blight"],
                "single_image_sufficient": False,
                "additional_observations": "Gently inspect inside central whorl for larvae or fresh frass pellets.",
                "cultural_care": "Apply whorl-directed Neem Oil 1500 ppm or Bacillus thuringiensis early morning.",
            },
        ],
        "field_inspection_step": (
            "Inspect inner leaf whorls and neighboring maize plants for elliptical cigar-shaped lesions or sawdust-like frass from Fall Armyworm."
        ),
        "aliases": [
            "maize", "corn", "zea mays", "maize (corn)", "makka", "bhutta", "मक्का",
            "ಮೆಕ್ಕೆಜೋಳ", "మొక్కజొన్న", "జొన్న", "மக்காச்சோளம்", "ചോളം", "മക്കച്ചോളം",
            "मका", "મકાઈ", "ਮੱਕੀ", "ভুট্টা", "ମକା", "মাকৈ", "مکئی"
        ],
        "agro_guidance": {
            "disease": "Turcicum Leaf Blight, Common Rust & Gray Leaf Spot",
            "pathogen": "Exserohilum turcicum / Puccinia sorghi / Cercospora zeae-maydis",
            "pests": "Fall Armyworm (Spodoptera frugiperda), Stem borer",
            "organic_spray": "Bacillus thuringiensis (Bt) @ 2 g/L OR Neem Oil 1500 ppm in leaf whorls for early instars",
            "chemical_spray": "Consult RSK/KVK; whorl-targeted bio/labelled control only after threshold confirmation.",
            "fertilizer": "Split Nitrogen (Urea) top dressing at knee-high (30 DAS) and tasseling stages.",
            "water_tip": "Maintain adequate soil moisture during knee-high, tasseling, and silking without waterlogging.",
        },
    },
    "Rice": {
        "id": "rice",
        "canonical_name": "Rice",
        "display_name": "Rice",
        "scientific_name": "Oryza sativa",
        "family": "Poaceae",
        "icon": "🌾",
        "is_dashboard_crop": True,
        "support_tier": "dedicated_reference",
        "morphology_summary": (
            "Slender, narrow erect monocot paddy blades (1–2 cm wide) with fine parallel venation, rough margin, "
            "membranous ligule and fringed auricles at sheath junction."
        ),
        "common_conditions": [
            "Healthy Foliage",
            "Rice Blast",
            "Brown Spot",
            "Bacterial Leaf Blight",
            "Sheath Blight",
            "Tungro / Yellowing",
        ],
        "reference_sources": ["IRRI Rice Knowledge Bank", "ICAR-NRRI Cuttack", "TNAU"],
        "supported_plant_parts": ["leaf", "sheath", "neck", "panicle"],
        "condition_differentials": [
            {
                "condition": "Rice Blast (Magnaporthe oryzae)",
                "plant_parts": ["leaf", "neck", "node"],
                "visible_symptoms": "Distinct spindle-shaped or diamond-shaped lesions with pointed tapering ends, a pale grey-white or ashy necrotic center, and a dark reddish-brown margin often with a yellow outer halo.",
                "similar_conditions": ["Brown Spot", "Sheath Blight", "Narrow Brown Leaf Spot"],
                "single_image_sufficient": False,
                "additional_observations": "Check panicle neck nodes for dark rotting lesions and check nitrogen fertilization timing.",
                "cultural_care": "Split nitrogen doses (avoid excess Urea), maintain shallow water management, spray Pseudomonas fluorescens.",
            },
            {
                "condition": "Brown Spot (Bipolaris oryzae)",
                "plant_parts": ["leaf", "grain"],
                "visible_symptoms": "Numerous small uniform round-to-oval dark brown sesame-seed spots scattered evenly across leaf surface, lacking large pointed diamond grey centers.",
                "similar_conditions": ["Rice Blast", "Potassium / Zinc Deficiency"],
                "single_image_sufficient": False,
                "additional_observations": "Check soil fertility/nutrient stress and compare uniform tiny oval spots vs spindle diamond lesions.",
                "cultural_care": "Correct potash/zinc deficiency, improve soil organic matter, consult RSK for nursery/foliar care.",
            },
            {
                "condition": "Bacterial Leaf Blight (Xanthomonas oryzae)",
                "plant_parts": ["leaf"],
                "visible_symptoms": "Wavy pale-yellow to straw-colored water-soaked stripes starting from leaf tips and advancing along blade margins.",
                "similar_conditions": ["Water / Tip Burn", "Sheath Blight"],
                "single_image_sufficient": False,
                "additional_observations": "Check morning leaf edges for dried pale bacterial ooze beads and avoid draining water between plots.",
                "cultural_care": "Drain excess stagnant flood water, stop Nitrogen top-dressing temporarily, prevent plot-to-plot water flow.",
            },
        ],
        "field_inspection_step": (
            "Check lower leaf sheaths near water level and tillers across the bund for diamond blast lesions, sheath blight bands, or hopper burn."
        ),
        "aliases": [
            "rice", "paddy", "paddy (rice)", "oryza sativa", "dhan", "chawal", "धान", "चावल",
            "ಭತ್ತ", "వరి", "ధాన్యం", "நெல்", "നെല്ല്", "भात", "ડાંગર", "ਝੋਨਾ",
            "ধান", "ଧାନ", "چاول", "دھان"
        ],
        "agro_guidance": {
            "disease": "Rice Blast, Brown Spot, Bacterial Leaf Blight & Sheath Blight",
            "pathogen": "Magnaporthe oryzae / Bipolaris oryzae / Xanthomonas oryzae",
            "pests": "Brown Planthopper (BPH), Yellow Stem Borer, Leaf folder",
            "organic_spray": "Pseudomonas fluorescens 1% WP @ 10 g/L foliar spray + 5% Neem Seed Kernel Extract",
            "chemical_spray": "Consult RSK/KVK; blast and bacterial blight require completely different treatments — verify before spraying.",
            "fertilizer": "Avoid excess Nitrogen top-dressing during leaf blast/BPH buildup; apply basal Zinc sulphate 10 kg/acre if Khaira yellowing appears.",
            "water_tip": "Practice Alternate Wetting and Drying (AWD) instead of deep continuous standing water.",
        },
    },
    "Cotton": {
        "id": "cotton",
        "canonical_name": "Cotton",
        "display_name": "Cotton",
        "scientific_name": "Gossypium hirsutum",
        "family": "Malvaceae",
        "icon": "☁️",
        "is_dashboard_crop": True,
        "support_tier": "dedicated_reference",
        "morphology_summary": (
            "Broad palmately 3-to-5-lobed dicot leaves with radiating palmate venation, long petioles, "
            "and prominent foliar midrib nectaries."
        ),
        "common_conditions": [
            "Healthy Foliage",
            "Bacterial Blight (Angular Leaf Spot)",
            "Alternaria Leaf Spot",
            "Cotton Leaf Curl Virus",
            "Grey Mildew",
            "Sucking Pest / Jassid Reddening",
        ],
        "reference_sources": ["ICAR-CICR Nagpur", "UAS Dharwad", "TNAU"],
        "supported_plant_parts": ["leaf", "stem", "square", "boll"],
        "condition_differentials": [
            {
                "condition": "Pest / Leaf Roller & Chewing Damage",
                "plant_parts": ["leaf"],
                "visible_symptoms": "Folded, rolled, or webbed green leaf margins, skeletonized patches, ragged holes, or visible caterpillars/larvae — NOT healthy even when lamina remains green.",
                "similar_conditions": ["Cotton Leaf Curl Virus", "Jassid / Thrips Deformation", "Wind Tear"],
                "single_image_sufficient": False,
                "additional_observations": "Unroll folded leaf margins gently to inspect for leaf-roller larvae/webbing and check undersides for jassids/whiteflies.",
                "cultural_care": "Hand-collect rolled leaves containing larvae early, spray Neem Oil 1500 ppm, monitor ETL thresholds.",
            },
            {
                "condition": "Sucking Pest / Leaf Curl Complex",
                "plant_parts": ["leaf", "shoot"],
                "visible_symptoms": "Upward or downward cupping, puckering, thickened veins, yellow-reddish marginal bronzing (jassid hopperburn) without brown fungal circles.",
                "similar_conditions": ["Cotton Leaf Curl Virus", "Herbicide Drift", "Potassium Deficiency"],
                "single_image_sufficient": False,
                "additional_observations": "Check leaf undersides for small green jassid nymphs, aphids, or whiteflies.",
                "cultural_care": "Install yellow sticky traps (15/acre), conserve ladybird predators, apply Neem Oil 1500 ppm.",
            },
            {
                "condition": "Bacterial Blight (Angular Leaf Spot)",
                "plant_parts": ["leaf", "stem", "boll"],
                "visible_symptoms": "Dark brown-black angular water-soaked spots sharply bounded by small leaf veins.",
                "similar_conditions": ["Alternaria Leaf Spot", "Grey Mildew"],
                "single_image_sufficient": False,
                "additional_observations": "Check stem petioles (black arm) and bolls for dark sunken lesions.",
                "cultural_care": "Use acid-delinted healthy seed next season, remove crop debris, consult RSK for approved foliar control.",
            },
        ],
        "field_inspection_step": (
            "Inspect leaf undersides, fruiting squares, and neighboring cotton rows for angular water-soaked spots, whiteflies, or jassid cupping."
        ),
        "aliases": [
            "cotton", "gossypium", "gossypium hirsutum", "kapas", "कपास", "ಹತ್ತಿ",
            "పత్తి", "பருத்தி", "പരുത്തി", "कापूस", "કપાસ", "ਕਪਾਹ", "তুলা",
            "କପା", "কপাহ", "کپاس"
        ],
        "agro_guidance": {
            "disease": "Bacterial Blight (Angular Leaf Spot), Alternaria Spot & Leaf Curl",
            "pathogen": "Xanthomonas citri pv. malvacearum / Begomovirus",
            "pests": "Pink Bollworm, Whiteflies, Jassids, Thrips",
            "organic_spray": "Neem Oil 1500 ppm @ 5 ml/L + yellow sticky traps (15/acre) + Dashaparni Ark 5%",
            "chemical_spray": "Consult RSK/KVK; bacterial blight requires bactericide guidance while whitefly/jassids need ETL-based sucking pest management.",
            "fertilizer": "Basal DAP + Potash; 1% Magnesium Sulphate + 2% Urea foliar spray at boll development if leaf reddening appears.",
            "water_tip": "Avoid heavy flood irrigation and waterlogging in black cotton soils during square formation.",
        },
    },
    "Chilli": {
        "id": "chilli",
        "canonical_name": "Chilli",
        "display_name": "Chilli",
        "scientific_name": "Capsicum annuum",
        "family": "Solanaceae",
        "icon": "🌶️",
        "is_dashboard_crop": True,
        "support_tier": "dedicated_reference",
        "morphology_summary": (
            "Simple undivided ovate-lanceolate glossy green leaves with smooth entire margins and acuminate tips "
            "(not compound like tomato/potato)."
        ),
        "common_conditions": [
            "Healthy Foliage",
            "Chilli Leaf Curl (Murda Complex)",
            "Cercospora Leaf Spot (Frogeye)",
            "Anthracnose / Die-back",
            "Powdery Mildew",
            "Bacterial Leaf Spot",
        ],
        "reference_sources": ["PlantVillage Pepper Bell", "ICAR-IIHR", "ANGRAU Guntur"],
        "supported_plant_parts": ["leaf", "shoot", "fruit"],
        "condition_differentials": [
            {
                "condition": "Sucking Pest / Leaf Curl Deformation (Aphids, Thrips, Mites, Murda)",
                "plant_parts": ["leaf", "shoot"],
                "visible_symptoms": "Green leaf showing pronounced curling, puckering, crinkling, blistering, asymmetrical distortion, upward boat-cupping (thrips), or downward cupping (mites/aphids) even when brown fungal spots are absent.",
                "similar_conditions": ["Chilli Leaf Curl Virus", "Aphid Feeding Deformation", "Broad Mite Injury", "Thrips Injury"],
                "single_image_sufficient": False,
                "additional_observations": "Inspect leaf undersides and tender apical buds with a hand lens for aphids, mites, honeydew, or thrips.",
                "cultural_care": "Apply Neem Oil 1500 ppm + sour buttermilk spray on undersides; set blue/yellow sticky traps; prune curled tips if severe.",
            },
            {
                "condition": "Cercospora Frogeye Leaf Spot",
                "plant_parts": ["leaf"],
                "visible_symptoms": "Circular spots with light grey centers and dark brown borders ('frogeye' appearance) that may drop out.",
                "similar_conditions": ["Bacterial Leaf Spot", "Anthracnose"],
                "single_image_sufficient": False,
                "additional_observations": "Check water-soaked raised underside lesions (Bacterial Spot) vs dry grey frogeye centers (Cercospora).",
                "cultural_care": "Improve furrow aeration, avoid overhead watering, remove heavily spotted older leaves.",
            },
        ],
        "field_inspection_step": (
            "Inspect growing shoot tips and leaf undersides with a lens to check for upward boat-cupping (thrips) vs downward curling (mites) and virus spread."
        ),
        "aliases": [
            "chilli", "chili", "pepper", "pepper bell", "capsicum", "capsicum annuum",
            "mirch", "मिर्च", "ಮೆಣಸಿನಕಾಯಿ", "మిరప", "మిర్చి", "மிளகாய்",
            "മുളക്", "मिरची", "મરચાં", "ਮਿਰਚ", "লঙ্কা", "ମরিচ", "ଲଙ୍କା", "জলকীয়া", "مرچ"
        ],
        "agro_guidance": {
            "disease": "Chilli Leaf Curl (Murda), Cercospora Frogeye Spot & Anthracnose",
            "pathogen": "Chilli Leaf Curl Virus (thrips/mite/whitefly complex) / Colletotrichum capsici",
            "pests": "Chilli Thrips, Yellow Mites, Fruit borer, Aphids",
            "organic_spray": "Sour buttermilk spray (50 ml/L) + Neem Oil 1500 ppm @ 5 ml/L + blue & yellow sticky traps",
            "chemical_spray": "Consult RSK/KVK before spraying; verify whether downward curl (mites) or upward curl (thrips) dominates.",
            "fertilizer": "Balanced NPK + Calcium-Boron and Micronutrient foliar spray at flowering & fruiting.",
            "water_tip": "Prefer drip or alternate furrow irrigation; high humidity triggers anthracnose fruit rot.",
        },
    },
    "Wheat": {
        "id": "wheat",
        "canonical_name": "Wheat",
        "display_name": "Wheat",
        "scientific_name": "Triticum aestivum",
        "family": "Poaceae",
        "icon": "🌾",
        "is_dashboard_crop": True,
        "support_tier": "dedicated_reference",
        "morphology_summary": (
            "Narrow linear temperate cereal grass blades with parallel veins, clasping hairy auricles at collar, "
            "less coarse and narrower than maize."
        ),
        "common_conditions": [
            "Healthy Foliage",
            "Yellow / Stripe Rust",
            "Brown / Leaf Rust",
            "Leaf Blight (Spot Blotch)",
            "Powdery Mildew",
        ],
        "reference_sources": ["ICAR-IIWBR Karnal", "PAU Ludhiana", "CIMMYT Rust Mapper"],
        "supported_plant_parts": ["leaf", "sheath", "spike"],
        "condition_differentials": [
            {
                "condition": "Brown / Leaf Rust (Puccinia triticina)",
                "plant_parts": ["leaf"],
                "visible_symptoms": "Small round-to-oval orange-brown or reddish-brown powdery pustules (uredinia) scattered randomly/irregularly across upper leaf surface, NOT aligned in long linear stripes.",
                "similar_conditions": ["Yellow / Stripe Rust", "Stem Rust", "Spot Blotch"],
                "single_image_sufficient": False,
                "additional_observations": "Confirm whether pustules are scattered randomly (Leaf Rust) vs strictly lined up in yellow parallel stripes (Stripe Rust) or dark torn stem pustules (Stem Rust).",
                "cultural_care": "Alert KVK immediately if pustules rub orange powder on fingers; grow rust-resistant wheat varieties next cycle.",
            },
            {
                "condition": "Yellow / Stripe Rust (Puccinia striiformis)",
                "plant_parts": ["leaf", "glume"],
                "visible_symptoms": "Tiny bright yellow-orange pustules arranged tightly in long narrow continuous parallel stripes along leaf veins.",
                "similar_conditions": ["Brown / Leaf Rust", "Nutrient Chlorosis Stripes"],
                "single_image_sufficient": False,
                "additional_observations": "Inspect upper flag leaves in cool humid pockets for powdery yellow linear rows.",
                "cultural_care": "Consult KVK immediately on confirmation; avoid unnecessary late-season nitrogen excess.",
            },
        ],
        "field_inspection_step": (
            "Walk transect lines across the plot checking upper flag leaves for linear orange/yellow rust pustules that smear powdery spores onto fingers."
        ),
        "aliases": [
            "wheat", "triticum", "triticum aestivum", "gehun", "गेहूं", "ಗೋಧಿ",
            "గోధుమ", "గోధుమలు", "கோதுமை", "ഗോതമ്പ്", "गहू", "ઘઉં", "ਕਣਕ",
            "গম", "ଗହମ", "ঘেঁহু", "گندم"
        ],
        "agro_guidance": {
            "disease": "Yellow / Stripe Rust, Brown Rust & Spot Blotch",
            "pathogen": "Puccinia striiformis / Puccinia triticina / Bipolaris sorokiniana",
            "pests": "Aphids, Termites, Pink Stem Borer",
            "organic_spray": "Trichoderma viride @ 10 g/L early preventive wash + neem-based aphid deterrence",
            "chemical_spray": "Consult KVK immediately on rust confirmation; rust spreads quickly by wind across neighboring fields.",
            "fertilizer": "Balanced basal DAP + split Urea at Crown Root Initiation (CRI, 21 DAS) and tillering.",
            "water_tip": "Timely CRI irrigation (21 DAS) and milky-grain irrigation; avoid lodging during windy evenings.",
        },
    },
    "Sugarcane": {
        "id": "sugarcane",
        "canonical_name": "Sugarcane",
        "display_name": "Sugarcane",
        "scientific_name": "Saccharum officinarum",
        "family": "Poaceae",
        "icon": "🎋",
        "is_dashboard_crop": True,
        "support_tier": "dedicated_reference",
        "morphology_summary": (
            "Very long, broad, stiff monocot blades with prominent pale midrib, razor-sharp serrated siliceous margins, "
            "and fibrous clasping leaf sheaths."
        ),
        "common_conditions": [
            "Healthy Foliage",
            "Red Rot",
            "Brown Spot / Ring Spot",
            "Grass Shoot / Yellow Leaf Disease",
            "Smut / Mosaic",
        ],
        "reference_sources": ["ICAR-SBI Coimbatore", "IISR Lucknow", "UAS Mandya"],
        "supported_plant_parts": ["leaf", "stalk", "stem"],
        "condition_differentials": [
            {
                "condition": "Stalk Borer / Internal Stalk Rot Differential",
                "plant_parts": ["stalk", "stem"],
                "visible_symptoms": "In split cane stalks: visible borer larva/tunnels with red-stained margins, or reddish internal pith discoloration with characteristic white transverse bands (Red Rot) — cannot assess foliar rust from a stalk-only photo.",
                "similar_conditions": ["Red Rot (Colletotrichum falcatum)", "Sugarcane Stalk Borer", "Wilt / Pine-Apple Disease"],
                "single_image_sufficient": False,
                "additional_observations": "Check split internodes for sour alcoholic odor + white cross-bands (Red Rot) vs larval galleries/frass (Borer).",
                "cultural_care": "Rogue infected clumps completely, never reuse infected canes as seed setts, treat healthy setts with Trichoderma.",
            },
            {
                "condition": "Sugarcane Rust / Ring Spot",
                "plant_parts": ["leaf"],
                "visible_symptoms": "Elongated orange-brown to dark reddish pustules or oval brown ring spots along green leaf lamina (requires visible leaf blade, not bare stalk).",
                "similar_conditions": ["Brown Spot", "Yellow Leaf Disease"],
                "single_image_sufficient": False,
                "additional_observations": "Photograph open middle leaf blades clearly on both upper and lower surfaces.",
                "cultural_care": "Maintain good furrow drainage, trash-mulch inter-rows, avoid waterlogging.",
            },
        ],
        "field_inspection_step": (
            "Inspect basal internodes (split suspected canes gently if wilted), midribs for red lesions, and leaf whorls for rust/mosaic streaks."
        ),
        "aliases": [
            "sugarcane", "sugar cane", "saccharum", "saccharum officinarum", "ganna", "गन्ना",
            "ಕಬ್ಬು", "చెరకు", "చెరుకు", "கரும்பு", "കരിമ്പ്", "ऊस", "શેરડી",
            "ਕਮਾਦ", "আখ", "ଆଖୁ", "কুঁহিয়াৰ", "گنا"
        ],
        "agro_guidance": {
            "disease": "Red Rot, Ring Spot, Smut & Yellow Leaf Virus",
            "pathogen": "Colletotrichum falcatum / Leptosphaeria sacchari",
            "pests": "Early Shoot Borer, Top Borer, White Grub, Woolly Aphid",
            "organic_spray": "Sett treatment with Trichoderma harzianum @ 10 g/L before planting + trash mulching",
            "chemical_spray": "Consult RSK/KVK; red rot cannot be cured by foliar sprays and requires rogueing + healthy seed setts.",
            "fertilizer": "Basal FYM + DAP/MOP followed by earthing up and nitrogen splits during tillering phase.",
            "water_tip": "Use furrow/drip irrigation with trash mulching to retain moisture and discourage shoot borers.",
        },
    },
    # ── Extended AgriScan Planner Crops ───────────────────────────────────────
    "Chickpea": {
        "id": "chickpea",
        "canonical_name": "Chickpea",
        "display_name": "Chickpea (Bengal Gram)",
        "scientific_name": "Cicer arietinum",
        "family": "Fabaceae",
        "icon": "🫘",
        "is_dashboard_crop": False,
        "support_tier": "extended_reference",
        "morphology_summary": (
            "Delicate compound feathery leaves with 11–17 small paired serrated oval leaflets arranged along a slender rachis."
        ),
        "common_conditions": ["Healthy Foliage", "Ascochyta Blight", "Fusarium Wilt", "Botrytis Grey Mould"],
        "reference_sources": ["ICAR-IIPR Kanpur"],
        "field_inspection_step": "Check lower stem collars for browning/wilt and pod surfaces for circular Ascochyta lesions.",
        "aliases": ["chickpea", "bengal gram", "chana", "chickpea (bengal gram / chana)", "चना", "ಕಡಲೆ", "శనగలు", "கொண்டைக்கடலை"],
        "agro_guidance": {
            "disease": "Fusarium Wilt, Collar Rot & Ascochyta Blight",
            "pathogen": "Fusarium oxysporum f. sp. ciceris / Ascochyta rabiei",
            "pests": "Pod borer (Helicoverpa armigera), Cutworm",
            "organic_spray": "Trichoderma viride seed treatment + HaNPV / Neem Oil 1500 ppm @ 5 ml/L for pod borer",
            "chemical_spray": "Consult RSK/KVK; avoid waterlogging and remove isolated wilted clumps early.",
            "fertilizer": "Rhizobium + PSB seed inoculation with modest basal Phosphorus.",
            "water_tip": "Avoid irrigation at flowering peak or stagnant moisture; sensitive to excess water.",
        },
    },
    "Finger Millet": {
        "id": "finger_millet",
        "canonical_name": "Finger Millet",
        "display_name": "Finger Millet (Ragi)",
        "scientific_name": "Eleusine coracana",
        "family": "Poaceae",
        "icon": "🌾",
        "is_dashboard_crop": False,
        "support_tier": "extended_reference",
        "morphology_summary": "Linear narrow grass leaves arranged in compressed tufted tillers with prominent mid-vein fold.",
        "common_conditions": ["Healthy Foliage", "Finger Millet Blast", "Leaf Blight"],
        "reference_sources": ["ICAR-IIMR", "UAS Bangalore"],
        "field_inspection_step": "Check leaf blades and neck/finger panicles for diamond-shaped grey-centered blast spots.",
        "aliases": ["finger millet", "ragi", "finger millet (ragi)", "eleusine coracana", "रागी", "ರಾಗಿ", "రాగులు", "கேழ்வரகு"],
        "agro_guidance": {
            "disease": "Ragi Leaf & Neck Blast",
            "pathogen": "Pyricularia grisea",
            "pests": "Pink stem borer, Earhead caterpillars, Aphids",
            "organic_spray": "Pseudomonas fluorescens @ 10 g/L seed/foliar spray + timely inter-cultivation",
            "chemical_spray": "Consult RSK/KVK before spraying blast fungicides around panicle emergence.",
            "fertilizer": "Moderate NPK 20:20:0 + compost/FYM during land preparation.",
            "water_tip": "Drought-hardy rainfed millet; needs protective irrigation only during prolonged dry flowering spells.",
        },
    },
    "Groundnut": {
        "id": "groundnut",
        "canonical_name": "Groundnut",
        "display_name": "Groundnut (Peanut)",
        "scientific_name": "Arachis hypogaea",
        "family": "Fabaceae",
        "icon": "🥜",
        "is_dashboard_crop": False,
        "support_tier": "extended_reference",
        "morphology_summary": "Tetrafoliate (4-leaflet) even-pinnate compound oval leaves without terminal leaflet.",
        "common_conditions": ["Healthy Foliage", "Tikka Leaf Spot (Early/Late)", "Groundnut Rust", "Bud Necrosis"],
        "reference_sources": ["ICAR-DGR Junagadh", "TNAU"],
        "field_inspection_step": "Check underside of older lower leaflets for dark brown Tikka spots with yellow halos or orange rust pustules.",
        "aliases": ["groundnut", "peanut", "groundnut (peanut)", "arachis hypogaea", "मूंगफली", "ಕಡಲೆಕಾಯಿ", "వేరుశనగ", "வேர்க்கடலை"],
        "agro_guidance": {
            "disease": "Tikka Leaf Spot (Cercospora) & Groundnut Rust",
            "pathogen": "Cercospora arachidicola / Puccinia arachidis",
            "pests": "Leaf miner, Red hairy caterpillar, Thrips, White grub",
            "organic_spray": "Neem Oil 1500 ppm @ 5 ml/L + Trichoderma / Pseudomonas foliar protection",
            "chemical_spray": "Consult RSK/KVK for Tikka spot / rust management; avoid dense self-shaded sowing.",
            "fertilizer": "Apply Gypsum @ 200 kg/acre at pegging stage (35–40 DAS) for good pod filling.",
            "water_tip": "Critical irrigation at flowering and peg penetration; ensure loose sandy-loam drainage.",
        },
    },
    "Mustard": {
        "id": "mustard",
        "canonical_name": "Mustard",
        "display_name": "Mustard (Sarson)",
        "scientific_name": "Brassica juncea",
        "family": "Brassicaceae",
        "icon": "🌼",
        "is_dashboard_crop": False,
        "support_tier": "extended_reference",
        "morphology_summary": "Lyrate pinnatifid lower rosette leaves with coarse toothed margins and distinct terminal lobe.",
        "common_conditions": ["Healthy Foliage", "Alternaria Blight", "White Rust", "Downy Mildew"],
        "reference_sources": ["ICAR-DRMR Bharatpur"],
        "field_inspection_step": "Check undersides of leaves for creamy-white blister pustules (White Rust) and concentric dark rings (Alternaria).",
        "aliases": ["mustard", "sarson", "rape-mustard", "mustard (sarson)", "brassica juncea", "सरसों", "ಸಾಸಿವೆ", "ఆవాలు", "கடுகு"],
        "agro_guidance": {
            "disease": "Alternaria Leaf Blight & White Rust",
            "pathogen": "Alternaria brassicae / Albugo candida",
            "pests": "Mustard Aphid (Lipaphis erysimi), Painted bug, Sawfly",
            "organic_spray": "Neem Oil 3 ml/L + yellow sticky traps early when aphids appear on upper racemes",
            "chemical_spray": "Consult KVK before chemical application; avoid spraying when honeybees actively forage flowers.",
            "fertilizer": "Sulphur supplementation (20 kg S/ha) boosts oilseed yield alongside basal NPK.",
            "water_tip": "One pre-flowering irrigation and pod-filling irrigation; avoid stagnant water.",
        },
    },
    "Soybean": {
        "id": "soybean",
        "canonical_name": "Soybean",
        "display_name": "Soybean",
        "scientific_name": "Glycine max",
        "family": "Fabaceae",
        "icon": "🌱",
        "is_dashboard_crop": False,
        "support_tier": "extended_reference",
        "morphology_summary": "Trifoliolate (3 broad ovate leaflets) compound leaves with subtle downy hairs on underside.",
        "common_conditions": ["Healthy Foliage", "Soybean Rust", "Frogeye Leaf Spot", "Yellow Mosaic Virus"],
        "reference_sources": ["ICAR-IISR Indore"],
        "field_inspection_step": "Inspect lower trifoliolate leaves for angular brown rust flecks and check young leaves for golden mosaic mottling.",
        "aliases": ["soybean", "soya", "glycine max", "सोयाबीन", "ಸೋಯಾಬೀನ್", "సోయాబీన్", "சோயாபீன்"],
        "agro_guidance": {
            "disease": "Soybean Rust, Frogeye Leaf Spot & Yellow Mosaic",
            "pathogen": "Phakopsora pachyrhizi / Mungbean Yellow Mosaic Virus",
            "pests": "Girdle beetle, Semilooper, Whiteflies",
            "organic_spray": "Bt spray / Beauveria bassiana / Neem Oil 1500 ppm @ 5 ml/L + bird perches",
            "chemical_spray": "Consult RSK/KVK; yellow mosaic is viral (whitefly vector) and not cured by fungicides.",
            "fertilizer": "Bradyrhizobium seed treatment + basal DAP/Sulphur.",
            "water_tip": "Critical moisture at flowering and pod filling; provide ridge-furrow drainage in monsoon.",
        },
    },
    "Pearl Millet": {
        "id": "pearl_millet",
        "canonical_name": "Pearl Millet",
        "display_name": "Pearl Millet (Bajra)",
        "scientific_name": "Pennisetum glaucum",
        "family": "Poaceae",
        "icon": "🌾",
        "is_dashboard_crop": False,
        "support_tier": "extended_reference",
        "morphology_summary": "Long lanceolate-linear pale-green millet blades with wavy edges and prominent pale midrib.",
        "common_conditions": ["Healthy Foliage", "Downy Mildew (Green Ear)", "Rust", "Blast"],
        "reference_sources": ["ICAR-AICRP Pearl Millet"],
        "field_inspection_step": "Look for chlorotic yellowing streaks starting from leaf base and whitish downy growth on undersides.",
        "aliases": ["pearl millet", "bajra", "pearl millet (bajra)", "pennisetum glaucum", "बाजरा", "ಸಜ್ಜೆ", "సజ్జలు", "கம்பு"],
        "agro_guidance": {
            "disease": "Downy Mildew (Green Ear) & Leaf Blast",
            "pathogen": "Sclerospora graminicola",
            "pests": "Shoot fly, White grub, Earhead midge",
            "organic_spray": "Rogue infected downy-mildew plants promptly and apply Trichoderma/Neem protection",
            "chemical_spray": "Consult RSK/KVK for downy mildew resistant hybrid selection next season.",
            "fertilizer": "Split Nitrogen application under sufficient soil moisture.",
            "water_tip": "Highly drought tolerant; ensure drainage if heavy storms flood low plots.",
        },
    },
    "Pigeonpea": {
        "id": "pigeonpea",
        "canonical_name": "Pigeonpea",
        "display_name": "Pigeonpea (Arhar / Tur)",
        "scientific_name": "Cajanus cajan",
        "family": "Fabaceae",
        "icon": "🫛",
        "is_dashboard_crop": False,
        "support_tier": "extended_reference",
        "morphology_summary": "Pinnately trifoliolate oblong-lanceolate leaflets, green above and silvery-pubescent underneath.",
        "common_conditions": ["Healthy Foliage", "Sterility Mosaic", "Fusarium Wilt", "Phytophthora Blight"],
        "reference_sources": ["ICAR-IIPR", "UAS Raichur"],
        "field_inspection_step": "Check bushy light-green mosaic clusters (mite-transmitted Sterility Mosaic) and brown vascular staining near stem base.",
        "aliases": ["pigeonpea", "arhar", "tur", "red gram", "pigeonpea (red gram / arhar / tur)", "अरहर", "तूर", "ತೊಗರಿ", "కందులు", "துவரம்"],
        "agro_guidance": {
            "disease": "Sterility Mosaic Disease & Fusarium Wilt",
            "pathogen": "Pigeonpea Sterility Mosaic Virus / Fusarium udum",
            "pests": "Pod borer (Helicoverpa), Pod fly, Spotted pod borer",
            "organic_spray": "5% NSKE / Neem Oil @ 5 ml/L + pheromone traps (5/acre) at bud initiation",
            "chemical_spray": "Consult RSK/KVK; infected sterility-mosaic plants early should be rogued.",
            "fertilizer": "Basal DAP 40 kg/acre + Sulphur 10 kg/acre with Rhizobium culture.",
            "water_tip": "Deep-rooted; avoid ponding around main stem which triggers Phytophthora blight.",
        },
    },
    "Onion": {
        "id": "onion",
        "canonical_name": "Onion",
        "display_name": "Onion",
        "scientific_name": "Allium cepa",
        "family": "Amaryllidaceae",
        "icon": "🧅",
        "is_dashboard_crop": False,
        "support_tier": "extended_reference",
        "morphology_summary": "Hollow cylindrical bluish-green tubular leaves lacking flat lamina.",
        "common_conditions": ["Healthy Foliage", "Purple Blotch", "Stemphylium Blight", "Thrips Tip-Burn"],
        "reference_sources": ["ICAR-DOGR Pune"],
        "field_inspection_step": "Check tubular leaves for sunken purplish-brown spots (Purple Blotch) and silvery rasp streaks in leaf axils (Thrips).",
        "aliases": ["onion", "allium cepa", "pyaz", "प्याज", "ಈರುಳ್ಳಿ", "ఉల్లిపాయ", "வெங்காயம்", "कांदा"],
        "agro_guidance": {
            "disease": "Purple Blotch & Stemphylium Blight",
            "pathogen": "Alternaria porri / Stemphylium vesicarium",
            "pests": "Onion Thrips (Thrips tabaci)",
            "organic_spray": "Neem Oil 1500 ppm @ 3 ml/L + sticking agent + blue sticky traps",
            "chemical_spray": "Consult RSK/KVK before spraying; combine spreader-sticker carefully because onion leaves are waxy.",
            "fertilizer": "Balanced NPK + Sulphur (important for bulb pungency & quality); stop Nitrogen 3 weeks pre-harvest.",
            "water_tip": "Light frequent irrigation on raised beds; withhold water 10–15 days before neck-fall harvest.",
        },
    },
    "Watermelon": {
        "id": "watermelon",
        "canonical_name": "Watermelon",
        "display_name": "Watermelon",
        "scientific_name": "Citrullus lanatus",
        "family": "Cucurbitaceae",
        "icon": "🍉",
        "is_dashboard_crop": False,
        "support_tier": "extended_reference",
        "morphology_summary": "Deeply pinnately 3-to-5-lobed rough hairy cucurbit vine leaves with branched tendrils.",
        "common_conditions": ["Healthy Foliage", "Downy Mildew", "Powdery Mildew", "Anthracnose", "Mosaic Virus"],
        "reference_sources": ["ICAR-IIHR", "TNAU"],
        "field_inspection_step": "Check upper leaf surfaces for white powdery dust vs yellow angular patches with purplish grey spores beneath.",
        "aliases": ["watermelon", "citrullus lanatus", "tarbooj", "तरबूज", "ಕಲ್ಲಂಗಡಿ", "పుచ్చకాయ", "தர்பூசணி"],
        "agro_guidance": {
            "disease": "Downy Mildew, Powdery Mildew & Bud Necrosis",
            "pathogen": "Pseudoperonospora cubensis / Podosphaera xanthii",
            "pests": "Red pumpkin beetle, Fruit fly, Thrips, Aphids",
            "organic_spray": "Neem Oil 1500 ppm @ 3–4 ml/L (avoid spraying in scorching midday heat) + cue-lure fruit fly traps",
            "chemical_spray": "Consult RSK/KVK; protect bees during early morning flowering.",
            "fertilizer": "NPK + Boron & Potash splits during vine running and fruit set.",
            "water_tip": "Drip irrigation under plastic mulch prevents vine contact rot and improves fruit Brix sweetness.",
        },
    },
}

# Build fast lowercase alias index
_ALIAS_TO_CANONICAL: Dict[str, str] = {}
for _canon, _meta in CROP_REGISTRY.items():
    _ALIAS_TO_CANONICAL[_canon.lower()] = _canon
    _ALIAS_TO_CANONICAL[_meta["id"].lower()] = _canon
    _ALIAS_TO_CANONICAL[_meta["display_name"].lower()] = _canon
    _ALIAS_TO_CANONICAL[_meta["scientific_name"].lower()] = _canon
    for _alias in _meta.get("aliases", []):
        _ALIAS_TO_CANONICAL[_alias.lower().strip()] = _canon


def resolve_crop_name(raw_name: Optional[str]) -> Optional[str]:
    """
    Maps any English alias, scientific name, or regional vernacular name
    to the canonical registry crop name (e.g. 'Paddy (Rice)' -> 'Rice', 'Corn' -> 'Maize').
    Returns None if blank or not found in registry.
    """
    if not raw_name or not isinstance(raw_name, str):
        return None
    cleaned = raw_name.strip()
    cleaned_no_paren = cleaned.split("(")[0].strip()
    for candidate in (cleaned.lower(), cleaned_no_paren.lower()):
        if candidate in _ALIAS_TO_CANONICAL:
            return _ALIAS_TO_CANONICAL[candidate]
    for alias, canon in _ALIAS_TO_CANONICAL.items():
        if len(alias) >= 3 and alias in cleaned.lower():
            return canon
    return None


def get_crop_entry(crop_name: Optional[str]) -> Optional[Dict[str, Any]]:
    canon = resolve_crop_name(crop_name)
    return CROP_REGISTRY.get(canon) if canon else None


def is_dashboard_crop(crop_name: Optional[str]) -> bool:
    entry = get_crop_entry(crop_name)
    return bool(entry and entry.get("is_dashboard_crop"))


def get_support_tier(crop_name: Optional[str]) -> str:
    entry = get_crop_entry(crop_name)
    return entry["support_tier"] if entry else "general_visual"


def get_all_dashboard_crops() -> List[Dict[str, Any]]:
    return [CROP_REGISTRY[name] for name in CORE_DASHBOARD_CROPS]


def get_extended_planner_crops() -> List[Dict[str, Any]]:
    return [meta for name, meta in CROP_REGISTRY.items() if name not in CORE_DASHBOARD_CROPS]


def build_agro_data_map() -> Dict[str, Dict[str, Any]]:
    """Provides crop -> agro_guidance dict for Chat and VideoCall across all 17 registered crops."""
    return {canon: dict(meta["agro_guidance"]) for canon, meta in CROP_REGISTRY.items() if meta.get("agro_guidance")}


MORPHOLOGY_FAMILY_GROUPS: Dict[str, tuple] = {
    "cereal_narrow_grass": ("Rice", "Wheat", "Finger Millet", "Pearl Millet"),
    "broad_monocot_strap": ("Maize", "Sugarcane"),
    "solanaceae_compound": ("Tomato", "Potato"),
    "solanaceae_simple": ("Chilli",),
    "palmate_broadleaf": ("Cotton", "Watermelon"),
    "legume_compound": ("Chickpea", "Groundnut", "Soybean", "Pigeonpea"),
}


def get_crop_morphology_group(crop_name: Optional[str]) -> Optional[str]:
    canon = resolve_crop_name(crop_name)
    if not canon:
        return None
    for grp, members in MORPHOLOGY_FAMILY_GROUPS.items():
        if canon in members:
            return grp
    return None


def get_condition_reference_metadata(crop_name: Optional[str]) -> Dict[str, Any]:
    """Returns authoritative sources, supported plant parts, and condition differentials for a crop."""
    entry = get_crop_entry(crop_name)
    if not entry:
        return {
            "crop": crop_name or "Unknown Plant",
            "reference_sources": ["ICAR", "State Agricultural Universities (SAU)"],
            "supported_plant_parts": ["leaf", "stem", "stalk", "fruit"],
            "condition_differentials": [],
        }
    return {
        "crop": entry["canonical_name"],
        "reference_sources": list(entry.get("reference_sources") or []),
        "supported_plant_parts": list(entry.get("supported_plant_parts") or ["leaf"]),
        "condition_differentials": list(entry.get("condition_differentials") or []),
    }


def get_crop_differential_reference(crop_name: Optional[str], plant_part: str = "leaf") -> str:
    """
    Returns compact, authoritative crop- and plant-part-specific differential rules
    sourced from ICAR / IRRI / CIMMYT / SAU to anchor Stage-2 differential reasoning cleanly.
    """
    entry = get_crop_entry(crop_name)
    if not entry:
        return (
            "ICAR/SAU differentials: Compare fungal lesions (spots/rings/pustules/powdery mildew), "
            "bacterial water-soaked spots, viral/pest curling, nutrient chlorosis, or uncertain."
        )

    part_norm = (plant_part or "leaf").lower().strip()
    diffs = entry.get("condition_differentials") or []
    sources = ", ".join((entry.get("reference_sources") or ["ICAR"])[:2])
    lines = [f"{entry['canonical_name']} [{sources}] ({part_norm}):"]

    matched_diffs = [d for d in diffs if part_norm in [p.lower() for p in d.get("plant_parts", ["leaf"])]]
    selected = matched_diffs if matched_diffs else diffs
    for d in selected[:4]:
        sym_short = str(d.get("visible_symptoms", ""))[:115].rstrip(". ")
        sims = ", ".join((d.get("similar_conditions") or [])[:2])
        lines.append(f"- {d['condition']}: {sym_short} (vs {sims})")

    if not diffs:
        lines.append(f"- Conditions: {', '.join((entry.get('common_conditions') or [])[:4])}")
    return "\n".join(lines)


def get_curated_care_steps(
    crop_name: Optional[str],
    diagnosis_label: str = "",
    category: str = "unknown",
) -> List[Dict[str, Optional[str]]]:
    """
    Fast (<1ms) curated agronomic care lookup from crop registry without slow extra LLM calls.
    Returns practical immediate, monitoring, cultural, and confirmation steps.
    """
    entry = get_crop_entry(crop_name)
    label_low = (diagnosis_label or "").lower()
    if entry:
        for d in entry.get("condition_differentials") or []:
            cond_low = str(d.get("condition") or "").lower()
            cond_base = cond_low.split("(")[0].strip()
            if cond_base and (cond_base in label_low or any(w in label_low for w in cond_base.split() if len(w) > 4)):
                care_text = d.get("cultural_care") or ""
                obs_text = d.get("additional_observations") or ""
                return [
                    {"title": "Sanitation & Isolation", "action": care_text or "Remove severely symptomatic leaves carefully without shaking spores.", "category": "immediate", "action_type": "curative"},
                    {"title": "Field Verification", "action": obs_text or "Inspect leaf undersides and neighboring plants for progression.", "category": "monitoring", "action_type": "supportive"},
                    {"title": "Canopy & Moisture Care", "action": entry.get("field_inspection_step") or "Ensure airflow and avoid late-evening overhead watering.", "category": "cultural", "action_type": "preventative"},
                    {"title": "RSK / KVK Confirmation", "action": "Confirm with nearest RSK / KVK agronomist before chemical spraying.", "category": "professional", "action_type": "supportive"},
                ]
        agro = entry.get("agro_guidance") or {}
        if category == "pest" and agro.get("pests"):
            return [
                {"title": "Pest Scouting", "action": agro["pests"], "category": "immediate", "action_type": "curative"},
                {"title": "Neighboring Row Check", "action": entry.get("field_inspection_step") or "Check adjacent plants and new shoots.", "category": "monitoring", "action_type": "supportive"},
                {"title": "RSK / KVK Confirmation", "action": "Confirm threshold count with RSK / KVK before targeted sprays.", "category": "professional", "action_type": "supportive"},
            ]
        if agro.get("disease"):
            return [
                {"title": "Cultural & Field Care", "action": agro["disease"], "category": "cultural", "action_type": "preventative"},
                {"title": "Neighboring Row Check", "action": entry.get("field_inspection_step") or "Inspect nearby plants over 24-48 hours.", "category": "monitoring", "action_type": "supportive"},
                {"title": "RSK / KVK Confirmation", "action": "Verify symptom spread at nearest RSK / KVK before chemical application.", "category": "professional", "action_type": "supportive"},
            ]
    return []


def build_vision_crop_reference_guide(crop_hint: Optional[str] = None) -> str:
    """
    Concise crop identification & morphology guide injected into vision prompts
    so inference covers all AgriScan crops fairly without Tomato bias.
    """
    lines = [
        "Core AgriScan Crops (8 Dashboard Crops + Extended Crops):",
        "- Tomato: Odd-pinnate compound deeply toothed/serrated leaflets with fine glandular stem hairs.",
        "- Potato: Interrupted pinnate compound dull-green leaves with smooth-margined oval/cordate leaflets.",
        "- Maize: Broad arching linear monocot grass blades with prominent white midrib and parallel veins.",
        "- Rice: Narrow slender upright paddy blades with fine parallel veins and collar ligules.",
        "- Cotton: Broad palmately 3-to-5-lobed leaves with radiating palmate veins.",
        "- Chilli: Simple glossy undivided ovate-lanceolate entire-margined pointed leaves.",
        "- Wheat: Narrow linear cereal blades with parallel veins, finer than maize.",
        "- Sugarcane: Very long thick strap-like grass blades or segmented fibrous cane stalk/pith.",
        "- Also recognize if visible: Chickpea, Finger Millet (Ragi), Groundnut (4-leaflet), Mustard, Soybean (3-leaflet), Pearl Millet (Bajra), Pigeonpea, Onion (tubular), Watermelon (lobed vine), or another crop/plant.",
    ]
    if crop_hint:
        resolved = resolve_crop_name(crop_hint)
        if resolved and resolved in CROP_REGISTRY:
            meta = CROP_REGISTRY[resolved]
            lines.append(
                f"Optional UI dropdown context (DO NOT trust if visual traits differ): '{crop_hint}' ({resolved}, {meta['scientific_name']}) — {meta['morphology_summary']}"
            )
    return "\n".join(lines)
