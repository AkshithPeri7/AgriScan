import React, { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import ThemeModal from './ThemeModal';
import {
  Globe,
  Palette,
  Home,
  ScanLine,
  MessageSquare,
  LogOut,
  CloudSun,
  User,
  LayoutGrid,
  X,
  Stethoscope,
  Sprout,
  CalendarDays,
  Landmark,
  MapPin,
  Video,
  History,
  Settings
} from 'lucide-react';
import './Navbar.css';

export default function Navbar() {
  const {
    t,
    selectedLang,
    openLanguageGate,
    theme,
    themeMode,
    farmerUser,
    displayFarmerName,
    logoutFarmer,
    isVideoCallActive
  } = useApp();

  const navigate = useNavigate();
  const [isThemeModalOpen, setIsThemeModalOpen] = useState(false);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

  const isGuest = !farmerUser || farmerUser.isGuest;

  // Complete list of all 13 features for mobile drawer access
  const allFeatures = [
    { to: '/dashboard', label: t.nav_home || 'Home Dashboard', icon: <Home size={20} /> },
    { to: '/scan', label: t.nav_scan || 'Scan Crop', icon: <ScanLine size={20} /> },
    { to: '/diagnose', label: t.nav_diagnose || 'Disease Diagnosis', icon: <Stethoscope size={20} /> },
    { to: '/crop-planner', label: t.nav_crop_planner || 'Crop Planner & Soil AI', icon: <Sprout size={20} /> },
    { to: '/calendar', label: t.nav_calendar || 'Growth Calendar & Fertilizer', icon: <CalendarDays size={20} /> },
    { to: '/updates', label: t.nav_updates || 'Weather & Climate Updates', icon: <CloudSun size={20} /> },
    { to: '/schemes', label: t.nav_schemes || 'Government Schemes & Subsidies', icon: <Landmark size={20} /> },
    { to: '/locate', label: t.nav_locate || 'Remedy Dealers & RSKs', icon: <MapPin size={20} /> },
    { to: '/chat', label: t.nav_chat || 'AI Agro-Doctor Consultation', icon: <MessageSquare size={20} /> },
    { to: '/video-call', label: t.live_video_call || 'Live AI Video Call', icon: <Video size={20} /> },
    { to: '/history', label: t.nav_history || 'Diagnosis History Records', icon: <History size={20} /> },
    { to: '/profile', label: t.profile_tab || 'Farmer Profile', icon: <User size={20} /> },
    { to: '/settings', label: t.nav_settings || 'Settings', icon: <Settings size={20} /> }
  ];

  return (
    <>
      {/* Top Header - Clean, unified header without redundant desktop tabs or tour buttons */}
      <header className="app-header">
        <div className="header-container">
          <div className="brand" onClick={() => navigate('/dashboard')} role="button" tabIndex={0}>
            <span className="brand-logo">🌿</span>
            <span className="brand-title">{t.brand_name || t.app_title || 'AgriScan'}</span>
          </div>

          <div className="header-actions">
            {/* Authenticated Farmer Badge OR Guest Login Button */}
            {!isGuest ? (
              <div className="farmer-badge" title={displayFarmerName || farmerUser.name}>
                <NavLink to="/profile" className="farmer-name-link">
                  <span className="farmer-avatar-emoji">👨‍🌾</span>
                  <span className="farmer-name-pill">{displayFarmerName || farmerUser.name}</span>
                </NavLink>
                <button
                  type="button"
                  className="logout-mini-btn"
                  onClick={() => {
                    logoutFarmer();
                    navigate('/', { replace: true });
                  }}
                  title="Logout / Switch Farmer"
                  aria-label="Logout"
                >
                  <LogOut size={13} />
                  <span>{t.logout_btn || 'Logout'}</span>
                </button>
              </div>
            ) : (
              <button
                type="button"
                className="header-auth-btn"
                onClick={() => navigate('/login')}
                title="Login or Register Farmer Account"
              >
                <User size={15} />
                <span>{t.login_btn || 'Login / Sign Up'}</span>
              </button>
            )}

            {/* Language Switcher Badge */}
            <button
              type="button"
              className="lang-badge-btn"
              onClick={openLanguageGate}
              title={t.change_language || 'Change Language'}
              aria-label={t.change_language || 'Change Language'}
            >
              <Globe size={15} />
              <span className="lang-code">{selectedLang.toUpperCase()}</span>
            </button>

            {/* Themes Selector Button */}
            <button
              type="button"
              className="theme-toggle-btn"
              onClick={() => setIsThemeModalOpen(true)}
              title={`Theme: ${themeMode} (${theme})`}
              aria-label="Select Theme"
            >
              <Palette size={15} />
            </button>

            {/* Mobile All-Features Drawer Toggle (visible only on mobile) */}
            <button
              type="button"
              className="mobile-features-toggle-btn"
              onClick={() => setIsMobileMenuOpen(true)}
              title="All Features Menu"
              aria-label="All Agricultural Features"
            >
              <LayoutGrid size={16} />
            </button>
          </div>
        </div>
      </header>

      {/* Mobile-Only Bottom Navigation — hidden during active Video Call so call controls never overlap */}
      {!isVideoCallActive && (
      <nav className="bottom-nav" aria-label="Mobile Bottom Navigation">
        <div className="bottom-nav-inner">
          <NavLink to="/dashboard" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`} end>
            <Home size={19} />
            <span>{t.nav_home || 'Home'}</span>
          </NavLink>

          <NavLink to="/updates" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <CloudSun size={19} />
            <span>{t.nav_updates || 'Updates'}</span>
          </NavLink>

          <NavLink to="/scan" className={({ isActive }) => `nav-item nav-item-scan ${isActive ? 'active' : ''}`}>
            <div className="scan-icon-bubble">
              <ScanLine size={22} />
            </div>
            <span>{t.nav_scan || 'Scan'}</span>
          </NavLink>

          <NavLink to="/chat" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <MessageSquare size={19} />
            <span>{t.nav_chat || 'Doctor'}</span>
          </NavLink>

          <button
            type="button"
            className="nav-item mobile-menu-tab-btn"
            onClick={() => setIsMobileMenuOpen(true)}
            aria-label="All Agricultural Features Menu"
          >
            <LayoutGrid size={19} />
            <span>{t.menu_more || 'More'}</span>
          </button>
        </div>
      </nav>
      )}

      {/* Mobile All-Features Drawer (Guarantees 100% feature reachability on mobile) */}
      {isMobileMenuOpen && (
        <div className="mobile-features-drawer-backdrop" onClick={() => setIsMobileMenuOpen(false)}>
          <div className="mobile-features-drawer-sheet" onClick={(e) => e.stopPropagation()}>
            <div className="drawer-header">
              <div className="drawer-title-row">
                <span className="drawer-logo">🌿</span>
                <span className="drawer-title">{t.all_features_title || 'AgriScan Features'}</span>
              </div>
              <button
                type="button"
                className="drawer-close-btn"
                onClick={() => setIsMobileMenuOpen(false)}
                aria-label="Close Menu"
              >
                <X size={20} />
              </button>
            </div>

            <div className="drawer-features-grid">
              {allFeatures.map((feat) => (
                <NavLink
                  key={feat.to}
                  to={feat.to}
                  className={({ isActive }) => `drawer-feature-item ${isActive ? 'active' : ''}`}
                  onClick={() => setIsMobileMenuOpen(false)}
                >
                  <div className="drawer-icon-bubble">
                    {feat.icon}
                  </div>
                  <span className="drawer-feature-label">{feat.label}</span>
                </NavLink>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Theme Selection Modal */}
      <ThemeModal
        isOpen={isThemeModalOpen}
        onClose={() => setIsThemeModalOpen(false)}
      />
    </>
  );
}
