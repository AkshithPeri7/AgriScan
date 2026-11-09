import React, { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import ThemeModal from './ThemeModal';
import {
  Globe,
  Palette,
  Home,
  ScanLine,
  Stethoscope,
  MapPin,
  History,
  MessageSquare,
  LogOut
} from 'lucide-react';
import { getCropDisplayName } from '../utils/cropNames';
import './Navbar.css';

export default function Navbar() {
  const {
    t,
    selectedLang,
    openLanguageGate,
    selectedCrop,
    theme,
    themeMode,
    farmerUser,
    logoutFarmer
  } = useApp();

  const navigate = useNavigate();
  const [isThemeModalOpen, setIsThemeModalOpen] = useState(false);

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

          {/* Desktop Navigation Links (Visible on Laptop & Desktop) */}
          <nav className="desktop-nav-tabs">
            <NavLink to="/" className={({ isActive }) => `desktop-nav-link ${isActive ? 'active' : ''}`} end>
              <Home size={17} />
              <span>{t.nav_home || 'Home'}</span>
            </NavLink>

            <NavLink to="/scan" className={({ isActive }) => `desktop-nav-link ${isActive ? 'active' : ''}`}>
              <ScanLine size={17} />
              <span>{t.nav_scan || 'Scan Crop'}</span>
            </NavLink>

            <NavLink to="/diagnose" className={({ isActive }) => `desktop-nav-link ${isActive ? 'active' : ''}`}>
              <Stethoscope size={17} />
              <span>{t.nav_diagnose || 'Diagnose'}</span>
            </NavLink>

            <NavLink to="/locate" className={({ isActive }) => `desktop-nav-link ${isActive ? 'active' : ''}`}>
              <MapPin size={17} />
              <span>{t.nav_locate || 'Dealers'}</span>
            </NavLink>

            <NavLink to="/history" className={({ isActive }) => `desktop-nav-link ${isActive ? 'active' : ''}`}>
              <History size={17} />
              <span>{t.nav_history || 'History'}</span>
            </NavLink>

            <NavLink to="/chat" className={({ isActive }) => `desktop-nav-link ${isActive ? 'active' : ''}`}>
              <MessageSquare size={17} />
              <span>{t.nav_chat || 'AI Doctor'}</span>
            </NavLink>
          </nav>

          <div className="header-actions">
            {/* Farmer User Profile & Logout */}
            {farmerUser && (
              <div className="farmer-badge" title={`Farmer: ${farmerUser.name}`}>
                <span className="farmer-name-pill">👨‍🌾 {farmerUser.name}</span>
                <button
                  className="logout-mini-btn"
                  onClick={logoutFarmer}
                  title="Logout / Change Farmer"
                >
                  <LogOut size={12} />
                  <span>{t.logout_btn || 'Logout'}</span>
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

            {/* Themes Selector Button */}
            <button
              className="theme-toggle-btn"
              onClick={() => setIsThemeModalOpen(true)}
              title={`Theme: ${themeMode} (${theme})`}
              aria-label="Select Theme"
            >
              <Palette size={16} />
            </button>
          </div>
        </div>
      </header>

      {/* Mobile-Only Bottom Navigation */}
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

      {/* Theme Selection Modal */}
      <ThemeModal
        isOpen={isThemeModalOpen}
        onClose={() => setIsThemeModalOpen(false)}
      />
    </>
  );
}
