# AgriScan Frontend — React & Vite Application

AI-Powered Crop Disease Detection & Treatment Locator web app built for the VTU 5th-Semester CSE Mini Project.

---

## 🛠 Technology Stack

- **Framework**: React 18 + Vite
- **Routing**: React Router v6
- **Styling**: Vanilla CSS Design System with CSS Custom Properties (Theme tokens)
- **Map & Spatial UI**: Leaflet & OpenStreetMap
- **Icons**: Lucide React
- **Audio TTS**: Web Speech API (`speechSynthesis`)
- **Camera Capture**: `navigator.mediaDevices.getUserMedia` + File Upload Fallback

---

## 🎨 Design System

- **Background**: `#EEF2E6` (Pale Sage)
- **Ink**: `#22301C`
- **Leaf Green**: `#5B7A3A` / `#3F5828`
- **Rust Accent (Alert / Disease)**: `#B5501C`
- **Gold Accent (Secondary / Treatment)**: `#C99A2E`
- **Card Surface**: `#FBFAF4`
- **Dark Mode**: Supported natively via `prefers-color-scheme` and manual light/dark switcher toggle
- **Typography**:
  - Headlines: `'Fraunces'` (serif)
  - Body & UI: `'IBM Plex Sans'` (sans-serif)

---

## 📱 Supported Screens

1. **Language Gate (`/`)**:
   - 13 Indian languages in native script (English, ಕನ್ನಡ, हिन्दी, தமிழ், తెలుగు, മലയാളം, मराठी, ગુજરાતી, ਪੰਜਾਬੀ, বাংলা, ଓଡ଼ିଆ, অসমীয়া, اردو).
   - Selection persists in `localStorage` and can be reopened anytime via the navbar globe icon.
2. **Home (`/`)**:
   - Active Crop Picker (8 crops: Tomato, Potato, Maize, Rice, Cotton, Chilli, Wheat, Sugarcane).
   - Outbreak Alert card with regional disease advisory.
   - Quick Scan trigger and recent scans list with instant review.
3. **Scan (`/scan`)**:
   - Live camera capture with leaf framing viewfinder.
   - Fallback file drag-and-drop / file upload.
   - Pre-packaged sample leaf selector for instant one-click testing.
   - Animated neural scanline overlay communicating disease analysis progress.
4. **Diagnose (`/diagnose`)**:
   - Disease name in English + native script, Latin botanical name.
   - Precision SVG Confidence Ring gauge.
   - Severity pill (High / Medium / Low).
   - Organic vs Chemical treatment toggle with rich step, dosage, and precaution cards.
   - **"Listen" Button**: Audio speech synthesis in local language.
   - Cultural prevention & crop rotation guidelines.
5. **Locate (`/locate`)**:
   - Geolocation-based query returning nearby Raitha Samparka Kendras (RSK), KVKs, and certified agro-dealers sorted by distance.
   - Interactive Leaflet map with colored markers and popups.
   - Search by district and radius slider (15 km - 100 km).
   - One-tap phone calling (`tel:`) and Google Maps driving directions.
6. **History (`/history`)**:
   - Historical scan records log with disease tags, dates, confidence scores, and notes.
   - Filter by crop and search by disease.
7. **Chat & Video Call (`/chat`)**:
   - Text chat with AgriScan Virtual Crop Doctor.
   - Suggested agronomic question chips.
   - **Live Video Call Mode**: Fullscreen AR viewfinder with camera stream, bounding-box reticle, telemetry status, and instant prescription generation.

---

## 🚀 Getting Started

### 1. Install Dependencies
```bash
cd frontend
npm install
```

### 2. Configure Environment
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Default configuration:
```env
VITE_API_BASE_URL=http://localhost:8000/api
```

### 3. Start Development Server
```bash
npm run dev
```
Open [http://localhost:5173](http://localhost:5173) in your browser.

### 4. Build for Production
```bash
npm run build
```
The optimized bundle will be created under `frontend/dist/`.
