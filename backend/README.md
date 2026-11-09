# AgriScan Backend — FastAPI & PostGIS Service

AI-Powered Crop Disease Detection & Treatment Locator backend service built for the VTU 5th-Semester CSE Mini Project.

---

## 🛠 Technology Stack

- **Framework**: FastAPI (Python 3.11+)
- **Server**: Uvicorn ASGI
- **ORM**: SQLAlchemy 2.0
- **Spatial Database**: PostgreSQL with PostGIS extension (`ST_DWithin`, `ST_Distance`)
- **Data Validation**: Pydantic v2
- **Migrations**: Alembic

---

## 📁 Architecture & Directory Structure

```
backend/
├── app/
│   ├── api/                 # Endpoint route modules
│   │   ├── diagnose.py      # POST /api/diagnose (image upload + ML inference)
│   │   ├── diseases.py      # GET /api/diseases?crop={crop}
│   │   ├── dealers.py       # GET /api/dealers?lat={lat}&lng={lng}&radius_km={n}
│   │   ├── translations.py  # GET /api/translations/{lang_code}
│   │   ├── chat.py          # POST /api/chat (agricultural tele-advisory)
│   │   ├── history.py       # GET /api/history
│   │   └── health.py        # GET /api/health
│   ├── models/              # SQLAlchemy database models
│   │   └── models.py        # crops, diseases, treatments, dealers, scans, users
│   ├── schemas/             # Pydantic v2 validation models
│   │   └── schemas.py
│   ├── services/            # Core business logic
│   │   ├── geo_service.py   # PostGIS spatial queries + Haversine distance
│   │   ├── i18n_service.py  # 13 Indian languages string table loader
│   │   └── knowledge_service.py # Treatment database & chat assistant
│   ├── ml/                  # Machine Learning model wrapper
│   │   └── inference.py     # Crop disease inference stub (TFLite ready)
│   ├── i18n/                # Native script JSON seed files (13 languages)
│   │   ├── en.json, kn.json, hi.json, ta.json, te.json, ml.json, mr.json...
│   │   └── gu.json, pa.json, bn.json, or.json, as.json, ur.json
│   ├── config.py            # Pydantic settings & environment configuration
│   ├── database.py          # Database engine & session maker
│   ├── seed_data.py         # Database seeder (8 crops & 15 Karnataka dealers)
│   └── main.py              # FastAPI app instance with CORS & lifespan events
├── alembic/                 # Database migration scripts
├── alembic.ini              # Alembic config
├── requirements.txt         # Python dependencies
├── .env.example             # Template environment variables
└── README.md
```

---

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.11+
- PostgreSQL 14+ with PostGIS extension (or local SQLite for zero-setup demo testing)

### 2. Setting Up Virtual Environment
```bash
# Navigate to backend folder
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# Linux / macOS:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Database Setup (PostgreSQL + PostGIS)
In your PostgreSQL terminal (`psql`):
```sql
CREATE DATABASE agriscan;
\c agriscan
CREATE EXTENSION IF NOT EXISTS postgis;
```

Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Update your `DATABASE_URL` in `.env`:
```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/agriscan
```
*(Note: If no PostgreSQL server is running, the backend will automatically fall back to `sqlite:///./agriscan.db` so you can test immediately without setup blockers!)*

### 5. Run Database Seeding
```bash
python -m app.seed_data
```
This populates:
- 8 primary crops: Tomato, Potato, Maize, Rice, Cotton, Chilli, Wheat, Sugarcane
- Complete diseases, organic cures, chemical cures, dosages, and prevention tips
- 15 authentic dealers (RSKs, KVKs, and Certified Dealers across Karnataka districts)

### 6. Start the API Server
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
- Interactive Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
- Interactive ReDoc: [http://localhost:8000/redoc](http://localhost:8000/redoc)
- Health Check: [http://localhost:8000/api/health](http://localhost:8000/api/health)

---

## 📡 API Specification

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/diagnose` | Uploads leaf image + crop name; returns pathogen diagnosis, confidence %, severity, organic and chemical remedies |
| `GET` | `/api/diseases?crop={crop}` | Returns full treatment knowledge base entry for the crop |
| `GET` | `/api/dealers?lat={lat}&lng={lng}&radius_km={n}` | PostGIS spatial query returning nearby dealers/RSKs/KVKs sorted by distance |
| `GET` | `/api/translations/{lang_code}` | Full UI string table for 1 of 13 supported languages |
| `GET` | `/api/languages` | List of 13 supported languages in native scripts |
| `POST` | `/api/chat` | Natural agricultural tele-advisory query with history & voice notes |
| `POST` | `/api/video-chat` | **Gemini Live Multimodal Video Mode**: accepts live video frame snapshot (base64) + voice query |
| `GET` | `/api/history` | Past scan history records |
| `GET` | `/api/health` | Service and database health status |

---

## 🧠 Multimodal Vision & LLM Architecture

AgriScan is architected so that **customers never need to supply an API key**:
- **Default Local Mode (Zero-setup)**: The backend runs a high-fidelity local agronomic conversational engine and image color/lesion analyzer that parses video frames, identifies necrotic spot margins and chlorosis, and speaks back in natural language.
- **Google Gemini API Mode**: Whenever you (the developer/server admin) want to plug in real Google Gemini 1.5/2.0 Flash:
  Simply add your key to `backend/.env`:
  ```env
  GEMINI_API_KEY=AIzaSy...your_gemini_key
  LLM_MODEL=gemini-1.5-flash
  ```
  The backend automatically detects the key on startup and seamlessly switches to Google Gemini's live multimodal vision and conversational API for all users!
