"""
AgriScan Intelligent Soil-Based & Seasonal Crop Recommendation Service.
Provides evidence-based crop suitability recommendations based on:
1. Soil texture (Sandy, Loamy, Clayey, Silty, Sandy Loam, Clay Loam, or Unconfirmed).
2. Soil surface drainage & moisture conditions.
3. Indian agro-climatic zones and agricultural seasons (Kharif, Rabi, Zaid).
4. Sowing calendar for Indian states & districts (Karnataka, Maharashtra, Punjab, etc.).
5. Water availability / irrigation regimes (Rainfed, Limited Irrigation, Assured Irrigation).

Authoritative Data Sources:
- Indian Council of Agricultural Research (ICAR) Crop Calendars (2024-2025)
- University of Agricultural Sciences (UAS) Bangalore & Dharwad Package of Practices
- Tamil Nadu Agricultural University (TNAU) Agritech Portal
- Punjab Agricultural University (PAU) Crop Production Guides
- National Rainfed Area Authority (NRAA) Contingency Crop Plans
"""

from typing import List, Dict, Any, Optional
from datetime import datetime

# ── 13-LANGUAGE CROP LOCALIZATION DICTIONARY ──────────────────────────────────
CROP_NAMES_MULTILINGUAL = {
    "Chickpea (Bengal Gram / Chana)": {
        "en": "Chickpea (Bengal Gram)", "hi": "चना (बंगाल ग्राम)", "kn": "ಕಡಲೆ (ಬೆಂಗಾಲ್ ಗ್ರಾಂ)",
        "te": "శనగలు (బెంగాల్ గ్రామ్)", "ta": "கொண்டைக்கடலை (சுண்டல்)", "ml": "കടല (ബംഗാൾ ഗ്രാം)",
        "mr": "हरभरा (चना)", "gu": "ચણા (બંગાળ ગ્રામ)", "pa": "ਛੋਲੇ (ਚਨਾ)",
        "bn": "ছোলা (বেঙ্গল গ্রাম)", "or": "ବୁଟ (ବେଙ୍ଗଲ ଗ୍ରାମ)", "as": "বুট মাহ (বেঙ্গল গ্ৰাম)",
        "ur": "چنا (بنگال گرام)"
    },
    "Wheat": {
        "en": "Wheat", "hi": "गेहूं", "kn": "ಗೋಧಿ",
        "te": "గోధుమలు", "ta": "கோதுமை", "ml": "ഗോതമ്പ്",
        "mr": "गहू", "gu": "ઘઉં", "pa": "ਕਣਕ",
        "bn": "গম", "or": "ଗହମ", "as": "গম",
        "ur": "گندم"
    },
    "Finger Millet (Ragi)": {
        "en": "Finger Millet (Ragi)", "hi": "रागी (मंडुआ)", "kn": "ರಾಗಿ",
        "te": "రాగులు (తైదలు)", "ta": "கேழ்வரகு (ராகி)", "ml": "പഞ്ഞപ്പുല്ല് (റാഗി)",
        "mr": "नाचणी (रागी)", "gu": "રાગી (નાગલી)", "pa": "ਰਾਗੀ (ਕੋਧਰਾ)",
        "bn": "মারুয়া (রাগি)", "or": "ମାଣ୍ଡିଆ (ରାଗି)", "as": "মৰুৱা ধান (ৰাগী)",
        "ur": "راگی (منڈوا)"
    },
    "Groundnut (Peanut)": {
        "en": "Groundnut (Peanut)", "hi": "मूंगफली", "kn": "ಕಡಲೆಕಾಯಿ",
        "te": "వేరుశనగ", "ta": "வேர்க்கடலை (நிலக்கடலை)", "ml": "നിലക്കടല",
        "mr": "भुईमूग", "gu": "મગફળી", "pa": "ਮੂੰਗਫਲੀ",
        "bn": "চীনাবাদাম", "or": "ଚିନାବାଦାମ", "as": "বাদাম",
        "ur": "مونگ پھلی"
    },
    "Mustard (Sarson)": {
        "en": "Mustard (Rape-Mustard)", "hi": "सरसों / तोरिया", "kn": "ಸಾಸಿವೆ",
        "te": "ఆవాలు", "ta": "கடுகு", "ml": "കടുക്",
        "mr": "मोहरी", "gu": "રાઈ (સરસવ)", "pa": "ਸਰ੍ਹੋਂ / ਰਾਇਆ",
        "bn": "সরিষা", "or": "ସୋରିଷ", "as": "সৰিয়হ",
        "ur": "سرسوں / رائی"
    },
    "Maize (Corn)": {
        "en": "Maize (Corn)", "hi": "मक्का", "kn": "ಮೆಕ್ಕೆಜೋಳ",
        "te": "మొక్కజొన్న", "ta": "மக்காச்சோளம்", "ml": "മക്കച്ചോളം",
        "mr": "मका", "gu": "મકાઈ", "pa": "ਮੱਕੀ",
        "bn": "ভুট্টা", "or": "ମକା", "as": "মাকৈ",
        "ur": "مکئی"
    },
    "Cotton": {
        "en": "Cotton", "hi": "कपास", "kn": "ಹತ್ತಿ",
        "te": "పత్తి", "ta": "பருத்தி", "ml": "പരുത്തി",
        "mr": "कापूस", "gu": "કપાસ", "pa": "ਕਪਾਹ / ਨਰਮਾ",
        "bn": "তুলা", "or": "କପା", "as": "কপাহ",
        "ur": "کپاس"
    },
    "Paddy (Rice)": {
        "en": "Paddy (Rice)", "hi": "धान (चावल)", "kn": "ಭತ್ತ (ಅಕ್ಕಿ)",
        "te": "వరి (ధాన్యం)", "ta": "நெல் (அரிசி)", "ml": "നെല്ല്",
        "mr": "भात (धान)", "gu": "ડાંગર (ચોખા)", "pa": "ਝੋਨਾ / ਜੀਰੀ",
        "bn": "ধান", "or": "ଧାନ", "as": "ধান",
        "ur": "دھان (چاول)"
    },
    "Soybean": {
        "en": "Soybean", "hi": "सोयाबीन", "kn": "ಸೋಯಾಬೀನ್",
        "te": "సోయాబీన్", "ta": "சோயாபீன்", "ml": "സോയാബീൻ",
        "mr": "सोयाबीन", "gu": "સોયાબીન", "pa": "ਸੋਇਆਬੀਨ",
        "bn": "সয়াবিন", "or": "ସୋୟାବିନ୍", "as": "ছয়াবিন",
        "ur": "سویا بین"
    },
    "Pearl Millet (Bajra)": {
        "en": "Pearl Millet (Bajra)", "hi": "बाजरा", "kn": "ಸಜ್ಜೆ",
        "te": "సజ్జలు", "ta": "கம்பு", "ml": "കമ്പം",
        "mr": "बाजरी", "gu": "બાજરી", "pa": "ਬਾਜਰਾ",
        "bn": "বাজরা", "or": "ବାଜରା", "as": "বাজৰা",
        "ur": "باجرہ"
    },
    "Potato": {
        "en": "Potato", "hi": "आलू", "kn": "ಆಲೂಗಡ್ಡೆ",
        "te": "బంగాళాదుంప", "ta": "உருளைக்கிழங்கு", "ml": "ഉരുളക്കിഴങ്ങ്",
        "mr": "बटाटा", "gu": "બટાકા", "pa": "ਆਲੂ",
        "bn": "আলু", "or": "ଆଳୁ", "as": "আলু",
        "ur": "آلو"
    },
    "Tomato": {
        "en": "Tomato", "hi": "टमाटर", "kn": "ಟೊಮೇಟೊ",
        "te": "టమోటా", "ta": "தக்காளி", "ml": "തക്കാളി",
        "mr": "टोमॅटो", "gu": "ટામેટા", "pa": "ਟਮਾਟਰ",
        "bn": "টমেটো", "or": "ଟମାଟୋ", "as": "টমেটো",
        "ur": "ٹماٹر"
    },
    "Pigeonpea (Red Gram / Arhar / Tur)": {
        "en": "Pigeonpea (Arhar / Tur)", "hi": "अरहर (तूर / लाल चना)", "kn": "ತೊಗರಿ ಬೇಳೆ",
        "te": "కందులు (తొగరి)", "ta": "துவரம்பருப்பு", "ml": "തുവരപ്പരിപ്പ്",
        "mr": "तूर (अरहर)", "gu": "તુવેર", "pa": "ਅਰਹਰ (ਤੂਰ)",
        "bn": "অড়হর ডাল", "or": "ହରଡ଼ ଡାଲି", "as": "অৰহৰ মাহ",
        "ur": "ارہر (تور دال)"
    },
    "Onion": {
        "en": "Onion", "hi": "प्याज", "kn": "ಈರುಳ್ಳಿ",
        "te": "ఉల్లిపాయ", "ta": "வெங்காயம்", "ml": "സവാള (ഉള്ളി)",
        "mr": "कांदा", "gu": "ડુંગળી", "pa": "ਪਿਆਜ਼",
        "bn": "পেঁয়াজ", "or": "ପିଆଜ", "as": "পিয়াঁজ",
        "ur": "پیاز"
    },
    "Watermelon": {
        "en": "Watermelon", "hi": "तरबूज", "kn": "ಕಲ್ಲಂಗಡಿ",
        "te": "పుచ్చకాయ", "ta": "தர்பூசணி", "ml": "തണ്ണീർമത്തൻ",
        "mr": "कलिंगड", "gu": "તરબૂચ", "pa": "ਤਰਬੂਜ਼",
        "bn": "তরমুজ", "or": "ତରଭୁଜ", "as": "তৰমুজ",
        "ur": "تربوز"
    }
}

# ── AGRONOMIC CROP DATABASE ───────────────────────────────────────────────────
CROP_DATABASE = [
    {
        "id": "chickpea",
        "name": "Chickpea (Bengal Gram / Chana)",
        "scientific_name": "Cicer arietinum",
        "category": "pulse",
        "supported_textures": ["loamy", "clayey", "sandy_loam", "clay_loam", "black_soil", "alluvial"],
        "supported_seasons": ["rabi"],
        "sowing_months": [10, 11, 12],
        "regional_sowing_windows": {
            "Karnataka": "October 10 – November 15 (Post-monsoon / Rabi)",
            "Maharashtra": "October 15 – November 20 (Rabi season)",
            "Madhya Pradesh": "October 20 – November 25",
            "Punjab": "October 15 – November 10",
            "Andhra Pradesh": "October 15 – November 15",
            "Telangana": "October 15 – November 15",
            "General": "October – November (Rabi window)"
        },
        "water_requirement": "low",
        "drainage_requirement": "well_drained",
        "growing_duration_days": "90–110 days",
        "why_suits_soil": "Deep taproot utilizes subsoil moisture in heavier clayey/loamy profiles. Fixes atmospheric nitrogen and thrives in loose tilth.",
        "why_suits_season": "Requires cool, dry climate during vegetative phase and warm sunny days during pod filling. Avoids excessive monsoon humidity.",
        "soil_prep_advice": "Deep summer tillage followed by 2 cross-harrowings to create a firm, clod-free seedbed that conserves residual moisture.",
        "limitations": "Highly sensitive to waterlogging and soil salinity; excess moisture induces collar rot and Fusarium wilt.",
        "source": "ICAR-Indian Institute of Pulses Research (IIPR) Package of Practices"
    },
    {
        "id": "wheat",
        "name": "Wheat",
        "scientific_name": "Triticum aestivum",
        "category": "cereal",
        "supported_textures": ["loamy", "clay_loam", "alluvial", "silty"],
        "supported_seasons": ["rabi"],
        "sowing_months": [10, 11, 12],
        "regional_sowing_windows": {
            "Punjab": "November 1 – November 25 (Timely sown)",
            "Haryana": "November 1 – November 25",
            "Uttar Pradesh": "November 10 – December 5",
            "Madhya Pradesh": "November 5 – November 30",
            "Karnataka": "October 25 – November 20 (Durum/Bread wheat)",
            "Maharashtra": "November 1 – November 20",
            "General": "November (Optimal Rabi window)"
        },
        "water_requirement": "moderate",
        "drainage_requirement": "well_drained",
        "growing_duration_days": "115–130 days",
        "why_suits_soil": "Loams and clay loams provide optimal root penetration and hold adequate moisture across crown root initiation (CRI) and tillering.",
        "why_suits_season": "Temperate cool winter temperatures (15-20°C) favor tillering and uniform grain filling.",
        "soil_prep_advice": "Prepare a fine, pulverized seedbed free of stubble. Incorporate 8-10 tonnes/ha well-decomposed FYM before final disc harrowing.",
        "limitations": "Susceptible to terminal heat stress if sown late (December/January); cannot tolerate poorly drained stagnant water.",
        "source": "ICAR-Indian Institute of Wheat & Barley Research (IIWBR)"
    },
    {
        "id": "finger_millet",
        "name": "Finger Millet (Ragi)",
        "scientific_name": "Eleusine coracana",
        "category": "millet",
        "supported_textures": ["sandy_loam", "loamy", "red_soil", "laterite", "shallow_soil"],
        "supported_seasons": ["kharif", "zaid"],
        "sowing_months": [6, 7, 8, 1, 2],
        "regional_sowing_windows": {
            "Karnataka": "July 15 – August 15 (Main Kharif) / Jan–Feb (Summer irrigated)",
            "Tamil Nadu": "June–July (Kharif) / Dec–Jan (Navarai)",
            "Andhra Pradesh": "July – August",
            "Odisha": "June – July",
            "Maharashtra": "July 1 – July 25",
            "General": "July – August (Kharif monsoon)"
        },
        "water_requirement": "low",
        "drainage_requirement": "well_drained",
        "growing_duration_days": "105–120 days",
        "why_suits_soil": "Superb tolerance to acidic, gravelly red sandy loams and low fertility. Extensive fibrous root system prevents erosion.",
        "why_suits_season": "Hardy C4 crop adapted to monsoon rains with outstanding drought recovery capability between dry spells.",
        "soil_prep_advice": "Plough 2-3 times after pre-monsoon showers. In red soils, form conservation furrows every 3.3 meters to harvest rainwater.",
        "limitations": "Requires adequate sunshine during flowering; very heavy waterlogged clays reduce tillering.",
        "source": "ICAR-All India Coordinated Research Project on Small Millets & UAS Bangalore"
    },
    {
        "id": "groundnut",
        "name": "Groundnut (Peanut)",
        "scientific_name": "Arachis hypogaea",
        "category": "oilseed",
        "supported_textures": ["sandy_loam", "sandy", "loamy", "red_soil"],
        "supported_seasons": ["kharif", "rabi", "zaid"],
        "sowing_months": [6, 7, 11, 12, 1],
        "regional_sowing_windows": {
            "Gujarat": "June 15 – July 15 (Kharif)",
            "Andhra Pradesh": "June 15 – July 20 (Kharif) / Nov–Dec (Rabi)",
            "Karnataka": "June 10 – July 15 (Kharif) / Nov–Dec (Rabi)",
            "Tamil Nadu": "June–July (Kharif) / Dec–Jan (Rabi)",
            "Rajasthan": "June 20 – July 15",
            "General": "June – July (Kharif) or November (Rabi/Winter)"
        },
        "water_requirement": "moderate",
        "drainage_requirement": "well_drained",
        "growing_duration_days": "105–125 days",
        "why_suits_soil": "Friable, light sandy loam allows unhindered peg entry and smooth pod expansion. Enables easy harvesting without pod loss.",
        "why_suits_season": "Warm sunny days (25-30°C) enhance flowering and gynophore development.",
        "soil_prep_advice": "Plough to 15-20 cm depth. Avoid deep ploughing which forces pods to set too deep. Apply gypsum at pegging stage for calcium.",
        "limitations": "Heavy clays bake hard upon drying, trapping pods and preventing lifting; standing water causes Aspergillus pod rot.",
        "source": "ICAR-Directorate of Groundnut Research (DGR)"
    },
    {
        "id": "mustard",
        "name": "Mustard (Sarson)",
        "scientific_name": "Brassica juncea",
        "category": "oilseed",
        "supported_textures": ["sandy_loam", "loamy", "alluvial", "clay_loam"],
        "supported_seasons": ["rabi"],
        "sowing_months": [9, 10, 11],
        "regional_sowing_windows": {
            "Rajasthan": "September 25 – October 25 (Optimal)",
            "Haryana": "October 1 – October 25",
            "Punjab": "October 1 – October 20",
            "Uttar Pradesh": "October 5 – October 30",
            "Madhya Pradesh": "October 10 – November 10",
            "General": "October (Peak Rabi sowing)"
        },
        "water_requirement": "low",
        "drainage_requirement": "well_drained",
        "growing_duration_days": "105–125 days",
        "why_suits_soil": "Thrives across light sandy loams to alluvial soils with moderate moisture-holding capacity and good drainage.",
        "why_suits_season": "Requires moderate temperatures (18-25°C) for emergence and cool, clear weather for siliqua formation and oil synthesis.",
        "soil_prep_advice": "Conserve moisture from monsoon departure. Form fine seedbed with planking to minimize evaporation.",
        "limitations": "Cloudy, humid weather during flowering triggers aphid flare-ups and Alternaria blight; cannot tolerate salinity.",
        "source": "ICAR-Directorate of Rapeseed-Mustard Research (DRMR)"
    },
    {
        "id": "maize",
        "name": "Maize (Corn)",
        "scientific_name": "Zea mays",
        "category": "cereal",
        "supported_textures": ["loamy", "sandy_loam", "alluvial", "clay_loam"],
        "supported_seasons": ["kharif", "rabi", "zaid"],
        "sowing_months": [6, 7, 10, 11, 2, 3],
        "regional_sowing_windows": {
            "Karnataka": "June 15 – July 15 (Kharif) / Oct 15 – Nov 15 (Rabi)",
            "Telangana": "June 15 – July 15 (Kharif) / Oct–Nov (Rabi)",
            "Bihar": "June–July (Kharif) / October–November (Rabi)",
            "Maharashtra": "June 20 – July 15 / Oct 15 – Nov 10",
            "Punjab": "May 20 – June 30",
            "General": "June – July (Kharif) or October (Rabi)"
        },
        "water_requirement": "moderate",
        "drainage_requirement": "well_drained",
        "growing_duration_days": "95–115 days",
        "why_suits_soil": "Deep, well-aerated fertile loams allow strong brace root anchoring and high nutrient uptake for rapid vegetative growth.",
        "why_suits_season": "Adaptable to warm monsoon and mild winter seasons with adequate sunlight.",
        "soil_prep_advice": "Ridge and furrow system is strongly recommended to ensure root aeration and facilitate timely furrow irrigation.",
        "limitations": "Extremely vulnerable to water stagnation; even 24 hours of waterlogging at knee-high stage causes severe yellowing and yield loss.",
        "source": "ICAR-Indian Institute of Maize Research (IIMR)"
    },
    {
        "id": "cotton",
        "name": "Cotton",
        "scientific_name": "Gossypium hirsutum",
        "category": "cash_crop",
        "supported_textures": ["clayey", "clay_loam", "black_soil", "alluvial"],
        "supported_seasons": ["kharif"],
        "sowing_months": [5, 6, 7],
        "regional_sowing_windows": {
            "Punjab / Haryana": "April 15 – May 15 (Early Kharif)",
            "Gujarat": "June 15 – July 15 (Onset of monsoon)",
            "Maharashtra": "June 15 – July 15 (Vidarbha / Marathwada)",
            "Telangana": "June 15 – July 10",
            "Karnataka": "June 15 – July 15",
            "General": "June – July (Monsoon sowing)"
        },
        "water_requirement": "moderate",
        "drainage_requirement": "moderate",
        "growing_duration_days": "150–180 days",
        "why_suits_soil": "Black cotton soils (Vertisols) have exceptional water-holding capacity and swell-shrink self-mulching action ideal for deep taproots.",
        "why_suits_season": "Requires warm, sunny weather (21-30°C) with dry bright days during boll bursting to prevent lint staining.",
        "soil_prep_advice": "Deep summer chiseling to break subsoil hardpans, followed by broad-bed furrowing for in-situ moisture conservation.",
        "limitations": "Susceptible to sucking pest complex and boll rot in waterlogged fields; requires reliable drainage.",
        "source": "ICAR-Central Institute for Cotton Research (CICR)"
    },
    {
        "id": "paddy",
        "name": "Paddy (Rice)",
        "scientific_name": "Oryza sativa",
        "category": "cereal",
        "supported_textures": ["clayey", "clay_loam", "silty", "alluvial"],
        "supported_seasons": ["kharif", "zaid"],
        "sowing_months": [5, 6, 7, 11, 12],
        "regional_sowing_windows": {
            "Punjab / Haryana": "May 20 – June 20 (Nursery) / June 15 – July 10 (Transplanting)",
            "West Bengal": "June – July (Aman) / Nov – Dec (Boro)",
            "Andhra Pradesh / Telangana": "June 15 – July 15 (Sarva) / Dec–Jan (Dalwa)",
            "Tamil Nadu": "June–July (Kuruvai) / Aug–Sept (Samba)",
            "Odisha": "June 15 – July 15 (Kharif)",
            "General": "June – July (Main Kharif)"
        },
        "water_requirement": "high",
        "drainage_requirement": "high_water_retention",
        "growing_duration_days": "120–145 days",
        "why_suits_soil": "Heavy clays and clay loams possess low hydraulic conductivity, creating the impermeable puddled layer required for submerged cultivation.",
        "why_suits_season": "Abundant monsoon rainfall and high relative humidity create the ideal humid microclimate for vegetative tillering.",
        "soil_prep_advice": "Puddle field twice in standing water of 5 cm depth to seal soil pores and create soft mud for easy seedling transplanting.",
        "limitations": "High water requirement; inappropriate for sandy soils with high percolation losses unless drip-irrigated aerobic rice.",
        "source": "ICAR-National Rice Research Institute (NRRI)"
    },
    {
        "id": "soybean",
        "name": "Soybean",
        "scientific_name": "Glycine max",
        "category": "oilseed",
        "supported_textures": ["loamy", "clay_loam", "black_soil", "alluvial"],
        "supported_seasons": ["kharif"],
        "sowing_months": [6, 7],
        "regional_sowing_windows": {
            "Madhya Pradesh": "June 15 – July 10 (With 75-100 mm rainfall onset)",
            "Maharashtra": "June 20 – July 10",
            "Rajasthan": "June 25 – July 15",
            "Karnataka": "June 15 – July 10",
            "General": "June 20 – July 10 (Monsoon onset)"
        },
        "water_requirement": "moderate",
        "drainage_requirement": "well_drained",
        "growing_duration_days": "90–105 days",
        "why_suits_soil": "Medium to deep fertile black soils and loams retain sufficient moisture for pod filling while supplying natural potassium.",
        "why_suits_season": "Short-duration pulse/oilseed ideal for rainfed Kharif monsoon cropping systems.",
        "soil_prep_advice": "Broad bed and furrow (BBF) sowing is highly recommended to protect seedlings from monsoon excess water.",
        "limitations": "Germination drops drastically if crusting occurs before emergence; sensitive to both severe drought and prolonged waterlogging.",
        "source": "ICAR-Indian Institute of Soybean Research (IISR)"
    },
    {
        "id": "pearl_millet",
        "name": "Pearl Millet (Bajra)",
        "scientific_name": "Pennisetum glaucum",
        "category": "millet",
        "supported_textures": ["sandy", "sandy_loam", "shallow_soil", "light_soil"],
        "supported_seasons": ["kharif", "zaid"],
        "sowing_months": [6, 7, 8, 2, 3],
        "regional_sowing_windows": {
            "Rajasthan": "June 25 – July 20",
            "Gujarat": "July 1 – July 20 / Feb–March (Summer)",
            "Haryana": "July 1 – July 20",
            "Maharashtra": "June 20 – July 15",
            "Karnataka": "June 15 – July 15",
            "General": "July (Monsoon onset)"
        },
        "water_requirement": "low",
        "drainage_requirement": "well_drained",
        "growing_duration_days": "75–85 days",
        "why_suits_soil": "Exceptional adaptability to infertile, light sandy arid soils with minimal water-holding capacity.",
        "why_suits_season": "Extreme heat and drought tolerance (up to 42°C); matures rapidly before soil profile dries out.",
        "soil_prep_advice": "Shallow ploughing after first rain. Sowing with seed-cum-fertilizer drill at 2-3 cm depth ensures uniform emergence.",
        "limitations": "Cannot tolerate waterlogging or heavy compacted clays; rain during flowering causes grain mold (ergot).",
        "source": "ICAR-All India Coordinated Research Project on Pearl Millet"
    },
    {
        "id": "potato",
        "name": "Potato",
        "scientific_name": "Solanum tuberosum",
        "category": "vegetable",
        "supported_textures": ["sandy_loam", "loamy", "silty", "alluvial"],
        "supported_seasons": ["rabi"],
        "sowing_months": [10, 11],
        "regional_sowing_windows": {
            "Punjab / Haryana": "October 1 – October 20 (Early) / Oct 15 – Nov 5 (Main)",
            "Uttar Pradesh": "October 15 – November 10",
            "West Bengal": "November 1 – November 25",
            "Karnataka (Hassan)": "June–July (Kharif) / Oct–Nov (Rabi)",
            "General": "October – November (Autumn / Rabi)"
        },
        "water_requirement": "moderate",
        "drainage_requirement": "well_drained",
        "growing_duration_days": "75–100 days",
        "why_suits_soil": "Loose, friable sandy loam with generous organic matter allows unrestricted tuber bulking and easy harvest without tuber skin abrasion.",
        "why_suits_season": "Night temperatures below 18-20°C are critical for tuberization; day temperatures of 20-25°C support foliar canopy.",
        "soil_prep_advice": "Plough to 20-25 cm. Form broad ridges after planting sprouted seed tubers. Incorporate well-rotted compost 20 t/ha.",
        "limitations": "Heavy clays cause deformed, rot-prone tubers; alkaline soils induce common scab; sensitive to moisture fluctuations.",
        "source": "ICAR-Central Potato Research Institute (CPRI)"
    },
    {
        "id": "tomato",
        "name": "Tomato",
        "scientific_name": "Solanum lycopersicum",
        "category": "vegetable",
        "supported_textures": ["loamy", "sandy_loam", "red_soil", "alluvial", "clay_loam"],
        "supported_seasons": ["kharif", "rabi", "zaid"],
        "sowing_months": [6, 7, 10, 11, 1, 2],
        "regional_sowing_windows": {
            "Karnataka": "June–July (Kharif) / Oct–Nov (Rabi) / Jan–Feb (Summer)",
            "Maharashtra": "June–July / Sept–Oct / Jan–Feb",
            "Andhra Pradesh": "July–August / Oct–Nov",
            "General": "Year-round with irrigation; Oct–Nov (Rabi) is prime disease-free window"
        },
        "water_requirement": "moderate",
        "drainage_requirement": "well_drained",
        "growing_duration_days": "110–135 days",
        "why_suits_soil": "Rich, well-drained loams and red soils with high organic matter encourage extensive fibrous feeding roots.",
        "why_suits_season": "Mild dry winters reduce foliar blights and virus vector whiteflies, resulting in high fruit set and firm tomatoes.",
        "soil_prep_advice": "Raised beds with drip irrigation and silver-black polyethylene mulch for weed suppression and moisture conservation.",
        "limitations": "Excessive moisture induces blossom end rot and collar rot; extreme frost or heat (>38°C) causes flower drop.",
        "source": "ICAR-Indian Institute of Horticultural Research (IIHR)"
    },
    {
        "id": "pigeonpea",
        "name": "Pigeonpea (Red Gram / Arhar / Tur)",
        "scientific_name": "Cajanus cajan",
        "category": "pulse",
        "supported_textures": ["loamy", "clay_loam", "black_soil", "red_soil", "alluvial"],
        "supported_seasons": ["kharif"],
        "sowing_months": [6, 7],
        "regional_sowing_windows": {
            "Karnataka (Kalaburagi)": "June 15 – July 15 (Main Kharif pulse)",
            "Maharashtra": "June 20 – July 15",
            "Madhya Pradesh": "June 25 – July 15",
            "Uttar Pradesh": "June 15 – July 10",
            "General": "June – July (Monsoon sowing)"
        },
        "water_requirement": "low",
        "drainage_requirement": "well_drained",
        "growing_duration_days": "140–180 days",
        "why_suits_soil": "Deep penetrating taproot breaks plow pans, extracts deep residual moisture, and enriches soil with 40 kg N/ha via nodulation.",
        "why_suits_season": "Thrives during warm rainy season and continues maturity deep into the post-monsoon winter.",
        "soil_prep_advice": "Intercrop with soybean, groundnut, or pearl millet in 1:2 or 1:3 row ratio for optimal land equivalent ratio (LER).",
        "limitations": "Susceptible to Phytophthora stem blight and water stagnation; cannot tolerate un-drained heavy soil pockets.",
        "source": "ICAR-Indian Institute of Pulses Research (IIPR)"
    },
    {
        "id": "onion",
        "name": "Onion",
        "scientific_name": "Allium cepa",
        "category": "vegetable",
        "supported_textures": ["sandy_loam", "loamy", "silty", "alluvial"],
        "supported_seasons": ["kharif", "rabi"],
        "sowing_months": [5, 6, 9, 10, 11, 12],
        "regional_sowing_windows": {
            "Maharashtra (Nashik)": "May–June (Kharif) / Aug–Sept (Late Kharif) / Oct–Nov (Rabi)",
            "Karnataka": "June–July / Sept–Oct / Dec–Jan",
            "Gujarat": "October–November (Rabi)",
            "Madhya Pradesh": "October–November",
            "General": "October – November (Main Rabi storage crop)"
        },
        "water_requirement": "moderate",
        "drainage_requirement": "well_drained",
        "growing_duration_days": "90–120 days",
        "why_suits_soil": "Friable, fertile sandy loam permits concentric bulb enlargement without resistance, preventing split or misshapen bulbs.",
        "why_suits_season": "Rabi crop benefits from cool early vegetative weather followed by warm dry weather at bulb maturity for tight scales.",
        "soil_prep_advice": "Transplant 6-8 week old nursery seedlings on flat beds with 15x10 cm spacing. Ensure light frequent irrigation.",
        "limitations": "Heavy clays crust easily and impede bulb formation; waterlogging causes purple blotch and basal rot.",
        "source": "ICAR-Directorate of Onion and Garlic Research (DOGR)"
    },
    {
        "id": "watermelon",
        "name": "Watermelon",
        "scientific_name": "Citrullus lanatus",
        "category": "vegetable",
        "supported_textures": ["sandy", "sandy_loam", "alluvial"],
        "supported_seasons": ["zaid"],
        "sowing_months": [1, 2, 3],
        "regional_sowing_windows": {
            "North India (Plains)": "February – March (Zaid / Summer)",
            "South India": "January – February",
            "Western India": "January – March",
            "Riverbeds (Diaras)": "January – February",
            "General": "February – March (Summer season)"
        },
        "water_requirement": "moderate",
        "drainage_requirement": "well_drained",
        "growing_duration_days": "80–95 days",
        "why_suits_soil": "Deep sandy and alluvial soils warm up rapidly in spring, providing the aerated root zone required for vigorous vine runners.",
        "why_suits_season": "Dry, sunny hot summer weather (28-35°C) promotes rapid vegetative spread, high sugar accumulation, and sweet crisp flesh.",
        "soil_prep_advice": "Pit or furrow sowing with 2x2 meter vine spacing. Enrich each pit with 5 kg vermicompost and neem cake.",
        "limitations": "Cool humid nights invite downy mildew and powdery mildew; heavy waterlogged soil causes fruit cracking and souring.",
        "source": "ICAR-Indian Institute of Vegetable Research (IIVR)"
    }
]

# ── HELPER FUNCTIONS ──────────────────────────────────────────────────────────

def get_current_agricultural_season(month: Optional[int] = None) -> str:
    """
    Returns the Indian agricultural season based on month:
    - Kharif: June to October (Monsoon)
    - Rabi: October to March (Winter / Post-monsoon)
    - Zaid: March to June (Summer)
    """
    if month is None:
        month = datetime.now().month

    if 6 <= month <= 9:
        return "kharif"
    elif 10 <= month <= 12 or 1 <= month <= 2:
        return "rabi"
    else:  # 3, 4, 5
        return "zaid"


def normalize_texture_key(texture: Optional[str]) -> str:
    """Normalizes raw texture string into a standard classification key."""
    if not texture:
        return "unconfirmed"
    t = texture.lower().strip()
    if "sandy loam" in t:
        return "sandy_loam"
    elif "clay loam" in t:
        return "clay_loam"
    elif "sand" in t:
        return "sandy"
    elif "clay" in t or "black" in t or "vertisol" in t:
        return "clayey"
    elif "silt" in t:
        return "silty"
    elif "red" in t or "laterite" in t:
        return "red_soil"
    elif "loam" in t or "alluvial" in t:
        return "loamy"
    return "unconfirmed"


def build_crop_item(
    crop: Dict[str, Any],
    lang: str,
    status: str,
    score: int,
    texture_key: str,
    season_name: str,
    state: str
) -> Dict[str, Any]:
    """Builds a fully formatted and localized recommendation item."""
    name_dict = CROP_NAMES_MULTILINGUAL.get(crop["name"], {})
    localized_name = name_dict.get(lang) or name_dict.get("en") or crop["name"]
    sowing_window = crop["regional_sowing_windows"].get(state) or crop["regional_sowing_windows"].get("General")

    return {
        "crop_name": crop["name"],
        "localized_name": localized_name,
        "scientific_name": crop.get("scientific_name"),
        "suitability_status": status,
        "suitability_score": score,
        "why_suits_soil": crop.get("why_suits_soil"),
        "why_suits_season": crop.get("why_suits_season"),
        "suitable_season": crop.get("supported_seasons", ["rabi"])[0].capitalize(),
        "sowing_window": sowing_window,
        "growing_duration_days": crop.get("growing_duration_days"),
        "water_requirement": crop.get("water_requirement", "moderate").capitalize(),
        "drainage_requirement": crop.get("drainage_requirement", "well_drained").replace("_", " ").capitalize(),
        "soil_prep_advice": crop.get("soil_prep_advice"),
        "limitations": crop.get("limitations"),
        "source": crop.get("source")
    }


def recommend_crops(
    soil_texture: Optional[str] = "loamy",
    state: Optional[str] = "Karnataka",
    district: Optional[str] = "Bengaluru Rural",
    planting_month: Optional[int] = None,
    water_availability: Optional[str] = "limited",
    lang: str = "en",
    previous_crop: Optional[str] = None
) -> Dict[str, Any]:
    """
    Main recommendation engine calculating:
    A. Suitable for My Soil
    B. Suitable for This Season
    C. Best Matches for Both (Ranked transparently by agronomic fit)
    """
    if planting_month is None:
        planting_month = datetime.now().month

    season_key = get_current_agricultural_season(planting_month)
    season_display_names = {
        "kharif": "Kharif (Monsoon Season)",
        "rabi": "Rabi (Winter / Post-Monsoon Season)",
        "zaid": "Zaid (Summer Season)"
    }
    season_display = season_display_names.get(season_key, "Rabi")

    texture_key = normalize_texture_key(soil_texture)
    state_str = (state or "Karnataka").strip()
    water_key = (water_availability or "limited").lower().strip()

    suitable_for_soil = []
    suitable_for_season = []
    best_matches = []

    for crop in CROP_DATABASE:
        textures = crop["supported_textures"]
        seasons = crop["supported_seasons"]
        months = crop["sowing_months"]
        water_req = crop["water_requirement"]

        # Check Texture Match
        matches_texture = (
            texture_key == "unconfirmed"
            or texture_key in textures
            or ("loamy" in textures and texture_key in ("sandy_loam", "clay_loam", "alluvial"))
        )

        # Check Season Match (by season tag or sowing month window)
        matches_season = (season_key in seasons) or (planting_month in months)

        # Check Water Match
        matches_water = True
        if water_key == "rainfed" and water_req == "high":
            matches_water = False

        # Scoring
        score = 0
        status = "suitable"

        if matches_texture:
            soil_item = build_crop_item(crop, lang, "suitable", 85, texture_key, season_key, state_str)
            suitable_for_soil.append(soil_item)

        if matches_season:
            season_item = build_crop_item(crop, lang, "suitable", 85, texture_key, season_key, state_str)
            suitable_for_season.append(season_item)

        # Both match -> Best Match candidate!
        if matches_texture and matches_season:
            score = 90
            if texture_key in textures:
                score += 5
            if planting_month in months:
                score += 5
            if not matches_water:
                score -= 15
                status = "conditionally_suitable"
            elif water_key == "rainfed" and water_req == "low":
                score += 5

            best_item = build_crop_item(crop, lang, status, score, texture_key, season_key, state_str)
            best_matches.append(best_item)

    # Sort best matches by suitability score descending
    best_matches.sort(key=lambda x: x["suitability_score"], reverse=True)
    suitable_for_soil.sort(key=lambda x: x["suitability_score"], reverse=True)
    suitable_for_season.sort(key=lambda x: x["suitability_score"], reverse=True)

    limitations = [
        "Soil texture identified from photographs is provisional. Conduct a guided texture-by-feel test or laboratory analysis for confirmation.",
        f"Sowing recommendations for {state_str} assume standard onset dates; adjust by ±10 days based on local rainfall distribution.",
        "Chemical soil parameters (pH, EC, Available N-P-K) cannot be determined from optical photos."
    ]

    sources = [
        "ICAR Crop Calendars & Agricultural Contingency Plans (2024-2025)",
        f"State Agricultural University Package of Practices ({state_str})",
        "National Rainfed Area Authority (NRAA) Contingency Crop Guides"
    ]

    return {
        "location_state": state_str,
        "location_district": district or "District",
        "planting_month": planting_month,
        "season_name": season_display,
        "water_availability": water_key,
        "provisional_texture": soil_texture or "Soil texture not yet confirmed",
        "suitable_for_soil": suitable_for_soil[:6],
        "suitable_for_season": suitable_for_season[:6],
        "best_matches": best_matches[:6],
        "data_sources": sources,
        "limitations": limitations
    }
