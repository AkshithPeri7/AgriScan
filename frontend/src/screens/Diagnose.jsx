import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import ConfidenceRing from '../components/ConfidenceRing';
import TreatmentCard from '../components/TreatmentCard';
import SpeechButton from '../components/SpeechButton';
import TankMixChecker from '../components/TankMixChecker';
import PrescriptionSlipModal from '../components/PrescriptionSlipModal';
import { fetchDiseaseKnowledge, fetchCropRecommendations } from '../api/client';
import { getCropDisplayName } from '../utils/cropNames';
import { formatSeverityPill } from '../utils/severityFormat';
import {
  getLocalizedState,
  getLocalizedDistrict,
  getLocalizedSoilTexture,
  getLocalizedWaterNeedLevel,
  localizeSowingWindow,
  getLocalizedSeason
} from '../utils/localizedData';
import {
  MapPin,
  MessageSquare,
  RefreshCw,
  Lightbulb,
  CheckCircle2,
  AlertTriangle,
  Sparkles,
  Compass,
  Droplets,
  Calendar,
  Layers,
  ChevronRight,
  FileDown,
  CalendarDays,
  Home,
  UserPlus,
  LogIn
} from 'lucide-react';
import './Diagnose.css';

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
  'Assam'
];

const DISTRICTS_MAP = {
  'Karnataka': ['Bengaluru Rural', 'Belagavi', 'Dharwad', 'Mysuru', 'Mandya', 'Raichur', 'Shivamogga', 'Vijayapura'],
  'Andhra Pradesh': ['Anantapur', 'Guntur', 'Kurnool', 'Krishna', 'Chittoor'],
  'Telangana': ['Warangal', 'Nalgonda', 'Khammam', 'Karimnagar', 'Rangareddy'],
  'Maharashtra': ['Nashik', 'Pune', 'Ahmednagar', 'Solapur', 'Nagpur', 'Amravati'],
  'Tamil Nadu': ['Coimbatore', 'Madurai', 'Thanjavur', 'Salem', 'Dindigul'],
  'Punjab': ['Ludhiana', 'Amritsar', 'Bathinda', 'Patiala', 'Jalandhar'],
  'Uttar Pradesh': ['Varanasi', 'Lucknow', 'Kanpur', 'Agra', 'Prayagraj']
};

const MONTHS_LIST = [
  { val: 1, name: 'Jan (January)' },
  { val: 2, name: 'Feb (February)' },
  { val: 3, name: 'Mar (March)' },
  { val: 4, name: 'Apr (April)' },
  { val: 5, name: 'May (May)' },
  { val: 6, name: 'Jun (June)' },
  { val: 7, name: 'Jul (July)' },
  { val: 8, name: 'Aug (August)' },
  { val: 9, name: 'Sep (September)' },
  { val: 10, name: 'Oct (October)' },
  { val: 11, name: 'Nov (November)' },
  { val: 12, name: 'Dec (December)' }
];

const WATER_LEVELS = [
  { val: 'abundant', label: 'Abundant (Canal / Perennial Borewell)' },
  { val: 'limited', label: 'Limited (Protective Irrigation)' },
  { val: 'rainfed', label: 'Rainfed (Dryland / Monsoon Only)' }
];

const TEXTURE_OPTIONS = [
  'Loamy',
  'Sandy loam',
  'Clay loam',
  'Clayey',
  'Sandy',
  'Silty',
  'Unknown'
];

export default function Diagnose() {
  const {
    t,
    latestDiagnosis,
    selectedCrop,
    selectedLang,
    chooseCrop,
    cropsCatalog,
    setLatestDiagnosis,
    isGuest,
    guestScanCount,
    guestScansRemaining,
    isGuestLimitReached,
    openGuestLimitModal
  } = useApp();
  const navigate = useNavigate();

  // Active treatment tab: 'organic' or 'chemical'
  const [activeTab, setActiveTab] = useState('organic');
  const [isEditingCrop, setIsEditingCrop] = useState(false);
  const [isRxModalOpen, setIsRxModalOpen] = useState(false);

  // Soil & Crop Recommendations State
  const isSoilMode = latestDiagnosis?.scan_target === 'soil';
  const [soilRecTab, setSoilRecTab] = useState('best'); // 'best' | 'soil' | 'season'
  const [recsData, setRecsData] = useState(latestDiagnosis?.soil?.recommendations || null);
  const [filterState, setFilterState] = useState(latestDiagnosis?.soil?.recommendations?.location_state || 'Karnataka');
  const [filterDistrict, setFilterDistrict] = useState(latestDiagnosis?.soil?.recommendations?.location_district || 'Bengaluru Rural');
  const [filterMonth, setFilterMonth] = useState(latestDiagnosis?.soil?.recommendations?.planting_month || (new Date().getMonth() + 1));
  const [filterWater, setFilterWater] = useState(latestDiagnosis?.soil?.recommendations?.water_availability || 'limited');
  const [activeTexture, setActiveTexture] = useState(latestDiagnosis?.soil?.provisional_texture || 'Loamy');
  const [isUpdatingRecs, setIsUpdatingRecs] = useState(false);

  // Guided Texture-by-Feel Tool State
  const [showGuidedTool, setShowGuidedTool] = useState(false);
  const [ballFormed, setBallFormed] = useState(null); // 'yes' | 'no'
  const [ribbonLength, setRibbonLength] = useState(null); // 'short' | 'medium' | 'long'
  const [feelRub, setFeelRub] = useState(null); // 'gritty' | 'smooth' | 'sticky'

  useEffect(() => {
    if (latestDiagnosis?.soil?.recommendations) {
      setRecsData(latestDiagnosis.soil.recommendations);
      if (latestDiagnosis.soil.recommendations.location_state) setFilterState(latestDiagnosis.soil.recommendations.location_state);
      if (latestDiagnosis.soil.recommendations.location_district) setFilterDistrict(latestDiagnosis.soil.recommendations.location_district);
      if (latestDiagnosis.soil.recommendations.planting_month) setFilterMonth(latestDiagnosis.soil.recommendations.planting_month);
      if (latestDiagnosis.soil.recommendations.water_availability) setFilterWater(latestDiagnosis.soil.recommendations.water_availability);
      if (latestDiagnosis.soil.provisional_texture) setActiveTexture(latestDiagnosis.soil.provisional_texture);
    }
  }, [latestDiagnosis]);

  const handleUpdateRecommendations = async (overrideTexture = null) => {
    setIsUpdatingRecs(true);
    try {
      const data = await fetchCropRecommendations({
        soilTexture: overrideTexture || activeTexture,
        state: filterState,
        district: filterDistrict,
        plantingMonth: filterMonth,
        waterAvailability: filterWater,
        lang: selectedLang
      });
      setRecsData(data);
    } catch (e) {
      console.warn('Failed to update crop recommendations:', e);
    } finally {
      setIsUpdatingRecs(false);
    }
  };

  const getGuidedTextureSuggestion = () => {
    if (ballFormed === 'no') return 'Sandy';
    if (ribbonLength === 'short') {
      if (feelRub === 'gritty') return 'Sandy loam';
      if (feelRub === 'smooth') return 'Silty loam';
      return 'Loamy';
    }
    if (ribbonLength === 'medium') {
      if (feelRub === 'gritty') return 'Sandy clay loam';
      if (feelRub === 'smooth') return 'Silty clay loam';
      return 'Clay loam';
    }
    if (ribbonLength === 'long') {
      if (feelRub === 'gritty') return 'Sandy clay';
      if (feelRub === 'smooth') return 'Silty clay';
      return 'Clayey';
    }
    return null;
  };

  const handleApplyGuidedTexture = (textureName) => {
    setActiveTexture(textureName);
    handleUpdateRecommendations(textureName);
    setShowGuidedTool(false);
  };

  if (!latestDiagnosis) {
    return (
      <div className="diagnose-screen container">
        <div className="card empty-diagnosis-card" style={{ textAlign: 'center', padding: '48px 20px', marginTop: '20px' }}>
          <div style={{ fontSize: '3.2rem', marginBottom: '16px' }}>🌿</div>
          <h2 style={{ fontFamily: 'var(--font-serif)', color: 'var(--leaf-green-dark)', marginBottom: '8px' }}>
            {t.no_diagnosis_yet || 'No Active Crop Scan'}
          </h2>
          <p style={{ color: 'var(--ink-secondary)', maxWidth: '460px', margin: '0 auto 24px auto', lineHeight: 1.5 }}>
            {t.no_diagnosis_desc || 'Take or upload a clear photo of a crop leaf or farm soil to receive an AI-assisted visual crop assessment.'}
          </p>
          <div style={{ display: 'flex', gap: '12px', justifyContent: 'center', flexWrap: 'wrap' }}>
            <button className="btn-primary" onClick={() => navigate('/scan')}>
              {t.nav_scan || 'Start Leaf Scan'}
            </button>
            <button className="btn-secondary" onClick={() => navigate('/chat')}>
              {t.nav_chat || 'Ask AI Doctor'}
            </button>
          </div>
        </div>
      </div>
    );
  }

  const diagnosis = latestDiagnosis;
  const cleanCrop = (diagnosis.crop || selectedCrop || 'Crop')
    .replace(/\s*\((?:Not Yet Verified|Unverified)\)/gi, '')
    .trim();

  // Handle No Target (Non-plant object/face) or Unassessable Unclear Frame (blurry/insufficient evidence)
  const isUnassessableUncertain =
    diagnosis.status === 'uncertain' &&
    diagnosis.scan_target !== 'soil' &&
    (diagnosis.visual_severity_score === null || diagnosis.visual_severity_grade === 'Not assessable');

  if (diagnosis.status === 'no_target' || isUnassessableUncertain) {
    const titleMsg = isUnassessableUncertain
      ? (t.unclear_target_title || 'Unable to Identify Target Clearly')
      : (diagnosis.disease_name || t.no_plant_detected_title || 'No Crop Foliage or Soil Detected');
    const detailMsg = isUnassessableUncertain
      ? (diagnosis.warning || t.unclear_target_msg || 'Unable to identify the target clearly. Please capture a clearer image.')
      : (diagnosis.warning || diagnosis.image_observations?.[0] || t.no_plant_detected_msg || 'No plant detected. Please point your camera at a crop leaf or upload a clear plant photograph.');
    return (
      <div className="diagnose-screen container">
        <div className="card empty-diagnosis-card" style={{ textAlign: 'center', padding: '48px 20px', marginTop: '20px' }}>
          <div style={{ fontSize: '3.2rem', marginBottom: '16px' }}>🔍</div>
          <h2 style={{ fontFamily: 'var(--font-serif)', color: 'var(--rust-accent)', marginBottom: '8px' }}>
            {titleMsg}
          </h2>
          <p style={{ color: 'var(--ink-secondary)', maxWidth: '480px', margin: '0 auto 20px auto', lineHeight: 1.5 }}>
            {detailMsg}
          </p>
          {diagnosis.care?.immediate_steps?.length > 0 && (
            <div style={{ textAlign: 'left', maxWidth: '480px', margin: '0 auto 24px auto', background: 'var(--bg-subtle)', padding: '14px 18px', borderRadius: '8px' }}>
              <strong style={{ fontSize: '0.85rem', color: 'var(--ink-primary)' }}>{t.tips_for_accurate_scan || 'Tips for accurate scan:'}</strong>
              <ul style={{ margin: '8px 0 0 18px', padding: 0, fontSize: '0.82rem', color: 'var(--ink-secondary)' }}>
                {diagnosis.care.immediate_steps.map((step, idx) => (
                  <li key={idx} style={{ marginBottom: '4px' }}>{step}</li>
                ))}
              </ul>
            </div>
          )}
          <button className="btn-primary" onClick={() => navigate('/scan')}>
            {t.camera_retake || 'Retake Crop Photo'}
          </button>
        </div>
      </div>
    );
  }

  // Handle AI Unavailable State
  if (diagnosis.status === 'unavailable') {
    return (
      <div className="diagnose-screen container">
        <div className="card empty-diagnosis-card" style={{ textAlign: 'center', padding: '48px 20px', marginTop: '20px' }}>
          <div style={{ fontSize: '3.2rem', marginBottom: '16px' }}>⚙️</div>
          <h2 style={{ fontFamily: 'var(--font-serif)', color: 'var(--gold-accent)', marginBottom: '8px' }}>
            AI Diagnosis Not Configured
          </h2>
          <p style={{ color: 'var(--ink-secondary)', maxWidth: '480px', margin: '0 auto 16px auto', lineHeight: 1.5 }}>
            {diagnosis.warning || 'AI diagnosis is not configured on this server. No crop leaf was analyzed, and no disease or treatment was generated.'}
          </p>
          <div style={{ textAlign: 'left', maxWidth: '480px', margin: '0 auto 24px auto', background: 'var(--bg-subtle)', padding: '14px 18px', borderRadius: '8px', border: '1px solid var(--border-subtle)' }}>
            <strong style={{ fontSize: '0.85rem', color: 'var(--ink-primary)', display: 'block', marginBottom: '4px' }}>
              Selected Crop (Not Yet Verified): {cleanCrop}
            </strong>
            <p style={{ margin: 0, fontSize: '0.82rem', color: 'var(--ink-muted)' }}>
              To activate automated leaf recognition and disease identification, configure an active GEMINI_API_KEY or VISION_PROVIDER=local in backend/.env.
            </p>
          </div>
          <div style={{ display: 'flex', gap: '12px', justifyContent: 'center', flexWrap: 'wrap' }}>
            <button className="btn-primary" onClick={() => navigate('/scan')}>
              {t.camera_retake || 'Retake Crop Photo'}
            </button>
            <button className="btn-secondary" onClick={() => navigate('/locate')}>
              {t.diagnose_locate_btn || 'Find Nearby Agro Dealers (RSK)'}
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Build natural human-sounding prescription readout in the user's selected language
  const cropDisplayName = getCropDisplayName(diagnosis.crop, selectedLang);
  const isHealthy = diagnosis.severity === 'Healthy' || diagnosis.disease_name?.toLowerCase().includes('healthy');

  let speechText = '';
  if (isSoilMode) {
    const soilTexture = activeTexture || diagnosis.soil?.provisional_texture || 'Loamy';
    const topCropsList = (recsData?.best_matches || recsData?.suitable_for_soil || [])
      .slice(0, 3)
      .map(c => c.crop_name_multilingual?.[selectedLang] || c.crop_name)
      .join(', ') || 'pulses, millets';

    const SOIL_SPEECH = {
      te: `నేల దృశ్య పరిశీలన పూర్తయింది. అంచనా వేసిన నేల రకం: ${soilTexture}. ఈ కాలానికి మరియు నేలకు సిఫార్సు చేసిన ఉత్తమ పంటలు: ${topCropsList}. పూర్తి రసాయన పరీక్షల కోసం మట్టి నమూనాను సాయిಲ್ హెల్త్ కార్డ్ ల్యాబ్‌కు పంపండి.`,
      kn: `ಮಣ್ಣಿನ ದೃಶ್ಯ ಪರೀಕ್ಷೆ ಪೂರ್ಣಗೊಂಡಿದೆ. ಅಂದಾಜು ಮಣ್ಣಿನ ವಿಧ: ${soilTexture}. ಈ ಋತು ಮತ್ತು ಮಣ್ಣಿಗೆ ಸೂಕ್ತವಾದ ಪ್ರಮುಖ ಬೆಳೆಗಳು: ${topCropsList}. ನಿಖರ ರಸಗೊಬ್ಬರ ಯೋಜನೆಗಾಗಿ ಮಣ್ಣು ಪರೀಕ್ಷೆ ಮಾಡಿಸಿ.`,
      hi: `मिट्टी का दृश्य परीक्षण पूरा हुआ। अनुमानित मिट्टी प्रकार: ${soilTexture}। इस मौसम और मिट्टी के लिए सबसे उपयुक्त फसलें: ${topCropsList}। सटीक पोषण योजना के लिए प्रयोगशाला में मिट्टी स्वास्थ्य जांच कराएं।`,
      ta: `மண் மேற்பரப்பு ஆய்வு முடிந்தது. கணிக்கப்பட்ட மண் வகை: ${soilTexture}. இந்த பருவம் மற்றும் மண்ணுக்கு ஏற்ற பயிர்கள்: ${topCropsList}. முழுமையான உர மேலாண்மைக்கு மண் பரிசோதனை செய்யவும்.`,
      ml: `മണ്ണ് പരിശോധന പൂർത്തിയായി. അനുമാനിച്ച മണ്ണ് തരം: ${soilTexture}. ഈ സീസണിലും മണ്ണിലും അനുയോജ്യമായ വിളകൾ: ${topCropsList}. കൃത്യമായ വളപ്രയോഗത്തിന് സോയിൽ ഹെൽത്ത് കാർഡ് പരിശോധന നടത്തുക.`,
      mr: `मातीचे दृश्य परीक्षण पूर्ण झाले. अंदाजित मातीचा प्रकार: ${soilTexture}. या हंगामासाठी आणि जमिनीसाठी शिफारस केलेली पिके: ${topCropsList}. अचूक खत नियोजनासाठी माती परीक्षण करून घ्या.`,
      gu: `જમીનનું નિરીક્ષણ પૂર્ણ થયું. અંદાજિત જમીનનો પ્રકાર: ${soilTexture}. આ ઋતુ અને જમીન માટે શ્રેષ્ઠ પાક: ${topCropsList}. ચોક્કસ પોષક તત્વો માટે જમીન ચકાસણી કરાવો.`,
      pa: `ਮਿੱਟੀ ਦੀ ਜਾਂਚ ਮੁਕੰਮਲ ਹੋ ਗਈ। ਅਨੁਮਾਨਿਤ ਮਿੱਟੀ ਦੀ ਕਿਸਮ: ${soilTexture}। ਇਸ ਮੌਸਮ ਅਤੇ ਮਿੱਟੀ ਲਈ ਸਭ ਤੋਂ ਢੁਕਵੀਆਂ ਫ਼ਸਲਾਂ: ${topCropsList}। ਸਹੀ ਖਾਦ ਪ੍ਰਬੰਧਨ ਲਈ ਮਿੱਟੀ ਪਰਖ ਕਰਵਾਓ।`,
      bn: `মাটির দৃশ্যমান পরীক্ষা সম্পন্ন হয়েছে। আনুমানিক মাটির ধরন: ${soilTexture}। এই ঋতু ও মাটির জন্য সেরা উপযুক্ত ফসল: ${topCropsList}। সঠিক সারের জন্য মৃত্তিকা স্বাস্থ্য পরীক্ষা করান।`,
      or: `ମାଟି ପରୀକ୍ଷଣ ସମାପ୍ତ ହେଲା। ଆନୁମାନିକ ମାଟି ପ୍ରକାର: ${soilTexture}। ଏହି ଋତୁ ଏବଂ ମାଟି ପାଇଁ ଉପଯୁକ୍ତ ଫସଲ: ${topCropsList}। ସଠିକ ପୋଷକ ତତ୍ତ୍ୱ ପାଇଁ ମାଟି ପରୀକ୍ଷା କରାନ୍ତୁ।`,
      as: `মাটি পৰীক্ষা সম্পূৰ্ণ হ'ল। আনুমানিক মাটিৰ প্ৰকাৰ: ${soilTexture}। এই ঋতু আৰু মাটিৰ বাবে উপযুক্ত শস্য: ${topCropsList}। সঠিক সাৰ প্ৰয়োগৰ বাবে মাটি পৰীক্ষা কৰাওক।`,
      ur: `مٹی کا بصری معائنہ مکمل ہوا۔ متوقع مٹی کی قسم: ${soilTexture}۔ اس موسم اور مٹی کے لیے بہترین فصلیں: ${topCropsList}۔ درست کھاد کے لیے مٹی کا ٹیسٹ کروائیں۔`,
      en: `Soil visual assessment complete. Provisional texture: ${soilTexture}. Top recommended crops for this season and soil: ${topCropsList}. Visual analysis provides provisional guidance; submit a core sample for laboratory Soil Health Card testing.`
    };
    speechText = SOIL_SPEECH[selectedLang] || SOIL_SPEECH['en'];
  } else if (isHealthy) {
    const HEALTHY_PHRASES = {
      te: `${cropDisplayName} పంట సంపూర్ణ ఆరోగ్యంగా ఉంది. ఎలాంటి తెగుళ్ల లక్షణాలు కనిపించలేదు. సిఫార్సు చేసిన సహజ పోషకాలు మరియు నీటి యాజమాన్యం కొనసాగించండి.`,
      kn: `${cropDisplayName} ಬೆಳೆ ಸಂಪೂರ್ಣ ಆರೋಗ್ಯಕರವಾಗಿದೆ. ಯಾವುದೇ ರೋಗ ಲಕ್ಷಣಗಳಿಲ್ಲ. ಶಿಫಾರಸು ಮಾಡಿದ ಸಾವಯವ ಪೋಷಕಾಂಶ ನೀಡಿ ಬೆಳೆ ರಕ್ಷಿಸಿಕೊಳ್ಳಿ.`,
      hi: `${cropDisplayName} की फसल पूरी तरह स्वस्थ है। किसी रोग के लक्षण नहीं पाए गए हैं। अनुशंसित संतुलित पोषण और सिंचाई जारी रखें।`,
      ta: `${cropDisplayName} பயிர் முழுமையாக ஆரோக்கியமாக உள்ளது. எந்த நோய்த்தொற்றும் இல்லை. பரிந்துரைக்கப்பட்ட இயற்கை உரங்களை வழங்கி பராமரிக்கவும்.`,
      ml: `${cropDisplayName} വിള പൂർണ്ണ ആരോഗ്യവത്താണ്. രോഗലക്ഷണങ്ങളൊന്നുമില്ല. സമീകൃത ജൈവ വളപ്രയോഗം തുടരുക.`,
      mr: `${cropDisplayName} पीक पूर्णपणे निरोगी आहे. कोणत्याही रोगाची लक्षणे आढळली नाहीत. योग्य खते आणि पाणी नियोजन ठेवा.`,
      gu: `${cropDisplayName} નો પાક સંપૂર્ણપણે તંદુરસ્ત છે. કોઈ રોગના લક્ષણ નથી. નિયમિત પોષણ અને કાળજી ચાલુ રાખો.`,
      pa: `${cropDisplayName} ਦੀ ਫ਼ਸਲ ਪੂਰੀ ਤਰ੍ਹਾਂ ਤੰਦਰੁਸਤ ਹੈ। ਕੋਈ ਬਿਮਾਰੀ ਨਹੀਂ ਹੈ। ਸੰਤੁਲਿਤ ਖਾਦ ਅਤੇ ਪਾਣੀ ਜਾਰੀ ਰੱਖੋ।`,
      bn: `${cropDisplayName} ফসল সম্পূর্ণ সুস্থ আছে। কোনো রোগের লক্ষণ নেই। উপযুক্ত সার ও জল প্রয়োগ অব্যাহত রাখুন।`,
      or: `${cropDisplayName} ଫସଲ ସମ୍ପୂର୍ଣ୍ଣ ସୁସ୍ଥ ଅଛି। କୌଣସି ରୋଗର ଲକ୍ଷଣ ନାହିଁ। ସନ୍ତୁଳିତ ଖତ ଏବଂ ଜଳସେଚନ ଜାରି ରଖନ୍ତୁ।`,
      as: `${cropDisplayName} শস্য সম্পূৰ্ণ সুস্থ আছে। কোনো ৰোগৰ লক্ষণ নাই। উপযুক্ত সাৰ আৰু পানী ব্যৱস্থাপনা বজাই ৰাখক।`,
      ur: `${cropDisplayName} کی فصل مکمل طور پر صحت مند ہے۔ بیماری کی کوئی علامت نہیں ہے۔ متوازن کھاد اور پانی کا انتظام جاری رکھیں۔`,
      en: `${cropDisplayName} crop is completely healthy! No pathogen lesions detected. Continue recommended crop care and irrigation.`
    };
    speechText = HEALTHY_PHRASES[selectedLang] || HEALTHY_PHRASES['en'];
  } else {
    const organic = diagnosis.organic_cures?.[0];
    const organicAction = organic?.action || '';
    const organicDosage = (organic?.dosage && !organic.dosage.toLowerCase().includes('none')) ? organic.dosage : '';
    const organicPrecaution = organic?.precaution || '';

    const dosageEn = organicDosage ? ` Recommended dosage: ${organicDosage}.` : '';
    const dosageHi = organicDosage ? ` उपयोग की मात्रा: ${organicDosage}।` : '';
    const dosageTe = organicDosage ? ` మోతాదు: ${organicDosage}.` : '';
    const dosageKn = organicDosage ? ` ಪ್ರಮಾಣ: ${organicDosage}.` : '';
    const dosageTa = organicDosage ? ` அளவு: ${organicDosage}.` : '';
    const dosageMl = organicDosage ? ` അളവ്: ${organicDosage}.` : '';
    const dosageMr = organicDosage ? ` प्रमाण: ${organicDosage}.` : '';
    const dosageGu = organicDosage ? ` માત્રા: ${organicDosage}.` : '';
    const dosagePa = organicDosage ? ` ਖੁਰਾਕ: ${organicDosage}।` : '';
    const dosageBn = organicDosage ? ` মাত্রা: ${organicDosage}।` : '';
    const dosageOr = organicDosage ? ` ମାତ୍ରା: ${organicDosage}।` : '';
    const dosageAs = organicDosage ? ` মাত্ৰা: ${organicDosage}।` : '';
    const dosageUr = organicDosage ? ` خوراک: ${organicDosage}۔` : '';

    const DISEASE_SPEECH_BUILDERS = {
      te: `${cropDisplayName} పంటలో ${diagnosis.disease_name} గుర్తించబడింది. సిఫార్సు చేసిన సేంద్రీయ నివారణ: ${organicAction}.${dosageTe} ముఖ్యమైన రైతు జాగ్రత్త: ${organicPrecaution}.`,
      kn: `${cropDisplayName} ಬೆಳೆಯಲ್ಲಿ ${diagnosis.disease_name} ಕಂಡುಬಂದಿದೆ. ಶಿಫಾರಸು ಮಾಡಿದ ಸಾವಯವ ಪರಿಹಾರ: ${organicAction}.${dosageKn} ರೈತರ ಮುನ್ನೆಚ್ಚರಿಕೆ: ${organicPrecaution}.`,
      hi: `${cropDisplayName} की फसल में ${diagnosis.disease_name} की पहचान हुई है। अनुशंसित जैविक उपचार: ${organicAction}।${dosageHi} किसान सावधानी: ${organicPrecaution}।`,
      ta: `${cropDisplayName} பயிரில் ${diagnosis.disease_name} கண்டறியப்பட்டுள்ளது. பரிந்துரைக்கப்பட்ட இயற்கை தீர்வு: ${organicAction}.${dosageTa} விவசாயி எச்சரிக்கை: ${organicPrecaution}.`,
      ml: `${cropDisplayName} വിളയിൽ ${diagnosis.disease_name} ബാധിച്ചതായി കണ്ടെത്തി. ശുപാർശ ചെയ്യുന്ന ജൈവ പ്രതിവിധി: ${organicAction}.${dosageMl} കർഷക ജാഗ്രത: ${organicPrecaution}.`,
      mr: `${cropDisplayName} पिकावर ${diagnosis.disease_name} आढळला आहे. शिफारस केलेले सेंद्रिय नियंत्रण: ${organicAction}.${dosageMr} शेतकऱ्यांसाठी काळजी: ${organicPrecaution}.`,
      gu: `${cropDisplayName} ના પાકમાં ${diagnosis.disease_name} રોગ જણાયો છે. ભલામણ કરેલ જૈવિક ઉપચાર: ${organicAction}.${dosageGu} ખેડૂત સાવચેતી: ${organicPrecaution}.`,
      pa: `${cropDisplayName} ਦੀ ਫ਼ਸਲ ਵਿੱਚ ${diagnosis.disease_name} ਦੀ ਪਛਾਣ ਹੋਈ ਹੈ। ਸਿਫ਼ਾਰਸ਼ ਕੀਤਾ ਜੈਵਿਕ ਇਲਾਜ: ${organicAction}।${dosagePa} ਕਿਸਾਨ ਸਾਵਧਾਨੀ: ${organicPrecaution}।`,
      bn: `${cropDisplayName} ফসলে ${diagnosis.disease_name} সনাক্ত হয়েছে। প্রস্তাবিত জৈব প্রতিকার: ${organicAction}।${dosageBn} কৃষকের সতর্কতা: ${organicPrecaution}।`,
      or: `${cropDisplayName} ଫସଲରେ ${diagnosis.disease_name} ଚିହ୍ନଟ ହୋଇଛି। ସୁପାରିଶ କରାଯାଇଥିବା ଜୈବିକ ଉପଚାର: ${organicAction}।${dosageOr} କୃଷକ ସତର୍କତା: ${organicPrecaution}।`,
      as: `${cropDisplayName} শস্যত ${diagnosis.disease_name} ধৰা পৰিছে। প্ৰস্তাৱিত জৈৱিক প্ৰতিকাৰ: ${organicAction}।${dosageAs} কৃষকৰ সাৱধানতা: ${organicPrecaution}।`,
      ur: `${cropDisplayName} کی فصل میں ${diagnosis.disease_name} کی شناخت ہوئی ہے۔ تجویز کردہ نامیاتی علاج: ${organicAction}۔${dosageUr} کسانوں کے لیے احتیاط: ${organicPrecaution}۔`,
      en: `Identified ${diagnosis.disease_name} on ${cropDisplayName}. Recommended organic treatment: ${organicAction}.${dosageEn} Farmer precaution: ${organicPrecaution}.`
    };
    speechText = DISEASE_SPEECH_BUILDERS[selectedLang] || DISEASE_SPEECH_BUILDERS['en'];
  }

  const treatmentsToDisplay =
    activeTab === 'organic' ? diagnosis.organic_cures || [] : diagnosis.chemical_cures || [];

  return (
    <div className="diagnose-screen container">
      {/* Top Breadcrumb & ID */}
      <div className="diagnose-meta-bar">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
          {isSoilMode ? (
            <>
              <span className="diagnose-crop-badge" style={{ background: '#E8F5E9', color: '#2E7D32' }}>
                🌱 {t.soil_assessment_title || 'Farm Soil Assessment (Provisional)'}
              </span>
              <span style={{ fontSize: '0.74rem', background: 'var(--bg-subtle)', color: 'var(--ink-secondary)', padding: '3px 8px', borderRadius: '12px', border: '1px solid var(--border-subtle)' }}>
                {t.diagnose_location_prefix || 'Location:'} {getLocalizedDistrict(filterDistrict, selectedLang)}, {getLocalizedState(filterState, selectedLang)}
              </span>
              <span style={{ fontSize: '0.74rem', background: 'var(--gold-light)', color: 'var(--gold-accent)', padding: '3px 8px', borderRadius: '12px', fontWeight: 600 }}>
                {t.diagnose_season_prefix || 'Season:'} {recsData?.current_season ? getLocalizedSeason(recsData.current_season.toLowerCase(), selectedLang) : (t.current_season_label || 'Current Season')}
              </span>
            </>
          ) : (
            <>
              <span className="diagnose-crop-badge">
                🌿 {diagnosis.status === 'success'
                  ? `${getCropDisplayName(cleanCrop, selectedLang)} (${t.nav_diagnose || 'Pathology'})`
                  : `${getCropDisplayName(cleanCrop, selectedLang)} (${t.unverified_badge || 'Not Yet Verified'})`}
              </span>
              {diagnosis.selected_crop && (
                <span style={{ fontSize: '0.74rem', background: 'var(--bg-subtle)', color: 'var(--ink-secondary)', padding: '3px 8px', borderRadius: '12px', border: '1px solid var(--border-subtle)' }}>
                  {t.selected_crop_prefix || 'Selected Crop:'} {getCropDisplayName(diagnosis.selected_crop, selectedLang)}
                </span>
              )}
              {(diagnosis.detected_crop || diagnosis.crop_identification?.name) && (
                <span style={{ fontSize: '0.74rem', background: 'var(--gold-light)', color: 'var(--gold-accent)', padding: '3px 8px', borderRadius: '12px', fontWeight: 600 }}>
                  {t.identified_crop_prefix || t.ai_detected_crop_prefix || 'Identified Crop:'} {getCropDisplayName(diagnosis.detected_crop || diagnosis.crop_identification?.name, selectedLang)}
                </span>
              )}
              <button
                type="button"
                onClick={() => setIsEditingCrop(!isEditingCrop)}
                style={{ background: 'none', border: 'none', color: 'var(--color-primary)', fontSize: '0.74rem', textDecoration: 'underline', cursor: 'pointer', padding: '2px 4px' }}
              >
                {isEditingCrop ? (t.done_btn || 'Done') : (t.correct_plant_btn || 'Correct Plant?')}
              </button>
            </>
          )}
        </div>
        <span className="diagnose-timestamp">
          {new Date(diagnosis.timestamp).toLocaleDateString(undefined, {
            month: 'short',
            day: 'numeric',
            year: 'numeric'
          })}
        </span>
      </div>

      {/* Distinction / Confirmation notice for foliage if AI detected crop differs from UI selected crop or needs confirmation */}
      {!isSoilMode && (
        diagnosis.crop_mismatch ||
        diagnosis.requires_crop_confirmation ||
        (diagnosis.selected_crop && (diagnosis.detected_crop || diagnosis.crop_identification?.name) && diagnosis.selected_crop.toLowerCase() !== (diagnosis.detected_crop || diagnosis.crop_identification?.name).toLowerCase())
      ) && (() => {
        const detName = diagnosis.detected_crop || diagnosis.crop_identification?.name;
        const selName = diagnosis.selected_crop_hint || diagnosis.selected_crop;
        const candidateSet = Array.from(new Set([
          detName,
          selName,
          ...(diagnosis.crop_identification?.alternatives || [])
        ].filter((n) => n && !/^(unknown|other|unidentified plant)$/i.test(n))));
        return (
          <div className="card" style={{ padding: '12px 16px', marginBottom: '14px', background: 'var(--gold-light)', border: '1px solid var(--gold-accent)', borderRadius: '8px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '10px' }}>
              <AlertTriangle size={18} style={{ color: 'var(--gold-accent)', flexShrink: 0, marginTop: '2px' }} />
              <div style={{ fontSize: '0.83rem', color: 'var(--ink-primary)', lineHeight: 1.45 }}>
                <strong>{diagnosis.crop_mismatch ? (t.crop_distinction_title || 'Crop Distinction:') : (t.crop_confirm_title || 'Crop Confirmation Requested:')}</strong>{' '}
                {diagnosis.crop_mismatch_explanation || (
                  <>
                    {t.ai_identified_as || 'AI identified foliage as'} <strong>{getCropDisplayName(detName, selectedLang)}</strong>
                    {selName ? ` (${t.independent_of_ui_hint || 'independent of UI hint'} '${getCropDisplayName(selName, selectedLang)}')` : ''}.
                  </>
                )}
              </div>
            </div>
            {candidateSet.length > 0 && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap', paddingLeft: '28px' }}>
                <span style={{ fontSize: '0.74rem', fontWeight: 600, color: 'var(--ink-secondary)' }}>
                  {t.confirm_as_prefix || 'Confirm crop:'}
                </span>
                {candidateSet.slice(0, 4).map((cand) => (
                  <button
                    key={cand}
                    type="button"
                    onClick={() => {
                      chooseCrop(cand);
                      if (latestDiagnosis) {
                        setLatestDiagnosis({
                          ...latestDiagnosis,
                          crop: cand,
                          requires_crop_confirmation: false,
                          crop_identification_status: 'confirmed'
                        });
                      }
                    }}
                    style={{
                      padding: '3px 10px',
                      borderRadius: '14px',
                      border: '1px solid var(--gold-accent)',
                      background: cand.toLowerCase() === cleanCrop.toLowerCase() ? 'var(--color-primary)' : 'var(--bg-surface)',
                      color: cand.toLowerCase() === cleanCrop.toLowerCase() ? '#fff' : 'var(--ink-primary)',
                      fontSize: '0.75rem',
                      fontWeight: 600,
                      cursor: 'pointer'
                    }}
                  >
                    {getCropDisplayName(cand, selectedLang)}
                  </button>
                ))}
              </div>
            )}
          </div>
        );
      })()}

      {!isSoilMode && isEditingCrop && cropsCatalog && (
        <div className="card" style={{ padding: '12px 16px', marginBottom: '14px', background: 'var(--bg-subtle)' }}>
          <span style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--ink-secondary)', display: 'block', marginBottom: '8px' }}>
            {t.select_correct_crop || 'Select correct crop identity:'}
          </span>
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            {cropsCatalog.map((c) => (
              <button
                key={c.id}
                type="button"
                className={`crop-chip-btn ${c.id === diagnosis.crop ? 'active' : ''}`}
                style={{
                  padding: '4px 10px',
                  borderRadius: '16px',
                  border: '1px solid var(--border-subtle)',
                  background: c.id === diagnosis.crop ? 'var(--color-primary)' : 'var(--bg-surface)',
                  color: c.id === diagnosis.crop ? '#fff' : 'var(--ink-primary)',
                  fontSize: '0.78rem',
                  cursor: 'pointer'
                }}
                onClick={() => {
                  chooseCrop(c.id);
                  if (latestDiagnosis) {
                    setLatestDiagnosis({ ...latestDiagnosis, crop: c.id });
                  }
                  setIsEditingCrop(false);
                }}
              >
                {c.icon} {getCropDisplayName(c.name, selectedLang)}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* DASHBOARD DISPLAY: SOIL MODE VS FOLIAGE MODE */}
      {isSoilMode ? (
        <div className="diagnose-dashboard-grid">
          {/* Left Column: Soil Metrics, Traits, Ribbon Test, Actions */}
          <div className="diagnose-main-col">
            {/* Soil Hero Card */}
            <div className="disease-hero-card card" style={{ borderLeft: '4px solid var(--leaf-green-dark)' }}>
              <div className="disease-header-row">
                <div className="disease-titles">
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap', marginBottom: '4px' }}>
                    <h1 className="disease-primary-name" style={{ margin: 0 }}>
                      {diagnosis.crop && diagnosis.crop !== 'Agricultural Farm Soil' ? diagnosis.crop : (t.agri_farm_soil || 'Agricultural Farm Soil')}
                    </h1>
                    <span style={{ fontSize: '0.68rem', fontWeight: 700, letterSpacing: '0.5px', textTransform: 'uppercase', background: 'var(--gold-light)', color: 'var(--gold-accent)', padding: '2px 8px', borderRadius: '10px' }}>
                      {t.provisional_badge || 'PROVISIONAL'}
                    </span>
                  </div>
                  <p className="disease-latin-name" style={{ fontStyle: 'normal' }}>
                    {t.soil_surface_examination_subtitle || 'Visual Surface Examination & Seasonal Crop Recommendations'}
                  </p>
                </div>
                <SpeechButton textToRead={speechText} />
              </div>

              {/* Soil Quick Metrics */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: '10px', marginTop: '12px', paddingTop: '12px', borderTop: '1px solid var(--border-subtle)' }}>
                <div className="metric-box" style={{ background: 'var(--bg-subtle)', padding: '8px 12px', borderRadius: '8px' }}>
                  <span className="metric-label">{t.estimated_texture || 'Estimated Texture'}</span>
                  <span style={{ fontWeight: 700, color: 'var(--leaf-green-dark)', fontSize: '0.92rem' }}>
                    {getLocalizedSoilTexture(activeTexture || diagnosis.soil?.provisional_texture || 'Loamy', selectedLang)}
                  </span>
                  <span style={{ fontSize: '0.7rem', color: 'var(--ink-muted)' }}>{t.provisional_visual || 'Provisional Visual'}</span>
                </div>
                <div className="metric-box" style={{ background: 'var(--bg-subtle)', padding: '8px 12px', borderRadius: '8px' }}>
                  <span className="metric-label">{t.apparent_moisture || 'Apparent Moisture'}</span>
                  <span style={{ fontWeight: 600, color: 'var(--ink-primary)', fontSize: '0.85rem' }}>
                    {diagnosis.soil?.apparent_moisture || 'Moist / Adequate'}
                  </span>
                </div>
                <div className="metric-box" style={{ background: 'var(--bg-subtle)', padding: '8px 12px', borderRadius: '8px' }}>
                  <span className="metric-label">{t.crumb_structure || 'Crumb Structure'}</span>
                  <span style={{ fontWeight: 600, color: 'var(--ink-primary)', fontSize: '0.85rem' }}>
                    {diagnosis.soil?.visible_clumps || 'Granular crumbs'}
                  </span>
                </div>
                <div className="metric-box" style={{ background: 'var(--bg-subtle)', padding: '8px 12px', borderRadius: '8px' }}>
                  <span className="metric-label">{t.drainage_condition || 'Drainage Condition'}</span>
                  <span style={{ fontWeight: 600, color: 'var(--ink-primary)', fontSize: '0.85rem' }}>
                    {diagnosis.soil?.drainage_observation || 'Well-draining'}
                  </span>
                </div>
              </div>

              {/* Lab Testing Guidance Banner */}
              <div style={{ marginTop: '14px', background: 'var(--gold-light)', padding: '10px 14px', borderRadius: '8px', border: '1px solid var(--gold-accent)', fontSize: '0.78rem', color: 'var(--ink-primary)', lineHeight: 1.45 }}>
                <strong>🔬 {t.lab_notice_title || 'Laboratory Testing Notice:'}</strong> {t.lab_notice_body || 'Visual surface screening provides physical indicators only. Visual tools cannot measure pH, electrical conductivity (EC), or nitrogen/phosphorus/potassium (NPK) concentrations. Submit a core field sample under the Soil Health Card scheme for accurate chemical fertilization.'}
              </div>
            </div>

            {/* Visual Soil Surface Examination & Agronomic Traits */}
            <div className="card" style={{ padding: '16px 20px' }}>
              <h4 style={{ margin: '0 0 12px 0', fontSize: '0.94rem', color: 'var(--ink-primary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Sparkles size={16} style={{ color: 'var(--color-primary)' }} /> {t.visual_observations_title || 'Visual Observations & Physical Traits'}
              </h4>
              <p style={{ margin: '0 0 12px 0', fontSize: '0.84rem', color: 'var(--ink-secondary)', lineHeight: 1.5 }}>
                {diagnosis.soil?.visible_condition || 'Visual soil surface check completed.'}
              </p>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '8px', fontSize: '0.8rem' }}>
                <div style={{ background: 'var(--bg-subtle)', padding: '8px 10px', borderRadius: '6px' }}>
                  <strong style={{ color: 'var(--ink-muted)', display: 'block', fontSize: '0.72rem', textTransform: 'uppercase' }}>{t.soil_color_label || 'Surface Color'}</strong>
                  <span style={{ color: 'var(--ink-primary)' }}>{diagnosis.soil?.surface_color || 'Brown / Dark'}</span>
                </div>
                <div style={{ background: 'var(--bg-subtle)', padding: '8px 10px', borderRadius: '6px' }}>
                  <strong style={{ color: 'var(--ink-muted)', display: 'block', fontSize: '0.72rem', textTransform: 'uppercase' }}>{t.soil_aggregates_label || 'Particle Aggregates'}</strong>
                  <span style={{ color: 'var(--ink-primary)' }}>{diagnosis.soil?.visible_particles || 'Mixed grains'}</span>
                </div>
                <div style={{ background: 'var(--bg-subtle)', padding: '8px 10px', borderRadius: '6px' }}>
                  <strong style={{ color: 'var(--ink-muted)', display: 'block', fontSize: '0.72rem', textTransform: 'uppercase' }}>{t.soil_clumps_label || 'Clumps & Aggregation'}</strong>
                  <span style={{ color: 'var(--ink-primary)' }}>{diagnosis.soil?.visible_clumps || 'Granular crumbs'}</span>
                </div>
                <div style={{ background: 'var(--bg-subtle)', padding: '8px 10px', borderRadius: '6px' }}>
                  <strong style={{ color: 'var(--ink-muted)', display: 'block', fontSize: '0.72rem', textTransform: 'uppercase' }}>{t.soil_cracking_label || 'Surface Cracking'}</strong>
                  <span style={{ color: 'var(--ink-primary)' }}>{diagnosis.soil?.surface_cracking || 'No shrinkage cracks'}</span>
                </div>
                <div style={{ background: 'var(--bg-subtle)', padding: '8px 10px', borderRadius: '6px' }}>
                  <strong style={{ color: 'var(--ink-muted)', display: 'block', fontSize: '0.72rem', textTransform: 'uppercase' }}>{t.soil_crusting_label || 'Soil Crusting'}</strong>
                  <span style={{ color: 'var(--ink-primary)' }}>{diagnosis.soil?.crusting_status || 'Permeable surface'}</span>
                </div>
                <div style={{ background: 'var(--bg-subtle)', padding: '8px 10px', borderRadius: '6px' }}>
                  <strong style={{ color: 'var(--ink-muted)', display: 'block', fontSize: '0.72rem', textTransform: 'uppercase' }}>{t.soil_gravel_label || 'Stones & Gravel'}</strong>
                  <span style={{ color: 'var(--ink-primary)' }}>{diagnosis.soil?.stones_and_gravel || 'Minimal gravel'}</span>
                </div>
                <div style={{ background: 'var(--bg-subtle)', padding: '8px 10px', borderRadius: '6px' }}>
                  <strong style={{ color: 'var(--ink-muted)', display: 'block', fontSize: '0.72rem', textTransform: 'uppercase' }}>{t.soil_residues_label || 'Organic Residues'}</strong>
                  <span style={{ color: 'var(--ink-primary)' }}>{diagnosis.soil?.surface_residues || 'Organic mulch & leaves'}</span>
                </div>
                <div style={{ background: 'var(--bg-subtle)', padding: '8px 10px', borderRadius: '6px' }}>
                  <strong style={{ color: 'var(--ink-muted)', display: 'block', fontSize: '0.72rem', textTransform: 'uppercase' }}>{t.soil_erosion_label || 'Erosion Vulnerability'}</strong>
                  <span style={{ color: 'var(--ink-primary)' }}>{diagnosis.soil?.erosion_signs || 'Stable surface'}</span>
                </div>
              </div>
            </div>

            {/* Guided Texture-by-Feel Tool (Ribbon Test) */}
            <div className="card" style={{ padding: '16px 20px', border: '1px solid #C8E6C9' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
                <div>
                  <h4 style={{ margin: 0, fontSize: '0.94rem', color: 'var(--leaf-green-dark)' }}>
                    ✋ {t.confirm_soil_texture || 'Confirm Soil Texture (Ribbon Test)'}
                  </h4>
                  <span style={{ fontSize: '0.76rem', color: 'var(--ink-secondary)' }}>
                    {t.ribbon_test_subtitle || 'Quick 1-minute field test recommended by ICAR & KVK'}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => setShowGuidedTool(!showGuidedTool)}
                  style={{
                    background: showGuidedTool ? 'var(--bg-subtle)' : 'var(--leaf-green-glow)',
                    color: 'var(--leaf-green-dark)',
                    border: '1px solid var(--leaf-green-dark)',
                    padding: '6px 12px',
                    borderRadius: '6px',
                    fontSize: '0.8rem',
                    fontWeight: 600,
                    cursor: 'pointer'
                  }}
                >
                  {showGuidedTool ? (t.hide_guided_test || 'Hide Test') : (t.open_guided_test || 'Open Guided Test')}
                </button>
              </div>

              {showGuidedTool && (
                <div style={{ marginTop: '14px', paddingTop: '14px', borderTop: '1px solid var(--border-subtle)', display: 'flex', flexDirection: 'column', gap: '14px' }}>
                  {/* Step 1: Ball Formed */}
                  <div>
                    <label style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--ink-primary)', display: 'block', marginBottom: '6px' }}>
                      {t.ribbon_step1_label || 'Step 1: Take a palm-sized moist soil sample. Does it hold together in a ball when squeezed?'}
                    </label>
                    <div style={{ display: 'flex', gap: '8px' }}>
                      <button
                        type="button"
                        onClick={() => { setBallFormed('no'); }}
                        style={{
                          padding: '6px 12px',
                          borderRadius: '6px',
                          border: '1px solid var(--border-subtle)',
                          background: ballFormed === 'no' ? 'var(--leaf-green-dark)' : 'var(--bg-surface)',
                          color: ballFormed === 'no' ? '#fff' : 'var(--ink-primary)',
                          fontSize: '0.78rem',
                          cursor: 'pointer'
                        }}
                      >
                        {t.ribbon_ball_no || 'No (Crumbles easily)'}
                      </button>
                      <button
                        type="button"
                        onClick={() => { setBallFormed('yes'); }}
                        style={{
                          padding: '6px 12px',
                          borderRadius: '6px',
                          border: '1px solid var(--border-subtle)',
                          background: ballFormed === 'yes' ? 'var(--leaf-green-dark)' : 'var(--bg-surface)',
                          color: ballFormed === 'yes' ? '#fff' : 'var(--ink-primary)',
                          fontSize: '0.78rem',
                          cursor: 'pointer'
                        }}
                      >
                        {t.ribbon_ball_yes || 'Yes (Holds shape)'}
                      </button>
                    </div>
                  </div>

                  {/* Step 2: Ribbon Length (only if ball forms) */}
                  {ballFormed === 'yes' && (
                    <div>
                      <label style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--ink-primary)', display: 'block', marginBottom: '6px' }}>
                        {t.ribbon_step2_label || 'Step 2: Roll between thumb and forefinger into a ribbon. How long is it before breaking?'}
                      </label>
                      <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                        <button
                          type="button"
                          onClick={() => setRibbonLength('short')}
                          style={{
                            padding: '6px 12px',
                            borderRadius: '6px',
                            border: '1px solid var(--border-subtle)',
                            background: ribbonLength === 'short' ? 'var(--leaf-green-dark)' : 'var(--bg-surface)',
                            color: ribbonLength === 'short' ? '#fff' : 'var(--ink-primary)',
                            fontSize: '0.78rem',
                            cursor: 'pointer'
                          }}
                        >
                          {t.ribbon_len_short || '< 2.5 cm (Short ribbon)'}
                        </button>
                        <button
                          type="button"
                          onClick={() => setRibbonLength('medium')}
                          style={{
                            padding: '6px 12px',
                            borderRadius: '6px',
                            border: '1px solid var(--border-subtle)',
                            background: ribbonLength === 'medium' ? 'var(--leaf-green-dark)' : 'var(--bg-surface)',
                            color: ribbonLength === 'medium' ? '#fff' : 'var(--ink-primary)',
                            fontSize: '0.78rem',
                            cursor: 'pointer'
                          }}
                        >
                          {t.ribbon_len_medium || '2.5 – 5 cm (Medium ribbon)'}
                        </button>
                        <button
                          type="button"
                          onClick={() => setRibbonLength('long')}
                          style={{
                            padding: '6px 12px',
                            borderRadius: '6px',
                            border: '1px solid var(--border-subtle)',
                            background: ribbonLength === 'long' ? 'var(--leaf-green-dark)' : 'var(--bg-surface)',
                            color: ribbonLength === 'long' ? '#fff' : 'var(--ink-primary)',
                            fontSize: '0.78rem',
                            cursor: 'pointer'
                          }}
                        >
                          {t.ribbon_len_long || '> 5 cm (Long ribbon)'}
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Step 3: Feel Rub (only if ball forms) */}
                  {ballFormed === 'yes' && ribbonLength && (
                    <div>
                      <label style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--ink-primary)', display: 'block', marginBottom: '6px' }}>
                        {t.ribbon_step3_label || 'Step 3: Rub a small wet pinch in your palm. How does it feel?'}
                      </label>
                      <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                        <button
                          type="button"
                          onClick={() => setFeelRub('gritty')}
                          style={{
                            padding: '6px 12px',
                            borderRadius: '6px',
                            border: '1px solid var(--border-subtle)',
                            background: feelRub === 'gritty' ? 'var(--leaf-green-dark)' : 'var(--bg-surface)',
                            color: feelRub === 'gritty' ? '#fff' : 'var(--ink-primary)',
                            fontSize: '0.78rem',
                            cursor: 'pointer'
                          }}
                        >
                          {t.ribbon_feel_gritty || 'Gritty & Rough'}
                        </button>
                        <button
                          type="button"
                          onClick={() => setFeelRub('smooth')}
                          style={{
                            padding: '6px 12px',
                            borderRadius: '6px',
                            border: '1px solid var(--border-subtle)',
                            background: feelRub === 'smooth' ? 'var(--leaf-green-dark)' : 'var(--bg-surface)',
                            color: feelRub === 'smooth' ? '#fff' : 'var(--ink-primary)',
                            fontSize: '0.78rem',
                            cursor: 'pointer'
                          }}
                        >
                          {t.ribbon_feel_smooth || 'Smooth & Silky'}
                        </button>
                        <button
                          type="button"
                          onClick={() => setFeelRub('sticky')}
                          style={{
                            padding: '6px 12px',
                            borderRadius: '6px',
                            border: '1px solid var(--border-subtle)',
                            background: feelRub === 'sticky' ? 'var(--leaf-green-dark)' : 'var(--bg-surface)',
                            color: feelRub === 'sticky' ? '#fff' : 'var(--ink-primary)',
                            fontSize: '0.78rem',
                            cursor: 'pointer'
                          }}
                        >
                          {t.ribbon_feel_sticky || 'Sticky & Cohesive'}
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Suggested Texture Result & Action */}
                  {getGuidedTextureSuggestion() && (
                    <div style={{ background: '#F1F8E9', padding: '12px 14px', borderRadius: '8px', border: '1px solid #C5E1A5', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '10px' }}>
                      <div>
                        <span style={{ fontSize: '0.76rem', color: 'var(--ink-muted)', display: 'block' }}>{t.field_test_result || 'Field Test Result:'}</span>
                        <strong style={{ fontSize: '0.96rem', color: 'var(--leaf-green-dark)' }}>
                          {getGuidedTextureSuggestion()}
                        </strong>
                      </div>
                      <button
                        type="button"
                        onClick={() => handleApplyGuidedTexture(getGuidedTextureSuggestion())}
                        disabled={isUpdatingRecs}
                        style={{
                          background: 'var(--leaf-green-dark)',
                          color: '#FFFFFF',
                          border: 'none',
                          padding: '6px 14px',
                          borderRadius: '6px',
                          fontSize: '0.8rem',
                          fontWeight: 600,
                          cursor: 'pointer'
                        }}
                      >
                        {isUpdatingRecs ? (t.updating || 'Updating...') : (t.apply_update_recs || 'Apply & Update Crop Recommendations')}
                      </button>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Farmer Action CTAs */}
            <div className="diagnose-actions-card card">
              <h4 className="actions-title">{t.soil_health_next_steps || 'Soil Health & Next Steps'}</h4>
              <div className="actions-grid">
                <button className="btn-primary dealer-action-btn" onClick={() => navigate('/locate')}>
                  <MapPin size={18} />
                  <span>{t.find_soil_lab || 'Find Nearby Soil Testing Lab (RSK)'}</span>
                </button>
                <button className="btn-secondary chat-action-btn" onClick={() => navigate('/chat')}>
                  <MessageSquare size={18} />
                  <span>{t.ask_soil_doctor || 'Ask AI Soil Doctor'}</span>
                </button>
              </div>
              <button className="new-scan-text-btn" onClick={() => navigate('/scan')}>
                <RefreshCw size={14} />
                <span>{t.scan_another || 'Scan another farm soil or leaf'}</span>
              </button>
            </div>
          </div>

          {/* Right Column: Crop Recommendations & Soil Care Protocol */}
          <div className="diagnose-treatments-col">
            {/* Compact Soil Findings & Crop Discovery CTA */}
            <div className="card" style={{ padding: '18px 20px', borderTop: '4px solid var(--leaf-green-dark)' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px', marginBottom: '14px' }}>
                <div>
                  <h3 style={{ margin: 0, fontSize: '1.05rem', color: 'var(--ink-primary)' }}>
                    🌱 Recommended Crops for This Soil
                  </h3>
                  <span style={{ fontSize: '0.78rem', color: 'var(--ink-secondary)' }}>
                    {t.visual_assessment_prefix || 'Visual assessment:'} <strong>{activeTexture} {t.soil_noun || 'Soil'}</strong> • {recsData?.current_season || t.current_season_label || 'Current Agricultural Season'}
                  </span>
                </div>
                <span style={{ fontSize: '0.74rem', background: 'var(--leaf-green-glow)', color: 'var(--leaf-green-dark)', padding: '3px 8px', borderRadius: '12px', fontWeight: 600 }}>
                  {t.icar_sau_standards || 'ICAR / SAU Standards'}
                </span>
              </div>

              {/* Primary Action Button: Navigate to Dedicated Crop Planner */}
              <button
                type="button"
                className="btn-primary"
                onClick={() => navigate('/crop-planner', {
                  state: {
                    soilTexture: activeTexture,
                    soilState: filterState,
                    soilDistrict: filterDistrict,
                    soilMonth: filterMonth,
                    soilWater: filterWater,
                    fromScan: true
                  }
                })}
                style={{
                  width: '100%',
                  padding: '12px 18px',
                  borderRadius: '8px',
                  fontSize: '0.92rem',
                  fontWeight: 700,
                  marginBottom: '16px',
                  boxShadow: 'var(--shadow-sm)',
                  display: 'inline-flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '8px'
                }}
              >
                <span>🌱</span>
                <span>{t.find_suitable_crops_btn || 'Find Crops Suitable for This Soil'}</span>
                <ChevronRight size={18} />
              </button>

              {/* Compact Preview of Top Best Matches */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                <span style={{ fontSize: '0.76rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.5px', color: 'var(--ink-muted)' }}>
                  {t.top_sowing_matches || 'Top Sowing Matches:'}
                </span>
                {(recsData?.best_matches?.slice(0, 3) || []).map((crop) => {
                  const localizedName = crop.crop_name_multilingual?.[selectedLang] || getCropDisplayName(crop.crop_id || crop.crop_name, selectedLang);
                  const showEnglish = localizedName !== crop.crop_name && selectedLang === 'en';
                  return (
                    <div
                      key={crop.crop_id}
                      style={{
                        padding: '10px 14px',
                        background: 'var(--bg-subtle)',
                        borderRadius: '6px',
                        border: '1px solid var(--border-subtle)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        flexWrap: 'wrap',
                        gap: '6px'
                      }}
                    >
                      <div>
                        <strong style={{ fontSize: '0.92rem', color: 'var(--ink-primary)' }}>
                          {localizedName}
                        </strong>
                        {showEnglish && (
                          <span style={{ fontSize: '0.75rem', color: 'var(--ink-muted)', marginLeft: '6px' }}>
                            ({crop.crop_name})
                          </span>
                        )}
                        <span style={{ display: 'block', fontSize: '0.72rem', color: 'var(--ink-secondary)', marginTop: '2px' }}>
                          🗓️ {t.sowing_label || 'Sowing:'} {localizeSowingWindow(crop.sowing_window, selectedLang)} • 💧 {getLocalizedWaterNeedLevel(crop.water_requirement, selectedLang)}
                        </span>
                      </div>
                      <span style={{ fontSize: '0.74rem', fontWeight: 700, padding: '2px 8px', borderRadius: '10px', background: 'var(--leaf-green-glow)', color: 'var(--leaf-green-dark)' }}>
                        {crop.suitability_score}% {t.match_score || 'Match'}
                      </span>
                    </div>
                  );
                })}
              </div>

              <div style={{ marginTop: '14px', textAlign: 'center' }}>
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => navigate('/crop-planner', {
                    state: {
                      soilTexture: activeTexture,
                      soilState: filterState,
                      soilDistrict: filterDistrict,
                      soilMonth: filterMonth,
                      soilWater: filterWater,
                      fromScan: true
                    }
                  })}
                  style={{ width: '100%', fontSize: '0.82rem', padding: '8px 14px' }}
                >
                  <span>{t.view_all_in_crop_planner || 'View All Recommendations & Advice in Crop Planner →'}</span>
                </button>
              </div>
            </div>

            {/* Field Soil Management & Tilth Care Card */}
            <div className="card" style={{ padding: '18px 20px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
                <span style={{ fontSize: '1.4rem' }}>🌱</span>
                <div>
                  <h4 style={{ margin: 0, fontSize: '0.98rem', color: 'var(--leaf-green-dark)' }}>
                    {t.soil_management_title || 'Field Soil Management & Tilth Care'}
                  </h4>
                  <span style={{ fontSize: '0.75rem', color: 'var(--ink-secondary)' }}>
                    {t.soil_management_subtitle || 'Physical soil conditioning and biological enhancement steps'}
                  </span>
                </div>
              </div>

              <div className="treatments-list">
                {(diagnosis.organic_cures || []).map((step, idx) => (
                  <TreatmentCard key={idx} step={step} type="organic" />
                ))}
              </div>
            </div>
          </div>
        </div>
      ) : (
        /* FOLIAGE / PATHOLOGY DASHBOARD */
        <div className="diagnose-dashboard-grid">
          {/* Left Column: Diagnosis summary, metrics & farmer next steps */}
          <div className="diagnose-main-col">
            {/* Disease Diagnosis Hero Card */}
            <div className="disease-hero-card card">
              <div className="disease-header-row">
                <div className="disease-titles">
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap', marginBottom: '4px' }}>
                    <h1 className="disease-primary-name" style={{ margin: 0 }}>{diagnosis.disease_name}</h1>
                    <span style={{ fontSize: '0.68rem', fontWeight: 700, letterSpacing: '0.5px', textTransform: 'uppercase', background: 'var(--gold-light)', color: 'var(--gold-accent)', padding: '2px 8px', borderRadius: '10px' }}>
                      {t.provisional_badge || 'PROVISIONAL'}
                    </span>
                  </div>
                  <p className="disease-latin-name">{diagnosis.latin_name}</p>
                </div>

                {/* Audio TTS Listen Button */}
                <SpeechButton textToRead={speechText} />
              </div>

              {/* Metrics Bar */}
              <div className="diagnostic-metrics-row">
                <ConfidenceRing
                  percentage={diagnosis.confidence}
                  score={diagnosis.visual_severity_score}
                  grade={diagnosis.visual_severity_grade}
                  label={diagnosis.visual_severity_label}
                  size={96}
                  strokeWidth={8}
                />

                <div className="metrics-descriptors">
                  {(() => {
                    const pill = formatSeverityPill(diagnosis, t, isHealthy);
                    return (
                      <div className="metric-box">
                        <span className="metric-label">{t.severity_level || 'Severity Level'}</span>
                        <span className={`severity-pill ${pill.badgeClass}`}>
                          {isHealthy ? (
                            <CheckCircle2 size={14} />
                          ) : !pill.isUnassessable && (pill.score >= 3 || diagnosis.severity === 'High') ? (
                            <AlertTriangle size={14} />
                          ) : null}
                          <span>{pill.text}</span>
                        </span>
                        {diagnosis.visual_severity_label && (
                          <span className="metric-subtext-strong">
                            {t.visual_grade_prefix || 'Visual Grade:'} {diagnosis.visual_severity_label}
                          </span>
                        )}
                        {diagnosis.severity_evidence && (
                          <span className="metric-subtext-muted">
                            {t.evidence_prefix || 'Evidence:'} {diagnosis.severity_evidence}
                          </span>
                        )}
                      </div>
                    );
                  })()}

                  <div className="metric-box">
                    <span className="metric-label">{t.pathogen_type || 'Pathogen Type'}</span>
                    <span className="pathogen-type">{isHealthy ? (t.no_disease_detected || 'No Disease Detected') : (t[`pathogen_${(diagnosis.diagnosis?.category || diagnosis.pathogen_type || 'foliar_infection').toLowerCase()}`] || diagnosis.diagnosis?.category || diagnosis.pathogen_type || 'Foliar Infection')}</span>
                  </div>
                </div>
              </div>

              {diagnosis.provider && (
                <div style={{ marginTop: '12px', paddingTop: '10px', borderTop: '1px solid var(--border-subtle)', fontSize: '0.72rem', color: 'var(--ink-muted)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span>{t.engine_label || 'Engine:'} <strong>{diagnosis.provider}</strong></span>
                  {diagnosis.care?.expert_review_needed && (
                    <span style={{ color: 'var(--rust-accent)', fontWeight: 600 }}>• {t.in_person_verification_recommended || 'In-person verification recommended'}</span>
                  )}
                </div>
              )}
            </div>

            {/* Visual Observations & Evidence Card */}
            {((diagnosis.image_observations && diagnosis.image_observations.length > 0) || diagnosis.observed_crop_characteristics?.length > 0) && (
              <div className="card" style={{ padding: '16px 20px' }}>
                <h4 style={{ margin: '0 0 10px 0', fontSize: '0.92rem', color: 'var(--ink-primary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Sparkles size={16} style={{ color: 'var(--color-primary)' }} /> {t.visual_observations_title || 'Visual Observations & Evidence'}
                </h4>
                {diagnosis.observed_crop_characteristics && diagnosis.observed_crop_characteristics.length > 0 && (
                  <div style={{ marginBottom: '10px', fontSize: '0.78rem', color: 'var(--ink-secondary)' }}>
                    <strong>{t.observed_characteristics_title || 'Observed Crop Characteristics:'}</strong>{' '}
                    {diagnosis.observed_crop_characteristics.join(' • ')}
                  </div>
                )}
                {diagnosis.image_observations && diagnosis.image_observations.length > 0 && (
                  <ul style={{ margin: 0, paddingLeft: '18px', color: 'var(--ink-secondary)', fontSize: '0.84rem', lineHeight: 1.5 }}>
                    {diagnosis.image_observations.map((obs, idx) => (
                      <li key={idx} style={{ marginBottom: '4px' }}>{obs}</li>
                    ))}
                  </ul>
                )}
                {diagnosis.diagnosis?.alternatives && diagnosis.diagnosis.alternatives.length > 0 && (
                  <div style={{ marginTop: '10px', paddingTop: '10px', borderTop: '1px dashed var(--border-subtle)', fontSize: '0.78rem', color: 'var(--ink-muted)' }}>
                    <strong>{t.alternative_possibilities || 'Differential possibilities:'}</strong> {diagnosis.diagnosis.alternatives.join(', ')}
                  </div>
                )}
                {diagnosis.abnormality_assessment?.additional_observations_needed?.length > 0 && (
                  <div style={{ marginTop: '8px', fontSize: '0.78rem', color: 'var(--ink-secondary)' }}>
                    <strong>{t.additional_checks_title || 'Additional field checks:'}</strong>{' '}
                    {diagnosis.abnormality_assessment.additional_observations_needed.join(' ')}
                  </div>
                )}
                {diagnosis.abnormality_assessment?.reference_sources?.length > 0 && (
                  <div style={{ marginTop: '8px', fontSize: '0.73rem', color: 'var(--ink-muted)' }}>
                    <strong>{t.reference_sources_label || 'Reference Sources:'}</strong>{' '}
                    {diagnosis.abnormality_assessment.reference_sources.join(' • ')}
                  </div>
                )}
              </div>
            )}

            {/* Cultural Prevention & Field Management Card */}
            {diagnosis.prevention_tip && (
              <div className="prevention-card card">
                <div className="prevention-header">
                  <Lightbulb size={20} className="prevention-icon" />
                  <h4 className="prevention-title">
                    {t.diagnose_prevention || 'Prevention & Cultural Practices'}
                  </h4>
                </div>
                <p className="prevention-text">{diagnosis.prevention_tip}</p>
              </div>
            )}

            {/* Action CTAs */}
            <div className="diagnose-actions-card card">
              <h4 className="actions-title">{t.farmer_next_steps || 'Next Steps for Farmers'}</h4>
              <div className="actions-grid">
                <button
                  type="button"
                  className="btn-primary rx-download-btn"
                  onClick={() => setIsRxModalOpen(true)}
                  style={{ gridColumn: 'span 2', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px', padding: '10px 16px', background: 'var(--color-primary)', color: '#fff', borderRadius: '8px', fontWeight: 600, border: 'none', cursor: 'pointer' }}
                  title={t.view_assessment_report || 'Print / Save AI Agricultural Assessment Report (PDF)'}
                >
                  <FileDown size={18} />
                  <span>{t.view_assessment_report || 'Print / Save Assessment Report (PDF)'}</span>
                </button>

                <button
                  type="button"
                  className="btn-secondary calendar-link-btn"
                  onClick={() => navigate('/calendar')}
                  style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '6px' }}
                  title={t.nav_calendar || 'View Crop Growth Stages & Fertilizer Calculator'}
                >
                  <CalendarDays size={18} />
                  <span>{t.nav_calendar || 'Growth Calendar'}</span>
                </button>

                <button
                  type="button"
                  className="btn-primary dealer-action-btn"
                  onClick={() => navigate('/locate')}
                >
                  <MapPin size={18} />
                  <span>{t.diagnose_locate_btn || 'Find Dealers Near Me'}</span>
                </button>

                <button
                  type="button"
                  className="btn-secondary chat-action-btn"
                  onClick={() => navigate('/chat')}
                  style={{ gridColumn: 'span 2' }}
                >
                  <MessageSquare size={18} />
                  <span>{t.diagnose_chat_btn || 'Ask AI Doctor'}</span>
                </button>
              </div>

              <button
                type="button"
                className="new-scan-text-btn"
                onClick={() => navigate('/scan')}
              >
                <RefreshCw size={14} />
                <span>{t.nav_scan || 'Diagnose another plant or leaf'}</span>
              </button>
            </div>
          </div>

          {/* Right Column: Treatment Protocol (Organic & Chemical Tabs) */}
          <div className="diagnose-treatments-col">
            {/* Treatment Toggle Switcher */}
            <div className="treatment-section">
              <div className="treatment-tabs-container">
                <button
                  type="button"
                  className={`treatment-tab-btn ${activeTab === 'organic' ? 'active-organic' : ''}`}
                  onClick={() => setActiveTab('organic')}
                >
                  <span>🌿 {t.diagnose_organic_tab || 'Organic Remedies'}</span>
                  <span className="tab-count-pill">{diagnosis.organic_cures?.length || 0}</span>
                </button>

                <button
                  type="button"
                  className={`treatment-tab-btn ${activeTab === 'chemical' ? 'active-chemical' : ''}`}
                  onClick={() => setActiveTab('chemical')}
                >
                  <span>🧪 {t.diagnose_chemical_tab || 'Chemical Controls'}</span>
                  <span className="tab-count-pill">{diagnosis.chemical_cures?.length || 0}</span>
                </button>
              </div>

              {/* Treatment Cards List */}
              <div className="treatments-list">
                {treatmentsToDisplay.length > 0 ? (
                  treatmentsToDisplay.map((step, idx) => (
                    <TreatmentCard key={idx} step={step} type={activeTab} />
                  ))
                ) : (
                  <div className="card" style={{ padding: '24px 20px', textAlign: 'center', background: 'var(--bg-subtle)', borderRadius: '8px', border: '1px solid var(--border-subtle)' }}>
                    <div style={{ fontSize: '2rem', marginBottom: '8px' }}>🛡️</div>
                    <h4 style={{ margin: '0 0 6px 0', fontSize: '0.94rem', color: 'var(--ink-primary)' }}>
                      {t.no_chemical_title || 'No Chemical Controls Recommended'}
                    </h4>
                    <p style={{ margin: 0, fontSize: '0.84rem', color: 'var(--ink-secondary)', lineHeight: 1.5 }}>
                      {t.no_chemical_desc || 'Visual screening provides provisional indications only. Do not apply chemical fungicides or synthetic pesticides without in-person confirmation from your local Raitha Samparka Kendra (RSK) or certified agricultural officer.'}
                    </p>
                  </div>
                )}
              </div>

              {/* Tank-Mix Chemical Compatibility Checker */}
              {diagnosis && !diagnosis.is_healthy && (
                <TankMixChecker
                  diagnosis={diagnosis}
                  currentRemedy={treatmentsToDisplay[0]?.action || treatmentsToDisplay[0]?.title}
                  activeTab={activeTab}
                />
              )}
            </div>
          </div>
        </div>
      )}

      {/* Guest Mode Scan Limit Reached Banner on 2nd Completed Scan */}
      {isGuest && (isGuestLimitReached || guestScanCount >= 2) && (
        <div className="card" style={{
          marginTop: '24px',
          padding: '20px 24px',
          background: 'linear-gradient(135deg, rgba(22, 101, 52, 0.15) 0%, rgba(15, 23, 42, 0.25) 100%)',
          border: '1px solid rgba(74, 222, 128, 0.35)',
          borderRadius: '12px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '16px'
        }}>
          <div style={{ maxWidth: '600px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
              <span style={{ fontSize: '1.2rem' }}>🌿</span>
              <strong style={{ fontSize: '1rem', color: '#86efac' }}>
                {t.guest_report_limit_notice || 'You have used your 2 free AI scans'}
              </strong>
            </div>
            <p style={{ margin: 0, fontSize: '0.86rem', color: 'var(--ink-secondary)', lineHeight: 1.5 }}>
              {t.guest_report_limit_sub ||
                'You can still explore AgriScan and view your completed results. Create an account or log in to continue scanning.'}
            </p>
          </div>
          <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
            <button
              type="button"
              className="btn-secondary"
              onClick={() => navigate('/dashboard')}
              style={{ fontSize: '0.88rem', padding: '10px 18px', display: 'inline-flex', alignItems: 'center', gap: '6px' }}
            >
              <Home size={16} />
              <span>{t.guest_limit_back_to_home || t.back_to_home || 'Back to Home'}</span>
            </button>
            <button
              type="button"
              className="btn-primary"
              onClick={() => navigate('/login?mode=signup')}
              style={{ fontSize: '0.88rem', padding: '10px 18px', display: 'inline-flex', alignItems: 'center', gap: '6px' }}
            >
              <UserPlus size={16} />
              <span>{t.guest_limit_create_account || 'Create Free Account'}</span>
            </button>
            <button
              type="button"
              className="btn-secondary"
              onClick={() => navigate('/login?mode=login')}
              style={{ fontSize: '0.88rem', padding: '10px 16px', display: 'inline-flex', alignItems: 'center', gap: '6px' }}
            >
              <LogIn size={16} />
              <span>{t.guest_limit_login || 'Farmer Login'}</span>
            </button>
          </div>
        </div>
      )}

      {/* Official Downloadable PDF Prescription Slip Modal */}
      <PrescriptionSlipModal
        isOpen={isRxModalOpen}
        onClose={() => setIsRxModalOpen(false)}
        diagnosis={diagnosis}
      />
    </div>
  );
}
