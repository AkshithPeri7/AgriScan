import React, { useState, useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { fetchCropRecommendations } from '../api/client';
import { speakTextUniversal, stopAllSpeech } from '../utils/speech';
import {
  getLocalizedState,
  getLocalizedDistrict,
  getLocalizedSoilTexture,
  getLocalizedMonth,
  getLocalizedSeason,
  getLocalizedWaterAvailability,
  getLocalizedCropField,
  getLocalizedWaterNeedLevel,
  localizeDuration,
  localizeSowingWindow
} from '../utils/localizedData';
import { getCropDisplayName } from '../utils/cropNames';
import {
  Compass,
  Droplets,
  Calendar,
  Layers,
  Sparkles,
  RefreshCw,
  Volume2,
  VolumeX,
  MessageSquare,
  CheckCircle2,
  Camera,
  ArrowRight,
  ShieldAlert
} from 'lucide-react';
import './CropPlanner.css';

const INDIAN_STATES = [
  'Karnataka',
  'Andhra Pradesh',
  'Telangana',
  'Maharashtra',
  'Tamil Nadu',
  'Punjab',
  'Uttar Pradesh',
  'Madhya Pradesh',
  'Gujarat',
  'Rajasthan',
  'Haryana',
  'Bihar',
  'West Bengal',
  'Odisha',
  'Assam',
  'Kerala'
];

const DISTRICTS_MAP = {
  'Karnataka': ['Bengaluru Rural', 'Belagavi', 'Dharwad', 'Mysuru', 'Mandya', 'Raichur', 'Shivamogga', 'Vijayapura'],
  'Andhra Pradesh': ['Anantapur', 'Guntur', 'Kurnool', 'Krishna', 'Chittoor'],
  'Telangana': ['Warangal', 'Nalgonda', 'Khammam', 'Karimnagar', 'Rangareddy'],
  'Maharashtra': ['Nashik', 'Pune', 'Ahmednagar', 'Solapur', 'Nagpur', 'Amravati'],
  'Tamil Nadu': ['Coimbatore', 'Madurai', 'Thanjavur', 'Salem', 'Dindigul'],
  'Punjab': ['Ludhiana', 'Amritsar', 'Bathinda', 'Patiala', 'Jalandhar'],
  'Uttar Pradesh': ['Varanasi', 'Lucknow', 'Kanpur', 'Agra', 'Prayagraj'],
  'Madhya Pradesh': ['Bhopal', 'Indore', 'Jabalpur', 'Gwalior', 'Ujjain'],
  'Gujarat': ['Ahmedabad', 'Rajkot', 'Surat', 'Vadodara', 'Junagadh'],
  'Rajasthan': ['Jaipur', 'Jodhpur', 'Kota', 'Bikaner', 'Udaipur'],
  'Haryana': ['Karnal', 'Hisar', 'Rohtak', 'Ambala', 'Kurukshetra'],
  'Bihar': ['Patna', 'Muzaffarpur', 'Gaya', 'Bhagalpur', 'Darbhanga'],
  'West Bengal': ['Burdwan', 'Hooghly', 'Nadia', 'Murshidabad', 'Malda'],
  'Odisha': ['Cuttack', 'Sambalpur', 'Balasore', 'Bhadrak', 'Puri'],
  'Assam': ['Kamrup', 'Nagaon', 'Barpeta', 'Cachar', 'Sonitpur'],
  'Kerala': ['Palakkad', 'Alappuzha', 'Wayanad', 'Thrissur', 'Kottayam']
};

const MONTHS_LIST = [
  { val: 1, name: 'January (Late Rabi / Zaid)', season: 'rabi' },
  { val: 2, name: 'February (Zaid / Summer)', season: 'zaid' },
  { val: 3, name: 'March (Zaid / Summer)', season: 'zaid' },
  { val: 4, name: 'April (Early Summer)', season: 'zaid' },
  { val: 5, name: 'May (Pre-Monsoon / Summer)', season: 'zaid' },
  { val: 6, name: 'June (Kharif / Monsoon)', season: 'kharif' },
  { val: 7, name: 'July (Kharif / Peak Monsoon)', season: 'kharif' },
  { val: 8, name: 'August (Late Kharif)', season: 'kharif' },
  { val: 9, name: 'September (Late Kharif)', season: 'kharif' },
  { val: 10, name: 'October (Rabi / Winter)', season: 'rabi' },
  { val: 11, name: 'November (Rabi / Winter)', season: 'rabi' },
  { val: 12, name: 'December (Late Rabi)', season: 'rabi' }
];

const TEXTURE_OPTIONS = [
  'Loamy',
  'Sandy loam',
  'Clay loam',
  'Clayey',
  'Sandy',
  'Silty',
  'Black / Regur',
  'Red Laterite'
];

const WATER_LEVELS = [
  { val: 'assured', label: 'Assured Irrigation (Canal / Tube well / Drip)' },
  { val: 'limited', label: 'Limited Irrigation (1-2 protective irrigations)' },
  { val: 'rainfed', label: 'Rainfed / Dryland (Monsoon dependent)' }
];

export default function CropPlanner() {
  const { t, selectedLang } = useApp();
  const location = useLocation();
  const navigate = useNavigate();

  // Prefill from navigation state if coming from Soil Scan
  const navState = location.state || {};
  const [selectedState, setSelectedState] = useState(navState.soilState || 'Karnataka');
  const [selectedDistrict, setSelectedDistrict] = useState(navState.soilDistrict || 'Bengaluru Rural');
  const [soilTexture, setSoilTexture] = useState(navState.soilTexture || 'Loamy');
  const [sowingMonth, setSowingMonth] = useState(navState.soilMonth || (new Date().getMonth() + 1));
  const [waterAvailability, setWaterAvailability] = useState(navState.soilWater || 'limited');
  const [intendedCrop, setIntendedCrop] = useState('');

  const [activeTab, setActiveTab] = useState('best'); // 'best' | 'soil' | 'season'
  const [recsData, setRecsData] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);
  const [isSpeaking, setIsSpeaking] = useState(false);

  // Determine season label from selected month
  const currentMonthObj = MONTHS_LIST.find((m) => m.val === Number(sowingMonth)) || MONTHS_LIST[0];
  const currentSeasonLabel =
    currentMonthObj.season === 'kharif'
      ? 'Kharif (Monsoon Season)'
      : currentMonthObj.season === 'rabi'
      ? 'Rabi (Winter Season)'
      : 'Zaid (Summer Season)';

  // Load recommendations on mount and when parameters update
  const loadRecommendations = async () => {
    setIsLoading(true);
    setErrorMsg(null);
    try {
      const data = await fetchCropRecommendations({
        soil_texture: soilTexture,
        state: selectedState,
        district: selectedDistrict,
        planting_month: Number(sowingMonth),
        water_availability: waterAvailability,
        lang: selectedLang
      });
      setRecsData(data);
    } catch (err) {
      console.warn('Crop recommendation error:', err);
      const rawMsg = err?.message || '';
      const localizedFallback = t.planner_server_error_msg || t.weather_server_error_msg || 'Unable to load crop recommendations. Please try again.';
      setErrorMsg(!rawMsg || /cannot connect|agriscan server|failed to fetch|network|unreachable|load failed|timed out|unavailable/i.test(rawMsg) ? localizedFallback : rawMsg);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadRecommendations();
  }, [selectedLang]);

  const handleStateChange = (newState) => {
    setSelectedState(newState);
    const districts = DISTRICTS_MAP[newState] || [];
    if (districts.length > 0) {
      setSelectedDistrict(districts[0]);
    }
  };

  const handleListenRecommendations = () => {
    if (isSpeaking) {
      stopAllSpeech();
      setIsSpeaking(false);
      return;
    }

    const currentList =
      activeTab === 'best'
        ? recsData?.best_matches
        : activeTab === 'soil'
        ? recsData?.suitable_for_soil
        : recsData?.suitable_for_season;

    if (!currentList || currentList.length === 0) return;

    const topThree = currentList.slice(0, 3);
    const cropNames = topThree
      .map((c) => c.crop_name_multilingual?.[selectedLang] || getCropDisplayName(c.crop_id || c.crop_name, selectedLang))
      .join(', ');

    const readout = {
      te: `మీ నేల మరియు సీజన్‌కు అనుకూలమైన ప్రధాన పంటలు: ${cropNames}. విత్తే విధానం మరియు సలహాల కోసం దగ్గరలోని రైతు భరోసా కేంద్రాన్ని సంప్రదించండి.`,
      kn: `ನಿಮ್ಮ ಹೊಲದ ಮಣ್ಣು ಮತ್ತು ಪ್ರಸ್ತುತ ಋತುವಿಗೆ ಸೂಕ್ತವಾದ ಪ್ರಮುಖ ಬೆಳೆಗಳು: ${cropNames}. ಬೀಜೋಪಚಾರ ಮತ್ತು ಕೃಷಿ ಮಾಹಿತಿಗಾಗಿ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರವನ್ನು ಸಂಪರ್ಕಿಸಿ.`,
      hi: `आपकी मिट्टी और इस मौसम के लिए अनुशंसित प्रमुख फसलें हैं: ${cropNames}। विस्तृत बुवाई और पैकेज ऑफ प्रैक्टिसेज के लिए नजदीकी कृषि केंद्र से संपर्क करें।`,
      ta: `உங்கள் மண் மற்றும் பருவத்திற்கு ஏற்ற முக்கிய பயிர்கள்: ${cropNames}.`,
      ml: `നിങ്ങളുടെ മണ്ണിനും സീസണിനും അനുയോജ്യമായ പ്രധാന വിളകൾ: ${cropNames}.`,
      mr: `तुमच्या जमिनीसाठी आणि हंगामासाठी उपयुक्त प्रमुख पिके: ${cropNames}.`,
      gu: `તમારી જમીન અને મોસમ માટે યોગ્ય મુખ્ય પાકો: ${cropNames}.`,
      pa: `ਤੁਹਾਡੀ ਮਿੱਟੀ ਅਤੇ ਮੌਸਮ ਲਈ ਪ੍ਰਮੁੱਖ ਸਿਫ਼ਾਰਸ਼ ਕੀਤੀਆਂ ਫ਼ਸਲਾਂ: ${cropNames}।`,
      bn: `আপনার মাটি ও মৌসুমের জন্য উপযুক্ত প্রধান ফসল: ${cropNames}।`,
      or: `ଆପଣଙ୍କ ମାଟି ଏବଂ ଋତୁ ପାଇଁ ଉପଯୁକ୍ତ ପ୍ରମୁଖ ଫସଲ: ${cropNames}।`,
      as: `আপোনাৰ মাটি আৰু ঋতুৰ বাবে উপযুক্ত প্ৰধান শস্য: ${cropNames}।`,
      ur: `آپ کی مٹی اور موسم کے لیے موزوں اہم فصلیں: ${cropNames}۔`,
      en: `For your ${soilTexture} soil in ${currentSeasonLabel}, top recommended crops are: ${cropNames}. Consult your local agricultural extension center for verified seed varieties.`
    }[selectedLang] || `${getLocalizedSoilTexture(soilTexture, selectedLang)}: ${cropNames}.`;

    setIsSpeaking(true);
    speakTextUniversal(readout, selectedLang, {
      onEnd: () => setIsSpeaking(false),
      onError: () => setIsSpeaking(false)
    });
  };

  const displayedCrops =
    (activeTab === 'best'
      ? recsData?.best_matches
      : activeTab === 'soil'
      ? recsData?.suitable_for_soil
      : recsData?.suitable_for_season) || [];

  return (
    <div className="crop-planner-screen container">
      {/* Header */}
      <div className="planner-header">
        <div className="planner-header-text">
          <h1 className="planner-title">
            🌱 {t.crop_planner_title || 'Intelligent Soil & Seasonal Crop Planner'}
          </h1>
          <p className="planner-subtitle">
            {t.crop_planner_subtitle ||
              'Science-backed crop discovery matching your soil texture, district agronomy, and sowing calendar (ICAR & SAU Guidelines).'}
          </p>
        </div>

        <button
          type="button"
          className="btn-secondary listen-btn"
          onClick={handleListenRecommendations}
          disabled={isLoading || displayedCrops.length === 0}
          title={isSpeaking ? (t.planner_stop_voice || 'Stop Voice') : (t.planner_listen_btn || 'Listen (Audio Advisory)')}
        >
          {isSpeaking ? <VolumeX size={16} /> : <Volume2 size={16} />}
          <span>{isSpeaking ? (t.planner_stop_voice || 'Stop Voice') : (t.planner_listen_btn || 'Listen (Audio Advisory)')}</span>
        </button>
      </div>

      {/* Prefilled from Soil Scan Notification */}
      {navState.fromScan && (
        <div className="planner-scan-prefill-banner">
          <div className="prefill-banner-content">
            <CheckCircle2 size={18} className="text-leaf" />
            <span>
              <strong>{t.prefilled_from_soil_scan || 'Prefilled from recent Soil Scan:'}</strong> {getLocalizedSoilTexture(soilTexture, selectedLang)} • {getLocalizedDistrict(selectedDistrict, selectedLang)}, {getLocalizedState(selectedState, selectedLang)}
            </span>
          </div>
          <button
            type="button"
            className="rescan-link-btn"
            onClick={() => navigate('/scan')}
          >
            <Camera size={14} />
            <span>{t.scan_different_soil || 'Scan different soil'}</span>
          </button>
        </div>
      )}

      {/* Main Grid: Parameters Form (Left) & Crop Recommendations (Right) */}
      <div className="planner-layout-grid">
        {/* Left Column: Farm Location & Soil Parameters */}
        <div className="planner-sidebar-col">
          <div className="card planner-form-card">
            <div className="section-heading">
              <Compass size={17} className="text-leaf" />
              <h3>{t.planner_location_heading || '1. Farm Location'}</h3>
            </div>

            <div className="form-group">
              <label htmlFor="stateSelect">{t.planner_state_label || 'State / Region'}</label>
              <select
                id="stateSelect"
                className="planner-select"
                value={selectedState}
                onChange={(e) => handleStateChange(e.target.value)}
              >
                {INDIAN_STATES.map((s) => (
                  <option key={s} value={s}>
                    {getLocalizedState(s, selectedLang)}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="districtSelect">{t.planner_district_label || 'District'}</label>
              <select
                id="districtSelect"
                className="planner-select"
                value={selectedDistrict}
                onChange={(e) => setSelectedDistrict(e.target.value)}
              >
                {(DISTRICTS_MAP[selectedState] || [selectedDistrict]).map((d) => (
                  <option key={d} value={d}>
                    {getLocalizedDistrict(d, selectedLang)}
                  </option>
                ))}
              </select>
            </div>

            <div className="section-heading" style={{ marginTop: '16px' }}>
              <Layers size={17} className="text-leaf" />
              <h3>{t.planner_soil_heading || '2. Soil Characteristics'}</h3>
            </div>

            <div className="form-group">
              <label htmlFor="textureSelect">{t.planner_soil_texture_label || 'Soil Texture'}</label>
              <select
                id="textureSelect"
                className="planner-select"
                value={soilTexture}
                onChange={(e) => setSoilTexture(e.target.value)}
              >
                {TEXTURE_OPTIONS.map((tex) => (
                  <option key={tex} value={tex}>
                    {getLocalizedSoilTexture(tex, selectedLang)}
                  </option>
                ))}
              </select>
              <span className="form-hint">
                {t.need_to_confirm_texture || 'Need to confirm texture? Use the'}{' '}
                <button
                  type="button"
                  className="inline-link-btn"
                  onClick={() => navigate('/scan')}
                >
                  {t.soil_scan_camera || 'Soil Scan Camera'}
                </button>{' '}
                {t.to_inspect_ground || 'to inspect ground.'}
              </span>
            </div>

            <div className="section-heading" style={{ marginTop: '16px' }}>
              <Calendar size={17} className="text-leaf" />
              <h3>{t.planner_farming_conditions || '3. Farming Conditions'}</h3>
            </div>

            <div className="form-group">
              <label htmlFor="monthSelect">{t.planner_sowing_month || 'Planned Sowing Month'}</label>
              <select
                id="monthSelect"
                className="planner-select"
                value={sowingMonth}
                onChange={(e) => setSowingMonth(Number(e.target.value))}
              >
                {MONTHS_LIST.map((m) => (
                  <option key={m.val} value={m.val}>
                    {getLocalizedMonth(m.val, selectedLang)}
                  </option>
                ))}
              </select>
            </div>

            {/* Season Badge */}
            <div className="season-badge-box">
              <span className="season-badge-label">{t.planner_active_season || 'Active Agricultural Season:'}</span>
              <strong className="season-badge-value">{getLocalizedSeason(currentMonthObj.season, selectedLang)}</strong>
            </div>

            <div className="form-group" style={{ marginTop: '12px' }}>
              <label htmlFor="waterSelect">{t.planner_irrigation_label || 'Irrigation / Water Availability'}</label>
              <select
                id="waterSelect"
                className="planner-select"
                value={waterAvailability}
                onChange={(e) => setWaterAvailability(e.target.value)}
              >
                {WATER_LEVELS.map((w) => (
                  <option key={w.val} value={w.val}>
                    {getLocalizedWaterAvailability(w.val, selectedLang)}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="intendedCropInput">{t.planner_prev_crop || 'Previous / Intended Crop (Optional)'}</label>
              <input
                id="intendedCropInput"
                type="text"
                className="planner-input"
                value={intendedCrop}
                onChange={(e) => setIntendedCrop(e.target.value)}
                placeholder={t.planner_intended_crop_placeholder || 'e.g. Potato, Chickpea, Cotton'}
              />
            </div>

            <button
              type="button"
              className="btn-accent-update update-crops-btn"
              onClick={loadRecommendations}
              disabled={isLoading}
            >
              <RefreshCw size={16} className={isLoading ? 'spin-slow' : ''} />
              <span>{isLoading ? (t.planner_calculating || 'Calculating Agronomics...') : (t.planner_update_btn || 'Update Recommendations')}</span>
            </button>
          </div>

          {/* Quick Help Card */}
          <div className="card planner-help-card">
            <h4>💡 {t.planner_why_matters_title || 'Why Soil + Season Matters'}</h4>
            <p>
              {t.planner_why_matters_desc || 'Growing a crop unsuitable for your soil texture can reduce yields by up to 40%. Matching soil moisture retention with seasonal rainfall ensures optimal root aeration and prevents root rot diseases.'}
            </p>
          </div>
        </div>

        {/* Right Column: Crop Recommendations List */}
        <div className="planner-results-col">
          <div className="card planner-results-card">
            {/* Tab Controls */}
            <div className="planner-tabs-bar">
              <button
                type="button"
                className={`planner-tab-btn ${activeTab === 'best' ? 'active' : ''}`}
                onClick={() => setActiveTab('best')}
              >
                <span>⭐ {t.planner_tab_best || 'Best Matches'}</span>
                <span className="tab-count-badge">
                  {recsData?.best_matches?.length ?? 0}
                </span>
              </button>

              <button
                type="button"
                className={`planner-tab-btn ${activeTab === 'soil' ? 'active' : ''}`}
                onClick={() => setActiveTab('soil')}
              >
                <span>🌾 {t.planner_tab_soil || 'For My Soil'}</span>
                <span className="tab-count-badge">
                  {recsData?.suitable_for_soil?.length ?? 0}
                </span>
              </button>

              <button
                type="button"
                className={`planner-tab-btn ${activeTab === 'season' ? 'active' : ''}`}
                onClick={() => setActiveTab('season')}
              >
                <span>🗓️ {t.planner_tab_season || 'For This Season'}</span>
                <span className="tab-count-badge">
                  {recsData?.suitable_for_season?.length ?? 0}
                </span>
              </button>
            </div>

            {/* Error Message */}
            {errorMsg && (
              <div className="planner-error-box">
                <ShieldAlert size={18} className="text-rust" />
                <span>{errorMsg}</span>
              </div>
            )}

            {/* Loading Indicator */}
            {isLoading && (
              <div className="planner-loading-box">
                <RefreshCw size={32} className="spin-slow text-leaf" />
                <p>{t.analyzing_soil_drainage || 'Analyzing soil drainage, thermal units, and ICAR crop calendars...'}</p>
              </div>
            )}

            {/* Empty State */}
            {!isLoading && displayedCrops.length === 0 && !errorMsg && (
              <div className="planner-empty-box">
                <p>{t.no_crops_match || 'No crops match the exact criteria. Try adjusting irrigation or sowing window.'}</p>
              </div>
            )}

            {/* Crop Cards List */}
            {!isLoading && displayedCrops.length > 0 && (
              <div className="crops-list">
                {displayedCrops.map((crop, idx) => {
                  const cropIdentifier = crop.crop_id || crop.crop_name;
                  const localizedName =
                    (selectedLang !== 'en' && crop.localized_name) ||
                    crop.crop_name_multilingual?.[selectedLang] ||
                    getCropDisplayName(cropIdentifier, selectedLang) ||
                    crop.localized_name ||
                    crop.crop_name;
                  const showEnglish = false;
                  const isHighMatch = crop.suitability_score >= 85;
                  const isModMatch = crop.suitability_score >= 70 && crop.suitability_score < 85;
                  const durationVal = localizeDuration(crop.growing_duration_days || crop.duration_days, selectedLang);
                  const reasonVal = getLocalizedCropField(cropIdentifier, 'why_suits_soil', selectedLang, crop.why_suits_soil || crop.reason);
                  const adviceVal = getLocalizedCropField(cropIdentifier, 'soil_prep_advice', selectedLang, crop.soil_prep_advice || crop.agronomic_advice);
                  const seasonVal = getLocalizedCropField(cropIdentifier, 'why_suits_season', selectedLang, crop.why_suits_season);
                  const limitsVal = getLocalizedCropField(cropIdentifier, 'limitations', selectedLang, crop.limitations);
                  const sowingVal = localizeSowingWindow(crop.sowing_window, selectedLang);
                  const waterVal = getLocalizedWaterNeedLevel(crop.water_requirement, selectedLang);
                  const citationVal = crop.source || crop.citation || 'ICAR / KVK Advisory';

                  return (
                    <div key={crop.crop_id || crop.crop_name || idx} className="crop-rec-card">
                      <div className="crop-rec-header">
                        <div className="crop-rec-titles">
                          <strong className="crop-rec-name">{localizedName}</strong>
                          {showEnglish && (
                            <span className="crop-rec-subname">({crop.crop_name})</span>
                          )}
                        </div>

                        <div className="crop-rec-match-pill">
                          <span
                            className={`match-score-badge ${
                              isHighMatch ? 'badge-high' : isModMatch ? 'badge-moderate' : 'badge-marginal'
                            }`}
                          >
                            {crop.suitability_score}% {t.match_score || 'Match'}
                          </span>
                        </div>
                      </div>

                      {/* Agronomic Tag Strip */}
                      <div className="crop-tag-strip">
                        <span className="crop-tag">
                          🗓️ {t.tag_sowing || 'Sowing'}: <strong>{sowingVal || localizeSowingWindow(crop.sowing_window, selectedLang)}</strong>
                        </span>
                        {durationVal && (
                          <span className="crop-tag">
                            ⏱️ {t.tag_duration || 'Duration'}: <strong>{durationVal}</strong>
                          </span>
                        )}
                        <span className="crop-tag">
                          💧 {t.tag_water || 'Water'}: <strong>{waterVal}</strong>
                        </span>
                        {crop.yield_potential && (
                          <span className="crop-tag">
                            🌾 {t.tag_yield || 'Yield'}: <strong>{crop.yield_potential}</strong>
                          </span>
                        )}
                      </div>

                      {/* Rationale & Advice */}
                      <div className="crop-rationale-block">
                        {reasonVal && (
                          <p className="crop-rationale-text">
                            <strong>{t.agronomic_fit || 'Agronomic Fit'}:</strong> {reasonVal}
                          </p>
                        )}
                        {seasonVal && (
                          <p className="crop-rationale-text">
                            <strong>{t.season_label || 'Season'}:</strong> {seasonVal}
                          </p>
                        )}
                        {adviceVal && (
                          <p className="crop-advice-text">
                            <strong>{t.crop_management || 'Crop Management'}:</strong> {adviceVal}
                          </p>
                        )}
                        {limitsVal && (
                          <p className="crop-advice-text" style={{ color: 'var(--ink-secondary)' }}>
                            <strong>⚠️ {t.precautions_heading || t.precautions || 'Precautions'}:</strong> {limitsVal}
                          </p>
                        )}
                      </div>

                      {/* Citation */}
                      <div className="crop-citation-footer">
                        <span>🏛️ {citationVal}</span>
                        <button
                          type="button"
                          className="consult-doctor-btn"
                          onClick={() => navigate('/chat')}
                          title="Ask AI Agro-Doctor about this crop"
                        >
                          <MessageSquare size={13} />
                          <span>{t.ask_ai_doctor || 'Ask AI Doctor'}</span>
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {/* Disclaimer Footer */}
            <div className="planner-disclaimer">
              <p>
                {selectedLang === 'en'
                  ? (recsData?.disclaimer || t.planner_disclaimer_fallback)
                  : (t.planner_disclaimer_fallback || recsData?.disclaimer)}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
