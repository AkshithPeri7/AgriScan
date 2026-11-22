import React from 'react';
import { useApp } from '../context/AppContext';
import { ShieldAlert, Droplets, Info, Wrench, Eye, AlertCircle } from 'lucide-react';
import './TreatmentCard.css';

const CATEGORY_MAP = {
  immediate: { label: 'Immediate Action', color: '#D97706', bg: '#FEF3C7', icon: AlertCircle },
  cultural: { label: 'Cultural Sanitation', color: '#16A34A', bg: '#DCFCE7', icon: Wrench },
  monitoring: { label: 'Field Monitoring', color: '#0284C7', bg: '#E0F2FE', icon: Eye },
  prevention: { label: 'Prevention Guideline', color: '#2563EB', bg: '#DBEAFE', icon: Info },
  professional: { label: 'RSK / Agronomist Advisory', color: '#7C3AED', bg: '#F3E8FF', icon: ShieldAlert }
};

export default function TreatmentCard({ step, type = 'organic' }) {
  const { t } = useApp();
  const isOrganic = type === 'organic';

  const catMeta = CATEGORY_MAP[step.category] || CATEGORY_MAP.cultural;
  const CatIcon = catMeta.icon;

  const categoryLabel =
    step.category === 'immediate' ? (t.cat_immediate_action || catMeta.label) :
    step.category === 'cultural' ? (t.cat_cultural_sanitation || catMeta.label) :
    step.category === 'monitoring' ? (t.cat_field_monitoring || catMeta.label) :
    step.category === 'prevention' ? (t.cat_prevention_guideline || catMeta.label) :
    step.category === 'professional' ? (t.cat_rsk_advisory || catMeta.label) : catMeta.label;

  // Strict check: only render dosage box if real product dosage is provided (never for cultural/pruning steps)
  const isCulturalOrMonitoring = ['cultural', 'monitoring', 'immediate', 'prevention'].includes(step.category);
  const hasRealDosage = Boolean(
    step.dosage &&
    typeof step.dosage === 'string' &&
    step.dosage.trim().length > 0 &&
    !step.dosage.toLowerCase().includes('follow standard') &&
    !step.dosage.toLowerCase().includes('none') &&
    !isCulturalOrMonitoring
  );

  return (
    <div className={`treatment-card card ${isOrganic ? 'organic-card' : 'chemical-card'}`}>
      <div className="treatment-header">
        <div style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap' }}>
          <span className={`step-badge ${isOrganic ? 'badge-green' : 'badge-gold'}`}>
            {t.step_label || 'Step'} {step.step || 1}
          </span>
          <span
            className="category-pill"
            style={{
              fontSize: '0.72rem',
              fontWeight: 600,
              padding: '2px 8px',
              borderRadius: '12px',
              color: catMeta.color,
              backgroundColor: catMeta.bg,
              display: 'inline-flex',
              alignItems: 'center',
              gap: '4px'
            }}
          >
            <CatIcon size={12} />
            {categoryLabel}
          </span>
          {step.action_type && (
            <span
              className="action-type-pill"
              style={{
                fontSize: '0.68rem',
                fontWeight: 600,
                padding: '2px 7px',
                borderRadius: '10px',
                color: step.action_type === 'curative' ? '#b45309' : step.action_type === 'preventative' ? '#15803d' : '#0369a1',
                backgroundColor: step.action_type === 'curative' ? '#fef3c7' : step.action_type === 'preventative' ? '#dcfce7' : '#e0f2fe'
              }}
            >
              {step.action_type === 'curative' ? (t.action_curative || 'Curative') :
               step.action_type === 'preventative' ? (t.action_preventative || 'Preventative') :
               step.action_type === 'supportive' ? (t.action_supportive || 'Supportive') :
               step.action_type}
            </span>
          )}
        </div>

        <span className="type-badge">
          {isOrganic
            ? (t.organic_remedy_badge || '🌿 Cultural / Organic')
            : (t.chemical_control_badge || '🧪 Extension Advisory')}
        </span>
      </div>

      <h4 className="treatment-title">{step.title ? `${step.title}: ${step.action}` : step.action}</h4>

      {step.description && (
        <p className="treatment-desc">
          <Info size={14} className="inline-icon" />
          <span><strong>{t.why_this_helps || 'Why this helps:'}</strong> {step.description}</span>
        </p>
      )}

      {step.how_to_perform && (
        <div style={{ background: 'var(--bg-subtle)', borderRadius: '6px', padding: '8px 12px', fontSize: '0.84rem', color: 'var(--ink-secondary)' }}>
          <strong style={{ color: 'var(--ink-primary)', display: 'block', marginBottom: '2px', fontSize: '0.78rem', textTransform: 'uppercase' }}>
            {t.how_to_perform || 'How to Perform:'}
          </strong>
          {step.how_to_perform}
        </div>
      )}

      {hasRealDosage && (
        <div className="dosage-box">
          <div className="dosage-label">
            <Droplets size={15} />
            <span>{t.recommended_dosage_prefix || t.dosage_heading || `${t.dosage_label || 'Recommended Dosage'}:`}</span>
          </div>
          <p className="dosage-text">{step.dosage}</p>
        </div>
      )}

      {step.precaution && (
        <div className="precaution-box">
          <ShieldAlert size={16} className="precaution-icon" />
          <div className="precaution-content">
            <span className="precaution-heading">{t.farmer_precaution_prefix || t.precaution_heading || `${t.precaution_label || 'Farmer Precaution'}:`}</span>
            <span className="precaution-text">{step.precaution}</span>
          </div>
        </div>
      )}
    </div>
  );
}
