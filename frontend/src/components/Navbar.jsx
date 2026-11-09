import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { Globe, Moon, Sun, Home, ScanLine, Stethoscope, MapPin, History, MessageSquare } from 'lucide-react';
import { getCropDisplayName } from '../utils/cropNames';
import './Navbar.css';

export default function Navbar() {
  const { t, selectedLang, openLanguageGate, selectedCrop, theme, toggleTheme, farmerUser, logoutFarmer } = useApp();
  const navigate = useNavigate();

  return (
    <>
      {/* Top Header */}
      <header className="app-header">
        <div className="container header-inner">
          <div className="brand" onClick={() => navigate('/')}>
            <span className="brand-logo">🌿</span>
            <div className="brand-text">
              <span className="brand-title">AgriScan</span>
              <span className="brand-crop-tag">{getCropDisplayName(selectedCrop, selectedLang)}</span>
            </div>
          </div>

          <div className="header-actions">
            {/* Farmer User Profile & Logout */}
            {farmerUser && (
              <div className="farmer-badge" title={`Farmer: ${farmerUser.name}`}>
                <span className="farmer-name-pill">👨‍🌾 {farmerUser.name}</span>
                <button
                  className="logout-mini-btn"
                  onClick={logoutFarmer}
                  title="Switch Farmer Profile / Logout"
                >
                  {t.logout_btn || 'Logout'}
                </button>
              </div>
            )}

            {/* Language Switcher Badge */}
            <button
              className="lang-badge-btn"
              onClick={openLanguageGate}
              title="Change Language"
              aria-label="Change Language"
            >
              <Globe size={16} />
              <span className="lang-code">{selectedLang.toUpperCase()}</span>
            </button>

            {/* Dark Mode Toggle */}
            <button
              className="theme-toggle-btn"
              onClick={toggleTheme}
              title={`Switch to ${theme === 'light' ? 'Dark' : 'Light'} Mode`}
              aria-label="Toggle Theme"
            >
              {theme === 'light' ? <Moon size={16} /> : <Sun size={16} />}
            </button>
          </div>
        </div>
      </header>

      {/* Bottom Navigation for Mobile-First Ease */}
      <nav className="bottom-nav">
        <div className="bottom-nav-inner">
          <NavLink to="/" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`} end>
            <Home size={20} />
            <span>{t.nav_home || 'Home'}</span>
          </NavLink>

          <NavLink to="/scan" className={({ isActive }) => `nav-item nav-item-scan ${isActive ? 'active' : ''}`}>
            <div className="scan-icon-bubble">
              <ScanLine size={22} />
            </div>
            <span>{t.nav_scan || 'Scan'}</span>
          </NavLink>

          <NavLink to="/diagnose" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <Stethoscope size={20} />
            <span>{t.nav_diagnose || 'Diagnose'}</span>
          </NavLink>

          <NavLink to="/locate" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <MapPin size={20} />
            <span>{t.nav_locate || 'Dealers'}</span>
          </NavLink>

          <NavLink to="/history" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <History size={20} />
            <span>{t.nav_history || 'History'}</span>
          </NavLink>

          <NavLink to="/chat" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <MessageSquare size={20} />
            <span>{t.nav_chat || 'AI Doctor'}</span>
          </NavLink>
        </div>
      </nav>
    </>
  );
}
