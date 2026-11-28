import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  CalendarDays, 
  Sprout, 
  Droplets, 
  Bug, 
  Sparkles, 
  Calculator, 
  Layers, 
  Volume2, 
  VolumeX, 
  CheckCircle2, 
  ChevronRight, 
  FlaskConical,
  Clock,
  Calendar as CalendarIcon
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { fetchCropGrowthStages, calculateFertilizerDosage } from '../api/client';
import { getLocalizedGrowthStageName } from '../utils/localizedData';
import { getCropDisplayName } from '../utils/cropNames';
import { speakTextUniversal, stopAllSpeech } from '../utils/speech';
import './Calendar.css';

export default function Calendar() {
  const { t, selectedCrop, chooseCrop, cropsCatalog, selectedLang } = useApp();
  const navigate = useNavigate();

  // Selected crop (defaults to current app active crop)
  const [activeCrop, setActiveCrop] = useState(selectedCrop || 'Tomato');

  // Sowing Date & Days After Sowing (DAS)
  const [sowingDate, setSowingDate] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() - 35); // Default to 35 days ago (vegetative stage)
    return d.toISOString().split('T')[0];
  });
  const [currentDas, setCurrentDas] = useState(35);

  // Growth stages data
  const [stages, setStages] = useState([]);
  const [activeStageId, setActiveStageId] = useState('vegetative');
  const [loadingStages, setLoadingStages] = useState(true);

  // Calculator form
  const [acres, setAcres] = useState(1.0);
  const [method, setMethod] = useState('foliar'); // 'foliar', 'drip', 'soil'
  const [dosageResult, setDosageResult] = useState(null);
  const [calculating, setCalculating] = useState(false);

  // Audio Speech state
  const [isPlayingAudio, setIsPlayingAudio] = useState(false);

  useEffect(() => {
    return () => {
      stopAllSpeech();
    };
  }, []);

  // Calculate DAS when sowing date changes
  useEffect(() => {
    if (sowingDate) {
      const sowing = new Date(sowingDate);
      const today = new Date();
      const diffTime = today.getTime() - sowing.getTime();
      const diffDays = Math.max(0, Math.floor(diffTime / (1000 * 60 * 60 * 24)));
      setCurrentDas(diffDays);
    }
  }, [sowingDate]);

  // Load stages for the chosen crop
  useEffect(() => {
    let isSubscribed = true;
    setLoadingStages(true);

    fetchCropGrowthStages(activeCrop, selectedLang)
      .then((data) => {
        if (isSubscribed) {
          setStages(data.stages || []);
          setLoadingStages(false);

          // Auto-detect stage based on current DAS
          const matchedStage = (data.stages || []).find((s) => {
            const numbers = s.das_range.match(/\d+/g);
            if (numbers && numbers.length >= 2) {
              const start = parseInt(numbers[0], 10);
              const end = parseInt(numbers[1], 10);
              return currentDas >= start && currentDas <= end;
            }
            return false;
          });

          if (matchedStage) {
            setActiveStageId(matchedStage.id);
          } else if (data.stages?.length) {
            setActiveStageId(data.stages[0].id);
          }
        }
      })
      .catch((err) => {
        if (isSubscribed) {
          console.warn('Failed to fetch stages:', err);
          setLoadingStages(false);
        }
      });

    return () => {
      isSubscribed = false;
    };
  }, [activeCrop, currentDas, selectedLang]);

  // Calculate dosage whenever parameters change
  useEffect(() => {
    let isSubscribed = true;
    setCalculating(true);

    calculateFertilizerDosage(activeCrop, acres, activeStageId, method, selectedLang)
      .then((res) => {
        if (isSubscribed) {
          setDosageResult(res);
          setCalculating(false);
        }
      })
      .catch((err) => {
        if (isSubscribed) {
          console.warn('Dosage calculation error:', err);
          setCalculating(false);
        }
      });

    return () => {
      isSubscribed = false;
    };
  }, [activeCrop, acres, activeStageId, method, selectedLang]);

  // Audio Speech Readout
  const handleToggleAudio = () => {
    if (isPlayingAudio) {
      stopAllSpeech();
      setIsPlayingAudio(false);
      return;
    }

    if (!dosageResult) return;

    const localizedCrop = getCropDisplayName(activeCrop, selectedLang);
    const localizedStage = getLocalizedGrowthStageName(activeStageId, selectedLang) || dosageResult.stage_name;
    const acresWord = t.unit_acres || 'acres';
    const kgWord = t.unit_kg || 'kg';
    const gWord = t.unit_grams || 'grams';
    const lWord = t.unit_liters || 'Liters';

    const speech =
      `${localizedCrop} — ${localizedStage} (${acres} ${acresWord}). ` +
      `${t.primary_npk_label || 'Primary NPK'}: ${dosageResult.primary_fertilizer_name}, ${dosageResult.calculated_quantities.primary_npk_kg} ${kgWord}. ` +
      (dosageResult.calculated_quantities.micronutrients_grams > 0
        ? `${t.micronutrient_label || 'Micronutrient'}: ${dosageResult.calculated_quantities.micronutrients_grams} ${gWord}, `
        : '') +
      `${t.water_volume_label || 'Water'}: ${dosageResult.calculated_quantities.water_liters} ${lWord}. ` +
      `${dosageResult.dosage_per_16L_tank}. ${dosageResult.schedule_tip}`;

    setIsPlayingAudio(true);
    speakTextUniversal(speech, selectedLang || 'en', {
      onEnd: () => setIsPlayingAudio(false),
      onError: () => setIsPlayingAudio(false)
    });
  };

  const handleSelectCrop = (cropName) => {
    setActiveCrop(cropName);
    chooseCrop(cropName);
  };

  return (
    <div className="calendar-screen container">
      {/* Hero Header */}
      <div className="calendar-hero card">
        <div className="hero-top-row">
          <div className="hero-icon-box">
            <CalendarDays size={28} />
          </div>
          <div>
            <div className="hero-eyebrow">
              <Sparkles size={14} />
              <span>{t.calendar_hero_eyebrow || 'Agronomic Crop Care & Nutrition Plan'}</span>
            </div>
            <h1 className="hero-title">{t.calendar_title || 'Crop Stage Growth Calendar & Fertilizer Calculator'}</h1>
            <p className="hero-subtitle">
              {t.calendar_subtitle || 'Track developmental milestones, water needs, and pest alert windows. Calculate exact dynamic fertilizer dosages scaled to your field size.'}
            </p>
          </div>
        </div>

        {/* Sowing Date & Current Crop Age Card */}
        <div className="sowing-tracker-bar">
          <div className="sowing-date-input-group">
            <label className="sowing-label">
              <CalendarIcon size={16} />
              <span>{t.sowing_date_label || 'Date of Sowing / Transplanting:'}</span>
            </label>
            <input
              type="date"
              className="sowing-date-picker"
              value={sowingDate}
              onChange={(e) => setSowingDate(e.target.value)}
            />
          </div>

          <div className="sowing-age-display">
            <Clock size={16} className="text-green" />
            <span>{t.crop_age_label || 'Crop Age:'}</span>
            <strong className="das-badge">{currentDas} {t.days_after_sowing || 'Days After Sowing (DAS)'}</strong>
          </div>
        </div>
      </div>

      {/* Crop Selector Chips Slider */}
      <div className="crop-slider-box">
        <span className="slider-label">{t.select_focus_crop || 'Select Focus Crop:'}</span>
        <div className="crop-chips-row">
          {cropsCatalog.map((c) => (
            <button
              key={c.id}
              className={`crop-chip-btn ${activeCrop === c.name ? 'active' : ''}`}
              onClick={() => handleSelectCrop(c.name)}
            >
              <span className="crop-chip-icon">{c.icon}</span>
              <span className="crop-chip-name">{getCropDisplayName(c.name, selectedLang)}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Main Growth Stages Timeline */}
      <div className="growth-timeline-section">
        <div className="section-title-row">
          <h3 className="section-heading">
            <Sprout size={20} className="text-green" />
            <span>{t.growth_stages_heading || 'Developmental Growth Stages & Agronomic Milestones'}</span>
          </h3>
          <span className="timeline-hint">{t.click_stage_hint || 'Click any stage to recalculate fertilizer dosage'}</span>
        </div>

        {loadingStages ? (
          <div className="timeline-loading">{t.loading_growth_stages || 'Loading growth stages...'}</div>
        ) : (
          <div className="growth-stages-grid">
            {stages.map((stage, idx) => {
              const isSelected = activeStageId === stage.id;
              const localizedStageName = (selectedLang !== 'en' && stage.name) ? stage.name : (getLocalizedGrowthStageName(stage.id, selectedLang) || stage.name);
              return (
                <div
                  key={stage.id}
                  className={`stage-card card ${isSelected ? 'active-stage' : ''}`}
                  onClick={() => setActiveStageId(stage.id)}
                >
                  <div className="stage-card-header">
                    <span className="stage-icon">{stage.icon}</span>
                    <div className="stage-header-text">
                      <span className="stage-step-tag">{t.stage_step || 'Stage'} {idx + 1}</span>
                      <h4 className="stage-name">{localizedStageName}</h4>
                    </div>
                  </div>

                  <div className="stage-das-pill">
                    <Clock size={12} />
                    <span>{stage.das_range}</span>
                  </div>

                  <p className="stage-description">{stage.description}</p>

                  <div className="stage-metrics">
                    <div className="metric-row">
                      <Droplets size={14} className="text-blue" />
                      <span><strong>{t.water_need_label || 'Water:'}</strong> {stage.water_need}</span>
                    </div>
                    <div className="metric-row">
                      <Bug size={14} className="text-rust" />
                      <span><strong>{t.pests_scout_label || 'Pests to Scout:'}</strong> {stage.major_pests}</span>
                    </div>
                    <div className="metric-row">
                      <Layers size={14} className="text-gold" />
                      <span><strong>{t.primary_fertilizer_label || 'Primary Fertilizer:'}</strong> {stage.primary_fertilizer}</span>
                    </div>
                  </div>

                  <div className="stage-select-cta">
                    <span>{isSelected ? (t.currently_selected_calc || '✓ Currently Selected for Calculator') : (t.select_stage_calc || 'Select Stage & Calculate Dosage →')}</span>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Dynamic Fertilizer Dosage Calculator Section */}
      <div className="dosage-calculator-card card">
        <div className="calc-header-row">
          <div className="calc-title-group">
            <div className="calc-icon-box">
              <Calculator size={22} />
            </div>
            <div>
              <h3 className="calc-title">{t.calc_section_title || 'Dynamic Fertilizer Dosage & Dilution Calculator'}</h3>
              <p className="calc-subtitle">
                {t.accurately_scaled_for || 'Accurately scaled for'} {getCropDisplayName(activeCrop, selectedLang)} {t.during_stage || 'during'} <strong>{(selectedLang !== 'en' && dosageResult?.stage_name) ? dosageResult.stage_name : (getLocalizedGrowthStageName(activeStageId, selectedLang) || dosageResult?.stage_name)}</strong>
              </p>
            </div>
          </div>

          {/* Voice Narration Button */}
          <button
            className={`calc-audio-btn ${isPlayingAudio ? 'playing' : ''}`}
            onClick={handleToggleAudio}
            title={t.listen_btn || "Listen to dosage instructions in local language"}
          >
            {isPlayingAudio ? <VolumeX size={16} /> : <Volume2 size={16} />}
            <span>{isPlayingAudio ? (t.stop_voice || 'Stop Voice') : (t.listen_btn || 'Listen Instructions')}</span>
          </button>
        </div>

        {/* Calculator Control Inputs */}
        <div className="calc-inputs-grid">
          {/* Field Area */}
          <div className="calc-field">
            <label className="field-label">{t.field_area_label || 'Field Area (Acres):'}</label>
            <div className="area-input-wrapper">
              <input
                type="number"
                step="0.25"
                min="0.25"
                max="100"
                className="area-input"
                value={acres}
                onChange={(e) => setAcres(Math.max(0.1, parseFloat(e.target.value) || 0.1))}
              />
              <span className="unit-label">{t.unit_acres || 'Acres'}</span>
            </div>
          </div>

          {/* Application Method */}
          <div className="calc-field">
            <label className="field-label">{t.application_method_label || 'Application Method:'}</label>
            <div className="method-pill-group">
              <button
                type="button"
                className={`method-btn ${method === 'foliar' ? 'active' : ''}`}
                onClick={() => setMethod('foliar')}
              >
                {t.method_foliar || '🧪 Foliar Spray (Knapsack)'}
              </button>
              <button
                type="button"
                className={`method-btn ${method === 'drip' ? 'active' : ''}`}
                onClick={() => setMethod('drip')}
              >
                {t.method_drip || '💧 Drip Fertigation (Venturi)'}
              </button>
              <button
                type="button"
                className={`method-btn ${method === 'soil' ? 'active' : ''}`}
                onClick={() => setMethod('soil')}
              >
                {t.method_soil || '🌾 Basal / Soil Ring'}
              </button>
            </div>
          </div>
        </div>

        {/* Calculated Results Grid */}
        {dosageResult && (
          <div className="dosage-results-wrapper">
            <div className="dosage-cards-grid">
              {/* Primary NPK */}
              <div className="dose-card npk-card">
                <span className="dose-label">{t.primary_npk_label || 'Water-Soluble Primary NPK'}</span>
                <div className="dose-amount-row">
                  <span className="dose-value">{dosageResult.calculated_quantities.primary_npk_kg}</span>
                  <span className="dose-unit">{t.unit_kg || 'kg'}</span>
                </div>
                <span className="dose-desc">{dosageResult.primary_fertilizer_name}</span>
              </div>

              {/* Nitrogen Supplement */}
              {dosageResult.calculated_quantities.urea_supplement_kg > 0 && (
                <div className="dose-card urea-card">
                  <span className="dose-label">{t.urea_supplement_label || 'Nitrogen / Urea Supplement'}</span>
                  <div className="dose-amount-row">
                    <span className="dose-value">{dosageResult.calculated_quantities.urea_supplement_kg}</span>
                    <span className="dose-unit">{t.unit_kg || 'kg'}</span>
                  </div>
                  <span className="dose-desc">{t.urea_supplement_desc || 'Foliar grade or split soil top-dress'}</span>
                </div>
              )}

              {/* Micronutrients */}
              {dosageResult.calculated_quantities.micronutrients_grams > 0 && (
                <div className="dose-card micro-card">
                  <span className="dose-label">{t.micronutrient_label || 'Micronutrient Booster'}</span>
                  <div className="dose-amount-row">
                    <span className="dose-value">{dosageResult.calculated_quantities.micronutrients_grams}</span>
                    <span className="dose-unit">{t.unit_grams || 'grams'}</span>
                  </div>
                  <span className="dose-desc">{t.micronutrient_desc || 'Boron 20%, Chelated Zinc & Calcium'}</span>
                </div>
              )}

              {/* Water Volume */}
              <div className="dose-card water-card">
                <span className="dose-label">{t.water_volume_label || 'Dilution Water Volume'}</span>
                <div className="dose-amount-row">
                  <span className="dose-value">{dosageResult.calculated_quantities.water_liters}</span>
                  <span className="dose-unit">{t.unit_liters || 'Liters'}</span>
                </div>
                <span className="dose-desc">{t.water_clean_desc || 'Clean neutral well water (pH 6.5–7.0)'}</span>
              </div>
            </div>

            {/* Application Instructions Callout */}
            <div className="application-callout-box">
              <div className="callout-section">
                <strong>🚜 {t.tank_guidance_label || 'Tank Dilution & Equipment Guidance:'}</strong>
                <p>{dosageResult.application_instructions}</p>
                <div className="tank-breakdown-pill">
                  <CheckCircle2 size={16} className="text-green" />
                  <span>{dosageResult.dosage_per_16L_tank}</span>
                </div>
              </div>

              <div className="callout-section callout-tip">
                <strong>📅 {t.timing_schedule_label || 'Agronomist Timing Schedule:'}</strong>
                <p>{dosageResult.schedule_tip}</p>
              </div>

              {dosageResult.soil_test_notice && (
                <div className="callout-section callout-warning" style={{ backgroundColor: 'rgba(181, 80, 28, 0.08)', borderLeft: '4px solid #B5501C', padding: '10px 14px', borderRadius: '4px', marginTop: '10px' }}>
                  <strong style={{ color: '#B5501C' }}>{t.soil_test_required_title || '⚠️ Soil Test Required:'}</strong>
                  <p style={{ margin: '4px 0 0', fontSize: '0.82rem', color: 'var(--ink-secondary)' }}>{dosageResult.soil_test_notice}</p>
                </div>
              )}
            </div>

            {/* Quick Action to Tank-Mix Compatibility */}
            <div className="calc-bottom-actions">
              <button
                className="btn-primary tankmix-link-btn"
                onClick={() => navigate('/diagnose')}
              >
                <FlaskConical size={16} />
                <span>{t.verify_tankmix_btn || 'Check Chemical Tank-Mix Compatibility with Fungicides'}</span>
                <ChevronRight size={16} />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
