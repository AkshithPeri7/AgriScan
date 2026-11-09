# 🌿 AgriScan — AI-Powered Crop Disease Detection & Treatment Locator

> **VTU 5th-Semester CSE Mini Project**  
> An intelligent agricultural diagnostic system tailored for Indian farmers, delivering instant leaf disease identification, multi-language audio prescriptions across 13 Indian languages, PostGIS-powered geospatial navigation to Raitha Samparka Kendras (RSK) and Krishi Vigyan Kendras (KVK), and live tele-advisory.

---

## 🏛 System Architecture & Critical Structure

The project strictly adheres to a decoupled two-tier architecture with **zero shared code** between frontend and backend:

```mermaid
graph TD
    subgraph Frontend ["/frontend (React + Vite)"]
        UI["7 Screens: Language Gate, Home, Scan, Diagnose, Locate, History, Chat"]
        Theme["Vanilla CSS Design System (Sage/Leaf/Rust/Gold)"]
        Audio["Web Speech API (TTS in 13 Languages)"]
        LeafletMap["Leaflet GIS Map & Geolocation"]
        AR["AR Live Video Tele-Diagnosis"]
    end

    subgraph Backend ["/backend (Python FastAPI)"]
        Router["FastAPI REST Endpoints (/api)"]
        Inference["ML Inference Engine (Stubbed / TFLite-Ready)"]
        GeoService["PostGIS ST_DWithin & ST_Distance Spatial Engine"]
        i18n["13 Native JSON String Tables (/i18n)"]
        Knowledge["ICAR Treatment Catalog (Organic & Chemical)"]
    end

    subgraph Database ["PostgreSQL + PostGIS"]
        Tables[("crops • diseases • treatments • dealers • scans • users")]
    end

    UI -->|REST HTTP API| Router
    Router --> Inference
    Router --> GeoService
    Router --> i18n
    Router --> Knowledge
    GeoService --> Database
    Knowledge --> Database
```

---

## 📁 Repository Directory Structure

```
mini project/
├── backend/                  # Python FastAPI API Service
│   ├── app/
│   │   ├── api/              # Route modules (/diagnose, /diseases, /dealers, /chat, etc.)
│   │   ├── models/           # SQLAlchemy models (crops, diseases, treatments, dealers, scans)
│   │   ├── schemas/          # Pydantic v2 validation models
│   │   ├── services/         # Spatial queries, translation loader, agronomic knowledge
│   │   ├── ml/               # Model loading wrapper (MobileNet/EfficientNet TFLite stub)
│   │   ├── i18n/             # 13 Native language JSON dictionaries
│   │   ├── config.py         # App settings & CORS configuration
│   │   ├── database.py       # SQLAlchemy engine & session factory
│   │   ├── seed_data.py      # Seeds 8 crops, remedies, and 15 Karnataka RSKs/KVKs
│   │   └── main.py           # FastAPI entrypoint with CORS & lifespan events
│   ├── alembic/              # Alembic migrations directory
│   ├── alembic.ini           # Alembic config
│   ├── requirements.txt      # Python dependencies
│   ├── .env.example          # Template environment file
│   └── README.md             # Backend detailed documentation
│
├── frontend/                 # React Web Application (Vite)
│   ├── src/
│   │   ├── screens/          # 7 Core Screens:
│   │   │   ├── LanguageGate  # 13 Indian languages in native script
│   │   │   ├── Home          # Active crop picker, outbreak alert, recent scans
│   │   │   ├── Scan          # Camera capture, file upload, sample leaf tester
│   │   │   ├── Diagnose      # Confidence ring, severity, organic/chemical toggle, audio TTS
│   │   │   ├── Locate        # Interactive Leaflet map, GPS, nearby RSK/KVK dealer list
│   │   │   ├── History       # Field diagnosis log with search & crop filters
│   │   │   └── Chat          # AI Crop Doctor with Live Video Call AR mode
│   │   ├── components/       # Reusable UI widgets (ConfidenceRing, TreatmentCard, SpeechButton, etc.)
│   │   ├── theme/            # Design system tokens (Fraunces serif, IBM Plex Sans, Pale Sage palette)
│   │   ├── context/          # AppContext (active crop, language, persisted state)
│   │   ├── i18n/             # Multilingual loader with bundled local fallback
│   │   ├── api/              # Fetch wrappers for each backend endpoint
│   │   ├── App.jsx           # Main application routing
│   │   └── main.jsx          # React DOM mounting
│   ├── index.html            # HTML shell with Google Fonts & Leaflet styles
│   ├── vite.config.js        # Vite build & dev server config
│   ├── package.json          # Node dependencies
│   ├── .env.example          # Template environment file
│   └── README.md             # Frontend detailed documentation
│
└── README.md                 # Project Overview & Execution Guide (this file)
```

---

## ⚡ Quick Start: Running Both Halves Together Locally

### Step 1: PostgreSQL & PostGIS Setup
Make sure PostgreSQL is installed. In your PostgreSQL terminal (`psql` or pgAdmin):
```sql
-- 1. Create the AgriScan database
CREATE DATABASE agriscan;

-- 2. Connect to the database
\c agriscan

-- 3. Enable the PostGIS spatial extension
CREATE EXTENSION IF NOT EXISTS postgis;
```

> **Note for Local Testing without PostgreSQL**: The backend includes automatic SQLite fallback (`sqlite:///./agriscan.db`). If PostgreSQL is not configured immediately, the backend still runs, seeds, and calculates distances via the Haversine formula without crashing!

---

### Step 2: Start the Backend Service
Open a terminal in the root folder:
```bash
# 1. Move to backend directory
cd backend

# 2. Create and activate a Python virtual environment
python -m venv venv

# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# Linux / macOS:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy environment variables
cp .env.example .env
# (Optional: edit .env to adjust DATABASE_URL if your Postgres password differs)

# 5. Populate initial crops & Karnataka agro-dealers
python -m app.seed_data

# 6. Run the FastAPI development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
- **Backend API Base**: `http://localhost:8000/api`
- **Interactive Swagger Documentation**: `http://localhost:8000/docs`
- **Health Check**: `http://localhost:8000/api/health`

---

### Step 3: Start the Frontend React Web App
Open a second terminal:
```bash
# 1. Move to frontend directory
cd frontend

# 2. Install Node dependencies
npm install

# 3. Copy environment variables
cp .env.example .env

# 4. Start Vite development server
npm run dev
```
Open **[http://localhost:5173](http://localhost:5173)** in your browser!

---

## 📱 The 7 Application Screens

| Screen | Priority | Core Functionality |
|---|---|---|
| **1. Language Gate** | P0 | Grid of 13 Indian languages in native script (`English`, `ಕನ್ನಡ`, `हिन्दी`, `தமிழ்`, `తెలుగు`, `മലയാളം`, `मराठी`, `ગુજરાતી`, `ਪੰਜਾਬੀ`, `বাংলা`, `ଓଡ଼ିଆ`, `অসমೀয়া`, `اردو`). Persists in `localStorage` and reopens via navbar globe icon. |
| **2. Home** | P1 | Tappable 8-crop picker (Tomato, Potato, Maize, Rice, Cotton, Chilli, Wheat, Sugarcane) setting active crop app-wide; regional disease outbreak alert card; quick scan CTA; recent scans list. |
| **3. Scan** | P2 | Browser camera capture (`getUserMedia`) with viewfinder reticle, file upload/drag & drop fallback, sample leaf tester, and animated scanning beam. Posts to `POST /api/diagnose`. |
| **4. Diagnose** | P3 | Pathogen identification, animated SVG confidence ring, severity pill, organic vs chemical treatment toggle cards, audio prescription playback via Web Speech API (`speechSynthesis`), and cultural prevention guidelines. |
| **5. Locate** | P4 | Browser GPS geolocation querying `GET /api/dealers`. Interactive Leaflet map with colored markers for RSKs, KVKs, and agro-dealers; radius filter; direct phone dialing (`tel:`) and Google Maps directions. |
| **6. History** | P5 | Historical scan registry fetched from `GET /api/history`. Crop filtering, pathogen search, and tap-to-reinspect prescription. |
| **7. AI Chat & Video Call** | P6 | Natural agricultural conversational assistant against `POST /api/chat` with **Speech-to-Text dictation**, **Voice Note audio clips with in-bubble playback**, Text-to-Speech audio readouts, and **Gemini Live AI Video Call Mode** (`POST /api/video-chat`) streaming live camera frames with hands-free voice consultation and floating captions HUD. |

---

## 🎨 Design System & Palette

- **Pale Sage Background**: `#EEF2E6`
- **Deep Botanical Ink**: `#22301C`
- **Leaf Green**: `#5B7A3A` & `#3F5828`
- **Rust Accent (Alerts / Severity)**: `#B5501C`
- **Gold Accent (Secondary / Remedies)**: `#C99A2E`
- **Card Surface**: `#FBFAF4`
- **Typography**:
  - Headings: `'Fraunces'` (classic editorial serif)
  - Body & UI: `'IBM Plex Sans'` (crisp technical sans-serif)
- **Dark Mode**: Automatically respects OS preference and provides a manual toggle in the navigation header.

---

## 🔬 ML & LLM Integration (How to Swap Stubs)

Both ML and LLM integrations are clearly separated and marked with TODO stubs:

### 1. Swapping in the Real Crop Disease Model
- File: [`backend/app/ml/inference.py`](file:///c:/Users/akshi/OneDrive/Desktop/mini%20project/backend/app/ml/inference.py)
- Search for: `# TODO: replace with real model`
- To swap in your trained TFLite or ONNX model:
  1. Export your model from Google Colab / Kaggle as `crop_disease_model.tflite`.
  2. Place it under `backend/app/ml/models/`.
  3. Uncomment the TensorFlow Lite interpreter loader in `CropDiseaseModel.__init__` and the tensor feed in `predict()`.

### 2. LLM Tele-Advisory & Gemini Live Multimodal Video AI
- Files: [`backend/app/services/llm_service.py`](file:///c:/Users/akshi/OneDrive/Desktop/mini%20project/backend/app/services/llm_service.py) & [`backend/app/api/chat.py`](file:///c:/Users/akshi/OneDrive/Desktop/mini%20project/backend/app/api/chat.py)
- **Zero-Setup Local Mode**: By default, runs a local agronomic dialogue engine and image color/lesion analyzer that parses video frames, detects chlorosis and necrotic spot margins, and speaks back in natural language without requiring any external API key.
- **Connecting Google Gemini (Optional)**: Whenever the developer or administrator wants to enable real Google Gemini 1.5/2.0 Flash:
  Add `GEMINI_API_KEY=AIzaSy...` in `backend/.env`. The backend automatically detects the key on startup and upgrades all conversations and live video frames to Google Gemini Multimodal AI! End-users never have to supply an API key.

---

## 🎓 VTU Project Deliverables Checklist

- [x] Strict `/backend` and `/frontend` folder separation with independent configs
- [x] Python 3.11+ FastAPI service with SQLAlchemy 2.0 and Pydantic v2
- [x] PostGIS spatial queries (`ST_DWithin`, `ST_Distance`) with 15 Karnataka demo dealers
- [x] Seeded treatment knowledge base for 8 crops (Organic + Chemical cures)
- [x] Multilingual support across 13 Indian languages (with native script JSONs)
- [x] React 18 + Vite frontend with mobile-first Vanilla CSS design system
- [x] Web Speech API text-to-speech voice prescription
- [x] Leaflet map integration with custom dealer pins
- [x] Live Video Call AR mode with real-time detection bounding box simulation
- [x] Clean architectural stubs ready for trained ML model and LLM integration
