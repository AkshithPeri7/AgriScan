import React from 'react';
import './ConfidenceRing.css';

export default function ConfidenceRing({ percentage = 90, size = 120, strokeWidth = 10 }) {
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const progress = Math.min(100, Math.max(0, percentage));
  const strokeDashoffset = circumference - (progress / 100) * circumference;

  let strokeColor = 'var(--leaf-green-light)';
  if (progress < 75) {
    strokeColor = 'var(--rust-accent)';
  } else if (progress < 88) {
    strokeColor = 'var(--gold-accent)';
  }

  return (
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
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          className="confidence-ring-circle"
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
        />
      </svg>
      <div className="confidence-ring-content">
        <span className="confidence-number">{percentage.toFixed(1)}%</span>
        <span className="confidence-label">AI Score</span>
      </div>
    </div>
  );
}
