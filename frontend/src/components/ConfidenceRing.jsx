import React from 'react';
import { useApp } from '../context/AppContext';
import './ConfidenceRing.css';

export default function ConfidenceRing({
  percentage = null,
  score = null,
  grade = null,
  label = null,
  size = 120,
  strokeWidth = 10
}) {
  const { t } = useApp();
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;

  const hasCalibratedPercentage = percentage !== null && percentage !== undefined && !isNaN(percentage);
  const hasSeverityScore = score !== null && score !== undefined && !isNaN(score);

  let displayNumber = '—';
  let centerLabel = t.visual_severity || 'Visual Severity';
  let subLabel = t.diagnostic_confidence_uncalibrated || 'Diagnostic confidence: Not calibrated';
  let progress = 0;
  let strokeColor = 'var(--border-subtle)';
  let isDashed = true;

  if (hasCalibratedPercentage) {
    displayNumber = `${percentage.toFixed(1)}%`;
    centerLabel = t.calibrated_label || 'Calibrated';
    subLabel = t.model_confidence || 'Model Confidence';
    progress = Math.min(100, Math.max(0, percentage));
    strokeColor = progress < 75 ? 'var(--rust-accent)' : progress < 88 ? 'var(--gold-accent)' : 'var(--leaf-green-light)';
    isDashed = false;
  } else if (hasSeverityScore) {
    displayNumber = grade || `${score}/4`;
    centerLabel = t.visual_severity || 'Visual Severity';
    subLabel = t.diagnostic_confidence_uncalibrated || 'Diagnostic confidence: Not calibrated';
    isDashed = false;

    if (score === 0) {
      progress = 100;
      strokeColor = '#16a34a'; // Healthy green
    } else if (score === 1) {
      progress = 25;
      strokeColor = '#84cc16'; // Mild lime-green (<10% area)
    } else if (score === 2) {
      progress = 50;
      strokeColor = '#eab308'; // Amber/gold (10-35% area)
    } else if (score === 3) {
      progress = 75;
      strokeColor = '#f97316'; // Orange/rust (35-65% area)
    } else if (score >= 4) {
      progress = 100;
      strokeColor = '#ef4444'; // Red (>65% tissue collapse)
    }
  }

  const strokeDashoffset = isDashed
    ? 0
    : circumference - (progress / 100) * circumference;

  return (
    <div className="confidence-ring-wrapper">
      <div className="confidence-ring-container" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="confidence-ring-svg">
          {/* Background Track */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke="var(--border-subtle)"
            strokeWidth={strokeWidth}
            fill="none"
          />
          {/* Animated Progress Arc */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke={strokeColor}
            strokeWidth={strokeWidth}
            fill="none"
            strokeLinecap="round"
            strokeDasharray={isDashed ? '4 4' : circumference}
            strokeDashoffset={strokeDashoffset}
            className="confidence-ring-circle"
            transform={`rotate(-90 ${size / 2} ${size / 2})`}
          />
        </svg>
        <div className="confidence-ring-content">
          <span className="confidence-number">{displayNumber}</span>
          <span className="confidence-label">{centerLabel}</span>
        </div>
      </div>
      <div className="confidence-calibration-badge">
        {subLabel}
      </div>
    </div>
  );
}
