import React from 'react';
import { useApp } from '../context/AppContext';
import { Check, X, Palette, Sparkles } from 'lucide-react';
import './ThemeModal.css';

export default function ThemeModal({ isOpen, onClose }) {
  const { themeMode, selectThemeMode, appThemes } = useApp();

  if (!isOpen) return null;

  return (
    <div className="theme-modal-backdrop" onClick={onClose}>
      <div className="theme-modal-card card" onClick={(e) => e.stopPropagation()}>
        <div className="theme-modal-header">
          <div className="theme-title-group">
            <div className="theme-icon-circle">
              <Palette size={18} />
            </div>
            <div>
              <h3 className="theme-modal-title">Choose Theme</h3>
              <p className="theme-modal-subtitle">Personalize your AgriScan appearance</p>
            </div>
          </div>
          <button className="theme-close-btn" onClick={onClose} aria-label="Close theme selector">
            <X size={18} />
          </button>
        </div>

        <div className="theme-options-list">
          {appThemes.map((th) => {
            const isSelected = themeMode === th.id;
            return (
              <div
                key={th.id}
                className={`theme-option-row ${isSelected ? 'active' : ''}`}
                onClick={() => {
                  selectThemeMode(th.id);
                }}
                role="button"
                tabIndex={0}
              >
                <div className="theme-row-left">
                  <span className="theme-emoji-icon">{th.icon}</span>
                  <div className="theme-label-group">
                    <span className="theme-name">{th.name}</span>
                    <span className="theme-desc">{th.desc}</span>
                  </div>
                </div>

                <div className="theme-row-right">
                  {isSelected ? (
                    <div className="theme-check-bubble">
                      <Check size={14} />
                    </div>
                  ) : (
                    <div className="theme-radio-empty" />
                  )}
                </div>
              </div>
            );
          })}
        </div>

        <div className="theme-modal-footer">
          <Sparkles size={14} className="sparkle-hint" />
          <span>Themes adapt typography contrast and map tiles for outdoor field visibility</span>
        </div>
      </div>
    </div>
  );
}

