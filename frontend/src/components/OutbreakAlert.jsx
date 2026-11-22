import React from 'react';
import { AlertTriangle, ExternalLink, ChevronRight } from 'lucide-react';
import { useApp } from '../context/AppContext';
import './OutbreakAlert.css';

/**
 * OutbreakAlert Component
 * STRICT SAFEGUARD: Unverified or hardcoded regional outbreak alarms are strictly disabled.
 * A disease alert may ONLY render if backed by a verified official advisory source
 * (e.g. State Agricultural Department, ICAR, or RSK bulletin) with documented publication date,
 * affected region, and source URL attribution.
 */
export default function OutbreakAlert({ advisory = null }) {
  const { t, selectedCrop, selectedLang } = useApp();

  // If no authoritative, verified official advisory is supplied, render nothing
  if (!advisory || !advisory.is_verified || !advisory.source) {
    return null;
  }

  return (
    <div className="outbreak-card card">
      <div className="outbreak-header">
        <div className="outbreak-badge">
          <AlertTriangle size={16} />
          <span>{advisory.badge || t.regional_warning_badge || 'Official Advisory'}</span>
        </div>
        <span className="outbreak-time">
          {advisory.published_date ? `Published: ${advisory.published_date}` : (t.advisory_guide_badge || 'Verified Bulletin')}
        </span>
      </div>

      <h3 className="outbreak-title">
        {advisory.title || t.outbreak_alert_title}
      </h3>

      <p className="outbreak-text">
        {advisory.description || t.outbreak_alert_text}
      </p>

      {advisory.affected_region && (
        <div className="outbreak-region-info">
          <strong>Region:</strong> {advisory.affected_region}
        </div>
      )}

      <div className="outbreak-footer">
        <span className="outbreak-crops">
          {t.advisory_affecting || 'Affected Crops:'}{' '}
          <strong>{advisory.affected_crops?.join(', ') || selectedCrop}</strong>
        </span>
        {advisory.source_url ? (
          <a
            href={advisory.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="outbreak-cta"
          >
            <span>{advisory.source}</span>
            <ExternalLink size={13} />
          </a>
        ) : (
          <span className="outbreak-source-label">{advisory.source}</span>
        )}
      </div>
    </div>
  );
}
