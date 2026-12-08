# AgriScan — Multilingual AI-Powered Smart Agriculture Platform

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React + Vite](https://img.shields.io/badge/Frontend-React%2018%20%2B%20Vite%205-61DAFB?logo=react&logoColor=000)](https://react.dev/)
[![Android Capacitor](https://img.shields.io/badge/Android-Capacitor%208.5.2%20(SDK%2036)-3DDC84?logo=android&logoColor=000)](https://capacitorjs.com/)
[![Ollama Gemma 3](https://img.shields.io/badge/Vision%20AI-Ollama%20gemma3%3A4b-111827)](https://ollama.com/)
[![Languages](https://img.shields.io/badge/Languages-13%20Indian%20Scripts%20%2B%20RTL-orange)](#-multilingual-support--13-languages)
[![Crops](https://img.shields.io/badge/Crop%20Registry-17%20Indian%20Crops-22C55E)](#-supported-crops--17-crop-registry)

AgriScan is a cross-platform web and native Android smart-agriculture assistant engineered for Indian farmers. It combines local multimodal leaf & soil computer vision (**Ollama `gemma3:4b`**), regional-language **Text-to-Speech & Speech Recognition**, **Live AI Video Consultation**, exportable **HTML/PDF Diagnosis Reports**, **Open-Meteo Weather & Spray-Window Advisories**, **Soil & Seasonal Crop Planning**, **Fertilizer Calculators**, **Tank-Mix Safety Checks**, **RSK/KVK Dealer Locating**, and **Government Scheme Discovery** across **13 Indian languages**.

---

## 1. Problem Statement

Smallholder farmers frequently face delayed agronomic support, language barriers in technical extension material, and fragmented access to weather, dealer, and subsidy workflows:

- **Delayed Diagnosis:** Subtle foliar symptoms are easily confused across Solanaceous, cereal, pulse, and cash crops, while waiting for field visits risks yield loss.
- **Crop-Hint Bias:** Generic classifiers often force diagnoses to match whatever crop name a user happened to leave selected rather than checking the visual plant morphology.
- **Language & Literacy Barriers:** Agricultural advisories written purely in English fail farmers who read or listen in Kannada, Hindi, Telugu, Tamil, Marathi, Urdu, or regional scripts.
- **Fragmented Tools:** Farmers must switch between unrelated apps for weather forecasts, fertilizer dosage scaling, chemical compatibility, and KVK/RSK contacts.

AgriScan unifies these workflows into a single glassmorphic mobile-first interface running both in browsers and as an installable Android APK (`org.agriscan.app`).

---

## 2. Core Features

- **Hint-Free Two-Stage Crop & Leaf Pathology Assessment + Target Validation Gate:** Validates botanical foliage or genuine soil before diagnosing (`is_plant` / `is_soil` CV + Stage-1 VLM guardrails rejecting desks, keyboards, code monitors/screens, walls, animals, and artificial green objects as `no_target` with localized 13-language prompts; reserves `Unknown Plant` strictly for confirmed botanical specimens with unclear species; guards blurry/insufficient frames cleanly with zero arbitrary `2/4` severity or report actions; unified `0/4–4/4` scoring and live Stage-1 streaming via `POST /api/diagnose/stream`).
- **Soil Image & Seasonal Crop Planner:** Assesses field soil photographs (`leaf` vs `soil` mode) and pairs soil texture, moisture/drainage, district, and sowing season (Kharif, Rabi, Zaid) against curated Indian crop calendars.
- **13-Language UI, Farmer-Name Transliteration & Voice Accessibility:** Instant language switching across 13 scripts (including right-to-left Urdu), deterministic farmer-name transliteration (`farmerName.js`), Web Speech + **Native Android TTS/STT (`AgriScanVoicePlugin.java`)**, and backend `gTTS` / `edge-tts` audio synthesis fallback.
- **Live AI Video Consultation (`VideoCall.jsx`):** Hands-free responsive 6-section desktop & mobile interface (keeps camera, response log, text input, and `End Call`/action bar visible across `1920x1080`–`1024x768`, `80%`–`150%` browser zoom, all themes/RTL scripts, and `320px`–`430px` screens) with turn-by-turn localized audio responses, single-pass `fast_video` synthesis (`~14.4s` warm / `~70.8s` cold unseen frame on CPU), concurrency throttling, single-session lifecycle guarantees, and in-call **View Full Report / Save Report / Save PDF / Share Report** actions.
- **Exportable Farmer Diagnosis Reports:** Unified clinical prescription slip preview (`PrescriptionSlipModal.jsx`) with native Android WebView print/PDF share (`AgriScanReportPlugin.java`) and browser print/download HTML export (`reportExport.js`).
- **Live Meteorological & Spray-Window Advisory (`Updates.jsx`):** Connects to **Open-Meteo** for hourly and 7-day agricultural weather forecasts, spray drift/humidity viability indicators, and district/GPS resolution.
- **Growth Calendar, Fertilizer Calculator, Tank-Mix Checker & KVK/RSK Locator:** Calculates acreage-scaled nutrient/fertilizer schedules, flags chemical tank-mix incompatibilities (e.g., copper + soluble phosphates), searches Indian agricultural schemes (`Schemes.jsx`), and locates nearby Krishi Vigyan Kendras / Raitha Samparka Kendras (`Locate.jsx`).
- **Persistent Farmer Accounts, Explicit Auth States & Guest Privacy:** Explicit auth modes (`initializing` | `public` | `farmer` | `guest`) prevent logging out or switching languages from silently activating Guest Mode (`Logout -> Language Selection -> Public Landing Page`); users opt into Guest Mode explicitly via **Continue as Guest (2 Free Scans)** while preserving server-enforced guest quota across logout (`no_target` and blurry unassessable frames never deduct quota or save to History), canonical SQLite storage (`backend/agriscan.db`), and isolated farmer History.

---

## 3. Supported Crops — 17-Crop Registry

Centralized identically in [cropRegistry.js](frontend/src/utils/cropRegistry.js) and [crop_registry.py](backend/app/services/crop_registry.py):

### Core Dashboard Crops (8)
| # | Crop | Scientific Name | Morphology / Focus |
|---|---|---|---|
| 1 | **Tomato** | *Solanum lycopersicum* | Compound lobed leaflets; early/late blight, Septoria, leaf curl |
| 2 | **Potato** | *Solanum tuberosum* | Pinnate ovate leaflets; early/late blight, viral mosaic |
| 3 | **Maize** | *Zea mays* | Broad cereal blades; northern/southern blight, rust, fall armyworm |
| 4 | **Rice** | *Oryza sativa* | Narrow grass blades; blast, brown spot, bacterial blight, sheath blight |
| 5 | **Cotton** | *Gossypium hirsutum* | Palmate lobed leaves; bollworm/sucking pest damage, angular leaf spot |
| 6 | **Chilli** | *Capsicum annuum* | Smooth ovate leaves; thrips/mite/aphid leaf curl, anthracnose, dieback |
| 7 | **Wheat** | *Triticum aestivum* | Cereal narrow leaves; stripe/leaf/stem rust, powdery mildew |
| 8 | **Sugarcane** | *Saccharum officinarum* | Long fibrous blades; red rot, smut, grassy shoot, rust |

### Extended Crop Planner & AI Registry Crops (9)
| # | Crop | # | Crop | # | Crop |
|---|---|---|---|---|---|
| 9 | **Chickpea** (*Bengal Gram*) | 12 | **Mustard** (*Indian Mustard*) | 15 | **Pigeonpea** (*Red Gram / Arhar*) |
| 10 | **Finger Millet** (*Ragi*) | 13 | **Soybean** | 16 | **Onion** |
| 11 | **Groundnut** (*Peanut*) | 14 | **Pearl Millet** (*Bajra*) | 17 | **Watermelon** |

---

## 4. Multilingual Support — 13 Languages

Verified across frontend [fallback.js](frontend/src/i18n/fallback.js), `frontend/src/i18n/locales/*.json`, and backend `backend/app/i18n/*.json`:

| Code | Language | Native Script | Direction | Voice & Localized Cures |
|---|---|---|---|---|
| `en` | English | English | LTR | Web / Native TTS & STT + Backend Audio |
| `kn` | Kannada | ಕನ್ನಡ | LTR | Native Android TTS/STT + Localized UI & Treatments |
| `hi` | Hindi | हिन्दी | LTR | Native Android TTS/STT + Localized UI & Treatments |
| `ta` | Tamil | தமிழ் | LTR | Native Android TTS/STT + Localized UI & Treatments |
| `te` | Telugu | తెలుగు | LTR | Native Android TTS/STT + Localized UI & Treatments |
| `ml` | Malayalam | മലയാളം | LTR | Native Android TTS/STT + Localized UI & Treatments |
| `mr` | Marathi | मराठी | LTR | Native Android TTS/STT + Localized UI & Treatments |
| `gu` | Gujarati | ગુજરાતી | LTR | Native Android TTS/STT + Localized UI & Treatments |
| `pa` | Punjabi | ਪੰਜਾਬੀ | LTR | Native Android TTS/STT + Localized UI & Treatments |
| `bn` | Bengali | বাংলা | LTR | Native Android TTS/STT + Localized UI & Treatments |
| `or` | Odia | ଓଡ଼ିଆ | LTR | Native Android TTS/STT + Localized UI & Treatments |
| `as` | Assamese | অসমীয়া | LTR | Native Android TTS/STT + Localized UI & Treatments |
| `ur` | Urdu | اردو | **RTL** | Right-to-left mirrored layout + Localized UI & Voice |

---

## 5. Visual Showcase

All screenshots below capture guest-mode UI verification runs with zero personal phone numbers or private farmer accounts exposed:

| Desktop Home Dashboard (English) | Mobile Home Dashboard (English) | Adaptive Android App Icon |
| :---: | :---: | :---: |
| ![Desktop Home](docs/screenshots/home-dashboard-desktop-en.png) | ![Mobile Home](docs/screenshots/home-dashboard-mobile-en.png) | ![App Icon](docs/screenshots/android-app-icon.png) |

| Crop Scanner (Kannada) | Live Weather & Spray Advisory (Kannada) | Soil & Seasonal Crop Planner (Telugu) |
| :---: | :---: | :---: |
| ![Crop Scan](docs/screenshots/crop-scan-kannada.png) | ![Weather Advisory](docs/screenshots/weather-advisory-kannada.png) | ![Crop Planner](docs/screenshots/crop-planner-telugu.png) |

| Government Schemes (Kannada) | Live AI Video Consultation (Telugu) | Mirrored RTL Support (Urdu) |
| :---: | :---: | :---: |
| ![Govt Schemes](docs/screenshots/govt-schemes-kannada.png) | ![Video Call](docs/screenshots/video-call-telugu.png) | ![Urdu RTL](docs/screenshots/urdu-rtl-layout.png) |

---

## 6. System Architecture

```mermaid
flowchart LR
    subgraph Client["Web & Android Clients"]
        WEB["React 18 + Vite 5 SPA<br/>(Desktop & Mobile Responsive)"]
        CAP["Capacitor 8.5.2 Android Shell<br/>(org.agriscan.app, SDK 36)"]
        PLUGINS["Native Java Plugins<br/>AgriScanVoicePlugin (TTS/STT)<br/>AgriScanReportPlugin (HTML/PDF)<br/>WindowInsetsCompat Keyboard Handler"]
        WEB --> CAP --> PLUGINS
    end

    subgraph API["FastAPI Backend (Port 8000)"]
        GW["REST Routers<br/>/diagnose, /chat, /video-call<br/>/weather, /calendar, /tankmix<br/>/dealers, /schemes, /users, /guest"]
        VISION["Vision & Diagnosis Services<br/>LeafDetector + CropRegistry<br/>Two-Stage Vision + Localizer"]
        DB[("SQLite / SQLAlchemy<br/>Users, Scans, Guest Quotas<br/>Crop & Scheme Knowledge")]
        GW --> VISION --> DB
    end

    subgraph External["Local AI & Meteorological Services"]
        OLLAMA["Local Ollama Runtime<br/>gemma3:4b (127.0.0.1:11434)"]
        METEO["Open-Meteo API<br/>Hourly & 7-Day Forecast"]
        AUDIO["gTTS / edge-tts Fallback"]
    end

    Client -- "HTTP /api (Vite Proxy, ADB Reverse, LAN, or HTTPS)" --> GW
    VISION --> OLLAMA
    GW --> METEO
    GW --> AUDIO
```

---

## 7. AI Vision Assessment Pipeline

1. **Image Validation & Botanical Target Detection (`leaf_detector.py`):** Checks image dimensions, blur/exposure telemetry, and leaf vs soil visual cues to reject walls, faces, screenshots, and non-plant objects (`~0.11–0.12s`) without generating fake disease names or treatments.
2. **Adaptive Preprocessing & Conditional Two-Stage Visual Analysis (`llm_service.py` + `vision_diagnosis.py`):**
   - *Preprocessing (`config.py` / `OLLAMA_VISION_MAX_DIM`):* EXIF-normalized `512px` JPEG (`q85`) resize (`~5–29 ms`), preserving small foliar spot/pest detail without extra CPU encoding cost over `384px`.
   - *Stage 1 (Hint-Free):* Evaluates true plant species/morphology and 3-state health independently of the farmer's selected UI dropdown crop hint, streaming an early preview over `POST /api/diagnose/stream`.
   - *Conditional Fast Path vs Stage 2:* When the detected crop matches our curated 17-crop registry with no crop mismatch and unambiguous symptoms, Normal Crop Scan resolves directly with curated ICAR/SAU guidance (`stages_executed = 1`, `~0.13–2.51 ms` care lookup), bypassing the Stage-2 LLM call. When crop mismatch (e.g., Potato selected on Tomato foliage), unidentified species, or conflicting multi-symptom patterns appear, Stage 2 text differential reasoning executes (`stages_executed = 2`).
3. **Structured Response Validation (`schemas.py`):** Validates Pydantic `VisionDiagnosisResult` fields (`crop_identification`, `diagnosis`, `care`, `soil_analysis`), attaches unified `0/4–4/4` visual severity ratings, and eliminates unverified chemical recommendations for inconclusive or healthy specimens.
4. **13-Language Localization (`treatment_localizer.py`):** Translates diagnosis labels, severity badges, preventive practices, organic remedies, and chemical precautions into the user's selected Indian language in `<1 ms`.

---

## 8. Mobile & Native Android Features

Tested on a physical **OnePlus 13** device (`org.agriscan.app`, Capacitor `8.5.2`, `compileSdk 36`, `targetSdk 36`, `minSdk 24`):

- **Native Android Speech (`AgriScanVoicePlugin.java`):** Direct `android.speech.tts.TextToSpeech` and `SpeechRecognizer` bridge respecting regional BCP-47 locales (`kn-IN`, `hi-IN`, `te-IN`, `ta-IN`, `ur-IN`, etc.) with clean cancellation and Web Speech / backend audio fallback (`speech.js`).
- **Native Report Export (`AgriScanReportPlugin.java`):** Generates Android WebView print/PDF jobs and shareable clinical diagnosis HTML reports (`reportExport.js`).
- **Single-Source Keyboard & Viewport Layout:** Configures `SystemBars.insetsHandling = "disable"` in `capacitor.config.json`, `android:windowSoftInputMode="adjustResize"` in `AndroidManifest.xml`, single-source `WindowInsetsCompat` IME padding in `MainActivity.java`, and visual viewport keyboard awareness in `keyboard.js` so forms scroll cleanly without blank green gaps or bottom-nav overlap.
- **Adaptive Launcher Icons & Splash Screens:** Full `mipmap-mdpi` through `mipmap-xxxhdpi` plus `mipmap-anydpi-v26` adaptive foreground/background/monochrome icons and light/dark portrait/landscape splash screens.

---

## 9. Technology Stack

| Layer | Technologies |
|---|---|
| **Backend API** | Python 3.13, FastAPI, Uvicorn, Pydantic v2 (`pydantic-settings`), SQLAlchemy, Alembic |
| **Multimodal AI & Speech** | Ollama (`gemma3:4b` via REST API), optional `google-generativeai`, Pillow, `gTTS`, `edge-tts` |
| **Frontend Web UI** | React `18.3.1`, Vite `5.4.2`, React Router `6.26.2`, Lucide React, Leaflet `1.9.4`, Custom Glassmorphism CSS |
| **Native Android Wrapper** | Capacitor `8.5.2` (`@capacitor/app`, `@capacitor-community/text-to-speech`), Android Gradle `8.14.3`, JDK `21`, SDK `36` |
| **External Weather Data** | Open-Meteo real-time meteorological forecast & geocoding API |
| **Testing & Tooling** | `pytest` (backend API & service suites), Node built-in `node --test` (frontend unit suites), PowerShell automation |

---

## 10. Repository Structure

```text
AgriScan/
├── .env.example                       # Root environment template (no real secrets)
├── .gitignore                         # Excludes .env, *.db, *.apk, venv/, node_modules/, dist/, builds
├── README.md                          # Project documentation
├── docs/
│   └── screenshots/                   # 9 sanitized guest-mode UI & icon screenshots
├── scripts/
│   ├── start-backend.ps1              # Pre-checks Ollama and launches FastAPI on :8000
│   ├── start-web.ps1                  # Starts Vite dev server on :5173
│   ├── connect-phone.ps1              # Runs ADB reverse tcp:8000 (and optional :5173)
│   ├── build-android.ps1              # Auto-detects JDK 21, builds web + Capacitor sync + APK
│   └── install-android.ps1            # Installs app-debug.apk over ADB and forwards port 8000
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── alembic/                       # Database migration configuration
│   ├── app/
│   │   ├── main.py                    # FastAPI app entrypoint, lifespan seeding, CORS middleware
│   │   ├── config.py                  # Pydantic Settings configuration
│   │   ├── database.py                # SQLAlchemy engine & additive non-destructive migrations
│   │   ├── security.py                # PBKDF2-HMAC-SHA256 & HMAC-SHA256 token verification
│   │   ├── api/                       # REST routers (diagnose, weather, calendar, tankmix, users, guest, dealers, schemes, history, audio, diseases, translations, health)
│   │   ├── ai_chat_and_video/         # Agro-Doctor chat router/service, general LLM engine, Video Call service
│   │   ├── services/                  # Crop registry, leaf detector, vision diagnosis, LLM service, treatment localizer, crop planner, guest quota, geo
│   │   ├── i18n/                      # 13 JSON locale catalogs + calendar_i18n.py + schemes_i18n.py
│   │   ├── ml/                        # CropDiseaseModel shared diagnosis adapter
│   │   ├── models/                    # SQLAlchemy ORM models
│   │   └── schemas/                   # Pydantic request/response contracts
│   └── tests/                         # Automated offline & live integration pytest suites
└── frontend/
    ├── .env.example
    ├── capacitor.config.json          # Capacitor App ID (org.agriscan.app) & SystemBars disable config
    ├── vite.config.js                 # Vite /api -> http://127.0.0.1:8000 dev proxy
    ├── package.json
    ├── src/
    │   ├── App.jsx                    # Routes, responsive shell, keyboard manager
    │   ├── api/client.js              # HTTP API client
    │   ├── config/api.js              # Environment-aware API base URL resolver
    │   ├── context/AppContext.jsx     # Auth, guest quota, language, theme, global state
    │   ├── i18n/                      # 13 frontend JSON locale bundles + fallback.js
    │   ├── screens/                   # Home, Scan, Diagnose, Updates, Calendar, CropPlanner, Schemes, Locate, History, Auth, Profile, Settings, LanguageGate, LandingPage
    │   ├── ai_chat_and_video/         # Chat, VideoCall, VideoCallModal, videoCallSession state helpers
    │   ├── components/                # Navbar, Sidebar, AuthModal, GuestLimitModal, PrescriptionSlipModal, TankMixChecker, TreatmentCard, SpeechButton, ConfidenceRing, OutbreakAlert
    │   ├── theme/                     # agriscan-glass.css & design tokens
    │   └── utils/                     # cropRegistry.js, farmerName.js, speech.js, keyboard.js, reportExport.js, localizedData.js
    ├── tests/                         # Node unit tests (cropRegistry, farmerName, videoCallSession)
    └── android/                       # Native Capacitor Android project (Java plugins, manifests, adaptive icons)
```

---

## 11. Prerequisites & First-Time Windows Setup

### Required Tools
1. **Python 3.11+ (tested on 3.13):** Add Python to PATH.
2. **Node.js 18+ (20+ recommended) & npm:** For Vite and Capacitor CLI.
3. **Ollama + `gemma3:4b`:** Install Ollama for Windows, start the runtime, and pull the vision model:
   ```powershell
   ollama pull gemma3:4b
   ```
4. **For Android APK builds only:**
   - **JDK 21** (Eclipse Temurin 21, Microsoft OpenJDK 21, or Android Studio JetBrains Runtime 21).
   - **Android SDK (`compileSdk 36`, Build-Tools, Platform-Tools `adb`)** via Android Studio or SDK Manager.

### Environment & Virtual Environment Setup
```powershell
# 1. Clone repository
git clone https://github.com/AkshithPeri7/AgriScan.git
cd AgriScan

# 2. Generate a cryptographically strong SECRET_KEY for local backend/.env
python -c "import secrets; print(secrets.token_hex(32))"

# 3. Copy backend environment template and paste your generated SECRET_KEY
Copy-Item backend\.env.example backend\.env

# 4. Create Python virtual environment and install backend dependencies
python -m venv backend\venv
.\backend\venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt

# 5. Install frontend Node dependencies
npm install --prefix frontend
```

---

## 12. Running AgriScan Web App Locally

Open two terminals from the repository root:

**Terminal 1 — FastAPI Backend (`http://127.0.0.1:8000`):**
```powershell
.\scripts\start-backend.ps1
```
Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

**Terminal 2 — React + Vite Frontend (`http://localhost:5173`):**
```powershell
.\scripts\start-web.ps1
```
Vite automatically proxies `/api/*` requests to `http://127.0.0.1:8000`.

---

## 13. Building & Running the Android App via USB

### Important Note on JDK 21 vs Java 25
Capacitor `8.5.2` and Android Gradle `8.14.3` **require JDK 21**. If your system default Java is Java 25+, Gradle fails with `Unsupported class file major version 69`. `.\scripts\build-android.ps1` automatically searches standard Windows JDK 21 installations (or honors `JAVA_HOME` when set to JDK 21) without touching your global system default.

### Step-by-Step USB Workflow
1. Enable **Developer Options** and **USB Debugging** on your Android phone, then plug in the USB cable.
2. Start the backend server:
   ```powershell
   .\scripts\start-backend.ps1
   ```
3. Build Vite, sync Capacitor web assets, and compile the debug APK:
   ```powershell
   .\scripts\build-android.ps1
   ```
   Output APK: `frontend\android\app\build\outputs\apk\debug\app-debug.apk`.
4. Install the APK and configure ADB reverse port forwarding (`tcp:8000`):
   ```powershell
   .\scripts\install-android.ps1 -Launch
   ```
5. Whenever you reconnect the USB cable later, re-run the USB bridge without rebuilding:
   ```powershell
   .\scripts\connect-phone.ps1
   ```

---

## 14. Connecting the Android App WITHOUT USB

When disconnecting USB, `127.0.0.1` on the phone refers to the phone itself rather than your laptop. Use either option below:

### Option A — Same Wi-Fi / LAN Development Network
1. Ensure your laptop runs `.\scripts\start-backend.ps1` (listens on `0.0.0.0:8000`) and allow inbound TCP port `8000` in Windows Defender Firewall on private networks.
2. Find your laptop's private IPv4 address (e.g., `192.168.1.50` via `ipconfig`).
3. Set `VITE_API_BASE_URL=http://<YOUR_LAPTOP_LAN_IP>:8000/api` in `frontend\.env` before running `.\scripts\build-android.ps1` (or set custom API URL in `localStorage` `agriscan_api_url`), and add your LAN/Capacitor origin (`http://localhost,capacitor://localhost`) to `CORS_ORIGINS` in `backend\.env`.

### Option B — Public HTTPS Production Deployment
1. Deploy FastAPI + Ollama/vision worker behind a TLS reverse proxy (Nginx, Caddy, Cloudflare Tunnel) at `https://api.yourdomain.example`.
2. Set `ENVIRONMENT=production`, a 64-char random `SECRET_KEY`, and exact allowed origins in `CORS_ORIGINS`.
3. Build the Android bundle with `VITE_API_BASE_URL=https://api.yourdomain.example/api` so mobile devices work anywhere over 4G/5G without a laptop nearby.

---

## 15. Reusable PowerShell Scripts Reference

| Script | Purpose | Key Options |
|---|---|---|
| [start-backend.ps1](scripts/start-backend.ps1) | Pre-flight checks Ollama `gemma3:4b` and launches FastAPI (`0.0.0.0:8000`) | `-Port <int>`, `-Reload` |
| [start-web.ps1](scripts/start-web.ps1) | Installs missing `node_modules` if needed and launches Vite (`:5173`) | `-Port <int>` |
| [connect-phone.ps1](scripts/connect-phone.ps1) | Verifies ADB device connection and maps `adb reverse tcp:8000 tcp:8000` | `-BackendPort <int>`, `-IncludeVite` |
| [build-android.ps1](scripts/build-android.ps1) | Locates JDK 21, runs `npm run build`, `npx cap sync android`, and Gradle `assembleDebug` | `-SkipWebBuild` |
| [install-android.ps1](scripts/install-android.ps1) | Installs `app-debug.apk` over ADB, sets `tcp:8000` bridge, optionally opens app | `-ApkPath <str>`, `-Launch` |

---

## 16. Verified Evaluation & Test Results

All automated checks below were executed on the final repository state:

| Check Suite | Command / Scope | Verified Result | Notes |
|---|---|---|---|
| **Backend Offline Suite (18 files)** | `pytest` ignoring live weather/Ollama scripts (`test_account_history_and_weather.py`, `test_potato_vs_tomato.py`, `benchmark_ollama_speed.py`) | **147 passed, 0 failed** | Clean exit code `0` (`43.69s`); includes target validation gate (`no_target`/screens/desks/unclear), History `422` non-target guard, Conditional Fast Path, mismatch Stage-2 escalation, 13-lang localization, guest quota release & streaming tests |
| **Frontend Unit Tests (5 files)** | `node --test frontend/tests/*.test.mjs` | **25 passed, 0 failed** | Covers explicit auth state/logout preservation, VideoCall assessment gate, crop registry, 13-lang transliteration, Voice/STT, PDF report export, keyboard & severity formatting |
| **Frontend Production Bundle** | `npm run build --prefix frontend` | **1,671 modules built** | Clean exit code `0` (`56.53s`); `dist/index.html` & synced Android Capacitor bundle generated |
| **Target Validation, Auth & Responsive UI Verification** | Headless Chrome checks across `1366x768` & `390x844` mobile + live `gemma3:4b` sequential runs on screens, wooden desks, blurry frames, `tomato leaf.jpg`, `potato leaf.jpeg`, `cotton leaf healthy.jpg`, and `soil.webp` | **All passed; 0 stale cards, 0 auto-guest redirects** | Video Call & Scan clear stale cards on `no_target` (`0` quota deducted); live Ollama accepted Tomato (`2/4`), Potato mismatch (`2/4`), Healthy Cotton (`0/4`), Soil (`success`), and rejected non-plant screens/desks (`0` quota); Logout -> Language Gate -> Landing Page stays `public` until explicit `Continue as Guest` |
| **Android APK Sync & Rebuild** | `.\scripts\build-android.ps1` (Vite build + `npx cap sync android` + JDK `21.0.11` Gradle `assembleDebug`) | **APK rebuilt (`12.59 MB`, 03-12-2026)** | `org.agriscan.app` debug APK generated (`frontend/android/app/build/outputs/apk/debug/app-debug.apk`); physical OnePlus 13 ADB USB install pending device reconnection (`adb devices` empty) |

Earlier physical-device validation on a **OnePlus 13** confirmed native Android TTS/STT, bottom navigation clearance, adaptive launcher icon rendering, HTML/PDF report export, and keyboard resizing without viewport overlap; the latest rebuilt APK awaits physical device reconnection (`adb devices` showed no attached device during this build pass).

---

## 17. Known AI & Model Limitations

- **Local 4B Vision Model Ceilings:** `gemma3:4b` enables offline/local inference on consumer laptops without cloud fees, but subtle visually overlapping foliar patterns (e.g., Wheat brown rust pustules grouped under generic leaf spot/blight in single-pass mode, powdery mildew vs field dust, or small beetles/insects resting on undamaged green foliage) may still require agronomist inspection or return provisional/false-healthy labels.
- **CPU-Only Image Encoding Floor:** On CPU-only hosts (`12th Gen Intel Core i5-1235U`, `size_vram: 0`), encoding a previously unseen `512px` photograph through `gemma3:4b` vision weights requires `~57–75s` (dropping to `~14.4s` when warm / Conditional Fast Path or `fast_video=True`); Conditional Fast Path skips Stage 2 (`~9–25s` warm / `~30–63s` earlier saved) on unambiguous confirmed crops while Stage-1 progressive streaming (`/api/diagnose/stream`) surfaces crop identification and visual severity early.
- **Consistent Visual Severity Scale:** Leaf lesions with clear optical focus are graded `1/4–4/4` even if crop species or causal pathogen stays provisional; `Not assessable` is reserved exclusively for blurry, distant/insufficient-evidence, soil, or non-plant frames (never paired with `Mild`, `Medium`, or `High`).
- **Not a Replacement for Laboratory Plant Pathology:** AI assessments and weather spray advisories are informational decision-support tools only. Always confirm chemical applications and regulatory dosages with a certified **Raitha Samparka Kendra (RSK)** or **Krishi Vigyan Kendra (KVK)** agronomist.

---

## 18. Security & Privacy

- **Password Hashing & Session Tokens:** Passwords are salted and hashed with **PBKDF2-HMAC-SHA256**; API bearer tokens are signed via **HMAC-SHA256** ([security.py](backend/app/security.py)).
- **Environment Hygiene:** Real `.env` files, SQLite `.db` files, database backups, local uploads, and `.apk` binaries are excluded from version control in `.gitignore`. Generate a fresh `SECRET_KEY` before any public deployment.
- **CORS Discipline:** Wildcard `*` origins are automatically stripped from `CORS_ORIGINS` when credentialed browser requests are active ([config.py](backend/app/config.py)).
- **Farmer Data Isolation:** Authenticated scan records are scoped per user ID, and guest scans stay isolated inside signed guest session tokens with server-enforced scan leases.

---

## 19. Troubleshooting Guide

| Issue | Likely Cause | Fix |
|---|---|---|
| `Unsupported class file major version 69` during Gradle build | System `java` is Java 25+ while Gradle 8.14.3 / Capacitor 8 requires JDK 21 | Run `.\scripts\build-android.ps1` (auto-selects JDK 21) or set `$env:JAVA_HOME` to a JDK 21 directory |
| Phone app shows network error when connected by USB | `adb reverse` missing or laptop backend not running on `:8000` | Run `.\scripts\start-backend.ps1` then `.\scripts\connect-phone.ps1` |
| `No authorized Android device detected` in ADB | USB Debugging disabled or RSA prompt unaccepted on phone | Enable Developer Options -> USB Debugging -> replug USB -> tap **Allow** |
| `"Voice synthesis unavailable"` on Android or web | Missing regional TTS voice pack or outdated APK plugins | Install latest APK (`.\scripts\install-android.ps1`); ensure device Android TTS has regional Indian voices or verify backend `/api/audio` access |
| Ollama scan hangs or times out after 120s | `ollama` service stopped, `gemma3:4b` not pulled, or cold CPU swap | Run `ollama pull gemma3:4b`, ensure Ollama is running (`http://127.0.0.1:11434`), wait for warm model load |
| Live Weather shows unavailable | Host offline or DNS blocked for `api.open-meteo.com` | Restore internet connectivity and click **Refresh** on the Weather page |
| Phone cannot reach laptop over Wi-Fi | Windows Firewall blocks port `8000` or wrong `VITE_API_BASE_URL` | Allow TCP `8000` on Private networks, update `frontend\.env` with laptop IPv4, add origin to `backend\.env` `CORS_ORIGINS` |
| Web login / diagnosis fails with CORS error | Accessing frontend on custom port/IP not listed in `CORS_ORIGINS` | Use `http://localhost:5173` (Vite `/api` proxy) or add the frontend origin to `backend\.env` `CORS_ORIGINS` |
| Form fields hidden when Android keyboard opens | Outdated WebView cache or stale Android `MainActivity.java` build | Rebuild clean APK using `.\scripts\build-android.ps1` |
| `No module named pytest` inside `backend\venv` | `pytest` installed in global Python rather than `backend\venv` | Set `$env:PYTHONPATH = "backend;backend\venv\Lib\site-packages"` and run `python -m pytest ...`, or `pip install pytest` in `venv` |

---

## 20. Contributors & Future Enhancements

### Contributors
- **Akshith Peri** ([@AkshithPeri7](https://github.com/AkshithPeri7)) — Lead Full-Stack, AI Vision, Localization & Android Capacitor Architecture
- **Academic Collaborators & Teammates** — Crop Knowledge Cataloging, Field Feature Modules, Schemes/Calendar Research & Multilingual Validation

### Planned Future Enhancements
- On-device quantized TensorFlow Lite / ONNX edge inference for offline disease classification without a laptop Ollama server
- Expanded multi-image symptom angle aggregation and temporal lesion progression tracking across farmer scans
- Live state agricultural mandi price feeds and Push Notification outbreak alerts
- Signed Google Play Android App Bundle (`AAB`) release pipeline

---

*Built with care for sustainable farming and accessible multilingual agri-tech.*
