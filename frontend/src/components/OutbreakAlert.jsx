import React from 'react';
import { AlertTriangle, ChevronRight } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { useNavigate } from 'react-router-dom';
import './OutbreakAlert.css';

export default function OutbreakAlert() {
  const { t, selectedCrop } = useApp();
  const navigate = useNavigate();

  return (
    <div className="outbreak-card card" onClick={() => navigate('/scan')}>
      <div className="outbreak-header">
        <div className="outbreak-badge">
          <AlertTriangle size={16} />
          <span>Regional Warning</span>
        </div>
        <span className="outbreak-time">Updated Today</span>
      </div>

      <h3 className="outbreak-title">
        {t.outbreak_alert_title || 'High Humidity Blight Advisory'}
      </h3>

      <p className="outbreak-text">
        {t.outbreak_alert_text ||
          'Elevated fungal sporulation reported across Southern Karnataka districts due to continuous overcast conditions.'}
      </p>

      <div className="outbreak-footer">
        <span className="outbreak-crops">
          Affecting: <strong>{selectedCrop}</strong>, Potato, Maize
        </span>
        <span className="outbreak-cta">
          Inspect Now <ChevronRight size={14} />
        </span>
      </div>
    </div>
  );
}
