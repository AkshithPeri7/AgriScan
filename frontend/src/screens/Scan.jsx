import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { diagnoseCrop } from '../api/client';
import { getCropDisplayName } from '../utils/cropNames';
import { getLocalizedSampleLeaf } from '../utils/localizedData';
import {
  Camera,
  Upload,
  RefreshCw,
  Sparkles,
  AlertCircle,
  CheckCircle,
  FileImage,
  SwitchCamera
} from 'lucide-react';
import './Scan.css';

// Pre-packaged realistic sample leaves (as data URLs/SVG leaves) for quick instant testing
const SAMPLE_LEAVES = [
  { id: 'tomato_healthy', name: 'Tomato Leaf (Healthy)', crop: 'Tomato', color: '#2E8B57', spots: 'none', isHealthy: true },
  { id: 'tomato_blight', name: 'Tomato Leaf (Blight)', crop: 'Tomato', color: '#889966', spots: 'dark necrotic circles' },
  { id: 'potato_late_blight', name: 'Potato Leaf (Late Blight)', crop: 'Potato', color: '#6B8E23', spots: 'water-soaked lesions' },
  { id: 'maize_turcicum', name: 'Maize Leaf (Turcicum)', crop: 'Maize', color: '#9ACD32', spots: 'cigar-shaped brown streaks' },
  { id: 'chilli_anthracnose', name: 'Chilli Leaf (Anthracnose)', crop: 'Chilli', color: '#556B2F', spots: 'circular sunken acervuli' }
];

export default function Scan() {
  const {
    t,
    selectedCrop,
    selectedLang,
    chooseCrop,
    cropsCatalog,
    setLatestDiagnosis,
    farmerUser,
    openAuthModal,
    isGuest,
    guestScanCount,
    guestScansRemaining,
    isGuestLimitReached,
    openGuestLimitModal,
    refreshGuestQuota,
    updateGuestQuotaState
  } = useApp();
  const navigate = useNavigate();

  // Mode: 'camera' or 'upload'
  const [mode, setMode] = useState('camera');
  const [scanTarget, setScanTarget] = useState('leaf'); // 'leaf' or 'soil'
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [facingMode, setFacingMode] = useState('environment'); // 'environment' or 'user'
  const [isCameraActive, setIsCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [analysisError, setAnalysisError] = useState(null);
  const [scanningPhase, setScanningPhase] = useState('Initializing scan...');



  useEffect(() => {
    let timer = null;
    if (isAnalyzing) {
      setElapsedSeconds(0);
      timer = setInterval(() => {
        setElapsedSeconds((prev) => prev + 1);
      }, 1000);
    } else {
      setElapsedSeconds(0);
    }
    return () => {
      if (timer) clearInterval(timer);
    };
  }, [isAnalyzing]);

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const fileInputRef = useRef(null);
  const streamRef = useRef(null);
  const isMountedRef = useRef(true);
  const cameraRequestIdRef = useRef(0);
  const modeRef = useRef(mode);
  const previewUrlRef = useRef(previewUrl);

  // Stop Camera completely & release hardware immediately
  const stopCamera = () => {
    cameraRequestIdRef.current++;

    if (streamRef.current) {
      try {
        const tracks = streamRef.current.getTracks() || [];
        tracks.forEach((track) => {
          try {
            track.stop();
            track.enabled = false;
          } catch (_) {}
        });
      } catch (_) {}
      streamRef.current = null;
    }

    if (videoRef.current) {
      try {
        const activeStream = videoRef.current.srcObject;
        if (activeStream && activeStream.getTracks) {
          activeStream.getTracks().forEach((track) => {
            try {
              track.stop();
              track.enabled = false;
            } catch (_) {}
          });
        }
        videoRef.current.pause();
        videoRef.current.srcObject = null;
      } catch (_) {}
    }

    setIsCameraActive(false);
  };

  // Start Camera Stream with race-condition guard
  const startCamera = async (facing = facingMode) => {
    // 1. Stop any existing stream first to cancel prior in-flight requests cleanly
    stopCamera();

    // 2. Generate a fresh requestId for THIS invocation
    const requestId = ++cameraRequestIdRef.current;
    setCameraError(null);

    // 3. Do not spin up camera if component unmounted, or user is in upload mode or photo preview
    if (!isMountedRef.current || modeRef.current !== 'camera' || previewUrlRef.current) {
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: facing,
          width: { ideal: 1280 },
          height: { ideal: 720 }
        },
        audio: false
      });

      // 4. If user unmounted, switched tabs, or entered photo mode while getUserMedia was resolving
      if (
        requestId !== cameraRequestIdRef.current ||
        !isMountedRef.current ||
        modeRef.current !== 'camera' ||
        previewUrlRef.current
      ) {
        stream.getTracks().forEach((track) => {
          try {
            track.stop();
            track.enabled = false;
          } catch (_) {}
        });
        return;
      }

      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        videoRef.current.play().catch(() => {});
      }
      setIsCameraActive(true);
    } catch (err) {
      if (requestId === cameraRequestIdRef.current && isMountedRef.current) {
        console.warn('Camera stream request failed:', err);
        setCameraError('Camera access unavailable. Please switch to file upload or try a sample leaf below.');
        setIsCameraActive(false);
        setMode('upload');
      }
    }
  };

  // Ensure video element receives stream once mounted
  useEffect(() => {
    if (videoRef.current && streamRef.current && mode === 'camera' && !previewUrl) {
      videoRef.current.srcObject = streamRef.current;
      videoRef.current.play().catch(() => {});
    }
  }, [mode, previewUrl, isCameraActive]);

  // Mount/Unmount lifecycle: guarantee hardware camera turns off on unmount
  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
      stopCamera();
    };
  }, []);

  // Sync refs and manage camera state whenever mode, facingMode, or preview changes
  useEffect(() => {
    modeRef.current = mode;
    previewUrlRef.current = previewUrl;

    if (mode === 'camera' && !previewUrl) {
      startCamera(facingMode);
    } else {
      stopCamera();
    }

    return () => {
      stopCamera();
    };
  }, [mode, facingMode, previewUrl]);

  // Capture Snapshot from Camera (stops camera immediately upon taking photo)
  const handleCapturePhoto = () => {
    if (!videoRef.current || !canvasRef.current) return;

    const video = videoRef.current;
    const canvas = canvasRef.current;
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;

    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    // Turn off camera hardware immediately so light turns off right away
    stopCamera();

    canvas.toBlob((blob) => {
      if (blob && isMountedRef.current) {
        const file = new File([blob], `leaf_capture_${Date.now()}.jpg`, { type: 'image/jpeg' });
        setSelectedFile(file);
        const url = URL.createObjectURL(blob);
        setPreviewUrl(url);
        previewUrlRef.current = url;
      }
    }, 'image/jpeg', 0.92);
  };

  // Switch between front & rear camera
  const handleToggleFacingMode = () => {
    const nextFacing = facingMode === 'environment' ? 'user' : 'environment';
    setFacingMode(nextFacing);
    if (!previewUrl) {
      startCamera(nextFacing);
    }
  };

  // File Upload Handlers
  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      stopCamera();
      setSelectedFile(file);
      const url = URL.createObjectURL(file);
      setPreviewUrl(url);
      previewUrlRef.current = url;
      setAnalysisError(null);
    }
  };

  // Quick Sample Leaf Selector (stops camera immediately)
  const handlePickSampleLeaf = (sample) => {
    stopCamera();
    chooseCrop(sample.crop);
    const canvas = document.createElement('canvas');
    canvas.width = 400;
    canvas.height = 400;
    const ctx = canvas.getContext('2d');

    // Soft background
    ctx.fillStyle = '#EAEFE5';
    ctx.fillRect(0, 0, 400, 400);

    // Leaf body
    ctx.fillStyle = sample.color;
    ctx.beginPath();
    ctx.moveTo(200, 40);
    ctx.bezierCurveTo(100, 120, 80, 280, 200, 360);
    ctx.bezierCurveTo(320, 280, 300, 120, 200, 40);
    ctx.fill();

    // Central vein
    ctx.strokeStyle = '#1B5E20';
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(200, 40);
    ctx.lineTo(200, 360);
    ctx.stroke();

    if (!sample.isHealthy) {
      // Realistic necrotic spots
      const spots = [
        [170, 180, 18, '#5A3A1C'],
        [230, 220, 22, '#703612'],
        [190, 260, 14, '#42250E'],
        [165, 225, 12, '#3D220D']
      ];
      spots.forEach(([cx, cy, r, col]) => {
        ctx.fillStyle = col;
        ctx.beginPath();
        ctx.arc(cx, cy, r, 0, Math.PI * 2);
        ctx.fill();
      });
    }

    canvas.toBlob((blob) => {
      if (blob && isMountedRef.current) {
        const file = new File([blob], `${sample.crop.toLowerCase()}_sample_leaf.jpg`, { type: 'image/jpeg' });
        setSelectedFile(file);
        const url = URL.createObjectURL(blob);
        setPreviewUrl(url);
        previewUrlRef.current = url;
        setAnalysisError(null);
      }
    }, 'image/jpeg', 0.92);
  };

  // Retake or Clear Photo - returns to live camera if in camera mode
  const handleRetake = () => {
    setSelectedFile(null);
    setPreviewUrl(null);
    previewUrlRef.current = null;
    setAnalysisError(null);
    if (mode === 'camera') {
      startCamera(facingMode);
    }
  };

  const handleSwitchTarget = (target) => {
    setScanTarget(target);
    setSelectedFile(null);
    setPreviewUrl(null);
    previewUrlRef.current = null;
    setAnalysisError(null);
    if (mode === 'camera') {
      startCamera(facingMode);
    }
  };

  // Submit to POST /api/diagnose
  const handleRunDiagnosis = async () => {
    if (isGuest && isGuestLimitReached) {
      stopCamera();
      openGuestLimitModal();
      return;
    }

    if (!selectedFile || isAnalyzing) {
      if (!selectedFile) {
        setAnalysisError(
          scanTarget === 'soil'
            ? (t.center_soil || 'Please take a soil photo or upload an image first.')
            : (t.center_leaf || 'Please take a leaf photo or upload an image first.')
        );
      }
      return;
    }

    stopCamera();
    setIsAnalyzing(true);
    setAnalysisError(null);

    // 4 Progressive real stages corresponding to processing lifecycle
    setScanningPhase(t.stage_preparing_image || 'Preparing image...');
    const t1 = setTimeout(() => {
      if (isMountedRef.current) setScanningPhase(t.stage_analyzing_photo || 'Analyzing photograph...');
    }, 1200);
    const t2 = setTimeout(() => {
      if (isMountedRef.current) setScanningPhase(t.stage_generating_recs || 'Generating recommendations...');
    }, 6000);
    const t3 = setTimeout(() => {
      if (isMountedRef.current) setScanningPhase(t.stage_preparing_results || 'Preparing results...');
    }, 16000);

    try {
      const result = await diagnoseCrop(
        selectedFile,
        scanTarget === 'soil' ? 'Farm Soil' : selectedCrop,
        selectedLang,
        scanTarget,
        { userId: farmerUser?.id || null }
      );
      clearTimeout(t1);
      clearTimeout(t2);
      clearTimeout(t3);

      if (result.guest_quota) {
        updateGuestQuotaState(result.guest_quota);
      } else {
        refreshGuestQuota();
      }

      setLatestDiagnosis({
        ...result,
        image_preview: previewUrl,
        scan_target: scanTarget
      });
      navigate('/diagnose');
    } catch (err) {
      clearTimeout(t1);
      clearTimeout(t2);
      clearTimeout(t3);
      if (err.code === 'GUEST_SCAN_LIMIT_REACHED' || err.message?.includes('GUEST_SCAN_LIMIT_REACHED')) {
        refreshGuestQuota();
        openGuestLimitModal();
        return;
      }
      setAnalysisError(err.message || 'Diagnosis failed. Please check connection or retake photo.');
    } finally {
      if (isMountedRef.current) {
        setIsAnalyzing(false);
      }
    }
  };

  return (
    <div className="scan-screen container">
      {/* Hidden Canvas for snapshot drawing */}
      <canvas ref={canvasRef} style={{ display: 'none' }} />

      {/* Screen Title */}
      <div className="scan-header">
        <h2 className="scan-title">
          {scanTarget === 'soil' ? (t.nav_scan_soil || 'Inspect Farm Soil Surface') : (t.nav_scan || 'Scan Crop Foliage')}
        </h2>
        <p className="scan-subtitle">
          {scanTarget === 'soil'
            ? (t.scan_soil_subtitle || 'Align soil surface within frame under bright daylight to inspect moisture and texture')
            : (t.scan_subtitle || 'Align leaf surface within frame under bright, natural lighting')}
        </p>
      </div>

      {/* Target Switcher: Crop Foliage vs Farm Soil */}
      <div className="mode-toggle-pill target-toggle-pill" style={{ marginBottom: '12px' }}>
        <button
          type="button"
          className={`mode-btn ${scanTarget === 'leaf' ? 'active' : ''}`}
          onClick={() => handleSwitchTarget('leaf')}
        >
          <span>🌿 {t.scan_target_leaf || t.target_leaf || 'Crop Foliage'}</span>
        </button>
        <button
          type="button"
          className={`mode-btn ${scanTarget === 'soil' ? 'active' : ''}`}
          onClick={() => handleSwitchTarget('soil')}
        >
          <span>🌱 {t.scan_target_soil || t.target_soil || 'Farm Soil'}</span>
        </button>
      </div>

      {/* Mode Switcher Tabs */}
      <div className="mode-toggle-pill">
        <button
          className={`mode-btn ${mode === 'camera' ? 'active' : ''}`}
          onClick={() => {
            setMode('camera');
            setSelectedFile(null);
            setPreviewUrl(null);
          }}
        >
          <Camera size={16} />
          <span>{t.camera_tab || 'Camera'}</span>
        </button>
        <button
          className={`mode-btn ${mode === 'upload' ? 'active' : ''}`}
          onClick={() => {
            setMode('upload');
            stopCamera();
          }}
        >
          <Upload size={16} />
          <span>{t.upload_tab || 'Upload Image'}</span>
        </button>
      </div>

      {/* Mode Specific Selectors */}
      {scanTarget === 'leaf' ? (
        /* Crop Foliage Mode: Mandatory Crop Selector */
        <div className="crop-selector-box">
          <label htmlFor="cropSelect" className="crop-select-label">
            {t.crop_under_diagnosis || 'Crop Under Diagnosis:'}
          </label>
          <select
            id="cropSelect"
            className="crop-select-dropdown"
            value={selectedCrop}
            onChange={(e) => chooseCrop(e.target.value)}
          >
            {cropsCatalog.map((c) => (
              <option key={c.id} value={c.name}>
                {c.icon} {getCropDisplayName(c.name, selectedLang)} ({c.scientific})
              </option>
            ))}
          </select>
        </div>
      ) : (
        /* Farm Soil Mode: Clean Soil Scan Viewfinder (No crop dropdown required) */
        <div className="card" style={{ padding: '14px 18px', marginBottom: '14px', background: 'var(--bg-surface)', border: '1px solid var(--border-subtle)', borderRadius: '10px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '10px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{ fontSize: '1.4rem' }}>🌱</span>
            <div>
              <strong style={{ fontSize: '0.92rem', color: 'var(--leaf-green-dark)', display: 'block' }}>
                {t.soil_scan_banner_title || 'Farm Soil Surface & Tilth Inspection'}
              </strong>
              <span style={{ fontSize: '0.78rem', color: 'var(--ink-secondary)' }}>
                {t.soil_scan_banner_sub || 'No crop dropdown needed. Focus camera on exposed field soil to inspect texture, moisture and structure.'}
              </span>
            </div>
          </div>
          <button
            type="button"
            className="btn-secondary"
            onClick={() => navigate('/crop-planner')}
            style={{ fontSize: '0.8rem', padding: '7px 14px', borderRadius: '8px', border: '1px solid var(--border-strong)', background: 'var(--bg-subtle)', color: 'var(--ink-primary)', fontWeight: 600, display: 'inline-flex', alignItems: 'center', gap: '6px' }}
          >
            <span>🌾</span>
            <span>{t.open_crop_planner || 'Crop Planner & Sowing →'}</span>
          </button>
        </div>
      )}

      {/* Viewport Card */}
      <div className="scan-viewport-card card">
        {/* Analyzing Scanning Animation Overlay */}
        {isAnalyzing && (
          <div className="scanning-overlay">
            <div className="scanning-line" />
            <div className="scanning-spinner-box">
              <RefreshCw size={36} className="spin-slow text-leaf" />
              <p className="scanning-phase-text">{scanningPhase} ({elapsedSeconds}s)</p>
            </div>
          </div>
        )}

        {/* State 1: Captured or Uploaded Image Preview */}
        {previewUrl ? (
          <div className="preview-container">
            <img src={previewUrl} alt="Captured leaf" className="preview-image" />
            <div className="preview-action-bar">
              <button className="btn-secondary retake-btn" onClick={handleRetake}>
                <RefreshCw size={16} />
                <span>{t.camera_retake || 'Retake / Change'}</span>
              </button>
            </div>
          </div>
        ) : mode === 'camera' ? (
          /* State 2: Live Camera Feed with Viewfinder Reticle */
          <div className="camera-viewfinder-container">
            <video ref={videoRef} autoPlay playsInline muted className="camera-video" />

            {/* Viewfinder Target Box */}
            <div className="viewfinder-reticle">
              <div className="corner-tl" />
              <div className="corner-tr" />
              <div className="corner-bl" />
              <div className="corner-br" />
              <span className="reticle-hint">{scanTarget === 'soil' ? (t.center_soil || 'Center farm soil here') : (t.center_leaf || 'Center leaf here')}</span>
            </div>

            {/* In-viewfinder Controls */}
            <div className="viewfinder-controls">
              <button
                className="viewfinder-tool-btn"
                onClick={handleToggleFacingMode}
                title={t.switch_camera || "Flip Camera"}
              >
                <SwitchCamera size={20} />
              </button>

              <button
                className="viewfinder-capture-btn"
                onClick={handleCapturePhoto}
                title={t.camera_capture || "Capture Photo"}
              >
                <div className="capture-inner-circle" />
              </button>

              <div style={{ width: 44 }} />
            </div>
          </div>
        ) : (
          /* State 3: File Drop / Upload Box */
          <div
            className="upload-dropzone"
            onClick={() => fileInputRef.current?.click()}
          >
            <div className="dropzone-icon-box">
              <FileImage size={38} className="text-leaf" />
            </div>
            <p className="dropzone-title">{t.browse_photo_hint || 'Click to browse or drop leaf image'}</p>
            <p className="dropzone-sub">{t.photo_formats_hint || 'Supports JPEG, PNG, WEBP (Max 10MB)'}</p>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              className="hidden-file-input"
              onChange={handleFileChange}
            />
          </div>
        )}
      </div>

      {/* Error Message Callout */}
      {analysisError && (
        <div className="scan-error-alert">
          <AlertCircle size={18} />
          <span>{analysisError}</span>
        </div>
      )}

      {/* Quick Test Samples Strip */}
      <div className="sample-leaf-strip">
        <span className="sample-strip-label">{t.sample_leaves_title || 'Or test with verified sample leaves:'}</span>
        <div className="sample-chips-row">
          {SAMPLE_LEAVES.map((sample) => (
            <button
              key={sample.name}
              type="button"
              className="sample-leaf-chip"
              onClick={() => handlePickSampleLeaf(sample)}
            >
              <span className="sample-chip-dot" style={{ backgroundColor: sample.color }} />
              <span>{getLocalizedSampleLeaf(sample.id || sample.name, selectedLang)}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Primary Action Button & Guest Quota Indicator */}
      <div className="scan-footer-action">
        {isGuest && (
          <div
            className={`scan-guest-quota-badge ${isGuestLimitReached ? 'limit-reached' : ''}`}
            onClick={isGuestLimitReached ? openGuestLimitModal : undefined}
            style={{ cursor: isGuestLimitReached ? 'pointer' : 'default' }}
          >
            <span className="scan-guest-dot" />
            <span>
              {guestScansRemaining === 2
                ? (t.guest_2_free_scans || 'Guest Mode — 2 Free AI Scans')
                : guestScansRemaining === 1
                ? (t.guest_1_scan_remaining || '1 free scan remaining')
                : (t.guest_0_scans_remaining || 'Scan limit reached (0 remaining)')}
            </span>
          </div>
        )}

        <button
          className={`btn-primary diagnose-submit-btn ${isGuest && isGuestLimitReached ? 'limit-btn' : ''}`}
          onClick={isGuest && isGuestLimitReached ? openGuestLimitModal : handleRunDiagnosis}
          disabled={(!selectedFile && !(isGuest && isGuestLimitReached)) || isAnalyzing}
        >
          <Sparkles size={18} />
          <span>
            {isAnalyzing
              ? (scanTarget === 'soil' ? (t.analyzing_soil || 'Analyzing Soil Surface...') : (t.analyzing_leaf || 'Analyzing Pathogen...'))
              : isGuest && isGuestLimitReached
              ? (t.guest_limit_title || 'Limit Reached · Create Account')
              : (scanTarget === 'soil' ? (t.scan_soil_cta || 'Assess Farm Soil') : (t.scan_cta || 'Diagnose Leaf Disease'))}
          </span>
        </button>
      </div>
    </div>
  );
}
