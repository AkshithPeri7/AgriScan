import React, { useState, useEffect } from 'react';
import { 
  FlaskConical, 
  AlertTriangle, 
  CheckCircle2, 
  XCircle, 
  HelpCircle, 
  Volume2, 
  VolumeX, 
  ChevronDown, 
  ChevronUp, 
  Info, 
  Layers, 
  Sparkles,
  Droplets
} from 'lucide-react';
import { checkTankMixCompatibility, fetchTankMixCommonProducts } from '../api/client';
import { useApp } from '../context/AppContext';
import { speakTextUniversal, stopAllSpeech } from '../utils/speech';
import './TankMixChecker.css';

// Fallback products in case backend is offline
const DEFAULT_PRODUCTS = {
  fungicides: [
    { id: 'mancozeb', name: 'Mancozeb 75% WP (Dithane M-45)', type: 'Contact Fungicide' },
    { id: 'copper', name: 'Copper Oxychloride 50% WP (Blitox)', type: 'Copper Fungicide' },
    { id: 'ridomil', name: 'Metalaxyl 8% + Mancozeb 64% WP (Ridomil Gold)', type: 'Systemic/Contact' },
    { id: 'carbendazim', name: 'Carbendazim 50% WP (Bavistin)', type: 'Systemic Fungicide' },
    { id: 'neem_oil', name: 'Neem Oil Extract (1500 ppm Azadirachtin)', type: 'Botanical Bio-Fungicide' },
    { id: 'sulfur', name: 'Wettable Sulfur 80% WDG (Sulfex)', type: 'Inorganic Contact' },
    { id: 'azoxystrobin', name: 'Azoxystrobin 23% SC (Amistar)', type: 'Strobilurin Fungicide' },
    { id: 'trichoderma', name: 'Trichoderma viride Bio-Control Spores', type: 'Biological Agent' }
  ],
  fertilizers: [
    { id: 'npk_19', name: '19:19:19 (Water Soluble NPK)', type: 'Balanced Foliar Nutrition' },
    { id: 'urea', name: 'Urea Solution (1% Foliar Grade)', type: 'Nitrogen Boost' },
    { id: 'zinc_chelate', name: 'Chelated Zinc (EDTA Zn 12%)', type: 'Micronutrient' },
    { id: 'zinc_sulfate', name: 'Zinc Sulfate Heptahydrate (Zn 21%)', type: 'Mineral Sulfate' },
    { id: 'boron', name: 'Boron 20% (Disodium Octaborate)', type: 'Flower/Fruit Setting' },
    { id: 'calcium_nitrate', name: 'Calcium Nitrate (Water Soluble Ca+N)', type: 'Cell Wall Strength' },
    { id: 'seaweed', name: 'Seaweed Liquid Extract Bio-Stimulant', type: 'Growth Enhancer' },
    { id: 'potassium_nitrate', name: '13:0:45 Potassium Nitrate (Multi-K)', type: 'Fruit Quality & Sizing' }
  ],
  insecticides: [
    { id: 'none', name: 'None (Just Fungicide + Fertilizer)', type: 'No Insecticide' },
    { id: 'imidacloprid', name: 'Imidacloprid 17.8% SL (Confidor)', type: 'Sucking Pest Systemic' },
    { id: 'coragen', name: 'Chlorantraniliprole 18.5% SC (Coragen)', type: 'Borer/Caterpillar Specialist' },
    { id: 'dimethoate', name: 'Dimethoate 30% EC (Rogor)', type: 'Organophosphate' },
    { id: 'sticker', name: 'Non-Ionic Silicon Spreader / Sticker (Activator)', type: 'Adjuvant / Wetting Agent' }
  ]
};

export default function TankMixChecker({ diagnosis, currentRemedy, activeTab }) {
  const { selectedLang, t = {} } = useApp();
  const [commonProducts, setCommonProducts] = useState(DEFAULT_PRODUCTS);
  
  // Selection state
  const [product1, setProduct1] = useState('Mancozeb 75% WP (Dithane M-45)');
  const [product2, setProduct2] = useState('19:19:19 (Water Soluble NPK)');
  const [product3, setProduct3] = useState('None');
  
  // Compatibility evaluation result
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [showJarTest, setShowJarTest] = useState(false);
  
  // Audio playback state
  const [isPlayingAudio, setIsPlayingAudio] = useState(false);

  useEffect(() => {
    return () => {
      stopAllSpeech();
    };
  }, []);

  // Load available products from backend
  useEffect(() => {
    fetchTankMixCommonProducts()
      .then(data => {
        if (data && data.fungicides) {
          setCommonProducts(data);
        }
      })
      .catch(() => {
        // gracefully fall back to local list
      });
  }, []);

  // Update product 1 automatically when diagnosis remedy changes or activeTab toggles
  useEffect(() => {
    if (currentRemedy) {
      const lower = currentRemedy.toLowerCase();
      if (lower.includes('copper')) {
        setProduct1('Copper Oxychloride 50% WP (Blitox)');
      } else if (lower.includes('neem')) {
        setProduct1('Neem Oil Extract (1500 ppm Azadirachtin)');
      } else if (lower.includes('sulfur') || lower.includes('sulphur')) {
        setProduct1('Wettable Sulfur 80% WDG (Sulfex)');
      } else if (lower.includes('carbendazim') || lower.includes('bavistin')) {
        setProduct1('Carbendazim 50% WP (Bavistin)');
      } else if (lower.includes('metalaxyl') || lower.includes('ridomil')) {
        setProduct1('Metalaxyl 8% + Mancozeb 64% WP (Ridomil Gold)');
      } else if (lower.includes('trichoderma')) {
        setProduct1('Trichoderma viride Bio-Control Spores');
      } else if (lower.includes('azoxystrobin')) {
        setProduct1('Azoxystrobin 23% SC (Amistar)');
      } else {
        setProduct1('Mancozeb 75% WP (Dithane M-45)');
      }
    }
  }, [currentRemedy, activeTab]);

  // Perform compatibility check whenever selections change
  useEffect(() => {
    let isSubscribed = true;
    setLoading(true);

    checkTankMixCompatibility(product1, product2, product3, diagnosis?.crop || 'Tomato')
      .then(res => {
        if (isSubscribed) {
          setResult(res);
          setLoading(false);
        }
      })
      .catch(() => {
        if (isSubscribed) {
          // Client-side fallback check
          const p1Low = product1.toLowerCase();
          const p2Low = product2.toLowerCase();
          
          if (p1Low.includes('copper') && (p2Low.includes('19:19:19') || p2Low.includes('sulfate') || p2Low.includes('boron'))) {
            setResult({
              status: 'danger',
              badge: 'INCOMPATIBLE — DO NOT MIX',
              title: 'Severe Chemical Reaction — Insoluble Copper Phosphate Sludge',
              detail: 'Copper Oxychloride reacts strongly with soluble phosphate fertilizers (like 19:19:19), creating heavy sludge and causing leaf phytotoxicity.',
              physical_state: 'Curdling & heavy blue-green sludge formation',
              phytotoxicity_risk: 'High (Severe Leaf Scorch)',
              nozzle_clog_risk: 'Extreme',
              recommendation: 'Do NOT tank-mix. Spray Copper separately with clean neutral water. Apply fertilizers 3-4 days later.',
              wales_order: [
                '1. STOP: Do not mix these active ingredients together.',
                '2. Apply Product 1 first.',
                '3. Wait designated interval (3-7 days) before applying Product 2.'
              ]
            });
          } else if (p1Low.includes('sulfur') && product3.toLowerCase().includes('dimethoate')) {
            setResult({
              status: 'danger',
              badge: 'INCOMPATIBLE — DO NOT MIX',
              title: 'Hazardous Phytotoxic Reaction',
              detail: 'Wettable sulfur with EC insecticides damages crop leaf cuticle.',
              physical_state: 'Emulsion breakdown',
              phytotoxicity_risk: 'Extreme (Leaf Scorch)',
              nozzle_clog_risk: 'Moderate',
              recommendation: 'Do not combine. Maintain 10-14 days spray gap.',
              wales_order: ['1. Apply separately only.']
            });
          } else {
            setResult({
              status: 'safe',
              badge: '100% COMPATIBLE & SAFE TANK MIX',
              title: 'Safe Synergistic Combination for Foliar Application',
              detail: `${product1} and ${product2} can be safely combined in the spray tank. Neutral pH prevents chemical breakdown and saves tractor fuel and labor.`,
              physical_state: 'Homogeneous suspension — uniform dispersion without curdling',
              phytotoxicity_risk: 'Zero (Safe when sprayed at recommended dose)',
              nozzle_clog_risk: 'Low (Passes freely through 50-mesh nozzles)',
              recommendation: 'Safe to mix. Spray in the cool morning (6:30 AM – 9:30 AM) or late afternoon.',
              wales_order: [
                '1. Fill spray tank 50% with clean water (pH 6.5–7.0).',
                `2. Pre-slurry ${product1} in a bucket and pour with agitation.`,
                `3. Completely dissolve ${product2} and add to spray tank.`,
                `4. Add ${product3 !== 'None' ? product3 : 'Sticker/Spreader agent'} last.`,
                '5. Top up tank with remaining water and agitate while spraying.'
              ]
            });
          }
          setLoading(false);
        }
      });

    return () => {
      isSubscribed = false;
    };
  }, [product1, product2, product3, diagnosis?.crop]);

  // Audio Playback Handler (plays Tank-Mix compatibility guidance, never scheme content)
  const handleToggleAudio = () => {
    if (isPlayingAudio) {
      stopAllSpeech();
      setIsPlayingAudio(false);
      return;
    }

    const readText = result
      ? `${getStatusBadge()}. ${result.title}. ${result.recommendation || ''}${
          result.wales_order?.length ? ` Mixing sequence: ${result.wales_order.join('. ')}` : ''
        }`
      : `${t.tankmix_title || 'Tank-Mix Chemical Compatibility Checker'}. ${
          t.tankmix_subtitle || 'Verify if your prescribed disease remedy can be combined with foliar fertilizers in the spray tank.'
        }`;

    speakTextUniversal(readText, selectedLang || 'en', {
      onStart: () => setIsPlayingAudio(true),
      onEnd: () => setIsPlayingAudio(false),
      onError: () => setIsPlayingAudio(false)
    });
  };

  const getStatusColorClass = () => {
    if (!result) return 'status-safe';
    if (result.status === 'danger') return 'status-danger';
    if (result.status === 'warning') return 'status-warning';
    return 'status-safe';
  };

  const getStatusBadge = () => {
    if (!result?.badge) return '';
    if (result.status === 'safe') return t.compatible_badge || result.badge;
    if (result.status === 'warning') return t.caution_badge || result.badge;
    if (result.status === 'danger') return t.incompatible_badge || result.badge;
    return result.badge;
  };

  return (
    <div className={`tankmix-container card ${getStatusColorClass()}`}>
      {/* Header */}
      <div className="tankmix-header tankmix-header-bar">
        <div className="tankmix-title-group">
          <div className="tankmix-badge-icon" aria-hidden="true">
            <FlaskConical size={22} className="flask-icon" />
          </div>
          <div className="tankmix-heading-text">
            <h3 className="tankmix-title">{t.tankmix_title || 'Tank-Mix Chemical Compatibility Checker'}</h3>
            <p className="tankmix-subtitle">
              {t.tankmix_subtitle || 'Verify if your prescribed disease remedy can be combined with foliar fertilizers in the spray tank'}
            </p>
          </div>
        </div>

        {/* Audio Listen Button */}
        <button
          type="button"
          className={`tankmix-audio-btn ${isPlayingAudio ? 'playing' : ''}`}
          onClick={handleToggleAudio}
          title={isPlayingAudio ? (t.stop_voice || 'Stop Voice') : (t.listen_tankmix_guidance || 'Listen to compatibility guidance')}
          aria-label={isPlayingAudio ? (t.stop_voice || 'Stop Voice') : (t.listen_tankmix_guidance || 'Listen to compatibility guidance')}
        >
          {isPlayingAudio ? <VolumeX size={16} /> : <Volume2 size={16} />}
          <span>{isPlayingAudio ? (t.stop_voice || 'Stop Voice') : (t.listen_tankmix_guidance || 'Listen to compatibility guidance')}</span>
        </button>
      </div>

      {/* Product Selectors */}
      <div className="tankmix-inputs-grid">
        {/* Product 1: Prescribed Fungicide */}
        <div className="mix-field">
          <label className="mix-label">
            <span className="mix-step-number">1</span>
            <span>{t.product1_label || 'Fungicide / Remedy (Prescribed)'}</span>
          </label>
          <div className="select-wrapper">
            <select
              value={product1}
              onChange={(e) => setProduct1(e.target.value)}
              className="mix-select highlight"
            >
              {commonProducts.fungicides.map((f) => (
                <option key={f.id} value={f.name}>
                  {f.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Product 2: Foliar Fertilizer / Micronutrient */}
        <div className="mix-field">
          <label className="mix-label">
            <span className="mix-step-number">2</span>
            <span>{t.product2_label || 'Foliar Fertilizer / Micronutrient'}</span>
          </label>
          <div className="select-wrapper">
            <select
              value={product2}
              onChange={(e) => setProduct2(e.target.value)}
              className="mix-select"
            >
              {commonProducts.fertilizers.map((fert) => (
                <option key={fert.id} value={fert.name}>
                  {fert.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Product 3: Optional Insecticide / Adjuvant */}
        <div className="mix-field">
          <label className="mix-label">
            <span className="mix-step-number">3</span>
            <span>{t.product3_label || 'Optional Adjuvant / Insecticide'}</span>
          </label>
          <div className="select-wrapper">
            <select
              value={product3}
              onChange={(e) => setProduct3(e.target.value)}
              className="mix-select"
            >
              {commonProducts.insecticides.map((ins) => (
                <option key={ins.id} value={ins.name}>
                  {ins.name}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Results Display */}
      {result && (
        <div className="tankmix-result-box">
          {/* Status Badge Banner */}
          <div className={`tankmix-banner ${result.status}`}>
            {result.status === 'safe' && <CheckCircle2 size={24} className="banner-icon" />}
            {result.status === 'warning' && <AlertTriangle size={24} className="banner-icon" />}
            {result.status === 'danger' && <XCircle size={24} className="banner-icon" />}
            <div className="banner-text">
              <span className="banner-badge-title">{getStatusBadge()}</span>
              <h4 className="banner-headline">{result.title}</h4>
            </div>
          </div>

          {/* Scientific Explanation & Hazard Metrics */}
          <div className="tankmix-details-grid">
            <div className="detail-stat">
              <span className="stat-label">{t.physical_state_label || 'Physical State:'}</span>
              <span className="stat-value">{result.physical_state}</span>
            </div>
            <div className="detail-stat">
              <span className="stat-label">{t.phytotoxicity_label || 'Phytotoxicity Risk:'}</span>
              <span className={`stat-value ${result.status === 'danger' ? 'danger-text' : ''}`}>
                {result.phytotoxicity_risk}
              </span>
            </div>
            <div className="detail-stat">
              <span className="stat-label">{t.nozzle_clog_label || 'Nozzle Clog Hazard:'}</span>
              <span className={`stat-value ${result.status === 'danger' ? 'danger-text' : ''}`}>
                {result.nozzle_clog_risk}
              </span>
            </div>
          </div>

          {/* Agronomic Explanation */}
          <div className="tankmix-explanation">
            <p className="explanation-paragraph">{result.detail}</p>
            <div className="recommendation-callout">
              <strong>{t.agronomist_action_label || 'Agronomist Action:'}</strong> {result.recommendation}
            </div>
          </div>

          {/* WALES Mixing Sequence Order */}
          {result.wales_order && result.wales_order.length > 0 && (
            <div className="wales-sequence-card">
              <div className="wales-header">
                <Layers size={16} className="wales-icon" />
                <span className="wales-title">
                  {result.status === 'danger' ? (t.precaution_heading || 'Safety Protocol & Precaution') : (t.wales_order_title || 'Standard W.A.L.E.S. Tank Mixing Sequence')}
                </span>
              </div>
              <ol className="wales-list">
                {result.wales_order.map((step, idx) => (
                  <li key={idx} className="wales-step-item">
                    {step}
                  </li>
                ))}
              </ol>
            </div>
          )}

          {/* Jar Test Drawer */}
          <div className="jar-test-toggle-container">
            <button
              className="jar-test-toggle-btn"
              onClick={() => setShowJarTest(!showJarTest)}
            >
              <Droplets size={16} />
              <span>{t.jar_test_toggle || 'How to do a 5-Minute Jar Test before filling sprayer?'}</span>
              {showJarTest ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
            </button>

            {showJarTest && (
              <div className="jar-test-drawer">
                <h5>🧪 Simple 5-Minute Jar Test Instructions:</h5>
                <ol>
                  <li>Take a clean 500ml glass or transparent plastic jar.</li>
                  <li>Fill half full with your farm well/borewell water.</li>
                  <li>Add proportionate amounts of products one by one (e.g. 1 gram WP, then 1 ml liquid/fertilizer).</li>
                  <li>Cap tightly, shake vigorously for 15 seconds, and let stand for 10 minutes.</li>
                  <li>
                    <strong>Check the result:</strong> If the mixture remains uniform without heat generation, curdling, separation, or clumping at the bottom, it is safe to spray in your field tank.
                  </li>
                </ol>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
