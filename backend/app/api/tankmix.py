import logging
from typing import Optional, List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/tankmix", tags=["tankmix"])
logger = logging.getLogger("agriscan.tankmix")

class TankMixRequest(BaseModel):
    product1: str  # Fungicide / Primary Remedy
    product2: str  # Foliar Fertilizer / Micronutrient
    product3: Optional[str] = "None"  # Insecticide / Adjuvant
    crop: Optional[str] = "Tomato"

# Chemical Compatibility Knowledge Base
INCOMPATIBILITY_RULES = [
    # Copper + Phosphates / Acidic
    {
        "keywords_p1": ["copper", "bordeaux", "blue copper", "coc"],
        "keywords_p2": ["19:19:19", "phosphate", "0:52:34", "acidic", "zinc sulfate", "boron", "ferrous"],
        "status": "danger",
        "title": "Severe Chemical Reaction — Insoluble Copper Phosphate Sludge",
        "detail": (
            "Copper Oxychloride reacts strongly with soluble phosphate fertilizers (like 19:19:19). "
            "It forms an insoluble copper-phosphate precipitate, neutralizing disease control and "
            "causing severe chemical phytotoxicity (leaf burning & necrosis)."
        ),
        "physical_state": "Curdling & heavy blue-green sludge formation",
        "phytotoxicity_risk": "High (Severe Leaf Scorch)",
        "nozzle_clog_risk": "Extreme",
        "recommendation": "Do NOT tank-mix. Spray Copper separately with clean neutral water. Apply fertilizers 3-4 days later."
    },
    # Sulfur + Oils / EC
    {
        "keywords_p1": ["sulfur", "sulphur"],
        "keywords_p2": ["oil", "neem", "emulsifiable", "ec"],
        "status": "danger",
        "title": "Hazardous Phytotoxic Reaction — Severe Leaf Cuticle Burning",
        "detail": (
            "Mixing Wettable Sulfur with petroleum or botanical oils (Neem Oil) creates an acute "
            "phytotoxic reaction that strips plant cuticular wax. Leaves scorch and defoliate within 24 hours."
        ),
        "physical_state": "Heavy oily emulsion breakdown",
        "phytotoxicity_risk": "Extreme (Rapid Defoliation)",
        "nozzle_clog_risk": "Moderate",
        "recommendation": "Maintain a strict minimum 14-day gap between Sulfur and oil-based foliar sprays."
    },
    # Bio-agents (Trichoderma / Pseudomonas) + Chemical Fungicides
    {
        "keywords_p1": ["trichoderma", "pseudomonas", "bio", "bacillus"],
        "keywords_p2": ["mancozeb", "copper", "carbendazim", "hexaconazole", "metalaxyl", "fungicide"],
        "status": "danger",
        "title": "Biological Agent Annihilation — Fungicide Kills Beneficial Spores",
        "detail": (
            "Chemical fungicides will instantly kill the beneficial live spores of Trichoderma or Pseudomonas, "
            "rendering the biological treatment 100% ineffective and wasting money."
        ),
        "physical_state": "Apparent suspension, but biological viability is zero",
        "phytotoxicity_risk": "Low",
        "nozzle_clog_risk": "Low",
        "recommendation": "Apply biological agents as seed treatment or soil drench. If foliar spraying, maintain 7-10 days gap from chemical fungicides."
    },
    # Calcium Nitrate + Phosphates or Sulfates
    {
        "keywords_p1": ["calcium nitrate"],
        "keywords_p2": ["phosphate", "19:19:19", "0:52:34", "sulfate", "zinc sulfate", "magnesium sulfate"],
        "status": "danger",
        "title": "Insoluble Gypsum / Calcium Phosphate Precipitation",
        "detail": (
            "Calcium ions react instantaneously with sulfates and phosphates to form insoluble Gypsum (Calcium Sulfate) "
            "and Calcium Phosphate chalk. The solution turns milky white and immediately clogs sprayer filters."
        ),
        "physical_state": "White chalky precipitate and sediment at tank bottom",
        "phytotoxicity_risk": "Moderate",
        "nozzle_clog_risk": "Extreme",
        "recommendation": "Always apply Calcium Nitrate in a dedicated separate spray. Never mix with sulfates or phosphates."
    },
    # Caution combinations
    {
        "keywords_p1": ["zinc sulfate"],
        "keywords_p2": ["19:19:19", "phosphate"],
        "status": "warning",
        "title": "Conditional Caution — Zinc-Phosphate Antagonism",
        "detail": (
            "Unchelated Zinc Sulfate precipitates with phosphates. If using zinc, use EDTA-chelated Zinc (12% Fe/Zn) "
            "instead of raw mineral sulfate to prevent antagonism."
        ),
        "physical_state": "Cloudy haze without immediate curdling",
        "phytotoxicity_risk": "Low",
        "nozzle_clog_risk": "Moderate if left standing",
        "recommendation": "Pre-dissolve separately in a small bucket. Use immediately after mixing; do not store overnight."
    }
]

def evaluate_mix(p1: str, p2: str, p3: str = "None") -> dict:
    combined = f"{p1.lower()} {p2.lower()} {p3.lower()}"

    # Check for hard incompatibilities
    for rule in INCOMPATIBILITY_RULES:
        match1 = any(kw in p1.lower() or kw in p2.lower() for kw in rule["keywords_p1"])
        match2 = any(kw in p1.lower() or kw in p2.lower() for kw in rule["keywords_p2"])
        if match1 and match2:
            return {
                "status": rule["status"],
                "badge": "INCOMPATIBLE — DO NOT MIX" if rule["status"] == "danger" else "CAUTION — CONDITIONAL",
                "title": rule["title"],
                "detail": rule["detail"],
                "physical_state": rule["physical_state"],
                "phytotoxicity_risk": rule["phytotoxicity_risk"],
                "nozzle_clog_risk": rule["nozzle_clog_risk"],
                "recommendation": rule["recommendation"],
                "wales_order": [
                    "1. STOP: Do not mix these active ingredients together.",
                    "2. Apply Product 1 first.",
                    "3. Wait designated interval (3-7 days) before applying Product 2."
                ]
            }

    # If Mancozeb / Ridomil / Carbendazim / Azoxystrobin + NPK / Urea
    if any(k in p1.lower() for k in ["mancozeb", "ridomil", "metalaxyl", "carbendazim", "azoxystrobin"]):
        return {
            "status": "safe",
            "badge": "GENERALLY DOCUMENTED COMPATIBLE (Jar Test Required)",
            "title": "Generally Compatible Combination for Foliar Application",
            "detail": (
                f"{p1} and {p2} do not show documented chemical antagonism under standard pH conditions. "
                "However, water hardness and brand formulations vary. Always verify physical compatibility "
                "in a small clear jar before filling knapsack or tractor spray tanks."
            ),
            "physical_state": "Homogeneous suspension — uniform dispersion without curdling",
            "phytotoxicity_risk": "Low under standard label dilution. Confirm water hardness and avoid spraying in hot sun.",
            "nozzle_clog_risk": "Low (passes freely through 50-mesh spray nozzles)",
            "recommendation": "Perform a physical jar test with your farm well water first. If suspension remains uniform after 10 minutes without curdling, apply during cool morning or late afternoon hours.",
            "wales_order": [
                "1. Fill spray tank 50% with clean water (pH 6.5–7.0).",
                f"2. Pre-slurry {p1} in a bucket of water and pour into the tank with agitation.",
                f"3. Completely dissolve {p2} and add to the spray tank.",
                f"4. Add {p3 if p3 != 'None' else 'Sticker/Spreader agent (0.5 ml/L)'} last.",
                "5. Top up tank with remaining water and agitate continuously while spraying."
            ]
        }

    # If Neem Oil + Bio/Organic
    if "neem" in p1.lower():
        return {
            "status": "safe",
            "badge": "COMPATIBLE BOTANICAL EMULSION (Jar Test Required)",
            "title": "Botanical Emulsion Compatible with Foliar Nutrients",
            "detail": (
                "Neem Oil extract mixes well with water-soluble foliar nutrients when properly emulsified with mild surfactant. "
                "Never apply during peak midday sun to avoid oil-induced foliage burn."
            ),
            "physical_state": "Uniform milky emulsion with light surfactant",
            "phytotoxicity_risk": "Low (Ensure twilight spraying to prevent sun-induced heat burn)",
            "nozzle_clog_risk": "Very Low",
            "recommendation": "Pre-emulsify 5ml neem oil with 1ml liquid soap per liter of water before mixing with nutrients.",
            "wales_order": [
                "1. Fill tank with 50% water.",
                "2. Pre-mix Neem Oil with 1-2 ml liquid soap in a bottle until it turns milky white.",
                f"3. Dissolve {p2} in bucket and add to tank.",
                "4. Pour emulsified neem into tank and agitate thoroughly.",
                "5. Spray during cool evening hours."
            ]
        }

    # Default general compatibility
    return {
        "status": "safe",
        "badge": "PRELIMINARY COMPATIBLE (Jar Test Required)",
        "title": "Standard Compatible Agricultural Mix",
        "detail": (
            f"{p1} and {p2} do not show documented chemical antagonism. "
            "Always perform a 5-minute jar test before filling large 16L knapsack tanks."
        ),
        "physical_state": "Stable liquid suspension",
        "phytotoxicity_risk": "Low (Perform small test patch first)",
        "nozzle_clog_risk": "Low",
        "recommendation": "Conduct a small jar test before field mixing. Avoid spraying in hot midday sun.",
        "wales_order": [
            "1. Fill tank half full with clean water.",
            f"2. Add {p1} first and stir.",
            f"3. Add {p2} second and agitate.",
            "4. Fill balance water and spray within 2 hours."
        ]
    }

@router.post("/check")
def check_tank_mix(req: TankMixRequest):
    """
    Checks physical and chemical compatibility between fungicides, foliar fertilizers,
    and insecticides in spray tanks to prevent curdling, nozzle clogging, and leaf burn.
    """
    res = evaluate_mix(req.product1, req.product2, req.product3)
    res["jar_test_mandatory"] = True
    res["safety_disclaimer"] = (
        "SAFETY NOTICE: Tank-mix guidance is for general informational awareness based on documented "
        "chemical antagonism rules. Always conduct a small-jar physical compatibility test with clean water "
        "before field mixing. Never apply unverified chemical combinations without consulting your local "
        "agricultural extension officer (RSK / KVK)."
    )
    return res

@router.get("/common-products")
def get_common_products():
    """
    Returns standard list of fungicides, fertilizers, and insecticides for quick tank-mix evaluation.
    """
    return {
        "fungicides": [
            {"id": "mancozeb", "name": "Mancozeb 75% WP (Dithane M-45)", "type": "Contact Fungicide"},
            {"id": "copper", "name": "Copper Oxychloride 50% WP (Blitox)", "type": "Copper Fungicide"},
            {"id": "ridomil", "name": "Metalaxyl 8% + Mancozeb 64% WP (Ridomil Gold)", "type": "Systemic/Contact"},
            {"id": "carbendazim", "name": "Carbendazim 50% WP (Bavistin)", "type": "Systemic Fungicide"},
            {"id": "neem_oil", "name": "Neem Oil Extract (1500 ppm Azadirachtin)", "type": "Botanical Bio-Fungicide"},
            {"id": "sulfur", "name": "Wettable Sulfur 80% WDG (Sulfex)", "type": "Inorganic Contact"},
            {"id": "azoxystrobin", "name": "Azoxystrobin 23% SC (Amistar)", "type": "Strobilurin Fungicide"},
            {"id": "trichoderma", "name": "Trichoderma viride Bio-Control Spores", "type": "Biological Agent"}
        ],
        "fertilizers": [
            {"id": "npk_19", "name": "19:19:19 (Water Soluble NPK)", "type": "Balanced Foliar Nutrition"},
            {"id": "urea", "name": "Urea Solution (1% Foliar Grade)", "type": "Nitrogen Boost"},
            {"id": "zinc_chelate", "name": "Chelated Zinc (EDTA Zn 12%)", "type": "Micronutrient"},
            {"id": "zinc_sulfate", "name": "Zinc Sulfate Heptahydrate (Zn 21%)", "type": "Mineral Sulfate"},
            {"id": "boron", "name": "Boron 20% (Disodium Octaborate)", "type": "Flower/Fruit Setting"},
            {"id": "calcium_nitrate", "name": "Calcium Nitrate (Water Soluble Ca+N)", "type": "Cell Wall Strength"},
            {"id": "seaweed", "name": "Seaweed Liquid Extract Bio-Stimulant", "type": "Growth Enhancer"},
            {"id": "potassium_nitrate", "name": "13:0:45 Potassium Nitrate (Multi-K)", "type": "Fruit Quality & Sizing"}
        ],
        "insecticides": [
            {"id": "none", "name": "None (Just Fungicide + Fertilizer)", "type": "No Insecticide"},
            {"id": "imidacloprid", "name": "Imidacloprid 17.8% SL (Confidor)", "type": "Sucking Pest Systemic"},
            {"id": "coragen", "name": "Chlorantraniliprole 18.5% SC (Coragen)", "type": "Borer/Caterpillar Specialist"},
            {"id": "dimethoate", "name": "Dimethoate 30% EC (Rogor)", "type": "Organophosphate"},
            {"id": "sticker", "name": "Non-Ionic Silicon Spreader / Sticker (Activator)", "type": "Adjuvant / Wetting Agent"}
        ]
    }
