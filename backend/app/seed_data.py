import logging
from sqlalchemy.orm import Session
from app.database import SessionLocal, Base, engine, is_postgres, ensure_schema_migrations
from app.models.models import Crop, Disease, Treatment, Dealer, User, HAS_POSTGIS

# Try importing WKTElement for PostGIS geometry population
try:
    from geoalchemy2.elements import WKTElement
except ImportError:
    WKTElement = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("agriscan.seed")

# 15 Authentic Dealers across Karnataka districts (VTU home state context)
SEED_DEALERS = [
    {
        "name": "Raitha Samparka Kendra (RSK) - Yelahanka",
        "dealer_type": "Raitha Samparka Kendra",
        "address": "Near Old Bus Stand, Yelahanka Main Road",
        "district": "Bengaluru Urban",
        "state": "Karnataka",
        "phone": "+91 80 2856 1204",
        "lat": 13.1007,
        "lng": 77.5963
    },
    {
        "name": "Krishi Vigyan Kendra (KVK) - UAS Bengaluru",
        "dealer_type": "Krishi Vigyan Kendra",
        "address": "GKVK Campus, Bellary Road, Bengaluru",
        "district": "Bengaluru Urban",
        "state": "Karnataka",
        "phone": "+91 80 2363 6826",
        "lat": 13.0768,
        "lng": 77.5753
    },
    {
        "name": "Karnataka Agro Chemicals & Seeds",
        "dealer_type": "Certified Agro-Dealer",
        "address": "APMC Yard, Shop #14, Yeshwanthpur",
        "district": "Bengaluru Urban",
        "state": "Karnataka",
        "phone": "+91 94481 22341",
        "lat": 13.0238,
        "lng": 77.5519
    },
    {
        "name": "Raitha Samparka Kendra (RSK) - Mandya",
        "dealer_type": "Raitha Samparka Kendra",
        "address": "Taluk Office Road, Mandya City",
        "district": "Mandya",
        "state": "Karnataka",
        "phone": "+91 8232 224018",
        "lat": 12.5234,
        "lng": 76.8967
    },
    {
        "name": "Krishi Vigyan Kendra (KVK) - V.C. Farm",
        "dealer_type": "Krishi Vigyan Kendra",
        "address": "Zonal Agricultural Research Station, VC Farm, Mandya",
        "district": "Mandya",
        "state": "Karnataka",
        "phone": "+91 8232 274030",
        "lat": 12.5732,
        "lng": 76.8421
    },
    {
        "name": "Cauvery Kisan Seva Kendra",
        "dealer_type": "Certified Agro-Dealer",
        "address": "M.C. Road, Opp. APMC Market, Mandya",
        "district": "Mandya",
        "state": "Karnataka",
        "phone": "+91 98452 77102",
        "lat": 12.5280,
        "lng": 76.9012
    },
    {
        "name": "Raitha Samparka Kendra (RSK) - Mysuru South",
        "dealer_type": "Raitha Samparka Kendra",
        "address": "Kadur-Mangalore Road, Saraswathipuram, Mysuru",
        "district": "Mysuru",
        "state": "Karnataka",
        "phone": "+91 821 241 9302",
        "lat": 12.3051,
        "lng": 76.6385
    },
    {
        "name": "ICAR - JSS Krishi Vigyan Kendra",
        "dealer_type": "Krishi Vigyan Kendra",
        "address": "Suttur, Nanjangud Taluk, Mysuru District",
        "district": "Mysuru",
        "state": "Karnataka",
        "phone": "+91 8221 232218",
        "lat": 12.1643,
        "lng": 76.8291
    },
    {
        "name": "Chamundeshwari Agro Inputs & Bio-Fertilizers",
        "dealer_type": "Certified Agro-Dealer",
        "address": "Bandipalya APMC, Mysuru",
        "district": "Mysuru",
        "state": "Karnataka",
        "phone": "+91 94498 33410",
        "lat": 12.2745,
        "lng": 76.6782
    },
    {
        "name": "Raitha Samparka Kendra (RSK) - Hassan",
        "dealer_type": "Raitha Samparka Kendra",
        "address": "B.M. Road, Near Old Bus Stand, Hassan",
        "district": "Hassan",
        "state": "Karnataka",
        "phone": "+91 8172 268241",
        "lat": 13.0072,
        "lng": 76.1030
    },
    {
        "name": "Krishi Vigyan Kendra (KVK) - Kandali",
        "dealer_type": "Krishi Vigyan Kendra",
        "address": "NH-75, Kandali, Hassan",
        "district": "Hassan",
        "state": "Karnataka",
        "phone": "+91 8172 256792",
        "lat": 12.9850,
        "lng": 76.0712
    },
    {
        "name": "Raitha Samparka Kendra (RSK) - Belagavi City",
        "dealer_type": "Raitha Samparka Kendra",
        "address": "Club Road, Belagavi (VTU Headquarters Region)",
        "district": "Belagavi",
        "state": "Karnataka",
        "phone": "+91 831 240 7215",
        "lat": 15.8497,
        "lng": 74.4977
    },
    {
        "name": "ICAR - KLE Krishi Vigyan Kendra",
        "dealer_type": "Krishi Vigyan Kendra",
        "address": "Mattikopp, Bailhongal Taluk, Belagavi",
        "district": "Belagavi",
        "state": "Karnataka",
        "phone": "+91 8288 234144",
        "lat": 15.8123,
        "lng": 74.8519
    },
    {
        "name": "Raitha Samparka Kendra (RSK) - Dharwad Rural",
        "dealer_type": "Raitha Samparka Kendra",
        "address": "Near University of Agricultural Sciences, Dharwad",
        "district": "Dharwad",
        "state": "Karnataka",
        "phone": "+91 836 244 8512",
        "lat": 15.4889,
        "lng": 74.9810
    },
    {
        "name": "Raitha Samparka Kendra (RSK) - Tumakuru",
        "dealer_type": "Raitha Samparka Kendra",
        "address": "B.H. Road, Opposite Zilla Panchayat, Tumakuru",
        "district": "Tumakuru",
        "state": "Karnataka",
        "phone": "+91 816 227 8419",
        "lat": 13.3379,
        "lng": 77.1010
    }
]

# 8 Core Crops with primary disease and treatments
SEED_CROPS = [
    {
        "name": "Tomato",
        "scientific_name": "Solanum lycopersicum",
        "icon": "🍅",
        "description": "Widely cultivated solanaceous fruit vegetable prone to fungal blights during monsoon and humid winter cycles.",
        "disease": {
            "name": "Tomato Early Blight",
            "latin_name": "Alternaria solani",
            "severity_level": "Medium",
            "symptoms": "Dark brown to black necrotic spots with characteristic target-like concentric rings on older leaves, spreading upwards.",
            "prevention_tip": "Avoid overhead sprinkler irrigation to keep foliage dry. Maintain 60 cm row spacing and rotate with non-solanaceous crops.",
            "treatments": [
                {
                    "treatment_type": "organic",
                    "step_order": 1,
                    "title": "Neem Oil Spray (1500 ppm)",
                    "dosage": "5 ml per liter of water every 7 days",
                    "precaution": "Spray during early morning or after 4 PM to prevent leaf scorching.",
                    "description": "Natural triterpenoid azadirachtin disrupting fungal mycelial growth."
                },
                {
                    "treatment_type": "organic",
                    "step_order": 2,
                    "title": "Trichoderma viride Bio-fungicide",
                    "dosage": "10 g per liter of water as root drench & foliar spray",
                    "precaution": "Do not mix with chemical fungicides; maintain soil moisture.",
                    "description": "Beneficial antagonist fungus colonizing the rhizosphere and leaf surface."
                },
                {
                    "treatment_type": "chemical",
                    "step_order": 1,
                    "title": "Mancozeb 75% WP (Indofil M-45)",
                    "dosage": "2.5 g per liter of water (500 g/acre)",
                    "precaution": "Wear protective mask, gloves, and observe a 7-day waiting period before harvest.",
                    "description": "Broad-spectrum contact dithiocarbamate fungicide providing multi-site barrier protection."
                },
                {
                    "treatment_type": "chemical",
                    "step_order": 2,
                    "title": "Azoxystrobin 18.2% + Difenoconazole 11.4% SC",
                    "dosage": "1 ml per liter of water",
                    "precaution": "Rotate with different FRAC groups to prevent pathogen resistance.",
                    "description": "Curative and translaminar systemic fungicide arresting spore germination."
                }
            ]
        }
    },
    {
        "name": "Potato",
        "scientific_name": "Solanum tuberosum",
        "icon": "🥔",
        "description": "Key tuber crop vulnerable to rapid defoliation under high relative humidity (>90%) and cool temperatures.",
        "disease": {
            "name": "Potato Late Blight",
            "latin_name": "Phytophthora infestans",
            "severity_level": "High",
            "symptoms": "Water-soaked irregular lesions on leaf tips and margins; white downy mildew appears on leaf underside in humid weather.",
            "prevention_tip": "Plant certified disease-free seed tubers, hill up soil properly around stems, and destroy infected foliage before harvest.",
            "treatments": [
                {
                    "treatment_type": "organic",
                    "step_order": 1,
                    "title": "Bordeaux Mixture (1%)",
                    "dosage": "100 g copper sulphate + 100 g lime in 10 liters water",
                    "precaution": "Prepare fresh in plastic container; avoid metal buckets.",
                    "description": "Time-tested copper protectant preventing oomycete zoospore encystment."
                },
                {
                    "treatment_type": "chemical",
                    "step_order": 1,
                    "title": "Metalaxyl 8% + Mancozeb 64% WP (Ridomil MZ)",
                    "dosage": "2.5 g per liter of water",
                    "precaution": "Apply immediately upon early warning; max 2 sprays per crop season.",
                    "description": "Systemic and contact oomycide halting disease transmission within 24 hours."
                }
            ]
        }
    },
    {
        "name": "Maize",
        "scientific_name": "Zea mays",
        "icon": "🌽",
        "description": "Cereal crop cultivated across Kharif and Rabi seasons in Karnataka and peninsular India.",
        "disease": {
            "name": "Maize Turcicum Leaf Blight",
            "latin_name": "Exserohilum turcicum",
            "severity_level": "Medium",
            "symptoms": "Long, elliptical grayish-green or tan lesions (cigar-shaped) expanding parallel to leaf veins.",
            "prevention_tip": "Deep summer plowing to bury infected stover, avoid excessive nitrogenous top-dressing, and choose resistant hybrids.",
            "treatments": [
                {
                    "treatment_type": "organic",
                    "step_order": 1,
                    "title": "Panchagavya Foliar Spray",
                    "dosage": "30 ml per liter of water (3% solution)",
                    "precaution": "Strain thoroughly through muslin cloth to prevent nozzle blockages.",
                    "description": "Fermented organic biostimulant boosting plant systemic immune defenses."
                },
                {
                    "treatment_type": "chemical",
                    "step_order": 1,
                    "title": "Propiconazole 25% EC (Tilt)",
                    "dosage": "1 ml per liter of water (200 ml/acre)",
                    "precaution": "Ensure thorough coverage of both upper and lower canopy layers.",
                    "description": "Ergosterol biosynthesis inhibitor curbing secondary fungal cycle."
                }
            ]
        }
    },
    {
        "name": "Rice",
        "scientific_name": "Oryza sativa",
        "icon": "🌾",
        "description": "Primary staple paddy crop susceptible to bacterial leaf blight during heavy monsoon showers and high humidity.",
        "disease": {
            "name": "Rice Bacterial Leaf Blight",
            "latin_name": "Xanthomonas oryzae pv. oryzae",
            "severity_level": "High",
            "symptoms": "Water-soaked stripes starting from leaf tips with wavy margins turning straw yellow with milky bacterial ooze droplets.",
            "prevention_tip": "Drain excess water from the field for 3-4 days, avoid clipping seedling tips at transplanting, and withhold nitrogen.",
            "treatments": [
                {
                    "treatment_type": "organic",
                    "step_order": 1,
                    "title": "Fresh Cow Dung Slurry Filtrate + Hing",
                    "dosage": "20 kg fresh dung + 100g hing in 100L water, filtered and sprayed",
                    "precaution": "Use fresh dung within 6 hours of collection.",
                    "description": "Antagonistic lactic microflora competitive inhibition of Xanthomonas."
                },
                {
                    "treatment_type": "chemical",
                    "step_order": 1,
                    "title": "Streptocycline + Copper Oxychloride 50% WP",
                    "dosage": "6 g Streptocycline + 500 g COC in 200 L water per acre",
                    "precaution": "Do not spray during full bloom / anthesis period.",
                    "description": "Bactericidal antibiotic combination arresting tissue colonization."
                }
            ]
        }
    },
    {
        "name": "Cotton",
        "scientific_name": "Gossypium hirsutum",
        "icon": "🌱",
        "description": "Commercial fiber crop susceptible to sucking pest vectors and viral curl disorders.",
        "disease": {
            "name": "Cotton Leaf Curl Disease (CLCuD)",
            "latin_name": "Begomovirus / Geminiviridae",
            "severity_level": "High",
            "symptoms": "Upward or downward leaf curling, thickened veins, enations (leaf-like outgrowths), and stunted plant growth.",
            "prevention_tip": "Install yellow sticky traps (16/acre) to control the whitefly vector, remove weed hosts (Parthenium), and avoid excessive irrigation.",
            "treatments": [
                {
                    "treatment_type": "organic",
                    "step_order": 1,
                    "title": "Yellow Sticky Traps + NSKE 5% Spray",
                    "dosage": "16 traps/acre + 50 g crushed neem seed per liter water",
                    "precaution": "Clean trapped dust weekly to maintain stickiness.",
                    "description": "Suppresses vector population transmitting the viral pathogen."
                },
                {
                    "treatment_type": "chemical",
                    "step_order": 1,
                    "title": "Diafenthiuron 50% WP (Pegasus)",
                    "dosage": "1.25 g per liter of water",
                    "precaution": "Wear mask and gloves; spray on lower surface of leaves.",
                    "description": "Vapor action contact insecticide eliminating whitefly colonies."
                }
            ]
        }
    },
    {
        "name": "Chilli",
        "scientific_name": "Capsicum annuum",
        "icon": "🌶️",
        "description": "High-value spice crop susceptible to anthracnose fruit rot and branch die-back.",
        "disease": {
            "name": "Chilli Anthracnose / Fruit Rot",
            "latin_name": "Colletotrichum capsici",
            "severity_level": "Medium",
            "symptoms": "Circular sunken dark spots on ripening chillies with black concentric rings of fungal acervuli; twig die-back from tip downward.",
            "prevention_tip": "Collect and destroy mummified pods, use certified disease-free seed treated with Thiram (2g/kg), and maintain good air flow.",
            "treatments": [
                {
                    "treatment_type": "organic",
                    "step_order": 1,
                    "title": "Garlic + Chilli Extract Spray",
                    "dosage": "20 ml extract per liter of water",
                    "precaution": "Spray in the evening to avoid solar degradation.",
                    "description": "Natural organosulfur allicin possessing broad fungistatic properties."
                },
                {
                    "treatment_type": "chemical",
                    "step_order": 1,
                    "title": "Azoxystrobin 23% SC",
                    "dosage": "1 ml per liter of water",
                    "precaution": "Wait at least 3 days after spraying before picking mature chillies.",
                    "description": "Broad-spectrum strobilurin fungicide halting fungal ATP synthesis."
                }
            ]
        }
    },
    {
        "name": "Wheat",
        "scientific_name": "Triticum aestivum",
        "icon": "🌾",
        "description": "Major Rabi cereal vulnerable to airborne rust epidemics under cool, misty winter mornings.",
        "disease": {
            "name": "Wheat Yellow / Stripe Rust",
            "latin_name": "Puccinia striiformis f. sp. tritici",
            "severity_level": "High",
            "symptoms": "Bright yellow powdery pustules arranged in parallel narrow stripes along leaf veins on the upper leaf surface.",
            "prevention_tip": "Sow rust-resistant varieties like DBW 187 or HD 3086, avoid delayed sowing past November, and monitor wind corridors.",
            "treatments": [
                {
                    "treatment_type": "organic",
                    "step_order": 1,
                    "title": "Dashparni Kashayam Botanical Decoction",
                    "dosage": "20 ml per liter of water",
                    "precaution": "Filter cleanly before adding to knapsack sprayer.",
                    "description": "Traditional 10-herb fermented extract repelling fungal sporulation."
                },
                {
                    "treatment_type": "chemical",
                    "step_order": 1,
                    "title": "Tebuconazole 25.9% EC (Folicur)",
                    "dosage": "1 ml per liter of water (200 ml/acre)",
                    "precaution": "Apply immediately at the first sign of yellow stripe appearance.",
                    "description": "Fast-acting systemic triazole providing curative and eradicant action."
                }
            ]
        }
    },
    {
        "name": "Sugarcane",
        "scientific_name": "Saccharum officinarum",
        "icon": "🎋",
        "description": "Long-duration perennial cash crop prone to internal stem rot causing massive sucrose loss.",
        "disease": {
            "name": "Sugarcane Red Rot",
            "latin_name": "Colletotrichum falcatum",
            "severity_level": "High",
            "symptoms": "Discoloration of third or fourth leaf from top, followed by total crown drying; internal stalk pith turns dull red with white horizontal bands.",
            "prevention_tip": "Plant disease-free 3-budded setts from registered nurseries, rogue out affected clumps immediately, and rotate with paddy or green manure.",
            "treatments": [
                {
                    "treatment_type": "organic",
                    "step_order": 1,
                    "title": "Trichoderma viride Sett Inoculation",
                    "dosage": "1 kg Trichoderma per 100 liters water for 30 minutes sett dip",
                    "precaution": "Dry treated setts in shade for 1 hour before furrow planting.",
                    "description": "Colonizes sett cut ends and vascular bundles against fungal entry."
                },
                {
                    "treatment_type": "chemical",
                    "step_order": 1,
                    "title": "Carbendazim 50% WP Sett Soak",
                    "dosage": "1 g per liter of water (100g in 100L water for 15 min dip)",
                    "precaution": "Always wear rubber gloves during sett handling.",
                    "description": "Systemic benzimidazole protecting nodal buds during germination."
                }
            ]
        }
    }
]

def seed_database():
    """
    Creates tables and seeds initial crops, diseases, treatments, and dealers.
    """
    logger.info("Initializing database schema...")
    Base.metadata.create_all(bind=engine)
    ensure_schema_migrations(engine)

    db: Session = SessionLocal()
    try:
        # 1. Seed or update Users
        existing_user = db.query(User).first()
        if not existing_user:
            demo_user = User(name="Ramesh Gowda", phone="+91 98450 11223", preferred_lang="kn")
            db.add(demo_user)
            db.commit()
            logger.info("Created default farmer user.")

        # 2. Seed Dealers
        existing_dealer_count = db.query(Dealer).count()
        if existing_dealer_count == 0:
            logger.info(f"Seeding {len(SEED_DEALERS)} authentic agro-dealers, RSKs and KVKs...")
            for d in SEED_DEALERS:
                dealer_kwargs = {
                    "name": d["name"],
                    "dealer_type": d["dealer_type"],
                    "address": d["address"],
                    "district": d["district"],
                    "state": d["state"],
                    "phone": d["phone"],
                    "lat": d["lat"],
                    "lng": d["lng"]
                }
                # If PostGIS geometry is active on PostgreSQL
                if is_postgres() and HAS_POSTGIS and WKTElement:
                    dealer_kwargs["geom"] = WKTElement(f"POINT({d['lng']} {d['lat']})", srid=4326)

                dealer_obj = Dealer(**dealer_kwargs)
                db.add(dealer_obj)
            db.commit()
            logger.info("Dealers seeded successfully.")

        # 3. Seed Crops, Diseases, Treatments
        existing_crop_count = db.query(Crop).count()
        if existing_crop_count == 0:
            logger.info(f"Seeding {len(SEED_CROPS)} primary crops with diseases & remedies...")
            for crop_data in SEED_CROPS:
                crop = Crop(
                    name=crop_data["name"],
                    scientific_name=crop_data["scientific_name"],
                    icon=crop_data["icon"],
                    description=crop_data["description"]
                )
                db.add(crop)
                db.flush()

                disease_data = crop_data["disease"]
                disease = Disease(
                    crop_id=crop.id,
                    name=disease_data["name"],
                    latin_name=disease_data["latin_name"],
                    severity_level=disease_data["severity_level"],
                    symptoms=disease_data["symptoms"],
                    prevention_tip=disease_data["prevention_tip"]
                )
                db.add(disease)
                db.flush()

                for treat in disease_data["treatments"]:
                    treatment = Treatment(
                        disease_id=disease.id,
                        treatment_type=treat["treatment_type"],
                        step_order=treat["step_order"],
                        title=treat["title"],
                        dosage=treat["dosage"],
                        precaution=treat["precaution"],
                        description=treat["description"]
                    )
                    db.add(treatment)

            db.commit()
            logger.info("All 8 crops, diseases, and treatments seeded successfully.")

        logger.info("Database seeding completed.")
    except Exception as e:
        db.rollback()
        logger.error(f"Seeding error: {e}")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
