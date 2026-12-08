import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { Sparkles, UserPlus, LogIn, X, Home, Compass } from 'lucide-react';
import './GuestLimitModal.css';

export default function GuestLimitModal() {
  const { isGuestLimitModalOpen, closeGuestLimitModal, hasProtectedAccess, t } = useApp();
  const navigate = useNavigate();

  if (!isGuestLimitModalOpen) return null;

  const handleBackToHome = () => {
    closeGuestLimitModal();
    navigate(hasProtectedAccess ? '/dashboard' : '/');
  };

  const handleCreateAccount = () => {
    closeGuestLimitModal();
    navigate('/login?mode=signup');
  };

  const handleLogin = () => {
    closeGuestLimitModal();
    navigate('/login?mode=login');
  };

  return (
    <div className="guest-modal-backdrop" onClick={closeGuestLimitModal} role="dialog" aria-modal="true">
      <div className="guest-modal-card" onClick={(e) => e.stopPropagation()}>
        <button
          type="button"
          className="guest-modal-close-btn"
          onClick={closeGuestLimitModal}
          aria-label={t.guest_limit_not_now || 'Not Now'}
        >
          <X size={20} />
        </button>

        <div className="guest-modal-header">
          <div className="guest-modal-icon-badge">
            <Sparkles size={28} className="guest-sparkle-icon" />
          </div>
          <span className="guest-modal-tag">
            {t.guest_mode_badge || 'Guest Mode · Limit Reached'}
          </span>
          <h2 className="guest-modal-title">
            {t.guest_limit_title || 'Your 2 Free AI Scans Are Complete'}
          </h2>
          <p className="guest-modal-desc">
            {t.guest_limit_desc ||
              'You can still explore AgriScan and view your completed results. Create an account or log in to continue scanning.'}
          </p>
        </div>

        <div className="guest-modal-perks">
          <div className="guest-perk-item">
            <span className="perk-bullet">🌱</span>
            <span>{t.guest_perk_unlimited || 'Unlimited free leaf & soil diagnostic scans'}</span>
          </div>
          <div className="guest-perk-item">
            <span className="perk-bullet">📜</span>
            <span>{t.guest_perk_history || 'Save & revisit complete prescription reports'}</span>
          </div>
          <div className="guest-perk-item">
            <span className="perk-bullet">🌾</span>
            <span>{t.guest_perk_planner || 'Personalized crop calendar & fertilizer schedules'}</span>
          </div>
        </div>

        <div className="guest-modal-actions">
          <button
            type="button"
            className="guest-modal-btn guest-btn-home"
            onClick={handleBackToHome}
          >
            <Home size={18} />
            <span>{t.guest_limit_back_to_home || t.back_to_home || 'Back to Home'}</span>
          </button>

          <button
            type="button"
            className="guest-modal-btn guest-btn-primary"
            onClick={handleCreateAccount}
          >
            <UserPlus size={18} />
            <span>{t.guest_limit_create_account || t.auth_tab_signup || 'Create Free Account'}</span>
          </button>

          <button
            type="button"
            className="guest-modal-btn guest-btn-secondary"
            onClick={handleLogin}
          >
            <LogIn size={18} />
            <span>{t.guest_limit_login || t.auth_tab_login || 'Farmer Login'}</span>
          </button>

          <button
            type="button"
            className="guest-modal-btn guest-btn-ghost"
            onClick={closeGuestLimitModal}
          >
            <span>{t.guest_limit_not_now || 'Not Now'}</span>
          </button>
        </div>
      </div>
    </div>
  );
}
