import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.models import Crop, Disease, Treatment

logger = logging.getLogger("agriscan.knowledge")

def get_disease_knowledge_base(db: Session, crop_name: str) -> Optional[Dict[str, Any]]:
    """
    Retrieves the full treatment knowledge base entry for a given crop.
    Checks database first; falls back to internal knowledge catalog.
    """
    normalized = crop_name.strip().capitalize()

    # Query DB
    crop = db.query(Crop).filter(Crop.name.ilike(normalized)).first()
    if crop and crop.diseases:
        disease = crop.diseases[0]
        organic_steps = [
            {
                "step": t.step_order,
                "action": t.title,
                "dosage": t.dosage,
                "precaution": t.precaution,
                "description": t.description
            }
            for t in disease.treatments if t.treatment_type == "organic"
        ]
        chemical_steps = [
            {
                "step": t.step_order,
                "action": t.title,
                "dosage": t.dosage,
                "precaution": t.precaution,
                "description": t.description
            }
            for t in disease.treatments if t.treatment_type == "chemical"
        ]

        return {
            "id": disease.id,
            "crop": crop.name,
            "disease_name": disease.name,
            "latin_name": disease.latin_name,
            "severity_level": disease.severity_level,
            "symptoms": disease.symptoms,
            "prevention_tip": disease.prevention_tip,
            "organic_cures": organic_steps,
            "chemical_cures": chemical_steps
        }

    # Fallback to in-memory mock catalog if DB isn't seeded yet
    from app.ml.inference import CROP_DISEASE_MOCK_DATA
    if normalized in CROP_DISEASE_MOCK_DATA:
        item = CROP_DISEASE_MOCK_DATA[normalized]
        return {
            "id": 1,
            "crop": normalized,
            "disease_name": item["disease_name"],
            "latin_name": item["latin_name"],
            "severity_level": item["severity"],
            "symptoms": f"Characteristic foliar lesions and necrotic chlorosis in {normalized}.",
            "prevention_tip": item["prevention_tip"],
            "organic_cures": item["organic_cures"],
            "chemical_cures": item["chemical_cures"]
        }

    return None

def generate_chat_response(
    db: Session,
    message: str,
    crop_name: str = "Tomato",
    lang_code: str = "en"
) -> Dict[str, Any]:
    """
    Generates intelligent advice for farmers based on the crop treatment knowledge base.
    """
    # TODO: replace with real LLM
    # In production, this service would call OpenAI, Anthropic, or a locally hosted Llama-3-Indian-Languages model:
    # Example:
    # client = OpenAI(api_key=settings.OPENAI_API_KEY)
    # completion = client.chat.completions.create(
    #     model="gpt-4o-mini",
    #     messages=[
    #         {"role": "system", "content": f"You are an expert Indian agronomist assistant. Respond in language code {lang_code}."},
    #         {"role": "user", "content": f"Crop: {crop_name}. Query: {message}"}
    #     ]
    # )

    knowledge = get_disease_knowledge_base(db, crop_name)
    msg_lower = message.lower()

    disease_name = knowledge["disease_name"] if knowledge else f"{crop_name} Disease"
    latin_name = knowledge["latin_name"] if knowledge else "Pathogen"

    # Rule-based agronomic response synthesizer
    if any(k in msg_lower for k in ["dosage", "how much", "quantity", "mix"]):
        if knowledge and knowledge["organic_cures"]:
            cure = knowledge["organic_cures"][0]
            reply = (
                f"For {crop_name} affected by {disease_name} ({latin_name}), "
                f"the recommended organic treatment is {cure['action']}. "
                f"Recommended Dosage: {cure['dosage']}. "
                f"Safety Precaution: {cure['precaution']}"
            )
        else:
            reply = f"For {crop_name}, apply 5ml Neem Oil (1500 ppm) per liter of water during morning hours."

        suggestions = [
            f"What is the chemical alternative for {crop_name}?",
            "Where can I buy these inputs nearby?",
            "How frequently should I spray?"
        ]

    elif any(k in msg_lower for k in ["organic", "natural", "bio", "home remedy", "neem"]):
        if knowledge and knowledge["organic_cures"]:
            cures_text = "; ".join([f"{c['action']} ({c['dosage']})" for c in knowledge["organic_cures"]])
            reply = (
                f"Here are the verified organic remedies for {crop_name} ({disease_name}):\n"
                f"{cures_text}.\n"
                f"Precaution: Spray during calm, cooler hours of the day to avoid leaf scorch."
            )
        else:
            reply = f"Use 5% Neem Seed Kernel Extract (NSKE) or Trichoderma viride root drench for {crop_name}."

        suggestions = [
            "Are chemical sprays also needed?",
            "How to prevent disease recurrence next season?",
            "Find nearest Raitha Samparka Kendra"
        ]

    elif any(k in msg_lower for k in ["chemical", "fungicide", "spray", "pesticide"]):
        if knowledge and knowledge["chemical_cures"]:
            chem = knowledge["chemical_cures"][0]
            reply = (
                f"Targeted chemical control for {disease_name} on {crop_name}:\n"
                f"Active formulation: {chem['action']}.\n"
                f"Dosage: {chem['dosage']}.\n"
                f"Warning: {chem['precaution']} Always wear protective equipment."
            )
        else:
            reply = f"Consult your local agricultural extension officer before applying scheduled fungicides to {crop_name}."

        suggestions = [
            "What organic remedies can I use first?",
            "What is the pre-harvest safety interval?",
            "Locate authorized dealers nearby"
        ]

    elif any(k in msg_lower for k in ["dealer", "shop", "rsk", "buy", "store", "kvk", "where"]):
        reply = (
            f"You can procure certified inputs for {crop_name} at your nearest Raitha Samparka Kendra (RSK) "
            f"or Krishi Vigyan Kendra (KVK). Tap on the 'Remedy Dealers' tab to view verified outlets with "
            f"exact distances and contact numbers."
        )
        suggestions = [
            "Show nearby RSK locations",
            "What is the phone number of KVK?",
            "Tell me the price and subsidies available"
        ]

    elif any(k in msg_lower for k in ["prevent", "avoid", "care", "season", "water"]):
        prevention = knowledge["prevention_tip"] if knowledge else "Ensure good drainage and clean seeds."
        reply = (
            f"Field management and prevention tips for {crop_name} ({disease_name}):\n"
            f"{prevention}"
        )
        suggestions = [
            "What fertilizers are safest?",
            "How does weather affect this disease?",
            "Start live video diagnosis"
        ]

    else:
        reply = (
            f"Hello farmer! I am your AgriScan Assistant for {crop_name}. "
            f"The primary disease monitored is {disease_name} ({latin_name}). "
            f"You can ask me about organic cures, chemical dosages, spray precautions, "
            f"or tap 'Remedy Dealers' to locate certified agro-stores nearby."
        )
        suggestions = [
            f"What is the recommended dosage for {crop_name}?",
            "What organic remedies work best?",
            "Locate nearest Raitha Samparka Kendra"
        ]

    return {
        "reply": reply,
        "crop": crop_name,
        "language": lang_code,
        "suggestions": suggestions,
        "source": "AgriScan Knowledge Base & ICAR Extension Guidelines"
    }
