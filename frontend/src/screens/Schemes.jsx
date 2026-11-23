import React, { useState, useEffect } from 'react';
import { 
  Landmark, 
  Search, 
  Sparkles, 
  CheckCircle2, 
  ExternalLink, 
  PhoneCall, 
  FileText, 
  HelpCircle, 
  ChevronDown, 
  ChevronUp, 
  Volume2, 
  VolumeX, 
  Calculator,
  ShieldCheck,
  Check,
  Building2,
  Layers
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { fetchGovernmentSchemes, fetchSchemeCategories, getAudioTTSUrl } from '../api/client';
import './Schemes.css';

// Fallback scheme categories
const DEFAULT_CATEGORIES = [
  { id: 'all', label: 'All Schemes & Subsidies', icon: '🏛️' },
  { id: 'sprayer', label: 'Crop Protection & Sprayers', icon: '🧪' },
  { id: 'irrigation', label: 'Drip Irrigation & Water', icon: '💧' },
  { id: 'relief', label: 'Direct Benefit Transfer (DBT)', icon: '🌾' },
  { id: 'machinery', label: 'Farm Mechanization & Tractors', icon: '🚜' },
  { id: 'organic', label: 'Organic & Soil Health', icon: '🌱' },
  { id: 'credit', label: 'Low-Interest Agri Loans (KCC)', icon: '💳' }
];

export default function Schemes() {
  const { t, selectedLang } = useApp();
  
  const [categories, setCategories] = useState(DEFAULT_CATEGORIES);
  const [activeCategory, setActiveCategory] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [schemes, setSchemes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [expandedSchemeId, setExpandedSchemeId] = useState(null);

  // Audio Speech state
  const [activeAudioSchemeId, setActiveAudioSchemeId] = useState(null);
  const [audioElement, setAudioElement] = useState(null);

  // Subsidy Estimator Quick Tool state
  const [estimatorOpen, setEstimatorOpen] = useState(false);
  const [landCategory, setLandCategory] = useState('small'); // 'small' (< 2 ha) or 'large' (> 2 ha)
  const [farmerSocialCategory, setFarmerSocialCategory] = useState('general'); // 'general' or 'sc_st_women'

  // Load Categories & Schemes
  useEffect(() => {
    fetchSchemeCategories()
      .then(cats => {
        if (cats && cats.length) setCategories(cats);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    let isSubscribed = true;
    setLoading(true);

    fetchGovernmentSchemes(activeCategory, searchQuery, 'all', selectedLang)
      .then(data => {
        if (isSubscribed) {
          const list = Array.isArray(data) ? data : (data?.schemes || []);
          setSchemes(list);
          setLoading(false);
        }
      })
      .catch(err => {
        if (isSubscribed) {
          console.warn('Failed to load schemes from server:', err);
          setLoading(false);
        }
      });

    return () => {
      isSubscribed = false;
    };
  }, [activeCategory, searchQuery, selectedLang]);

  const handleToggleExpand = (id) => {
    setExpandedSchemeId(prev => (prev === id ? null : id));
  };

  // Audio Readout Handler
  const handleToggleAudio = (e, scheme) => {
    e.stopPropagation();

    if (activeAudioSchemeId === scheme.id && audioElement) {
      audioElement.pause();
      setActiveAudioSchemeId(null);
      return;
    }

    if (audioElement) {
      audioElement.pause();
    }

    const narrationText = `${scheme.name}. ${scheme.description}. Key benefit: ${scheme.subsidy_amount}. Subsidy: ${scheme.subsidy_percentage}. Eligibility: ${scheme.eligibility}. Apply online at ${scheme.official_portal_url} or visit nearest Raitha Samparka Kendra. Helpline: ${scheme.helpline_number}.`;
    const ttsUrl = getAudioTTSUrl(narrationText, selectedLang || 'en');
    const audio = new Audio(ttsUrl);

    audio.onended = () => setActiveAudioSchemeId(null);
    audio.onerror = () => setActiveAudioSchemeId(null);

    setAudioElement(audio);
    setActiveAudioSchemeId(scheme.id);
    audio.play().catch(() => setActiveAudioSchemeId(null));
  };

  // Calculation for Estimator
  const getEstimatedEntitlement = () => {
    const isSmall = landCategory === 'small';
    const isSpecial = farmerSocialCategory === 'sc_st_women';

    if (isSpecial && isSmall) {
      return {
        drip: '90% Subsidy',
        sprayers: '50% to 60% Subsidy',
        tractors: 'Up to ₹1,00,000 Support',
        note: 'You qualify for Priority Tier 1 Maximum Government Assistance as a Small/Marginal SC/ST or Woman Cultivator.'
      };
    } else if (isSmall) {
      return {
        drip: '75% to 90% Subsidy',
        sprayers: '50% Subsidy',
        tractors: 'Up to ₹75,000 Support',
        note: 'You qualify for Small/Marginal Farmer subsidies on micro-irrigation and knapsack equipment.'
      };
    } else if (isSpecial) {
      return {
        drip: '75% Subsidy',
        sprayers: '50% Subsidy',
        tractors: '40% to 50% Subsidy',
        note: 'You receive preferential SC/ST and Women Farmer equipment quotas across Central & State departments.'
      };
    } else {
      return {
        drip: '55% Subsidy',
        sprayers: '40% Subsidy',
        tractors: 'Up to ₹75,000 Support',
        note: 'You qualify for Standard General Farmer subsidies across all mechanization and irrigation programs.'
      };
    }
  };

  const estimated = getEstimatedEntitlement();

  return (
    <div className="schemes-screen container">
      {/* Hero Header */}
      <div className="schemes-hero-card card">
        <div className="schemes-hero-header">
          <div className="schemes-badge-icon">
            <Landmark size={28} />
          </div>
          <div className="schemes-hero-text">
            <div className="schemes-eyebrow">
              <Sparkles size={14} />
              <span>National & State Agricultural Welfare</span>
            </div>
            <h1 className="schemes-main-title">{t.schemes_title || 'Government Schemes & Subsidies Navigator'}</h1>
            <p className="schemes-main-subtitle">
              {t.schemes_subtitle || 'Verify your eligibility, subsidy percentages, required documents, and direct application links for central and state farm benefits.'}
            </p>
          </div>
        </div>

        {/* National Toll-Free Helpline Banner */}
        <div className="helpline-callout">
          <div className="helpline-left">
            <div className="helpline-icon-pill">
              <PhoneCall size={18} />
            </div>
            <div>
              <span className="helpline-label">{t.kisan_call_centre || 'Kisan Call Centre (Toll-Free, 22 Languages):'}</span>
              <a href="tel:18001801551" className="helpline-number">
                1800-180-1551
              </a>
              <span className="helpline-timing"> (6:00 AM – 10:00 PM Daily)</span>
            </div>
          </div>
          <button 
            className="estimator-toggle-btn"
            onClick={() => setEstimatorOpen(!estimatorOpen)}
          >
            <Calculator size={16} />
            <span>{estimatorOpen ? (t.hide_subsidy_btn || 'Hide Subsidy Calculator') : (t.check_subsidy_btn || 'Check My Subsidy Entitlement')}</span>
            {estimatorOpen ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          </button>
        </div>

        {/* Subsidy Estimator Drawer */}
        {estimatorOpen && (
          <div className="estimator-drawer">
            <h4 className="estimator-title">
              <Calculator size={18} />
              <span>{t.estimator_title || 'Quick Subsidy Entitlement Estimator'}</span>
            </h4>
            <div className="estimator-form-row">
              <div className="estimator-field">
                <label className="estimator-label">{t.landholding_label || '1. Total Landholding:'}</label>
                <div className="estimator-radio-group">
                  <button
                    type="button"
                    className={`estimator-pill ${landCategory === 'small' ? 'selected' : ''}`}
                    onClick={() => setLandCategory('small')}
                  >
                    {t.est_small_marginal || 'Small / Marginal (< 2 Hectares / 5 Acres)'}
                  </button>
                  <button
                    type="button"
                    className={`estimator-pill ${landCategory === 'large' ? 'selected' : ''}`}
                    onClick={() => setLandCategory('large')}
                  >
                    {t.est_medium_large || 'Medium / Large (> 2 Hectares)'}
                  </button>
                </div>
              </div>

              <div className="estimator-field">
                <label className="estimator-label">{t.social_category_label || '2. Farmer Social Category:'}</label>
                <div className="estimator-radio-group">
                  <button
                    type="button"
                    className={`estimator-pill ${farmerSocialCategory === 'general' ? 'selected' : ''}`}
                    onClick={() => setFarmerSocialCategory('general')}
                  >
                    {t.est_general || 'General Farmer'}
                  </button>
                  <button
                    type="button"
                    className={`estimator-pill ${farmerSocialCategory === 'sc_st_women' ? 'selected' : ''}`}
                    onClick={() => setFarmerSocialCategory('sc_st_women')}
                  >
                    {t.est_sc_st_women || 'SC / ST / Women Farmer'}
                  </button>
                </div>
              </div>
            </div>

            {/* Estimated Results */}
            <div className="estimator-results-box">
              <div className="est-stat">
                <span className="est-stat-label">💧 Drip / Micro-Irrigation</span>
                <span className="est-stat-val text-green">{estimated.drip}</span>
              </div>
              <div className="est-stat">
                <span className="est-stat-label">🧪 Battery & Power Sprayers</span>
                <span className="est-stat-val text-green">{estimated.sprayers}</span>
              </div>
              <div className="est-stat">
                <span className="est-stat-label">🚜 Mini-Tractors & Mechanization</span>
                <span className="est-stat-val text-green">{estimated.tractors}</span>
              </div>
              <div className="est-stat">
                <span className="est-stat-label">🌾 Direct DBT Income</span>
                <span className="est-stat-val text-green">₹6,000 / year (PM-KISAN)</span>
              </div>
            </div>
            <p className="est-note">{estimated.note}</p>
          </div>
        )}
      </div>

      {/* Search & Category Filter Controls */}
      <div className="schemes-controls-section">
        {/* Search Input */}
        <div className="schemes-search-bar">
          <Search size={18} className="search-icon" />
          <input
            type="text"
            className="schemes-search-input"
            placeholder={t.search_schemes_placeholder || "Search schemes by name, subsidy keyword, equipment (e.g. 'sprayer', 'drip', 'tractor', 'insurance')..."}
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
          {searchQuery && (
            <button className="clear-search-btn" onClick={() => setSearchQuery('')}>
              ✕
            </button>
          )}
        </div>

        {/* Category Pills Slider */}
        <div className="schemes-category-slider">
          {categories.map((cat) => (
            <button
              key={cat.id}
              className={`category-pill ${activeCategory === cat.id ? 'active' : ''}`}
              onClick={() => setActiveCategory(cat.id)}
            >
              <span className="cat-icon">{cat.icon}</span>
              <span className="cat-label">{t['cat_' + cat.id] || cat.label}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Schemes List Grid */}
      <div className="schemes-list-container">
        {loading ? (
          <div className="schemes-loading-state">
            <div className="loading-spinner" />
            <p>{t.loading_schemes || 'Loading verified government schemes database...'}</p>
          </div>
        ) : schemes.length === 0 ? (
          <div className="schemes-empty-state card">
            <HelpCircle size={40} className="empty-icon" />
            <h3>{t.no_schemes_found || 'No matching government schemes found'}</h3>
            <p>{t.try_broader_schemes || 'Try searching for broader keywords like "subsidy", "sprayer", "water", or "loan".'}</p>
            <button
              className="btn-secondary"
              onClick={() => {
                setActiveCategory('all');
                setSearchQuery('');
              }}
            >
              {t.reset_filters || 'Reset Filters'}
            </button>
          </div>
        ) : (
          <div className="schemes-grid">
            {schemes.map((scheme) => {
              const isExpanded = expandedSchemeId === scheme.id;
              const isPlaying = activeAudioSchemeId === scheme.id;

              return (
                <div
                  key={scheme.id}
                  className={`scheme-card card ${isExpanded ? 'expanded' : ''}`}
                  onClick={() => handleToggleExpand(scheme.id)}
                >
                  {/* Card Header */}
                  <div className="scheme-card-header">
                    <div className="scheme-top-tags">
                      <span className="category-tag">{scheme.category_label}</span>
                      <span className="scope-tag">📍 {scheme.state_scope}</span>
                    </div>

                    <div className="scheme-title-row">
                      <div>
                        <h3 className="scheme-name">{scheme.name}</h3>
                        <p className="scheme-hindi-title">{scheme.hindi_name}</p>
                      </div>

                      {/* TTS Listen Button */}
                      <button
                        className={`scheme-listen-btn ${isPlaying ? 'playing' : ''}`}
                        onClick={(e) => handleToggleAudio(e, scheme)}
                        title={t.listen_btn || "Listen to scheme details in regional voice"}
                      >
                        {isPlaying ? <VolumeX size={16} /> : <Volume2 size={16} />}
                        <span>{isPlaying ? (t.stop_voice || 'Stop') : (t.listen_btn || 'Listen')}</span>
                      </button>
                    </div>
                  </div>

                  {/* Highlight Metrics */}
                  <div className="scheme-metrics-banner">
                    <div className="metric-item">
                      <span className="m-label">{t.subsidy_amount_label || 'Subsidy / Financial Benefit:'}</span>
                      <strong className="m-val text-green">{scheme.subsidy_amount}</strong>
                    </div>
                    <div className="metric-item">
                      <span className="m-label">{t.subsidy_percentage_label || 'Subsidy Percentage:'}</span>
                      <strong className="m-val text-gold">{scheme.subsidy_percentage}</strong>
                    </div>
                  </div>

                  {/* Short Description */}
                  <p className="scheme-description-text">{scheme.description}</p>

                  {/* Eligibility Teaser */}
                  <div className="eligibility-teaser">
                    <strong>{t.eligibility_label || 'Eligibility:'}</strong> {scheme.eligibility}
                  </div>

                  {/* Beneficiary Tags */}
                  <div className="beneficiary-chips">
                    {scheme.beneficiaries.map((ben, idx) => (
                      <span key={idx} className="ben-chip">
                        <Check size={12} /> {ben}
                      </span>
                    ))}
                  </div>

                  {/* Expand / Collapse Action */}
                  <div className="card-expand-toggle">
                    <span>{isExpanded ? (t.hide_application_details || 'Hide Application Details') : (t.view_application_details || 'View Application Process & Documents Checklist')}</span>
                    {isExpanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                  </div>

                  {/* Expanded Detailed Accordion */}
                  {isExpanded && (
                    <div className="scheme-expanded-content" onClick={(e) => e.stopPropagation()}>
                      {/* Key Benefits */}
                      <div className="expanded-section">
                        <h4 className="expanded-sec-title">
                          <CheckCircle2 size={16} className="text-green" />
                          <span>{t.key_advantages_title || 'Key Advantages for Farmers:'}</span>
                        </h4>
                        <ul className="benefits-checklist">
                          {scheme.key_benefits.map((b, idx) => (
                            <li key={idx}>{b}</li>
                          ))}
                        </ul>
                      </div>

                      {/* Documents Checklist */}
                      <div className="expanded-section">
                        <h4 className="expanded-sec-title">
                          <FileText size={16} className="text-gold" />
                          <span>{t.required_docs_title || 'Required Documents Checklist:'}</span>
                        </h4>
                        <ul className="docs-checklist">
                          {scheme.required_documents.map((doc, idx) => (
                            <li key={idx} className="doc-item">
                              <span className="doc-check">✓</span>
                              <span>{doc}</span>
                            </li>
                          ))}
                        </ul>
                      </div>

                      {/* How to Apply (Online & Offline) */}
                      <div className="expanded-section">
                        <h4 className="expanded-sec-title">
                          <Building2 size={16} className="text-leaf" />
                          <span>{t.how_to_apply_title || 'How to Apply:'}</span>
                        </h4>
                        <div className="apply-dual-box">
                          <div className="apply-col">
                            <strong>💻 {t.apply_online_label || 'Online Application:'}</strong>
                            <p>{scheme.how_to_apply_online}</p>
                          </div>
                          <div className="apply-col">
                            <strong>🏢 {t.apply_offline_label || 'Offline Submission:'}</strong>
                            <p>{scheme.how_to_apply_offline}</p>
                          </div>
                        </div>
                      </div>

                      {/* Action Bar: Direct Portal & Helpline */}
                      <div className="scheme-action-bar">
                        <a
                          href={scheme.official_portal_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="btn-primary apply-portal-btn"
                        >
                          <span>{t.open_portal_btn || 'Open Official Government Portal'}</span>
                          <ExternalLink size={16} />
                        </a>

                        <a
                          href={`tel:${scheme.helpline_number.split('/')[0].replace(/[^0-9]/g, '')}`}
                          className="btn-secondary helpline-link-btn"
                        >
                          <PhoneCall size={16} />
                          <span>{t.helpline_label || 'Helpline:'} {scheme.helpline_number}</span>
                        </a>
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
