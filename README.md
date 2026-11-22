# 🌱 AgriScan — Multilingual AI-Powered Smart Agriculture Platform

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.3.1-61DAFB?style=flat&logo=react&logoColor=black)](https://react.dev)
[![Vite](https://img.shields.io/badge/Vite-5.4.2-646CFF?style=flat&logo=vite&logoColor=white)](https://vitejs.dev)
[![Ollama](https://img.shields.io/badge/AI_Engine-Ollama_Gemma_3:4B-FF6F00?style=flat)](https://ollama.ai)
[![Python](https://img.shields.io/badge/Python-3.10%20|%203.11%20|%203.12%20|%203.13-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org)
[![Database](https://img.shields.io/badge/Database-SQLite3-003B57?style=flat&logo=sqlite&logoColor=white)](https://www.sqlite.org)
[![Weather](https://img.shields.io/badge/Weather-Open--Meteo-orange?style=flat)](https://open-meteo.com)
[![Capacitor](https://img.shields.io/badge/Mobile-Capacitor_8.5.2-119EFF?style=flat&logo=capacitor&logoColor=white)](https://capacitorjs.com)
[![Languages](https://img.shields.io/badge/Languages-13_Indian_Languages-4CAF50?style=flat)](#5-supported-languages)

> **AgriScan** is a comprehensive, multilingual agricultural decision-support platform engineered for Indian smallholder and commercial farmers. Powered by local edge AI (**Google Gemma 3:4B executed via Ollama**), AgriScan delivers rapid visual foliar disease diagnosis, objective symptom severity grading (0–4 scale), soil surface texture evaluation, regional crop planning, hyper-local Open-Meteo weather forecasting, an interactive AI Agro-Doctor consultation suite, and a server-enforced **Two-Free-Scans Guest Quota** that enables frictionless exploration before farmer registration.

---

## 📑 Table of Contents

1. [Project Overview](#1-project-overview)
   - [The Agricultural Challenge](#the-agricultural-challenge)
   - [The AgriScan Solution](#the-agriscan-solution)
2. [Core Features](#2-core-features)
   - [AI Crop Leaf Diagnosis](#ai-crop-leaf-diagnosis)
   - [AI Soil Surface Analysis](#ai-soil-surface-analysis)
   - [AI Agro-Doctor Consultation](#ai-agro-doctor-consultation)
   - [Live AI Video Call Tele-Advisory](#live-ai-video-call-tele-advisory)
   - [Crop Planner & Regional Suitability](#crop-planner--regional-suitability)
   - [Weather & Climate Updates](#weather--climate-updates)
   - [Integrated Agronomic Utilities](#integrated-agronomic-utilities)
3. [Guest Mode — Two Free AI Scans Quota](#3-guest-mode--two-free-ai-scans-quota)
   - [Architecture & Quota Enforcement](#architecture--quota-enforcement)
   - [Long-Inference Lease Protection](#long-inference-lease-protection)
   - [Navigation Freedom After Quota Consumption](#navigation-freedom-after-quota-consumption)
   - [Non-Destructive Account Claiming](#non-destructive-account-claiming)
4. [Farmer Account & Security Features](#4-farmer-account--security-features)
   - [Streamlined Mobile-First Signup](#streamlined-mobile-first-signup)
   - [Tenant Data Isolation & Privacy](#tenant-data-isolation--privacy)
5. [Supported Languages](#5-supported-languages)
6. [Technology Stack](#6-technology-stack)
7. [System Architecture](#7-system-architecture)
8. [Project Folder Structure](#8-project-folder-structure)
9. [Installation & Setup Instructions](#9-installation--setup-instructions)
10. [Application User Flow](#10-application-user-flow)
11. [AI Model Architecture & Local Edge Inference](#11-ai-model-architecture--local-edge-inference)
12. [User Interface & Screenshots](#12-user-interface--screenshots)
13. [API Documentation](#13-api-documentation)
14. [Automated Testing & Verification](#14-automated-testing--verification)
15. [Android Mobile Application (Capacitor)](#15-android-mobile-application-capacitor)
16. [Honest Technical Limitations](#16-honest-technical-limitations)
17. [Security, Data Privacy & Ethical AI Guidelines](#17-security-data-privacy--ethical-ai-guidelines)
18. [Contributors](#18-contributors)
19. [License](#19-license)
20. [Acknowledgements](#20-acknowledgements)

---

## 1. Project Overview

### The Agricultural Challenge
Across India's agrarian landscape, smallholder and commercial farmers face persistent yield losses ranging from **20% to 40% annually** due to foliar blights, rusts, viral infections, and unmanaged soil degradation. Crucial obstacles include:
- **Delayed Intervention:** In rural farming belts, agricultural extension officers cannot physically inspect every farm plot in time to halt early pathogen spore germination.
- **Language & Literacy Barriers:** The vast majority of modern agronomic applications are published exclusively in English or standardized Hindi, leaving millions of regional cultivators excluded from actionable phytosanitary advice.
- **Overuse of Chemical Pesticides:** Lacking timely symptom identification, farmers routinely resort to broad-spectrum chemical fungicides, escalating input costs, degrading soil biomes, and accelerating chemical resistance.
- **Onboarding Friction:** Many digital agriculture portals mandate lengthy registration forms, demanding detailed land records and GPS coordinates before offering any utility.

### The AgriScan Solution
AgriScan delivers a modular, localized, and privacy-preserving agricultural decision-support system built on modern web and mobile standards:
- **Local Edge AI Inference:** Runs **Gemma 3:4B** locally via Ollama (`127.0.0.1:11434`), eliminating third-party cloud data transmission for farmer photographs.
- **13 Indian Languages:** Comprehensive user interface localization, RTL layout support for Urdu, and regional Text-to-Speech (TTS) voice readouts.
- **Dual-Track Phytosanitary Guidance:** Concurrently presents biological/organic remedies and regulated chemical options with label-compliant dosage instructions.
- **Frictionless Exploration:** Features a server-enforced **Two-Free-Scans Guest Quota**, allowing farmers to evaluate AI diagnoses immediately before creating an account.
- **Holistic Agronomic Toolkit:** Combines visual diagnosis with Open-Meteo weather intelligence, crop suitability planning, growth calendars, fertilizer dosage calculators, government welfare schemes, and an agricultural input dealer directory.

---

## 2. Core Features

### AI Crop Leaf Diagnosis
- **Multi-Modal Foliar Assessment:** Farmers capture or upload high-resolution leaf photographs; the local Gemma 3:4B vision pipeline identifies visible pathogens and physiological disorders.
- **Supported Crops:** Automatically detects and diagnoses key agrarian staples, including Tomato, Potato, Corn/Maize, Wheat, Rice/Paddy, Soybean, Cotton, and regional vegetables.
- **Visual Severity Grading (0–4 Scale):** Transparent, symptom-based foliar scoring:
  - **Grade 0/4 — Healthy:** No obvious visible foliar damage (<1% leaf area affected). Curative pesticides are strictly suppressed in favor of preventative hygiene.
  - **Grade 1/4 — Low:** Early-stage isolated lesions or mild chlorosis (<10% leaf area affected).
  - **Grade 2/4 — Moderate:** Evident foliar necrosis and expanding spots (10–35% leaf area affected).
  - **Grade 3/4 — High:** Extensive necrotic lesions and curling (35–65% leaf area affected).
  - **Grade 4/4 — Critical:** Severe foliar collapse and widespread blighting (>65% leaf area affected).
- **Separated Phytosanitary Management:** Numbered, practical management protocols that strictly separate eco-friendly biological/organic controls (e.g., *Neem seed kernel extract 1500 ppm*, *Trichoderma viride*) from registered chemical treatments (e.g., *Mancozeb 75% WP*, *Copper oxychloride*).
- **Non-Plant Rejection Guardrail:** Pre-inference discriminator identifies and rejects non-agricultural images (human faces, household objects, documents) without consuming diagnostic quota.

### AI Soil Surface Analysis
- **Surface Texture Classification:** Categorizes visible soil structure into indicative textural groups (Loamy, Clayey, Sandy, Silty).
- **Physical Soil Indicators:** Evaluates topsoil surface moisture retention, compaction crusting, and visible organic matter hints.
- **Agronomic Matching:** Directly links observed soil conditions to recommended seasonal crops, irrigation practices, and soil conditioning advice.
- **Scientific Integrity:** Explicitly clarifies that surface photographs cannot measure chemical N-P-K nutrient values or exact pH, transparently advising wet-chemistry soil testing at a certified laboratory.

### AI Agro-Doctor Consultation
- **Multimodal Conversational Chat:** Farmers can submit agronomic questions in their native language and attach foliar photos for contextual follow-up evaluation.
- **Conversational Context Retention:** Follow-up conversational turns maintain knowledge of previous diagnoses within the active consultation session.
- **Fallback Heuristic Engine:** If the local Ollama daemon is busy or temporarily unreachable, a built-in agronomist heuristic engine provides uninterrupted agronomic assistance.
- **Speech Readout:** Spoken regional audio playback powered by the W3C Web Speech API.

### Live AI Video Call Tele-Advisory
- **Camera Stream Consultation:** Farmers can initiate a live camera session to stream crop frames directly to the diagnostic service.
- **Frame-by-Frame Assessment:** Analyzes incoming video frames to detect crops, identify visible symptoms, and provide spoken diagnostic feedback.
- **Concurrency Throttling & Background Lock:** Prevents model queue overload on standard hardware by synchronizing frame analysis with GPU/CPU availability.

### Crop Planner & Regional Suitability
- **Multi-Factor Matching:** Suggests optimal crops based on soil texture, geographical state/district, and planting season (**Kharif, Rabi, Zaid**).
- **Irrigation Guidance:** Identifies water requirements across rainfed, drip, canal, and well systems along with maturity timelines.

### Weather & Climate Updates
- **Live Open-Meteo Integration:** Real-time agrometeorological parameters (temperature, relative humidity, wind velocity, precipitation probability, surface atmospheric pressure).
- **7-Day Agricultural Forecast:** Actionable weekly forecasts tailored for pesticide spraying windows, irrigation planning, and harvest scheduling.
- **Multi-District Directory:** Pre-curated directory of major agricultural districts across Karnataka, Maharashtra, Telangana, Tamil Nadu, Punjab, and other agrarian states (default coordinates set to Bengaluru).

### Integrated Agronomic Utilities
- **Crop Growth Calendar & Fertilizer Calculator:** Week-by-week crop development milestones with indicative Nitrogen, Phosphorus, and Potassium dosage estimations based on land acreage.
- **Government Schemes Directory:** Curated guide to central and state agricultural welfare programs (PM-KISAN, PMFBY crop insurance, Soil Health Card subsidies, micro-irrigation grants).
- **Remedy Dealers & RSK Locator:** Searchable directory and interactive Leaflet map locating verified agricultural input dealers, Raitha Samparka Kendras (RSK), and Krishi Vigyan Kendras (KVK).
- **Chemical Tank Mix Safety Checker:** Validates active chemical combinations against safety rules to prevent phytotoxic crop injury and hazardous pesticide tank mixes.
- **Account-Specific Scan History:** SQLite-backed user history isolation ensuring each farmer's diagnosis records remain completely private.
- **Printable A4 Assessment Slips:** Clean, professional printable reports with specimen thumbnails, severity grades, and numbered care protocols, with zero fabricated institutional certifications.

---

## 3. Guest Mode — Two Free AI Scans Quota

AgriScan balances low farmer onboarding friction with local compute resource protection by providing a secure, server-enforced **Two-Free-Scans Guest Quota**.

```
┌────────────────────────────────────────────────────────────────────────┐
│                        GUEST SCAN LIFECYCLE                            │
├────────────────────────────────────────────────────────────────────────┤
│ 1. Guest visits AgriScan (Language Gate -> Landing Page -> Dashboard)  │
│ 2. Server creates/verifies HMAC-signed session identifier              │
│    • Web: HttpOnly secure cookie (`agriscan_guest_session`)            │
│    • Mobile: Platform adapter header (`X-AgriScan-Mobile-Session`)     │
│ 3. Scan 1: Reserved -> Gemma 3:4B Inference -> Finalized (1/2 used)    │
│ 4. Scan 2: Reserved -> Gemma 3:4B Inference -> Finalized (2/2 used)    │
│ 5. Scan 3: Blocked (403 Quota Exceeded) -> Non-intrusive Limit Modal   │
│ 6. Full Dashboard, Weather, Crop Planner & Calendar remain UNLOCKED    │
│ 7. On Signup/Login: Guest reports claimable into new farmer account     │
└────────────────────────────────────────────────────────────────────────┘
```

### Architecture & Quota Enforcement
- **Quota Limit:** Exactly **two free successful AI diagnostic scans** per guest session.
- **Server-Side Verification:** Atomic quota reservation in the `guest_usages` SQLite database table (`POST /api/diagnose`).
- **Dual-Adapter Session Protection:**
  - **Web Client:** Uses an `HttpOnly`, `SameSite=Lax` cryptographically signed cookie (`agriscan_guest_session`) containing an HMAC-SHA256 signature. This prevents client-side session tampering and shields the identifier from JavaScript XSS extraction.
  - **Mobile Client:** Native Android Capacitor clients communicate via the `X-AgriScan-Mobile-Session` header, managed by an isolated platform adapter.
- **Zero-Cost Exploration:** Text chat inquiries, weather checks, crop planning, calendar calculations, government schemes, and dealer lookups **do not consume guest quota**.

### Long-Inference Lease Protection
On standard laptops without dedicated GPUs, local Gemma 3:4B image inference can take between 30 and 90+ seconds. AgriScan incorporates a **180-second reservation lease**:
- When an inference request begins, a quota slot transitions to `reserved` status with an active timestamp lease.
- If an image is rejected early (e.g., non-plant leaf guardrail), the reservation is immediately released without deducting a scan.
- Concurrency locks prevent two simultaneous requests from bypassing the 2-scan ceiling.
- Retrying a transient network timeout reuses the active lease without double-charging the guest.

### Navigation Freedom After Quota Consumption
When a guest completes their second free scan:
1. **Uninterrupted Diagnostic Reading:** The farmer can thoroughly read, translate, and print their second diagnosis report.
2. **Back to Home Button:** The guest limit modal and post-diagnosis banner feature a dedicated **"Back to Home"** action.
3. **Full Application Accessibility:** Guests are **never trapped or force-redirected** to login. They can navigate freely across `/dashboard`, `/updates` (Weather), `/crop-planner`, `/calendar`, `/schemes`, and `/locate`.
4. **Non-Intrusive Prompts:** The guest limit modal only surfaces when the guest attempts to initiate a third AI scan.

### Non-Destructive Account Claiming
When a guest chooses to register or log in, their previous diagnostic reports are not lost:
- The frontend offers an option to claim existing guest scan records.
- The backend (`POST /api/guest/claim`) validates the request and re-links the records to the newly authenticated `user_id`.
- The target farmer identity is derived strictly from the cryptographically verified JWT bearer token, preventing unauthorized record hijacking.

---

## 4. Farmer Account & Security Features

### Streamlined Mobile-First Signup
Designed specifically for Indian rural usability, AgriScan eliminates cumbersome onboarding hurdles:
- **Mandatory Fields:**
  1. **Full Name:** Minimum 2 characters; fully supports Indian vernacular scripts (Kannada, Devanagari, Telugu, Tamil, etc.).
  2. **Mobile Number:** 10-digit Indian mobile number; automatically normalized and validated against regex `^[6-9]\d{9}$`. Duplicate registrations are strictly prevented.
  3. **Password:** Minimum 6 characters with secure client-side and backend validation.
- **Optional Preferences:** Fields such as *Primary Crop Focus* and *State / Agricultural Zone* are completely optional and can be updated anytime in the farmer's **Profile** screen. A farmer is never blocked from registration by mandatory crop or location fields.

### Tenant Data Isolation & Privacy
- **Password Security:** Salted cryptographic password hashing powered by **PBKDF2-HMAC-SHA256** with cryptographically secure random per-user salts.
- **JWT Bearer Authentication:** Authenticated requests carry signed JSON Web Tokens (`HS256`) with configured expiration windows.
- **Strict Row-Level Isolation:** Every historical diagnosis record is linked to a specific `user_id`. Backend endpoints (`/api/history`, `/api/history/{id}`) enforce strict authorization checks:
  - Farmer A cannot view, query, or delete Farmer B's diagnosis reports (`403 Forbidden`).
  - Accessing non-existent records correctly returns `404 Not Found`.
- **Local Privacy Guarantee:** Leaf and soil images are processed strictly on the local machine (`127.0.0.1:11434`). No farmer photographs are uploaded to external tracking or cloud vision services.

---

## 5. Supported Languages

AgriScan provides complete end-to-end interface localization, clinical agronomic translations, and Text-to-Speech (TTS) readouts across **13 Indian languages**:

| # | Language | Script Name | Interface Coverage | Text Direction | Speech Synthesis (TTS) |
| :---: | :--- | :--- | :---: | :---: | :---: |
| 1 | **English** | English | 100% Complete | LTR | Native W3C Web Speech |
| 2 | **Hindi** | हिन्दी | 100% Complete | LTR | Native W3C Web Speech |
| 3 | **Kannada** | ಕನ್ನಡ | 100% Complete | LTR | Native W3C Web Speech |
| 4 | **Telugu** | తెలుగు | 100% Complete | LTR | Native W3C Web Speech |
| 5 | **Tamil** | தமிழ் | 100% Complete | LTR | Native W3C Web Speech |
| 6 | **Malayalam** | മലയാളം | 100% Complete | LTR | Native W3C Web Speech |
| 7 | **Marathi** | मराठी | 100% Complete | LTR | Native W3C Web Speech |
| 8 | **Gujarati** | ગુજરાતી | 100% Complete | LTR | Native W3C Web Speech |
| 9 | **Punjabi** | ਪੰਜਾਬੀ | 100% Complete | LTR | Native W3C Web Speech |
| 10 | **Bengali** | বাংলা | 100% Complete | LTR | Native W3C Web Speech |
| 11 | **Odia** | ଓଡ଼ିଆ | 100% Complete | LTR | Native W3C Web Speech |
| 12 | **Assamese** | অসমীয়া | 100% Complete | LTR | Native W3C Web Speech |
| 13 | **Urdu** | اردو | 100% Complete | **RTL** | Native W3C Web Speech |

### Language Gate & Location Independence
- **Dedicated Language Selection Gate:** Upon first launch, farmers are presented with a clean visual grid of all 13 languages, featuring native script labels and spoken pronunciation previews.
- **Location Independence:** Language selection is strictly user-controlled and never forcibly inferred from GPS coordinates (e.g., a Kannada speaker farming in Delhi or a Punjabi speaker in Karnataka can use their preferred language without location conflicts).
- **Persistent Switcher:** The language can be toggled instantly from the top navigation bar or the farmer's profile screen at any time.

---

## 6. Technology Stack

### Frontend Architecture
| Component | Technology | Version | Purpose |
| :--- | :--- | :--- | :--- |
| **Framework** | React | `18.3.1` | Component-driven reactive user interface |
| **Build Tool** | Vite | `5.4.2` | High-speed ESM development server & production bundler |
| **Routing** | React Router DOM | `6.26.2` | Client-side routing with protected route guards |
| **Iconography** | Lucide React | `0.441.0` | Accessible, tree-shakeable SVG icons |
| **Mapping Engine**| Leaflet | `1.9.4` | Interactive dealer & RSK mapping |
| **Mobile Runtime**| Capacitor | `8.5.2` | Cross-platform bridge for native Android packaging |
| **Styling** | Pure CSS3 + Glassmorphism | — | Custom agricultural design system with responsive layouts |

### Backend Architecture
| Component | Technology | Version | Purpose |
| :--- | :--- | :--- | :--- |
| **Web Framework** | FastAPI | `0.110+` | Asynchronous REST API with automatic OpenAPI specs |
| **ASGI Server** | Uvicorn | `0.28+` | High-performance ASGI production server |
| **Data Validation**| Pydantic & Pydantic-Settings| `v2.6+` | Strict schema validation and typed settings |
| **ORM** | SQLAlchemy | `2.0+` | Database object-relational mapping and queries |
| **Database** | SQLite 3 | `3.x` | Zero-configuration ACID-compliant relational storage |
| **Security** | PBKDF2-HMAC-SHA256 & Python-Jose | — | Salted password hashing and signed JWT bearer tokens |
| **Image Handling** | Pillow (PIL) | `10.2+` | Image aspect ratio normalization and byte validation |

### Artificial Intelligence & Local Edge Engine
| Component | Technology | Purpose |
| :--- | :--- | :--- |
| **Inference Daemon** | Ollama | Local edge model orchestration and lifecycle management |
| **Vision-Language Model** | Google Gemma 3:4B (`gemma3:4b`) | Open-weights multimodal vision and agronomic reasoning model |
| **Inference Protocol** | Local REST HTTP (`127.0.0.1:11434`) | Direct local inference with zero cloud dependency |
| **Fallback Engine** | Built-in Heuristic Agronomist | Rule-based agronomic engine ensuring 100% uptime when Ollama is offline |

### External APIs
| Service | Provider | Purpose |
| :--- | :--- | :--- |
| **Agro-Meteorology** | Open-Meteo API | Free, open-access meteorological data (no API key required) |

---

## 7. System Architecture

```mermaid
flowchart TD
    subgraph ClientTier ["Client Tier (Browser & Native Android Capacitor)"]
        UI["React 18 Single Page Application<br/>(Vite Bundler)"]
        LangGate["13-Language Selection Gate"]
        SpeechEngine["W3C Web Speech Audio Engine"]
        CapacitorBridge["Capacitor Android Native Runtime<br/>(org.agriscan.app)"]
    end

    subgraph APIGateway ["Backend API Gateway (FastAPI)"]
        Router["Central API Router (/api)"]
        AuthMiddleware["JWT Authentication Guard<br/>(PBKDF2-HMAC-SHA256)"]
        GuestMiddleware["Guest Session Adapter<br/>(HMAC Cookie / Mobile Header)"]
        
        DiagnoseAPI["/api/diagnose"]
        GuestAPI["/api/guest/quota & /api/guest/claim"]
        ChatAPI["/api/chat & /api/video-call"]
        WeatherAPI["/api/weather"]
        AgronomyAPI["/api/crop-planner, /api/calendar, /api/schemes, /api/tankmix"]
        DealersAPI["/api/dealers"]
        HistoryAPI["/api/history"]
        UsersAPI["/api/users"]
    end

    subgraph StorageTier ["Data Storage Tier"]
        DB[("SQLite Database<br/>agriscan.db")]
        UserTable["users table"]
        HistoryTable["diagnosis_history table"]
        GuestTable["guest_usages table (Quota Tracking)"]
    end

    subgraph EdgeAITier ["Local Edge AI Tier (Zero Cloud Transmission)"]
        OllamaDaemon["Ollama Daemon<br/>(http://127.0.0.1:11434)"]
        GemmaModel["Gemma 3:4B Multimodal Model<br/>(Vision & Agronomic Reasoning)"]
        FallbackEngine["Fallback Agronomist Rule Engine<br/>(Guaranteed Offline Availability)"]
    end

    subgraph ExternalServices ["External Open Services"]
        OpenMeteo["Open-Meteo Weather API<br/>(Real-Time Agrometeorology)"]
    end

    UI -->|HTTP Requests| Router
    CapacitorBridge -.->|Native Wrapper| UI
    Router --> AuthMiddleware
    Router --> GuestMiddleware
    
    AuthMiddleware --> UsersAPI
    AuthMiddleware --> HistoryAPI
    GuestMiddleware --> GuestAPI
    GuestMiddleware --> DiagnoseAPI
    
    Router --> ChatAPI
    Router --> WeatherAPI
    Router --> AgronomyAPI
    Router --> DealersAPI

    UsersAPI --> UserTable
    HistoryAPI --> HistoryTable
    GuestAPI --> GuestTable
    DiagnoseAPI --> GuestTable
    DiagnoseAPI --> HistoryTable

    DiagnoseAPI -->|Foliar/Soil Base64 Payload| OllamaDaemon
    ChatAPI -->|Prompt & Image Context| OllamaDaemon
    OllamaDaemon --> GemmaModel
    OllamaDaemon -.->|Timeout / Fallback| FallbackEngine

    WeatherAPI -->|District Coordinates| OpenMeteo
```

---

## 8. Project Folder Structure

```
AgriScan/
├── .env.example                     # Root environment configuration template
├── .gitignore                       # Multi-stack Git ignore (Python, Vite, Android, SQLite)
├── README.md                        # Master project documentation
├── AgriScan.apk                     # Compiled demonstration Android APK
│
├── backend/                         # FastAPI Python Backend Application
│   ├── .env.example                 # Backend environment variable template
│   ├── requirements.txt             # Backend Python dependencies
│   ├── alembic/                     # Database migrations
│   │   ├── env.py
│   │   └── versions/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                  # FastAPI application entrypoint & middleware
│   │   ├── config.py                # Typed Pydantic settings & CORS configuration
│   │   ├── database.py              # SQLAlchemy engine & session maker
│   │   ├── security.py              # PBKDF2 password hashing & signed token utilities
│   │   ├── seed_data.py             # Automatic database seeding on first startup
│   │   ├── ai_chat_and_video/       # Multimodal chat & live video services
│   │   │   ├── chat_router.py
│   │   │   ├── chat_service.py
│   │   │   ├── video_call_router.py
│   │   │   ├── video_call_service.py
│   │   │   └── general_llm_engine.py
│   │   ├── api/                     # REST API route handlers
│   │   │   ├── diagnose.py          # Foliar & soil image diagnosis endpoint
│   │   │   ├── guest.py             # Guest quota status & report claiming
│   │   │   ├── history.py           # Account-specific diagnosis history
│   │   │   ├── users.py             # Farmer signup, login & profile management
│   │   │   ├── weather.py           # Open-Meteo weather endpoint
│   │   │   ├── calendar.py          # Growth calendar & fertilizer calculator
│   │   │   ├── schemes.py           # Government agricultural welfare directory
│   │   │   ├── tankmix.py           # Chemical tank mix safety validator
│   │   │   ├── dealers.py           # Agricultural input dealers & RSK locator
│   │   │   ├── diseases.py          # Crop disease catalog
│   │   │   ├── translations.py      # Locale dictionary endpoints
│   │   │   ├── audio.py             # Audio stream handlers
│   │   │   └── health.py            # API health probe
│   │   ├── models/                  # SQLAlchemy ORM models
│   │   │   └── models.py            # User, DiagnosisHistory, GuestUsage, Crop, Scheme
│   │   ├── schemas/                 # Pydantic request/response validation schemas
│   │   │   └── schemas.py
│   │   ├── services/                # Business logic & AI orchestration
│   │   │   ├── vision_diagnosis.py  # Local Gemma 3:4B vision pipeline
│   │   │   ├── guest_quota_service.py # 2-scan quota, HMAC cookies & lease management
│   │   │   ├── leaf_detector.py     # Crop leaf vs non-plant discriminator
│   │   │   ├── treatment_localizer.py # Dynamic 13-language treatment translation
│   │   │   └── crop_recommendation_service.py # Soil & crop suitability rules
│   │   └── i18n/                    # Backend 13-language JSON catalogs
│   │       ├── en.json, hi.json, kn.json, te.json, ta.json, ml.json, mr.json...
│   └── tests/                       # Comprehensive automated test suite
│       ├── test_guest_quota.py      # 16 tests: Quota enforcement, leases & claims
│       ├── test_farmer_signup.py    # 9 tests: Mobile validation, Indian scripts, optional crop/state
│       ├── test_account_history_and_weather.py # 4 tests: Tenant isolation, 403 checks, weather
│       ├── test_multilingual_chat_and_soil.py  # 15 tests: 13-lang matrix, guardrails, soil
│       ├── test_visual_severity_and_organic_care.py # 9 tests: 0-4 severity, organic separation
│       ├── test_teammate_features.py# 5 tests: Auth, Weather, Calendar, Schemes, Tank Mix
│       ├── test_startup_and_routes.py # 3 tests: Route registration & startup checks
│       └── ...
│
└── frontend/                        # React + Vite Frontend Application
    ├── .env.example                 # Frontend environment variable template
    ├── index.html                   # HTML entrypoint
    ├── package.json                 # Node.js dependencies & scripts
    ├── vite.config.js               # Vite build configuration
    ├── capacitor.config.json        # Capacitor native bridge configuration
    ├── android/                     # Native Android Gradle wrapper project
    │   ├── app/
    │   ├── build.gradle
    │   └── AndroidManifest.xml
    └── src/
        ├── App.jsx                  # Main routing, layout shell & route guards
        ├── main.jsx                 # React root renderer
        ├── api/                     # HTTP client methods (client.js)
        ├── components/              # Reusable UI components
        │   ├── Navbar.jsx           # Clean header navigation & language selector
        │   ├── Sidebar.jsx          # Expandable navigation rail
        │   ├── AuthModal.jsx        # Farmer login & registration modal
        │   ├── GuestLimitModal.jsx  # Non-intrusive 2-scan quota limit modal with Back to Home
        │   ├── PrescriptionSlipModal.jsx # A4 printable assessment report modal
        │   ├── TankMixChecker.jsx   # Chemical compatibility checker
        │   └── OutbreakAlert.jsx    # Real-time disease outbreak notice
        ├── screens/                 # Core application views
        │   ├── LanguageGate.jsx     # Startup 13-language selection screen
        │   ├── LandingPage.jsx      # Public LEAF AI greenhouse landing screen
        │   ├── Auth.jsx             # Dedicated farmer login & signup screen
        │   ├── Home.jsx             # Authenticated farmer dashboard
        │   ├── Scan.jsx             # Live camera snap & file upload screen
        │   ├── Diagnose.jsx         # Diagnostic findings, severity & care steps
        │   ├── CropPlanner.jsx      # Soil suitability & crop planner
        │   ├── Calendar.jsx         # Growth calendar & fertilizer calculator
        │   ├── Updates.jsx          # Live Open-Meteo weather updates
        │   ├── Schemes.jsx          # Government schemes & subsidies
        │   ├── Locate.jsx           # RSK & remedy dealer directory with Leaflet map
        │   ├── History.jsx          # Account diagnosis records & print triggers
        │   ├── Profile.jsx          # Farmer profile & language selection
        │   └── Settings.jsx         # Application preferences
        ├── ai_chat_and_video/       # Chat and Live Video Call components
        ├── context/                 # Global AppContext (auth, guest quota, language, theme)
        ├── theme/                   # Agriscan glassmorphism styles
        └── i18n/                    # Bundled frontend language catalogs
```

---

## 9. Installation & Setup Instructions

Follow these step-by-step Windows PowerShell instructions to set up and run AgriScan locally:

### Prerequisites
Ensure the following tools are installed:
1. **Python:** Version `3.10`, `3.11`, `3.12`, or `3.13` (64-bit).
2. **Node.js:** Version `18.x` or `20.x LTS` (includes `npm`).
3. **Ollama:** Version `0.5.0` or newer ([Download Ollama](https://ollama.ai)).
4. **Git:** Modern Git client.

---

### Step 1: Clone the Repository
```powershell
git clone https://github.com/AkshithPeri7/AgriScan.git
Set-Location -Path "AgriScan"
```

---

### Step 2: Set Up Backend Virtual Environment
```powershell
Set-Location -Path "backend"

# Create a clean Python virtual environment
python -m venv venv

# Activate the virtual environment
.\venv\Scripts\Activate.ps1

# Upgrade pip and install all backend dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

### Step 3: Configure Backend Environment Variables
```powershell
# Copy the sanitized example configuration
Copy-Item -Path ".env.example" -Destination ".env"
```

*Review `backend\.env` to confirm the default settings:*
- `DATABASE_URL=sqlite:///./agriscan.db`
- `LOCAL_VISION_URL=http://127.0.0.1:11434/api/generate`
- `LOCAL_VISION_MODEL=gemma3:4b`
- `SECRET_KEY=your-secure-random-secret-key-change-in-production`
- `ACCESS_TOKEN_EXPIRE_MINUTES=1440`

---

### Step 4: Download and Verify Local Vision Model
Ensure the Ollama application is running, then pull the Gemma 3:4B vision model:
```powershell
ollama pull gemma3:4b
```
Verify that the model is ready:
```powershell
ollama list
```
*(You should see `gemma3:4b` listed in the output).*

---

### Step 5: Install Frontend Dependencies
Open a second PowerShell terminal in the repository root:
```powershell
Set-Location -Path "frontend"

# Copy the frontend environment configuration
Copy-Item -Path ".env.example" -Destination ".env"

# Install Node.js dependencies
npm install
```

---

### Step 6: Start the Development Servers

**Terminal 1 — Start the FastAPI Backend:**
```powershell
Set-Location -Path "backend"
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
*FastAPI will start at `http://localhost:8000`. Database tables in `agriscan.db` will initialize automatically on first startup.*

**Terminal 2 — Start the React Frontend:**
```powershell
Set-Location -Path "frontend"
npm run dev
```
*Vite will start at `http://localhost:5173`.*

Open your browser and navigate to **`http://localhost:5173`** to access AgriScan.

---

## 10. Application User Flow

```
[1] Fresh Launch ──► Language Selection Gate (13 Languages)
         │
         ▼
[2] Public Landing Page (LEAF AI Greenhouse)
         │
         ├──► Click "START FREE SCAN" ────────┐
         │                                    │
         ▼                                    ▼
[3] Authenticated Flow                [3] Guest Mode (Frictionless)
    • Sign Up (Name + Mobile + Pass)       • Auto-issued HMAC session
    • Login (JWT Bearer Token)             • 2 Free AI Scans Quota
         │                                    │
         └──────────────────┬─────────────────┘
                            │
                            ▼
[4] Main Dashboard (/dashboard)
    ├──► [Scan Crop] ──────────► Foliar Disease Diagnosis & 0–4 Severity
    ├──► [Soil AI] ────────────► Visible Surface Texture & Crop Matching
    ├──► [AI Doctor] ──────────► Multimodal Chat & Voice Readout
    ├──► [Live Video Call] ────► Real-Time Camera Tele-Advisory
    ├──► [Weather] ────────────► 7-Day Open-Meteo Agricultural Forecasts
    ├──► [Crop Planner] ───────► Soil, District & Seasonal Planning
    ├──► [Growth Calendar] ────► Crop Stages & N-P-K Fertilizer Calculator
    ├──► [Government Schemes] ─► Central & State Welfare Programs
    ├──► [Remedy Locator] ─────► Nearby RSK & Dealer Directory (Map)
    └──► [Assessment Slip] ────► Printable A4 Advisory PDF Report
```

---

## 11. AI Model Architecture & Local Edge Inference

AgriScan leverages **Gemma 3:4B**, an open-weights multimodal vision-language model developed by Google, executed locally through the **Ollama** engine.

```
┌────────────────────────────────────────────────────────┐
│  Foliar / Soil Image (Camera Snap or File Upload)      │
└──────────────────────────┬─────────────────────────────┘
                           │ Multipart HTTP POST
                           ▼
┌────────────────────────────────────────────────────────┐
│  FastAPI Backend Service (/api/diagnose)               │
│  • Session validation & 2-scan quota reservation       │
│  • Aspect ratio normalization via Pillow (PIL)         │
│  • Base64 encoding & agronomic prompt formulation      │
└──────────────────────────┬─────────────────────────────┘
                           │ Local REST HTTP (Port 11434)
                           ▼
┌────────────────────────────────────────────────────────┐
│  Ollama Engine (`gemma3:4b`)                           │
│  • Visual feature extraction (chlorosis, blights, halo)│
│  • Multilingual disease pathology reasoning            │
│  • Structured JSON response parsing                    │
└──────────────────────────┬─────────────────────────────┘
                           │ Typed Response
                           ▼
┌────────────────────────────────────────────────────────┐
│  AgriScan Assessment Engine                            │
│  • 0–4 Severity Grade verification                     │
│  • Dual organic & chemical phytosanitary mapping       │
│  • Dynamic 13-language translation & speech synthesis  │
│  • Quota deduction (atomic finalization)               │
└────────────────────────────────────────────────────────┘
```

### Key AI Architecture Principles:
- **Local Edge Inference:** Photographs are processed strictly on the local machine (`127.0.0.1:11434`). No farmer images are uploaded to external tracking servers.
- **Offline Capable:** Foliar and soil diagnosis operates entirely without an active internet connection once the model is pulled into Ollama.
- **Zero Hallucination Guardrails:** If foliage is healthy, the system strictly suppresses curative chemical recommendations. For soil analysis, exact chemical NPK values are not guessed; physical lab testing is explicitly advised.

---

## 12. User Interface & Screenshots

The AgriScan user interface features a custom dark-green and lime-green glassmorphic agricultural theme with responsive layouts:

| Interface | Description |
| :--- | :--- |
| **Language Selection Gate** | Clean 13-language selection grid with native script labels and audio pronunciation previews. |
| **Public Landing Page** | LEAF AI greenhouse hero design featuring a liquid navigation dock and responsive feature cards. |
| **Farmer Signup & Login** | Streamlined mobile-first registration requiring only Name, Mobile Number, and Password. |
| **Farmer Dashboard** | Comprehensive agricultural dashboard with Quick Scan cards, Outbreak Alerts, and recent scans. |
| **Crop Leaf Scanner** | Dual-mode capture interface supporting live camera viewfinders and file uploads with progressive steps. |
| **Disease Diagnosis View** | Objective visual severity gauge (0–4), observed symptom checklist, and separated organic vs chemical care. |
| **AI Agro-Doctor Chat** | Multilingual chat interface supporting image attachments, agronomic context retention, and speech playback. |
| **Live AI Video Call** | Real-time camera tele-advisory analyzing streaming video frames with spoken guidance. |
| **Crop Planner & Soil AI** | Soil texture analysis, crop suitability matching, irrigation guides, and seasonal planning. |
| **Weather & Climate Updates** | Live Open-Meteo agrometeorological data with 7-day agricultural forecasts across Indian districts. |
| **Guest Quota Limit Modal** | Non-intrusive modal showing 2/2 scans used, with options to Sign Up, Log In, or navigate **Back to Home**. |
| **Printable Assessment Slip** | Professional A4 printable advisory report with specimen photo thumbnail, severity rating, and care steps. |

---

## 13. API Documentation

When the FastAPI backend is running, interactive API documentation is available at:
- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

### Core API Endpoints

| Method | Endpoint | Description |
| :---: | :--- | :--- |
| `POST` | `/api/diagnose` | Uploads foliar/soil photo; verifies quota; returns structured diagnosis & care |
| `GET` | `/api/guest/quota` | Returns current guest quota usage (`used`, `limit`, `remaining`) |
| `POST` | `/api/guest/claim` | Claims guest diagnosis reports into newly authenticated farmer account |
| `POST` | `/api/chat` | Multimodal chat consultation with support for image attachments |
| `POST` | `/api/video-call` | Analyzes live camera video frame and returns spoken advisory |
| `POST` | `/api/users/signup` | Registers new farmer account with hashed credentials |
| `POST` | `/api/users/login` | Authenticates farmer and issues signed JWT bearer token |
| `GET` | `/api/users/profile/{id}` | Retrieves farmer profile and agricultural preferences |
| `GET` | `/api/history` | Fetches isolated diagnosis history for the authenticated farmer |
| `DELETE`| `/api/history/{id}` | Deletes a specific diagnosis record belonging to the authenticated farmer |
| `GET` | `/api/weather` | Returns live Open-Meteo agrometeorological data for district coordinates |
| `GET` | `/api/calendar/stages` | Returns weekly crop growth stages and management recommendations |
| `POST` | `/api/calendar/calculate-dosage` | Computes indicative N-P-K fertilizer requirements based on land acreage |
| `GET` | `/api/schemes` | Lists verified central and state agricultural welfare schemes |
| `POST` | `/api/tankmix/check` | Checks pesticide tank mix combinations against safety compatibility rules |
| `GET` | `/api/dealers` | Returns directory of nearby certified agricultural input dealers and RSKs |

---

## 14. Automated Testing & Verification

AgriScan maintains an automated backend test suite and production build verification.

### Run Backend Unit Tests
From the `backend/` directory with the virtual environment activated:
```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

### Verified Test Suite Breakdown:
- **`test_guest_quota.py`**: **16/16 tests passing** (2-free-scans ceiling, 180s inference lease protection, text-chat quota exemption, weather exemption, non-plant image rejection safety, non-destructive account claiming).
- **`test_farmer_signup.py`**: **9/9 tests passing** (mobile number normalization, duplicate prevention, Indian script name validation, optional crop/state registration).
- **`test_account_history_and_weather.py`**: **4/4 tests passing** (strict tenant isolation, 403 cross-user protection, live Open-Meteo weather integration).
- **`test_multilingual_chat_and_soil.py`**: **15/15 tests passing** (13-language matrix, non-plant safety guardrails, multimodal chat attachments, soil surface analysis).
- **`test_visual_severity_and_organic_care.py`**: **9/9 tests passing** (severity grades 0–4, dual organic/chemical care separation, healthy foliage pesticide suppression).
- **`test_teammate_features.py`**: **5/5 tests passing** (authentication, weather endpoints, growth calendar, government schemes, tank mix validator).
- **`test_startup_and_routes.py`**: **3/3 tests passing** (router imports, symbol integrity, FastAPI lifespan).

> **Total Verified Tests:** **105 automated unit tests** covering backend endpoints, security rules, and business logic.

### Run Frontend Production Build
From the `frontend/` directory:
```powershell
npm run build
```
*Output: Production bundle compiles cleanly via Vite with zero syntax errors.*

---

## 15. Android Mobile Application (Capacitor)

AgriScan incorporates **Capacitor 8.5.2** to package the application as a native Android package (`org.agriscan.app`).

```
Mobile Architecture Overview:
┌────────────────────────────────────────────────────────┐
│  Android Mobile Application (Capacitor / Android Studio)│
│  • Native Camera API Integration                       │
│  • X-AgriScan-Mobile-Session Platform Adapter          │
│  • Touch-optimized bottom navigation dock              │
└──────────────────────────┬─────────────────────────────┘
                           │ HTTPS / REST API
                           ▼
┌────────────────────────────────────────────────────────┐
│  FastAPI Backend (Hosted or Local Server)              │
│  • Ollama Gemma 3 Vision Engine                        │
│  • Open-Meteo Weather Service                          │
└────────────────────────────────────────────────────────┘
```

- **Current Status:** The repository contains the complete `@capacitor/android` integration in `frontend/android/` with AndroidManifest, Gradle build wrappers, and MainActivity configured. A pre-compiled demonstration APK (`AgriScan.apk`) is present in the repository root.
- **Future Milestone:** Full packaging, splash screen assets, APK/AAB release build generation with production keystore signing, and Google Play Store compliance testing.

---

## 16. Honest Technical Limitations

For transparency and academic evaluation, users and reviewers should note the following operational boundaries:

1. **Provisional Guidance:** Visual AI diagnosis provides decision-support observations. It is not an official statutory phytosanitary certificate or a replacement for laboratory PCR pathology testing.
2. **Soil Surface Observation Boundary:** Surface photograph analysis can only estimate physical texture (e.g., loamy, clayey) and visible moisture; exact soil pH, nitrogen, phosphorus, and potassium levels require physical wet-chemistry soil testing at a soil testing laboratory.
3. **Hardware Inference Latency:** Running local Gemma 3:4B on standard CPU hardware may take 15 to 45 seconds per diagnosis. Machines with dedicated NVIDIA GPUs (CUDA) or Apple Silicon (Metal) will experience significantly faster inference (<3 seconds).
4. **Speech Synthesis Platform Variance:** Regional voice readouts rely on voice packs installed on the host operating system or browser. If a device lacks voice data for a specific language (e.g., Assamese or Odia), text will be displayed without audio playback.
5. **Weather Forecast Nature:** Weather data is provided through Open-Meteo numerical weather prediction models; localized microclimate variations may differ from regional forecasts.

---

## 17. Security, Data Privacy & Ethical AI Guidelines

- **Zero Cloud Photo Transmission:** All foliar and soil images are processed strictly on the local machine (`127.0.0.1:11434`), preserving farmer data privacy and eliminating external surveillance.
- **Cryptographic Authentication:** Password storage utilizes PBKDF2-HMAC-SHA256 with cryptographically random per-user salts. Sessions are protected via signed JWT bearer tokens.
- **Tamper-Proof Guest Quota:** Guest sessions are anchored by HMAC-SHA256 signatures stored in `HttpOnly` cookies, preventing unauthorized quota manipulation.
- **Responsible Agricultural Guidance:** AgriScan strictly suppresses curative chemical pesticides when healthy foliage is detected. Assessment reports avoid fabricated institutional seals, providing transparent, science-based decision support.

---

## 18. Contributors

- **Akshith Peri** ([@AkshithPeri7](https://github.com/AkshithPeri7)) — Full-Stack Architecture, Edge AI Vision Integration, Multilingual Localization, and System Engineering.
- **Academic Collaborators & Teammates** — Agro-meteorological research, scheme cataloging, and field validation.

---

## 19. License

An explicit open-source license decision is currently pending for this project. All rights are reserved by the authors until an official open-source license (such as Apache 2.0 or MIT) is formally designated.

---

## 20. Acknowledgements

We gratefully acknowledge the open-source tools, models, and data services that make AgriScan possible:
- **[Ollama](https://ollama.ai)** for the local LLM and vision model runtime.
- **[Google DeepMind](https://github.com/google-deepmind)** for the Gemma 3 open model family.
- **[Open-Meteo](https://open-meteo.com)** for providing free, reliable, non-commercial meteorological APIs.
- **[Leaflet](https://leafletjs.com)** and **[Lucide Icons](https://lucide.dev)** for interactive mapping and accessible UI iconography.
- **Indian Council of Agricultural Research (ICAR)**, **Raitha Samparka Kendras (RSK)**, and **Krishi Vigyan Kendras (KVK)** for standard agricultural extension literature and diagnostic practices.
