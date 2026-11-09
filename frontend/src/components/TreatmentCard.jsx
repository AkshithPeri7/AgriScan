import React from 'react';
import { useApp } from '../context/AppContext';
import { ShieldAlert, Droplets, Info } from 'lucide-react';
import './TreatmentCard.css';

export default function TreatmentCard({ step, type = 'organic' }) {
  const { t } = useApp();
  const isOrganic = type === 'organic';

  return (
    <div className={`treatment-card card ${isOrganic ? 'organic-card' : 'chemical-card'}`}>
      <div className="treatment-header">
        <span className={`step-badge ${isOrganic ? 'badge-green' : 'badge-gold'}`}>
          {t.step_label || 'Step'} {step.step || 1}
        </span>
        <span className="type-badge">
          {isOrganic
            ? (t.organic_remedy_badge || '🌿 Organic Remedy')
            : (t.chemical_control_badge || '🧪 Chemical Control')}
        </span>
      </div>

      <h4 className="treatment-title">{step.action || step.title}</h4>

      {step.description && (
        <p className="treatment-desc">
          <Info size={14} className="inline-icon" />
          {step.description}
        </p>
      )}

      {step.dosage && (
        <div className="dosage-box">
          <div className="dosage-label">
            <Droplets size={15} />
            <span>{t.dosage_heading || `${t.dosage_label || 'Recommended Dosage'}:`}</span>
          </div>
          <p className="dosage-text">{step.dosage}</p>
        </div>
      )}

      {step.precaution && (
        <div className="precaution-box">
          <ShieldAlert size={16} className="precaution-icon" />
          <div className="precaution-content">
            <span className="precaution-heading">{t.precaution_heading || `${t.precaution_label || 'Farmer Precaution'}:`}</span>
            <span className="precaution-text">{step.precaution}</span>
          </div>
        </div>
      )}
    </div>
  );
}
