import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import CropChip from '../components/CropChip';
import OutbreakAlert from '../components/OutbreakAlert';
import { fetchHistory } from '../api/client';
import { getCropDisplayName } from '../utils/cropNames';
import { stopAllSpeech } from '../utils/speech';
import {
  Camera,
  Video,
  ArrowRight,
  ShieldCheck,
  Activity,
  Award,
  Sparkles
} from 'lucide-react';
import './Home.css';

export default function Home() {
  const {
    t,
    selectedCrop,
    selectedLang,
    chooseCrop,
    cropsCatalog,
    setLatestDiagnosis,
    farmerUser,
    isGuest,
    guestScanCount,
    guestScansRemaining,
    isGuestLimitReached,
    openGuestLimitModal,
    historyVersion
  } = useApp();
  const navigate = useNavigate();

  const [recentScans, setRecentScans] = useState([]);

  useEffect(() => {
    if (isGuest || !farmerUser?.id) {
      setRecentScans([]);
      return;
    }
    fetchHistory(farmerUser?.id || null, selectedLang)
      .then((data) => {
        if (Array.isArray(data)) {
          setRecentScans(data.slice(0, 3));
        }
      })
      .catch((err) => console.warn('Could not load recent scans:', err));
  }, [selectedLang, farmerUser?.id, farmerUser?.access_token, isGuest, historyVersion]);

  const handleScanItemClick = (scan) => {
    if (scan.diagnosis_data && typeof scan.diagnosis_data === 'object') {
      setLatestDiagnosis({
        ...scan.diagnosis_data,
        scan_id: scan.id,
        crop: scan.crop_name,
        disease_name: scan.disease_name,
        latin_name: scan.latin_name,
        severity: scan.severity,
        visual_severity_score: scan.visual_severity_score,
        visual_severity_grade: scan.visual_severity_grade,
        visual_severity_label: scan.visual_severity_label
      });
      navigate('/diagnose');
      return;
    }

    // Populate latest diagnosis with this item's details and navigate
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
          action: 'Neem Oil Extract Spray (1500 ppm)',
          dosage: '5 ml / liter water',
          precaution: 'Apply during twilight hours.',
          description: 'Suppresses pathogen spore germination.'
        }
      ],
      chemical_cures: [
        {
          step: 1,
          action: 'Mancozeb 75% WP',
          dosage: '2.5 g / liter water',
          precaution: 'Observe 7 days pre-harvest safety interval.',
          description: 'Contact broad-spectrum fungicide.'
        }
      ],
      prevention_tip: 'Avoid overhead sprinkler watering and rotate crops seasonally.',
      timestamp: scan.created_at
    });
    navigate('/diagnose');
  };

  return (
    <div className="home-screen container">
      <div className="home-dashboard-grid">
        {/* Main Column */}
        <div className="home-dashboard-main">
          {/* Outbreak Alert Card */}
          <OutbreakAlert />

          {/* Guest Mode Quota Banner */}
          {isGuest && (
            <div
              className={`home-guest-quota-banner ${isGuestLimitReached ? 'limit-reached' : ''}`}
              onClick={isGuestLimitReached ? openGuestLimitModal : undefined}
              style={{ cursor: isGuestLimitReached ? 'pointer' : 'default' }}
            >
              <div className="home-guest-quota-left">
                <span className="guest-quota-dot" />
                <span className="guest-quota-text">
                  {guestScansRemaining === 2
                    ? (t.guest_2_free_scans || 'Guest Mode — 2 Free AI Scans')
                    : guestScansRemaining === 1
                    ? (t.guest_1_scan_remaining || 'Guest · 1 free scan remaining')
                    : (t.guest_0_scans_remaining || 'Guest · Scan limit reached (2/2 used)')}
                </span>
              </div>
              {isGuestLimitReached ? (
                <span className="guest-quota-action-link">
                  {t.guest_limit_create_account || 'Create Account →'}
                </span>
              ) : (
                <span className="guest-quota-count-badge">
                  {guestScansRemaining}/2
                </span>
              )}
            </div>
          )}

          {/* Hero Quick Scan Action Card */}
          <div className="hero-scan-card card">
            <div className="hero-scan-badge">
              <Sparkles size={14} />
              <span>{t.instant_leaf_analysis || 'Instant AI Leaf Analysis'}</span>
            </div>
            <h2 className="hero-scan-title">{t.scan_cta || 'Diagnose Leaf Disease'}</h2>
            <p className="hero-scan-desc">
              {t.scan_cta_sub ||
                'Snap a clear leaf photo or upload an image to receive instant diagnosis, certified organic cures & nearby dealers.'}
            </p>

            <div className="hero-actions-row">
              <button className="btn-primary hero-main-btn" onClick={() => navigate('/scan')}>
                <Camera size={18} />
                <span>{t.nav_scan || 'Start Leaf Scan'}</span>
              </button>

              <button className="btn-secondary hero-video-btn" onClick={() => { stopAllSpeech(); navigate('/video-call'); }}>
                <Video size={18} className="text-rust" />
                <span>{t.live_video_call || 'Live Video Call'}</span>
              </button>
            </div>
          </div>

          {/* Crop Picker Section */}
          <section className="crops-section">
            <div className="section-header">
              <h3 className="section-title">{t.crop_picker_title || 'Select Crop in Focus'}</h3>
              <span className="section-subtitle">
                {t.active_crop_label || 'Active'}: <strong>{getCropDisplayName(selectedCrop, selectedLang)}</strong>
              </span>
            </div>

            <div className="crops-scroll-container">
              {cropsCatalog.map((crop) => (
                <CropChip
                  key={crop.id}
                  crop={crop}
                  isSelected={selectedCrop === crop.name}
                  onSelect={chooseCrop}
                />
              ))}
            </div>
          </section>

          {/* Agricultural Stats Strip */}
          <div className="stats-strip card">
            <div className="stat-item">
              <div className="stat-icon-wrapper leaf-bg">
                <Activity size={18} />
              </div>
              <div className="stat-details">
                <span className="stat-value">Gemma 3</span>
                <span className="stat-label">{t.stat_model_engine || 'Vision AI Model'}</span>
              </div>
            </div>

            <div className="stat-divider" />

            <div className="stat-item">
              <div className="stat-icon-wrapper gold-bg">
                <Award size={18} />
              </div>
              <div className="stat-details">
                <span className="stat-value">13</span>
                <span className="stat-label">{t.stat_languages_label || 'Indian Languages'}</span>
              </div>
            </div>

            <div className="stat-divider" />

            <div className="stat-item">
              <div className="stat-icon-wrapper rust-bg">
                <ShieldCheck size={18} />
              </div>
              <div className="stat-details">
                <span className="stat-value">1,200+</span>
                <span className="stat-label">{t.stat_centers_label || 'RSKs & KVKs'}</span>
              </div>
            </div>
          </div>
        </div>

        {/* Side Column (Recent Scans & AI Consultation) */}
        <div className="home-dashboard-side">
          {/* Recent Scans Section */}
          <section className="recent-scans-section">
            <div className="section-header">
              <h3 className="section-title">{t.recent_scans_title || 'Recent Crop Scans'}</h3>
              <button className="view-all-link" onClick={() => navigate('/history')}>
                <span>{t.view_all || 'View All'}</span> <ArrowRight size={14} />
              </button>
            </div>

            {recentScans.length > 0 ? (
              <div className="recent-scans-list">
                {recentScans.map((scan) => (
                  <div
                    key={scan.id}
                    className="recent-scan-item card"
                    onClick={() => handleScanItemClick(scan)}
                  >
                    <div className="scan-thumbnail-box">
                      <span className="scan-crop-emoji">
                        {cropsCatalog.find((c) => c.name === scan.crop_name)?.icon || '🍃'}
                      </span>
                    </div>

                    <div className="scan-item-info">
                      <div className="scan-item-header">
                        <span className="scan-disease-name">{scan.disease_name}</span>
                        <span
                          className={`scan-severity-pill ${
                            scan.severity === 'Healthy'
                              ? 'badge-green'
                              : scan.severity === 'High'
                              ? 'badge-rust'
                              : scan.severity === 'Medium'
                              ? 'badge-gold'
                              : 'badge-green'
                          }`}
                        >
                          {scan.severity === 'Healthy'
                            ? (t.healthy_status || 'Healthy')
                            : scan.severity === 'High'
                            ? (t.severity_high || 'High')
                            : scan.severity === 'Medium'
                            ? (t.severity_medium || 'Medium')
                            : scan.severity === 'Low'
                            ? (t.severity_low || 'Low')
                            : (scan.visual_severity_grade || scan.severity)}
                        </span>
                      </div>
                      <span className="scan-latin-name">{scan.latin_name}</span>
                      <div className="scan-item-meta">
                        <span className="scan-crop-tag">{getCropDisplayName(scan.crop_name, selectedLang)}</span>
                        <span className="scan-confidence-tag">{scan.confidence ? `${scan.confidence}% ${t.match_label || 'match'}` : (t.provisional_badge || 'Provisional')}</span>
                      </div>
                    </div>

                    <ArrowRight size={16} className="scan-chevron" />
                  </div>
                ))}
              </div>
            ) : (
              <div className="empty-recent-card card">
                <p>{t.history_empty || 'No recent scans yet. Scan your first crop above!'}</p>
              </div>
            )}
          </section>

          {/* Quick AI Agro-Doctor Consultation Card */}
          <div className="ai-doctor-card card" onClick={() => navigate('/chat')} role="button" tabIndex={0}>
            <div className="doctor-card-icon">👨‍⚕️</div>
            <div className="doctor-card-body">
              <h4 className="doctor-card-title">{t.agro_doctor_title || 'AI Agro-Doctor Consultation'}</h4>
              <p className="doctor-card-desc">{t.agro_doctor_desc || 'Ask crop treatment questions in your local regional language with instant voice readout.'}</p>
              <span className="doctor-card-link">{t.start_consultation || 'Start Consultation'} <ArrowRight size={14} /></span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
