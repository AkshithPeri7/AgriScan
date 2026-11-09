import React from 'react';
import { useApp } from '../context/AppContext';
import { getCropDisplayName } from '../utils/cropNames';
import './CropChip.css';

export default function CropChip({ crop, isSelected, onSelect }) {
  const { selectedLang } = useApp();
  const displayName = getCropDisplayName(crop.name, selectedLang);

  return (
    <button
      className={`crop-chip ${isSelected ? 'active' : ''}`}
      onClick={() => onSelect(crop.name)}
      type="button"
      aria-pressed={isSelected}
    >
      <span className="crop-icon">{crop.icon}</span>
      <div className="crop-info">
        <span className="crop-name">{displayName}</span>
        {crop.scientific && <span className="crop-scientific">{crop.scientific}</span>}
      </div>
      {isSelected && <span className="active-dot" />}
    </button>
  );
}
