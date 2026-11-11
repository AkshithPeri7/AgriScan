import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { diagnoseCrop } from '../api/client';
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
  { name: 'Tomato Leaf (Healthy)', crop: 'Tomato', color: '#2E8B57', spots: 'none', isHealthy: true },
  { name: 'Tomato Leaf (Blight)', crop: 'Tomato', color: '#889966', spots: 'dark necrotic circles' },
  { name: 'Potato Leaf (Late Blight)', crop: 'Potato', color: '#6B8E23', spots: 'water-soaked lesions' },
  { name: 'Maize Leaf (Turcicum)', crop: 'Maize', color: '#9ACD32', spots: 'cigar-shaped brown streaks' },
  { name: 'Chilli Leaf (Anthracnose)', crop: 'Chilli', color: '#556B2F', spots: 'circular sunken acervuli' }
];

export default function Scan() {
  const { t, selectedCrop, selectedLang, chooseCrop, cropsCatalog, setLatestDiagnosis } = useApp();
  const navigate = useNavigate();

  // Mode: 'camera' or 'upload'
  const [mode, setMode] = useState('camera');
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [facingMode, setFacingMode] = useState('environment'); // 'environment' or 'user'
  const [isCameraActive, setIsCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisError, setAnalysisError] = useState(null);
  const [scanningPhase, setScanningPhase] = useState('Initializing scan...');

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const fileInputRef = useRef(null);
  const streamRef = useRef(null);

  // Start Camera Stream
  const startCamera = async (facing = facingMode) => {
    setCameraError(null);
    try {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
      }
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: facing,
          width: { ideal: 1280 },
          height: { ideal: 720 }
        },
        audio: false
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
      setIsCameraActive(true);
    } catch (err) {
      console.warn('Camera stream request failed:', err);
      setCameraError('Camera access unavailable. Please switch to file upload or try a sample leaf below.');
      setIsCameraActive(false);
      setMode('upload');
    }
  };

  // Stop Camera
  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setIsCameraActive(false);
  };

  useEffect(() => {
    if (mode === 'camera') {
      startCamera(facingMode);
    } else {
      stopCamera();
    }

    return () => {
      stopCamera();
    };
  }, [mode, facingMode]);

  // Capture Snapshot from Camera
  const handleCapturePhoto = () => {
    if (!videoRef.current || !canvasRef.current) return;

    const video = videoRef.current;
    const canvas = canvasRef.current;
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;

    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    canvas.toBlob((blob) => {
      if (blob) {
        const file = new File([blob], `leaf_capture_${Date.now()}.jpg`, { type: 'image/jpeg' });
        setSelectedFile(file);
        setPreviewUrl(URL.createObjectURL(blob));
        stopCamera();
      }
    }, 'image/jpeg', 0.92);
  };

  // Switch between front & rear camera
  const handleToggleFacingMode = () => {
    const nextFacing = facingMode === 'environment' ? 'user' : 'environment';
    setFacingMode(nextFacing);
    startCamera(nextFacing);
  };

  // File Upload Handlers
  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      setSelectedFile(file);
      setPreviewUrl(URL.createObjectURL(file));
      setAnalysisError(null);
    }
  };

  // Quick Sample Leaf Selector (draws real JPEG on canvas so Python PIL CV detector works accurately)
  const handlePickSampleLeaf = (sample) => {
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
      if (blob) {
        const file = new File([blob], `${sample.crop.toLowerCase()}_sample_leaf.jpg`, { type: 'image/jpeg' });
        setSelectedFile(file);
        setPreviewUrl(URL.createObjectURL(blob));
        setAnalysisError(null);
      }
    }, 'image/jpeg', 0.92);
  };

  // Retake or Clear Photo
  const handleRetake = () => {
    setSelectedFile(null);
    setPreviewUrl(null);
    setAnalysisError(null);
    if (mode === 'camera') {
      startCamera();
    }
  };

  // Submit to POST /api/diagnose
  const handleRunDiagnosis = async () => {
    if (!selectedFile) {
      setAnalysisError(t.center_leaf || 'Please take a leaf photo or upload an image first.');
      return;
    }

    setIsAnalyzing(true);
    setAnalysisError(null);

    // Dynamic scanning progress phases
    setScanningPhase('Extracting leaf texture & morphology...');
    const t1 = setTimeout(() => setScanningPhase('Analyzing foliar chlorosis & lesion margins...'), 700);
    const t2 = setTimeout(() => setScanningPhase('Correlating symptoms with ICAR pathogen database...'), 1400);

    try {
      const result = await diagnoseCrop(selectedFile, selectedCrop, selectedLang);
      clearTimeout(t1);
      clearTimeout(t2);
      setLatestDiagnosis(result);
      navigate('/diagnose');
    } catch (err) {
      clearTimeout(t1);
      clearTimeout(t2);
      console.error('Diagnosis failed:', err);
      setAnalysisError(err.message || 'Diagnosis failed. Please check backend connection.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  return (
    <div className="scan-screen container">
      {/* Hidden Canvas for snapshot drawing */}
      <canvas ref={canvasRef} style={{ display: 'none' }} />

      {/* Screen Title */}
      <div className="scan-header">
        <h2 className="scan-title">{t.nav_scan || 'Scan Crop Foliage'}</h2>
        <p className="scan-subtitle">
          {t.scan_subtitle || 'Align leaf surface within frame under bright, natural lighting'}
        </p>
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

      {/* Active Crop Selection Selector */}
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
              {c.icon} {c.name} ({c.scientific})
            </option>
          ))}
        </select>
      </div>

      {/* Viewport Card */}
      <div className="scan-viewport-card card">
        {/* Analyzing Scanning Animation Overlay */}
        {isAnalyzing && (
          <div className="scanning-overlay">
            <div className="scanning-line" />
            <div className="scanning-spinner-box">
              <RefreshCw size={36} className="spin-slow text-leaf" />
              <p className="scanning-phase-text">{scanningPhase}</p>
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
              <span className="reticle-hint">{t.center_leaf || 'Center leaf here'}</span>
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
                title={t.scan_tab || "Capture Photo"}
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
              <span>{sample.name}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Primary Action Button */}
      <div className="scan-footer-action">
        <button
          className="btn-primary diagnose-submit-btn"
          onClick={handleRunDiagnosis}
          disabled={!selectedFile || isAnalyzing}
        >
          <Sparkles size={18} />
          <span>{isAnalyzing ? (t.analyzing_leaf || 'Analyzing Pathogen...') : (t.scan_cta || 'Diagnose Leaf Disease')}</span>
        </button>
      </div>
    </div>
  );
}
