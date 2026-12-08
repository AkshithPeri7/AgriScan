import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { fetchHistory, deleteScan } from '../api/client';
import { getCropDisplayName } from '../utils/cropNames';
import PrescriptionSlipModal from '../components/PrescriptionSlipModal';
import {
  History as HistoryIcon,
  Search,
  Filter,
  Calendar,
  AlertTriangle,
  ChevronRight,
  RefreshCw,
  FolderOpen,
  FileText,
  Printer,
  Trash2,
  Stethoscope,
  X,
  CheckCircle2,
  ShieldCheck,
  Sprout,
  Layers,
  Sparkles,
  Info,
  Clock,
  ArrowUpDown,
  User
} from 'lucide-react';
import './History.css';

export default function History() {
  const {
    t,
    selectedLang,
    cropsCatalog,
    setLatestDiagnosis,
    farmerUser,
    openAuthModal,
    historyVersion
  } = useApp();
  const navigate = useNavigate();

  const [scans, setScans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [historyError, setHistoryError] = useState(null);
  const [selectedCropFilter, setSelectedCropFilter] = useState('all');
  const [selectedTargetFilter, setSelectedTargetFilter] = useState('all'); // 'all' | 'leaf' | 'soil'
  const [sortBy, setSortBy] = useState('newest'); // 'newest' | 'oldest' | 'severity'
  const [searchQuery, setSearchQuery] = useState('');

  // Modals
  const [selectedReport, setSelectedReport] = useState(null);
  const [printingDiagnosis, setPrintingDiagnosis] = useState(null);
  const [deletingId, setDeletingId] = useState(null);

  const isGuest = !farmerUser || farmerUser.isGuest;

  // Load History for Current Authenticated Farmer (never erases valid records on transient error)
  const loadUserHistory = () => {
    setLoading(true);
    setHistoryError(null);
    if (isGuest) {
      // Guest mode: do not show other registered farmers' scans
      setScans([]);
      setLoading(false);
      return;
    }

    fetchHistory(farmerUser?.id, selectedLang)
      .then((data) => {
        if (Array.isArray(data)) {
          setScans(data);
        } else {
          setScans([]);
        }
      })
      .catch((err) => {
        console.warn('Failed to load private history:', err);
        setHistoryError({
          status: err?.status || 500,
          message: err?.message || 'Unable to load History from backend.'
        });
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadUserHistory();
  }, [farmerUser?.id, farmerUser?.access_token, selectedLang, isGuest, historyVersion]);

  // Construct a normalized diagnosis object suitable for modal and diagnose screen
  const buildDiagnosisViewModel = (scan) => {
    if (scan.diagnosis_data && typeof scan.diagnosis_data === 'object') {
      return {
        ...scan.diagnosis_data,
        scan_id: scan.id,
        crop: scan.crop_name,
        disease_name: scan.disease_name,
        latin_name: scan.latin_name,
        severity: scan.severity,
        visual_severity_score: scan.visual_severity_score,
        visual_severity_grade: scan.visual_severity_grade,
        visual_severity_label: scan.visual_severity_label,
        source_type: scan.source_type || scan.diagnosis_data.source_type,
        image_preview: scan.diagnosis_data.image_preview || scan.image_url || null,
        timestamp: scan.created_at
      };
    }

    // Legacy or synthesized record
    const isHealthy = scan.severity === 'Healthy' || (scan.disease_name && scan.disease_name.toLowerCase().includes('healthy'));
    const isSoil = scan.scan_target === 'soil' || scan.crop_name.toLowerCase().includes('soil');

    return {
      scan_id: scan.id,
      crop: scan.crop_name,
      detected_crop: scan.crop_name,
      selected_crop: scan.crop_name,
      disease_name: scan.disease_name,
      latin_name: scan.latin_name || 'Visual AI Assessment',
      confidence: scan.confidence,
      severity: scan.severity,
      visual_severity_score: scan.visual_severity_score ?? (isHealthy ? 0 : 2),
      visual_severity_grade: scan.visual_severity_grade || (isHealthy ? '0/4' : '2/4'),
      visual_severity_label: scan.visual_severity_label || (isHealthy ? 'No visible damage' : 'Moderate visible damage (10–35% leaf area)'),
      is_provisional: true,
      image_observations: scan.summary_observation ? [scan.summary_observation] : ['Diagnostic visual inspection completed.'],
      organic_cures: isSoil ? [
        {
          step: 1,
          title: 'Organic Soil Enrichment',
          action: 'Incorporate well-rotted farmyard manure (FYM) or vermicompost into topsoil.',
          dosage: '4–5 tonnes / acre',
          description: 'Improves water-holding capacity and encourages beneficial microbial rhizosphere activity.',
          precaution: 'Ensure manure is fully composted to avoid weed seeds and soil pathogens.'
        },
        {
          step: 2,
          title: 'Moisture Conservation',
          action: 'Apply dry organic paddy straw or sugarcane bagasse mulch along crop furrows.',
          dosage: '3-inch uniform layer',
          description: 'Reduces surface water evaporation and moderates soil root temperatures.',
          precaution: 'Keep mulch 2 inches away from plant collars.'
        }
      ] : (isHealthy ? [
        {
          step: 1,
          title: 'Balanced Nutrition',
          action: 'Apply well-decomposed organic compost along furrow beds.',
          dosage: '2 kg / plant ring',
          description: 'Strengthens cellular wall resilience and natural plant defenses.',
          precaution: 'Avoid excessive synthetic nitrogen application.'
        },
        {
          step: 2,
          title: 'Routine Canopy Scouting',
          action: 'Conduct weekly inspections of lower canopy foliage and leaf undersides.',
          dosage: 'Field walk',
          description: 'Enables prompt identification of early pest or fungal lesions.',
          precaution: 'Check during morning light.'
        }
      ] : [
        {
          step: 1,
          title: 'Sanitation & Pruning',
          action: 'Prune severely blighted lower leaves with disinfected pruning shears.',
          dosage: 'Immediate manual pruning',
          description: 'Removes primary fungal inoculum from spreading to upper foliage.',
          precaution: 'Do not add infected clippings to active compost; bury or burn away from field.'
        },
        {
          step: 2,
          title: 'Irrigation & Canopy Aeration',
          action: 'Switch strictly to furrow or drip irrigation to keep leaf surfaces dry.',
          dosage: 'Ground level watering',
          description: 'Water film on leaves is required for fungal spore germination.',
          precaution: 'Water during early morning so surface soil dries before dusk.'
        },
        {
          step: 3,
          title: 'Preventive Bio-agent / Botanical Spray',
          action: 'Spray Cold-Pressed Neem Oil (1500 ppm) with mild soap emulsifier.',
          dosage: '5 ml / liter clean water',
          description: 'Suppresses fungal mycelial growth and repels secondary sucking insect vectors.',
          precaution: 'Apply during twilight hours to prevent foliar scorch.'
        }
      ]),
      chemical_cures: [
        {
          step: 1,
          title: 'RSK Agronomist Verification',
          action: 'Consult Certified Agronomist or RSK before chemical application',
          dosage: 'Per RSK label prescription',
          precaution: 'Do not apply chemical controls without verified in-person diagnosis.',
          description: 'Regulated chemical fungicides and pesticides require confirmed in-person pathogen identification.'
        }
      ],
      prevention_tip: scan.summary_observation || 'Maintain row aeration, avoid overhead sprinkler wetting, and rotate crops seasonally.',
      timestamp: scan.created_at
    };
  };

  // Action: View Full Report Modal
  const handleOpenReportModal = (scan) => {
    const model = buildDiagnosisViewModel(scan);
    setSelectedReport(model);
  };

  // Action: Open in Diagnose Page
  const handleCareGuidance = (scan) => {
    const model = buildDiagnosisViewModel(scan);
    setLatestDiagnosis(model);
    navigate('/diagnose');
  };

  // Action: Print / PDF Prescription Slip
  const handlePrintSlip = (scan) => {
    const model = buildDiagnosisViewModel(scan);
    setPrintingDiagnosis(model);
  };

  // Action: Delete Scan Report
  const handleDeleteScan = async (scanId) => {
    if (!window.confirm(t.confirm_delete_scan || 'Are you sure you want to permanently delete this diagnosis report?')) {
      return;
    }
    setDeletingId(scanId);
    try {
      await deleteScan(scanId);
      setScans((prev) => prev.filter((s) => s.id !== scanId));
      if (selectedReport?.scan_id === scanId) {
        setSelectedReport(null);
      }
    } catch (err) {
      alert(err.message || 'Failed to delete report.');
    } finally {
      setDeletingId(null);
    }
  };

  // Canonical crop normalizer so localized or "(Unverified)" labels still match crop filter chips
  const getCanonicalCropForFilter = (scan) => {
    if (scan?.canonical_crop) return scan.canonical_crop;
    return String(scan?.crop_name || '').replace(/\s*\((?:Unverified|Not Yet Verified)\)/gi, '').trim();
  };

  // Filter & Sort
  const filteredScans = scans
    .filter((scan) => {
      const scanCropKey = getCanonicalCropForFilter(scan);
      const matchesCrop =
        selectedCropFilter === 'all' ||
        scanCropKey.toLowerCase() === selectedCropFilter.toLowerCase() ||
        (scan.crop_name || '').toLowerCase() === selectedCropFilter.toLowerCase();
      const matchesTarget =
        selectedTargetFilter === 'all' ||
        scan.scan_target === selectedTargetFilter;
      const matchesSearch =
        !searchQuery ||
        scan.disease_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        scan.crop_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        (scan.latin_name && scan.latin_name.toLowerCase().includes(searchQuery.toLowerCase())) ||
        (scan.summary_observation && scan.summary_observation.toLowerCase().includes(searchQuery.toLowerCase()));
      return matchesCrop && matchesTarget && matchesSearch;
    })
    .sort((a, b) => {
      if (sortBy === 'newest') return new Date(b.created_at) - new Date(a.created_at);
      if (sortBy === 'oldest') return new Date(a.created_at) - new Date(b.created_at);
      if (sortBy === 'severity') {
        const scoreA = a.visual_severity_score ?? -1;
        const scoreB = b.visual_severity_score ?? -1;
        return scoreB - scoreA;
      }
      return 0;
    });

  return (
    <div className="history-screen container">
      {/* Screen Header */}
      <div className="history-header">
        <div className="history-title-row">
          <div className="history-badge">
            <HistoryIcon size={14} />
            <span>{t.nav_history || 'Diagnosis Records'}</span>
          </div>
          <h1 className="history-title">{t.history_title || 'Field Diagnosis Log & Reports'}</h1>
          <p className="history-subtitle">
            {t.history_subtitle || 'Track past plant health scans, soil assessments, and organic prescription history.'}
          </p>
        </div>
      </div>

      {/* Guest Mode Callout */}
      {isGuest && (
        <div className="history-guest-alert card">
          <div className="guest-alert-left">
            <User size={20} className="text-leaf" />
            <div>
              <strong>{t.guest_mode_alert_title || 'Using AgriScan as Guest'}</strong>
              <p>{t.guest_mode_alert_text || 'You are viewing AgriScan in guest mode. Log in or create a farmer account to save and access your field diagnosis history across devices.'}</p>
            </div>
          </div>
          <button
            type="button"
            className="btn-primary"
            onClick={() => openAuthModal('login')}
          >
            {t.login_signup_btn || 'Log In / Sign Up'}
          </button>
        </div>
      )}

      {/* Filter & Search Bar */}
      <div className="history-filter-card card">
        <div className="filter-controls-row">
          {/* Search Field */}
          <div className="history-search-box">
            <Search size={16} className="search-icon" />
            <input
              type="text"
              className="search-field"
              placeholder={t.search_history_placeholder || 'Search by crop, disease, or observations...'}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>

          {/* Sort Selector */}
          <div className="history-sort-box">
            <ArrowUpDown size={14} />
            <select
              className="sort-select"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              aria-label="Sort reports"
            >
              <option value="newest">{t.sort_newest || 'Newest First'}</option>
              <option value="oldest">{t.sort_oldest || 'Oldest First'}</option>
              <option value="severity">{t.sort_severity || 'Highest Severity'}</option>
            </select>
          </div>
        </div>

        {/* Scan Type Filter Tabs (All / Leaf / Soil) */}
        <div className="target-filter-pills">
          <button
            type="button"
            className={`target-pill ${selectedTargetFilter === 'all' ? 'active' : ''}`}
            onClick={() => setSelectedTargetFilter('all')}
          >
            {t.filter_all_scans || 'All Scans'} ({scans.length})
          </button>
          <button
            type="button"
            className={`target-pill ${selectedTargetFilter === 'leaf' ? 'active' : ''}`}
            onClick={() => setSelectedTargetFilter('leaf')}
          >
            🌿 {t.filter_crop_foliage || 'Crop Foliage'} ({scans.filter((s) => s.scan_target !== 'soil').length})
          </button>
          <button
            type="button"
            className={`target-pill ${selectedTargetFilter === 'soil' ? 'active' : ''}`}
            onClick={() => setSelectedTargetFilter('soil')}
          >
            🌱 {t.filter_soil_assessments || 'Farm Soil'} ({scans.filter((s) => s.scan_target === 'soil').length})
          </button>
        </div>

        {/* Crop Filter Chips */}
        <div className="crop-filter-chips">
          <button
            type="button"
            className={`crop-filter-chip ${selectedCropFilter === 'all' ? 'active' : ''}`}
            onClick={() => setSelectedCropFilter('all')}
          >
            {t.all_crops || 'All Crops'}
          </button>
          {cropsCatalog.map((c) => (
            <button
              key={c.id}
              type="button"
              className={`crop-filter-chip ${selectedCropFilter === c.name ? 'active' : ''}`}
              onClick={() => setSelectedCropFilter(c.name)}
            >
              {c.icon} {getCropDisplayName(c.name, selectedLang)}
            </button>
          ))}
        </div>
      </div>

      {/* History Cards Content */}
      <div className="history-content">
        <div className="history-status-row">
          <span className="scans-count">
            {t.showing_records || 'Showing'} {filteredScans.length} {t.diagnostic_records || 'reports'}
          </span>
          <button
            type="button"
            className="refresh-history-btn"
            onClick={loadUserHistory}
            disabled={loading}
            title="Refresh History"
          >
            <RefreshCw size={13} className={loading ? 'spin-slow' : ''} />
            <span>Refresh</span>
          </button>
        </div>

        {historyError && (
          <div className="history-guest-alert card" style={{ marginBottom: '14px', borderColor: 'var(--rust-accent)' }}>
            <div className="guest-alert-left">
              <AlertTriangle size={20} className="text-rust" />
              <div>
                <strong>{historyError.status === 401 ? (t.session_expired_title || 'Session Expired') : (t.history_error_title || 'Could Not Refresh History')}</strong>
                <p>{historyError.message}</p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
              {historyError.status === 401 && (
                <button type="button" className="btn-primary" onClick={() => openAuthModal('login')}>
                  {t.nav_login || 'Log In'}
                </button>
              )}
              <button type="button" className="btn-secondary" onClick={loadUserHistory}>
                {t.retry_btn || 'Retry'}
              </button>
            </div>
          </div>
        )}

        {filteredScans.length > 0 ? (
          <div className="history-cards-list">
            {filteredScans.map((scan) => {
              const canonicalKey = getCanonicalCropForFilter(scan);
              const cropMeta = cropsCatalog.find((c) => c.name.toLowerCase() === canonicalKey.toLowerCase());
              const dateStr = new Date(scan.created_at).toLocaleDateString(undefined, {
                month: 'short',
                day: 'numeric',
                year: 'numeric'
              });
              const timeStr = new Date(scan.created_at).toLocaleTimeString(undefined, {
                hour: '2-digit',
                minute: '2-digit'
              });

              const isSoil = scan.scan_target === 'soil' || scan.crop_name.toLowerCase().includes('soil');
              const isHealthy = scan.severity === 'Healthy' || (scan.disease_name && scan.disease_name.toLowerCase().includes('healthy'));

              return (
                <div key={scan.id} className="history-card card">
                  {/* Card Header */}
                  <div className="history-card-header">
                    <div className="history-crop-badge">
                      <span className="crop-emoji">{cropMeta?.icon || (isSoil ? '🌱' : '🍃')}</span>
                      <strong>{getCropDisplayName(scan.crop_name, selectedLang)}</strong>
                      <span className={`target-badge ${isSoil ? 'soil-tag' : 'leaf-tag'}`}>
                        {isSoil ? (t.soil_scan_badge || 'Soil Scan') : (t.leaf_scan_badge || 'Leaf Scan')}
                      </span>
                      {(scan.source_type === 'video_call' || String(scan.id || '').startsWith('vc_')) && (
                        <span className="target-badge video-call-source-tag">
                          {t.ai_video_call_assessment || 'AI Video Call Assessment'}
                        </span>
                      )}
                    </div>

                    <div className="history-date">
                      <Calendar size={12} />
                      <span>{dateStr} • {timeStr}</span>
                    </div>
                  </div>

                  {/* Card Body - CLEAN READABLE CONTENT, ZERO RAW JSON */}
                  <div className="history-card-body">
                    <div className="disease-info-group">
                      <h3 className="history-disease-title">{scan.disease_name}</h3>
                      <p className="history-latin-title">{scan.latin_name}</p>
                    </div>

                    {/* Severity and Assessment Pill */}
                    <div className="history-badges-row">
                      <span
                        className={`history-severity-tag ${
                          isHealthy
                            ? 'badge-green'
                            : scan.severity === 'High'
                            ? 'badge-rust'
                            : scan.severity === 'Medium'
                            ? 'badge-gold'
                            : 'badge-green'
                        }`}
                      >
                        {scan.severity === 'High' && <AlertTriangle size={12} />}
                        {scan.visual_severity_grade && scan.visual_severity_grade !== 'Not assessable'
                          ? `Visual Severity: ${scan.visual_severity_grade}`
                          : (scan.visual_severity_grade || scan.severity)}
                      </span>

                      {scan.visual_severity_label && (
                        <span className="history-severity-desc">
                          {scan.visual_severity_label}
                        </span>
                      )}
                    </div>

                    {/* Brief Observations (Plain text, never raw JSON) */}
                    {scan.summary_observation && (
                      <p className="history-observation-snippet">
                        {scan.summary_observation}
                      </p>
                    )}
                  </div>

                  {/* Card Action Buttons */}
                  <div className="history-card-actions">
                    <button
                      type="button"
                      className="btn-card-action view-report-btn"
                      onClick={() => handleOpenReportModal(scan)}
                      title={t.view_full_report || "View Full Diagnosis Report"}
                    >
                      <FileText size={14} />
                      <span>{t.view_full_report || 'View Full Report'}</span>
                    </button>

                    <button
                      type="button"
                      className="btn-card-action guidance-btn"
                      onClick={() => handleCareGuidance(scan)}
                      title={t.care_guidance || "Open in Care Guidance screen"}
                    >
                      <Stethoscope size={14} />
                      <span>{t.care_guidance || 'Care Guidance'}</span>
                    </button>

                    <button
                      type="button"
                      className="btn-card-action print-btn"
                      onClick={() => handlePrintSlip(scan)}
                      title={t.print_slip || "Print Official Prescription Slip"}
                    >
                      <Printer size={14} />
                      <span>{t.print_slip || 'Print Slip'}</span>
                    </button>

                    <button
                      type="button"
                      className="btn-card-action delete-btn"
                      onClick={() => handleDeleteScan(scan.id)}
                      disabled={deletingId === scan.id}
                      title={t.delete_report || "Delete Report"}
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <div className="empty-history-card card">
            <FolderOpen size={48} className="empty-icon text-muted" />
            <h3 className="empty-title">
              {isGuest
                ? (t.no_scans_guest || 'No scans yet. Scan your first crop to get started.')
                : (t.no_scans_farmer || 'No diagnosis records found for your account.')}
            </h3>
            <p className="empty-desc">
              {isGuest
                ? (t.no_scans_guest_desc || 'Capture clear crop leaf or farm soil photos to receive instant AI pathology and organic care recommendations.')
                : (t.no_scans_farmer_desc || 'When you diagnose a plant leaf or soil patch, your authenticated report will appear here privately.')}
            </p>
            <button
              type="button"
              className="btn-primary start-scan-btn"
              onClick={() => navigate('/scan')}
            >
              <Sprout size={16} />
              <span>{t.start_crop_scan || 'Start Crop Scan'}</span>
            </button>
          </div>
        )}
      </div>

      {/* ──────────────────────────────────────────────────────────── */}
      {/* MODAL 1: FULL READABLE DIAGNOSIS REPORT MODAL                */}
      {/* ──────────────────────────────────────────────────────────── */}
      {selectedReport && (
        <div className="report-modal-backdrop" onClick={() => setSelectedReport(null)}>
          <div className="report-modal-dialog card" onClick={(e) => e.stopPropagation()}>
            <div className="report-modal-header">
              <div className="modal-title-group">
                <span className="modal-crop-tag">
                  {selectedReport.scan_target === 'soil' ? '🌱 Farm Soil Assessment' : `🌿 ${selectedReport.crop}`}
                </span>
                <h2 className="modal-heading">{selectedReport.disease_name}</h2>
                <span className="modal-latin">{selectedReport.latin_name}</span>
              </div>
              <button
                type="button"
                className="modal-close-btn"
                onClick={() => setSelectedReport(null)}
                title="Close Report"
              >
                <X size={18} />
              </button>
            </div>

            <div className="report-modal-body">
              {/* Summary Strip */}
              <div className="modal-summary-strip">
                <div className="summary-item">
                  <span className="summary-label">{t.visual_severity_label || 'Visual Severity'}</span>
                  <strong className="summary-value text-leaf">
                    {selectedReport.visual_severity_grade || 'Not assessable'}
                  </strong>
                  <span className="summary-sub">{selectedReport.visual_severity_label || (t.provisional_assessment || 'Provisional Assessment')}</span>
                </div>
                <div className="summary-item">
                  <span className="summary-label">{t.diagnosis_status || 'Diagnosis Status'}</span>
                  <strong className="summary-value text-green">{t.truthful_visual_ai || 'Truthful Visual AI'}</strong>
                  <span className="summary-sub">{t.no_unverified_confidences || 'No unverified confidences'}</span>
                </div>
                <div className="summary-item">
                  <span className="summary-label">{t.date_created || 'Date Created'}</span>
                  <strong className="summary-value">
                    {new Date(selectedReport.timestamp || Date.now()).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })}
                  </strong>
                  <span className="summary-sub">
                    {new Date(selectedReport.timestamp || Date.now()).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })}
                  </span>
                </div>
              </div>

              {/* Observed Symptoms */}
              {selectedReport.image_observations && selectedReport.image_observations.length > 0 && (
                <div className="report-section">
                  <h4 className="report-section-title">
                    <Sparkles size={16} className="text-leaf" /> {t.observed_symptoms || 'Observed Visual Symptoms'}
                  </h4>
                  <ul className="observations-list">
                    {selectedReport.image_observations.map((obs, idx) => (
                      <li key={idx}>{obs}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Structured Care Recommendations */}
              {selectedReport.organic_cures && selectedReport.organic_cures.length > 0 && (
                <div className="report-section">
                  <h4 className="report-section-title">
                    <Sprout size={16} className="text-leaf" /> {t.structured_organic_plan || 'Structured Organic & Cultural Care Plan'}
                  </h4>
                  <div className="treatment-steps-stack">
                    {selectedReport.organic_cures.map((cure, idx) => (
                      <div key={idx} className="report-cure-card">
                        <div className="cure-step-badge">{t.step_label || 'Step'} {cure.step || idx + 1}</div>
                        <div className="cure-content">
                          <h5 className="cure-title">{cure.title || cure.action}</h5>
                          <p className="cure-action"><strong>{t.action_label || 'Action'}:</strong> {cure.action}</p>
                          {cure.dosage && <p className="cure-dosage"><strong>{t.dosage_label || 'Dosage'}:</strong> {cure.dosage}</p>}
                          {cure.description && <p className="cure-desc">{cure.description}</p>}
                          {cure.precaution && (
                            <p className="cure-precaution"><strong>{t.precaution_label || 'Precaution'}:</strong> {cure.precaution}</p>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Prevention Advice */}
              {selectedReport.prevention_tip && (
                <div className="report-section">
                  <h4 className="report-section-title">
                    <ShieldCheck size={16} className="text-leaf" /> {t.prevention_mgmt || 'Prevention & Cultural Management'}
                  </h4>
                  <p className="prevention-text">{selectedReport.prevention_tip}</p>
                </div>
              )}

              {/* Professional Agronomist Advisory */}
              <div className="report-disclaimer-card">
                <Info size={18} className="text-gold" />
                <p>
                  <strong>{t.provisional_advisory_notice || 'Provisional Advisory Notice:'}</strong> {t.provisional_notice || 'This visual report is provisional based on computer vision morphology. Regulated chemical applications should always be verified in person by an agronomist at your nearest Raitha Samparka Kendra (RSK) or KVK.'}
                </p>
              </div>
            </div>

            {/* Modal Actions */}
            <div className="report-modal-footer">
              <button
                type="button"
                className="btn-primary"
                onClick={() => {
                  setPrintingDiagnosis(selectedReport);
                }}
              >
                <Printer size={15} />
                <span>{t.print_save_pdf || 'Print / Save Assessment Report (PDF)'}</span>
              </button>

              <button
                type="button"
                className="btn-secondary"
                onClick={() => {
                  setLatestDiagnosis(selectedReport);
                  navigate('/diagnose');
                }}
              >
                <Stethoscope size={15} />
                <span>{t.open_in_diagnosis || 'Open in Diagnosis Screen'}</span>
              </button>

              <button
                type="button"
                className="btn-card-action"
                onClick={() => setSelectedReport(null)}
              >
                {t.close_btn || 'Close'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ──────────────────────────────────────────────────────────── */}
      {/* MODAL 2: OFFICIAL PRESCRIPTION SLIP MODAL                    */}
      {/* ──────────────────────────────────────────────────────────── */}
      <PrescriptionSlipModal
        isOpen={!!printingDiagnosis}
        onClose={() => setPrintingDiagnosis(null)}
        diagnosis={printingDiagnosis}
      />
    </div>
  );
}
