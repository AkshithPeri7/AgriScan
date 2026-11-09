import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { fetchHistory } from '../api/client';
import { getCropDisplayName } from '../utils/cropNames';
import {
  History as HistoryIcon,
  Search,
  Filter,
  Calendar,
  AlertTriangle,
  ChevronRight,
  RefreshCw,
  FolderOpen
} from 'lucide-react';
import './History.css';

export default function History() {
  const { t, selectedLang, cropsCatalog, setLatestDiagnosis } = useApp();
  const navigate = useNavigate();

  const [scans, setScans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedCropFilter, setSelectedCropFilter] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    setLoading(true);
    fetchHistory(null, selectedLang)
      .then((data) => {
        if (Array.isArray(data)) {
          setScans(data);
        }
      })
      .catch((err) => console.warn('Failed to load history:', err))
      .finally(() => setLoading(false));
  }, [selectedLang]);

  const handleCardClick = (scan) => {
    setLatestDiagnosis({
      scan_id: scan.id,
      crop: scan.crop_name,
      disease_name: scan.disease_name,
      latin_name: scan.latin_name,
      confidence: scan.confidence,
      severity: scan.severity,
      organic_cures: [
        {
          step: 1,
          action: 'Neem Oil Spray (1500 ppm)',
          dosage: '5 ml per liter of water',
          precaution: 'Spray during cool morning or evening hours.',
          description: 'Suppresses fungal mycelial expansion.'
        }
      ],
      chemical_cures: [
        {
          step: 1,
          action: 'Mancozeb 75% WP',
          dosage: '2.5 g per liter of water',
          precaution: 'Observe 7 days pre-harvest safety interval.',
          description: 'Broad-spectrum contact fungicide.'
        }
      ],
      prevention_tip: 'Avoid overhead sprinkler irrigation and maintain 60cm row spacing.',
      timestamp: scan.created_at
    });
    navigate('/diagnose');
  };

  const filteredScans = scans.filter((scan) => {
    const matchesCrop =
      selectedCropFilter === 'all' ||
      scan.crop_name.toLowerCase() === selectedCropFilter.toLowerCase();
    const matchesSearch =
      !searchQuery ||
      scan.disease_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      scan.latin_name.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCrop && matchesSearch;
  });

  return (
    <div className="history-screen container">
      {/* Header */}
      <div className="history-header">
        <h2 className="history-title">{t.history_title || 'Field Diagnosis Log'}</h2>
        <p className="history-subtitle">
          {t.history_subtitle || 'Track past scans, disease progression, and treatment notes'}
        </p>
      </div>

      {/* Search and Crop Filter */}
      <div className="history-filter-card card">
        <div className="history-search-box">
          <Search size={16} className="search-icon" />
          <input
            type="text"
            className="search-field"
            placeholder="Search by disease or pathogen..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </div>

        <div className="crop-filter-chips">
          <button
            className={`crop-filter-chip ${selectedCropFilter === 'all' ? 'active' : ''}`}
            onClick={() => setSelectedCropFilter('all')}
          >
            {t.all_crops || 'All Crops'} ({scans.length})
          </button>
          {cropsCatalog.map((c) => (
            <button
              key={c.id}
              className={`crop-filter-chip ${selectedCropFilter === c.name ? 'active' : ''}`}
              onClick={() => setSelectedCropFilter(c.name)}
            >
              {c.icon} {getCropDisplayName(c.name, selectedLang)}
            </button>
          ))}
        </div>
      </div>

      {/* History Items List */}
      <div className="history-content">
        <div className="history-status-row">
          <span className="scans-count">
            {t.showing_records || 'Showing'} {filteredScans.length} {t.diagnostic_records || 'records'}
          </span>
          {loading && <RefreshCw size={14} className="spin-slow" />}
        </div>

        {filteredScans.length > 0 ? (
          <div className="history-cards-list">
            {filteredScans.map((scan) => {
              const cropMeta = cropsCatalog.find((c) => c.name === scan.crop_name);
              const dateStr = new Date(scan.created_at).toLocaleDateString(undefined, {
                month: 'short',
                day: 'numeric',
                year: 'numeric'
              });

              return (
                <div
                  key={scan.id}
                  className="history-card card"
                  onClick={() => handleCardClick(scan)}
                >
                  <div className="history-card-header">
                    <div className="history-crop-badge">
                      <span>{cropMeta?.icon || '🌱'}</span>
                      <strong>{getCropDisplayName(scan.crop_name, selectedLang)}</strong>
                    </div>

                    <div className="history-date">
                      <Calendar size={12} />
                      <span>{dateStr}</span>
                    </div>
                  </div>

                  <div className="history-card-body">
                    <div className="disease-info-group">
                      <h4 className="history-disease-title">{scan.disease_name}</h4>
                      <p className="history-latin-title">{scan.latin_name}</p>
                    </div>

                    <div className="history-badges-row">
                      <span
                        className={`history-severity-tag ${
                          scan.severity === 'Healthy'
                            ? 'badge-green'
                            : scan.severity === 'High'
                            ? 'badge-rust'
                            : scan.severity === 'Medium'
                            ? 'badge-gold'
                            : 'badge-green'
                        }`}
                      >
                        {scan.severity === 'High' && <AlertTriangle size={12} />}
                        {scan.severity === 'Healthy'
                          ? (t.healthy_status || 'Healthy')
                          : scan.severity === 'High'
                          ? (t.severity_high || 'High')
                          : scan.severity === 'Medium'
                          ? (t.severity_medium || 'Medium')
                          : (t.severity_low || 'Low')} {t.severity_label || 'Severity'}
                      </span>

                      <span className="history-confidence-tag">
                        {scan.confidence}% {t.confidence_label || 'Confidence'}
                      </span>
                    </div>

                    {scan.notes && <p className="history-notes">{scan.notes}</p>}
                  </div>

                  <div className="history-card-footer">
                    <span className="reinspect-text">{t.tap_to_review || 'Tap to review prescriptions'}</span>
                    <ChevronRight size={16} className="chevron-icon" />
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <div className="empty-history-card card">
            <FolderOpen size={40} className="empty-icon" />
            <p className="empty-title">
              {t.history_empty || 'No past scans match your filter criteria.'}
            </p>
            <button className="btn-primary start-scan-btn" onClick={() => navigate('/scan')}>
              Scan a Crop Now
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
