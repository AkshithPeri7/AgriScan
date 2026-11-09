import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import ConfidenceRing from '../components/ConfidenceRing';
import TreatmentCard from '../components/TreatmentCard';
import SpeechButton from '../components/SpeechButton';
import { fetchDiseaseKnowledge } from '../api/client';
import { getCropDisplayName } from '../utils/cropNames';
import {
  MapPin,
  MessageSquare,
  RefreshCw,
  Lightbulb,
  CheckCircle2,
  AlertTriangle,
  Sparkles
} from 'lucide-react';
import './Diagnose.css';

export default function Diagnose() {
  const { t, latestDiagnosis, selectedCrop, selectedLang, setLatestDiagnosis } = useApp();
  const navigate = useNavigate();

  // Active treatment tab: 'organic' or 'chemical'
  const [activeTab, setActiveTab] = useState('organic');
  const [loading, setLoading] = useState(false);

  // If no diagnosis is currently set, fetch default knowledge for the selected crop
  useEffect(() => {
    if (!latestDiagnosis) {
      setLoading(true);
      fetchDiseaseKnowledge(selectedCrop, selectedLang)
        .then((data) => {
          setLatestDiagnosis({
            scan_id: 'scn_default',
            crop: data.crop,
            disease_name: data.disease_name,
            latin_name: data.latin_name,
            confidence: 94.6,
            severity: data.severity_level,
            organic_cures: data.organic_cures,
            chemical_cures: data.chemical_cures,
            prevention_tip: data.prevention_tip,
            timestamp: new Date().toISOString()
          });
        })
        .catch((err) => console.warn('Knowledge fetch fallback:', err))
        .finally(() => setLoading(false));
    }
  }, [latestDiagnosis, selectedCrop, selectedLang, setLatestDiagnosis]);

  const diagnosis = latestDiagnosis || {
    crop: selectedCrop,
    disease_name: `${selectedCrop} Early Blight`,
    latin_name: 'Alternaria solani',
    confidence: 94.6,
    severity: 'Medium',
    organic_cures: [
      {
        step: 1,
        action: 'Neem Oil Spray (1500 ppm)',
        dosage: '5 ml per liter of water every 7 days',
        precaution: 'Spray during early morning or after 4 PM to prevent leaf scorching.',
        description: 'Botanical antifungal agent disrupting fungal spore germination.'
      }
    ],
    chemical_cures: [
      {
        step: 1,
        action: 'Mancozeb 75% WP',
        dosage: '2.5 g per liter of water',
        precaution: 'Wear protective mask and observe a 7-day pre-harvest waiting interval.',
        description: 'Broad-spectrum contact protective fungicide.'
      }
    ],
    prevention_tip: 'Avoid overhead irrigation to keep foliage dry. Maintain 60 cm row spacing.',
    timestamp: new Date().toISOString()
  };

  // Build natural human-sounding prescription readout in the user's selected language
  const cropDisplayName = getCropDisplayName(diagnosis.crop, selectedLang);
  const isHealthy = diagnosis.severity === 'Healthy' || diagnosis.disease_name?.toLowerCase().includes('healthy');

  let speechText = '';
  if (isHealthy) {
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
    const organicDosage = organic?.dosage || '';
    const organicPrecaution = organic?.precaution || '';

    const DISEASE_SPEECH_BUILDERS = {
      te: `${cropDisplayName} పంటలో ${diagnosis.disease_name} గుర్తించబడింది. సిఫార్సు చేసిన సేంద్రీయ నివారణ: ${organicAction}. మోతాదు: ${organicDosage}. ముఖ్యమైన రైతు జాగ్రత్త: ${organicPrecaution}.`,
      kn: `${cropDisplayName} ಬೆಳೆಯಲ್ಲಿ ${diagnosis.disease_name} ಕಂಡುಬಂದಿದೆ. ಶಿಫಾರಸು ಮಾಡಿದ ಸಾವಯವ ಪರಿಹಾರ: ${organicAction}. ಪ್ರಮಾಣ: ${organicDosage}. ರೈತರ ಮುನ್ನೆಚ್ಚರಿಕೆ: ${organicPrecaution}.`,
      hi: `${cropDisplayName} की फसल में ${diagnosis.disease_name} की पहचान हुई है। अनुशंसित जैविक उपचार: ${organicAction}। उपयोग की मात्रा: ${organicDosage}। किसान सावधानी: ${organicPrecaution}।`,
      ta: `${cropDisplayName} பயிரில் ${diagnosis.disease_name} கண்டறியப்பட்டுள்ளது. பரிந்துரைக்கப்பட்ட இயற்கை தீர்வு: ${organicAction}. அளவு: ${organicDosage}. விவசாயி எச்சரிக்கை: ${organicPrecaution}.`,
      ml: `${cropDisplayName} വിളയിൽ ${diagnosis.disease_name} ബാധിച്ചതായി കണ്ടെത്തി. ശുപാർശ ചെയ്യുന്ന ജൈവ പ്രതിവിധി: ${organicAction}. അളവ്: ${organicDosage}. കർഷക ജാഗ്രത: ${organicPrecaution}.`,
      mr: `${cropDisplayName} पिकावर ${diagnosis.disease_name} आढळला आहे. शिफारस केलेले सेंद्रिय नियंत्रण: ${organicAction}. प्रमाण: ${organicDosage}. शेतकऱ्यांसाठी काळजी: ${organicPrecaution}.`,
      gu: `${cropDisplayName} ના પાકમાં ${diagnosis.disease_name} રોગ જણાયો છે. ભલામણ કરેલ જૈવિક ઉપચાર: ${organicAction}. માત્રા: ${organicDosage}. ખેડૂત સાવચેતી: ${organicPrecaution}.`,
      pa: `${cropDisplayName} ਦੀ ਫ਼ਸਲ ਵਿੱਚ ${diagnosis.disease_name} ਦੀ ਪਛਾਣ ਹੋਈ ਹੈ। ਸਿਫ਼ਾਰਸ਼ ਕੀਤਾ ਜੈਵਿਕ ਇਲਾਜ: ${organicAction}। ਖੁਰਾਕ: ${organicDosage}। ਕਿਸਾਨ ਸਾਵਧਾਨੀ: ${organicPrecaution}।`,
      bn: `${cropDisplayName} ফসলে ${diagnosis.disease_name} সনাক্ত হয়েছে। প্রস্তাবিত জৈব প্রতিকার: ${organicAction}। মাত্রা: ${organicDosage}। কৃষকের সতর্কতা: ${organicPrecaution}।`,
      or: `${cropDisplayName} ଫସଲରେ ${diagnosis.disease_name} ଚିହ୍ନଟ ହୋଇଛି। ସୁପାରିଶ କରାଯାଇଥିବା ଜୈବିକ ଉପଚାର: ${organicAction}। ମାତ୍ରା: ${organicDosage}। କୃଷକ ସତର୍କତା: ${organicPrecaution}।`,
      as: `${cropDisplayName} শস্যত ${diagnosis.disease_name} ধৰা পৰিছে। প্ৰস্তাৱিত জৈৱিক প্ৰতিকাৰ: ${organicAction}। মাত্ৰা: ${organicDosage}। কৃষকৰ সাৱধানতা: ${organicPrecaution}।`,
      ur: `${cropDisplayName} کی فصل میں ${diagnosis.disease_name} کی شناخت ہوئی ہے۔ تجویز کردہ نامیاتی علاج: ${organicAction}۔ خوراک: ${organicDosage}۔ کسانوں کے لیے احتیاط: ${organicPrecaution}۔`,
      en: `Identified ${diagnosis.disease_name} on ${cropDisplayName}. Recommended organic treatment: ${organicAction}. Recommended dosage: ${organicDosage}. Farmer precaution: ${organicPrecaution}.`
    };
    speechText = DISEASE_SPEECH_BUILDERS[selectedLang] || DISEASE_SPEECH_BUILDERS['en'];
  }

  const treatmentsToDisplay =
    activeTab === 'organic' ? diagnosis.organic_cures || [] : diagnosis.chemical_cures || [];

  return (
    <div className="diagnose-screen container">
      {/* Top Breadcrumb & ID */}
      <div className="diagnose-meta-bar">
        <span className="diagnose-crop-badge">🌿 {getCropDisplayName(diagnosis.crop, selectedLang)} ({t.nav_diagnose || 'Pathology'})</span>
        <span className="diagnose-timestamp">
          {new Date(diagnosis.timestamp).toLocaleDateString(undefined, {
            month: 'short',
            day: 'numeric',
            year: 'numeric'
          })}
        </span>
      </div>

      <div className="diagnose-dashboard-grid">
        {/* Left Column: Diagnosis summary, metrics & farmer next steps */}
        <div className="diagnose-main-col">
          {/* Disease Diagnosis Hero Card */}
          <div className="disease-hero-card card">
            <div className="disease-header-row">
              <div className="disease-titles">
                <h1 className="disease-primary-name">{diagnosis.disease_name}</h1>
                <p className="disease-latin-name">{diagnosis.latin_name}</p>
              </div>

              {/* Audio TTS Listen Button */}
              <SpeechButton textToRead={speechText} />
            </div>

            {/* Metrics Bar */}
            <div className="diagnostic-metrics-row">
              <ConfidenceRing percentage={diagnosis.confidence} size={96} strokeWidth={8} />

              <div className="metrics-descriptors">
                <div className="metric-box">
                  <span className="metric-label">{t.severity_level || 'Severity Level'}</span>
                  <span
                    className={`severity-pill ${
                      isHealthy
                        ? 'badge-green'
                        : diagnosis.severity === 'High'
                        ? 'badge-rust'
                        : diagnosis.severity === 'Medium'
                        ? 'badge-gold'
                        : 'badge-green'
                    }`}
                  >
                    {isHealthy ? <CheckCircle2 size={14} /> : diagnosis.severity === 'High' ? <AlertTriangle size={14} /> : null}
                    {isHealthy ? (t.healthy_status || 'Healthy Plant') : `${diagnosis.severity} ${t.severity_level || 'Severity'}`}
                  </span>
                </div>

                <div className="metric-box">
                  <span className="metric-label">{t.pathogen_type || 'Pathogen Type'}</span>
                  <span className="pathogen-type">{isHealthy ? (t.no_disease_detected || 'No Disease Detected') : (diagnosis.pathogen_type || 'Foliar Infection')}</span>
                </div>
              </div>
            </div>
          </div>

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
            <h4 className="actions-title">{t.farmer_label ? `${t.farmer_label} - Next Steps` : 'Next Steps for Farmers'}</h4>
            <div className="actions-grid">
              <button
                className="btn-primary dealer-action-btn"
                onClick={() => navigate('/locate')}
              >
                <MapPin size={18} />
                <span>{t.diagnose_locate_btn || 'Find Dealers Near Me'}</span>
              </button>

              <button
                className="btn-secondary chat-action-btn"
                onClick={() => navigate('/chat')}
              >
                <MessageSquare size={18} />
                <span>{t.diagnose_chat_btn || 'Ask AI Doctor'}</span>
              </button>
            </div>

            <button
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
                className={`treatment-tab-btn ${activeTab === 'organic' ? 'active-organic' : ''}`}
                onClick={() => setActiveTab('organic')}
              >
                <span>🌿 {t.diagnose_organic_tab || 'Organic Remedies'}</span>
                <span className="tab-count-pill">{diagnosis.organic_cures?.length || 0}</span>
              </button>

              <button
                className={`treatment-tab-btn ${activeTab === 'chemical' ? 'active-chemical' : ''}`}
                onClick={() => setActiveTab('chemical')}
              >
                <span>🧪 {t.diagnose_chemical_tab || 'Chemical Controls'}</span>
                <span className="tab-count-pill">{diagnosis.chemical_cures?.length || 0}</span>
              </button>
            </div>

            {/* Treatment Cards List */}
            <div className="treatments-list">
              {treatmentsToDisplay.map((step, idx) => (
                <TreatmentCard key={idx} step={step} type={activeTab} />
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
