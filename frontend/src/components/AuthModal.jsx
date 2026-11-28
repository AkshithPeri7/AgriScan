import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { loginFarmer, signupFarmer } from '../api/client';
import {
  X,
  User,
  Phone,
  Mail,
  Lock,
  Eye,
  EyeOff,
  LogIn,
  UserPlus,
  ShieldCheck,
  AlertCircle,
  Check,
  ArrowRight,
  Sparkles,
  FileText
} from 'lucide-react';
import './AuthModal.css';

export default function AuthModal({ isOpen, onClose, initialMode = 'login' }) {
  const {
    t = {},
    selectedLang,
    farmerUser,
    loginFarmerProfile,
    isAuthModalOpen,
    authModalMode,
    closeAuthModal
  } = useApp();

  // Support both context-based and direct-prop control
  const effectiveOpen = isOpen !== undefined ? isOpen : isAuthModalOpen;
  const handleClose = onClose || closeAuthModal;
  const effectiveInitialMode = authModalMode || initialMode || 'login';

  const [authMode, setAuthMode] = useState(effectiveInitialMode);

  // Login inputs
  const [loginIdentifier, setLoginIdentifier] = useState(farmerUser?.phone || farmerUser?.name || '');
  const [loginPassword, setLoginPassword] = useState('');
  const [showLoginPassword, setShowLoginPassword] = useState(false);

  // Signup inputs (Required & Optional Fields Only)
  const [signupName, setSignupName] = useState('');
  const [signupPhone, setSignupPhone] = useState('');
  const [signupEmail, setSignupEmail] = useState('');
  const [signupPassword, setSignupPassword] = useState('');
  const [signupConfirmPassword, setSignupConfirmPassword] = useState('');
  const [showSignupPassword, setShowSignupPassword] = useState(false);
  const [showSignupConfirmPassword, setShowSignupConfirmPassword] = useState(false);
  const [agreeTerms, setAgreeTerms] = useState(false);
  const [policyView, setPolicyView] = useState(null); // null | 'terms' | 'privacy'

  // State & errors
  const [errorMsg, setErrorMsg] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (!effectiveOpen) return null;

  const switchMode = (mode) => {
    setAuthMode(mode);
    setErrorMsg(null);
    setSuccessMsg(null);
  };

  const handleLogin = async (e) => {
    e?.preventDefault();
    setErrorMsg(null);
    setSuccessMsg(null);

    const id = loginIdentifier.trim();
    if (!id) {
      setErrorMsg(t.login_id_error || 'Please enter your Farmer Name or Mobile Number.');
      return;
    }
    if (!loginPassword) {
      setErrorMsg(t.password_required || 'Please enter your account password.');
      return;
    }

    setIsSubmitting(true);
    try {
      const user = await loginFarmer(id, loginPassword, selectedLang);
      setSuccessMsg(t.login_success || 'Login successful! Welcome back.');
      loginFarmerProfile(user);
      setTimeout(() => {
        handleClose();
      }, 400);
    } catch (err) {
      setErrorMsg(err.message || 'Login failed. Please check your credentials.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleSignup = async (e) => {
    e?.preventDefault();
    setErrorMsg(null);
    setSuccessMsg(null);

    const name = signupName.trim();
    const phone = signupPhone.trim();
    const cleanDigits = phone.replace(/\D/g, '');
    const cleanEmail = signupEmail.trim().toLowerCase();

    if (!name || name.length < 2) {
      setErrorMsg(t.name_min_length || 'Please enter your full name (minimum 2 letters).');
      return;
    }
    if (cleanDigits.length < 10) {
      setErrorMsg(t.phone_10_digits || 'Please provide a valid 10-digit mobile number.');
      return;
    }
    const normalizedMobile = cleanDigits.slice(-10);
    if (!/^[6-9]\d{9}$/.test(normalizedMobile)) {
      setErrorMsg(
        t.mobile_invalid || 'Please enter a valid 10-digit Indian mobile number (starting with 6, 7, 8, or 9).'
      );
      return;
    }
    if (cleanEmail && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(cleanEmail)) {
      setErrorMsg(t.email_invalid || 'Please enter a valid email address.');
      return;
    }
    if (!signupPassword || signupPassword.length < 6) {
      setErrorMsg(t.password_min_length || 'Password must be at least 6 characters long.');
      return;
    }
    if (signupPassword !== signupConfirmPassword) {
      setErrorMsg(t.passwords_do_not_match || 'Passwords do not match. Please re-enter.');
      return;
    }
    if (!agreeTerms) {
      setErrorMsg(t.terms_required || 'Please acknowledge the Terms of Service and Privacy Policy to continue.');
      return;
    }

    setIsSubmitting(true);
    try {
      const user = await signupFarmer({
        name,
        phone: normalizedMobile,
        email: cleanEmail || null,
        password: signupPassword,
        preferred_lang: selectedLang
      });
      setSuccessMsg(t.account_created_success || 'Account created successfully! Welcome to AgriScan.');
      loginFarmerProfile(user);
      setTimeout(() => {
        handleClose();
      }, 400);
    } catch (err) {
      setErrorMsg(err.message || 'Signup failed. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="auth-modal-backdrop" onClick={handleClose}>
      <div className="auth-modal-container card" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
        {/* Header */}
        <div className="auth-modal-header">
          <div className="auth-modal-branding">
            <span className="auth-emblem">🌿</span>
            <div>
              <h3 className="auth-title">{t.brand_name || t.app_title || 'AgriScan'}</h3>
              <p className="auth-subtitle">{t.auth_subtitle || 'Farmer Account & Diagnostic Security'}</p>
            </div>
          </div>
          <button
            type="button"
            className="auth-close-btn"
            onClick={handleClose}
            aria-label="Close modal"
          >
            <X size={18} />
          </button>
        </div>

        {/* Tab Switcher */}
        <div className="auth-mode-tabs" role="tablist">
          <button
            type="button"
            role="tab"
            aria-selected={authMode === 'login'}
            className={`auth-tab-btn ${authMode === 'login' ? 'active' : ''}`}
            onClick={() => switchMode('login')}
          >
            <LogIn size={15} />
            <span>{t.auth_tab_login || 'Log In'}</span>
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={authMode === 'signup'}
            className={`auth-tab-btn ${authMode === 'signup' ? 'active' : ''}`}
            onClick={() => switchMode('signup')}
          >
            <UserPlus size={15} />
            <span>{t.auth_tab_signup || 'New Farmer Sign Up'}</span>
          </button>
        </div>

        {/* Status Banners */}
        {errorMsg && (
          <div className="auth-alert error" role="alert">
            <AlertCircle size={15} />
            <span>{errorMsg}</span>
          </div>
        )}
        {successMsg && (
          <div className="auth-alert success" role="status">
            <Check size={15} />
            <span>{successMsg}</span>
          </div>
        )}

        {authMode === 'login' ? (
          /* 1. LOGIN FORM */
          <form className="auth-form" onSubmit={handleLogin}>
            <div className="auth-input-group">
              <label className="auth-label">
                <User size={14} /> {t.login_identifier_label || t.farmer_name_label || 'Farmer Name, Mobile, or Email'}
              </label>
              <input
                type="text"
                className="auth-input"
                placeholder={t.login_identifier_placeholder || t.farmer_name_placeholder || 'e.g. Ramesh Kumar, 9876543210, or email'}
                value={loginIdentifier}
                onChange={(e) => setLoginIdentifier(e.target.value)}
                autoComplete="username"
                enterKeyHint="next"
                required
              />
            </div>

            <div className="auth-input-group">
              <label className="auth-label">
                <Lock size={14} /> {t.password_label || 'Password'}
              </label>
              <div className="auth-password-wrapper">
                <input
                  type={showLoginPassword ? 'text' : 'password'}
                  className="auth-input password-field"
                  placeholder={t.password_placeholder || 'Enter password'}
                  value={loginPassword}
                  onChange={(e) => setLoginPassword(e.target.value)}
                  autoComplete="current-password"
                  enterKeyHint="done"
                  required
                />
                <button
                  type="button"
                  className="auth-eye-btn"
                  onClick={() => setShowLoginPassword((prev) => !prev)}
                  tabIndex={-1}
                  aria-label={showLoginPassword ? 'Hide password' : 'Show password'}
                >
                  {showLoginPassword ? <EyeOff size={15} /> : <Eye size={15} />}
                </button>
              </div>
            </div>

            <div className="auth-benefit-hint">
              <ShieldCheck size={14} className="text-leaf" />
              <span>
                {t.login_benefits_tip || 'Logging in unlocks unlimited crop scans, personal farm records, and saved prescriptions.'}
              </span>
            </div>

            <button type="submit" className="btn-primary auth-submit-btn" disabled={isSubmitting}>
              <span>{isSubmitting ? (t.entering_label || 'Authenticating...') : (t.login_and_enter_btn || 'Log In to Account')}</span>
              <ArrowRight size={17} />
            </button>

            <div className="auth-footer-prompt">
              <span>{t.no_account_prompt || "Don't have a farmer account?"}</span>{' '}
              <button type="button" className="auth-switch-link" onClick={() => switchMode('signup')}>
                {t.auth_tab_signup || 'Create Farmer Account'}
              </button>
            </div>
          </form>
        ) : (
          /* 2. SIGNUP FORM (No crop or state fields) */
          <form className="auth-form" onSubmit={handleSignup}>
            <div className="auth-input-group">
              <label className="auth-label">
                <User size={14} /> {t.full_name_label || 'Farmer Full Name'} *
              </label>
              <input
                type="text"
                className="auth-input"
                placeholder={t.full_name_placeholder || 'e.g. Ramesh Kumar'}
                value={signupName}
                onChange={(e) => setSignupName(e.target.value)}
                autoComplete="name"
                required
              />
            </div>

            <div className="auth-input-group">
              <label className="auth-label">
                <Phone size={14} /> {t.mobile_number_label || '10-Digit Mobile Number'} *
              </label>
              <input
                type="tel"
                inputMode="numeric"
                maxLength={15}
                className="auth-input"
                placeholder={t.mobile_number_placeholder || 'e.g. 9876543210'}
                value={signupPhone}
                onChange={(e) => setSignupPhone(e.target.value)}
                autoComplete="tel"
                required
              />
            </div>

            <div className="auth-input-group">
              <label className="auth-label">
                <Mail size={14} /> {t.email_address_label || 'Email Address'} (Optional)
              </label>
              <input
                type="email"
                inputMode="email"
                className="auth-input"
                placeholder={t.email_address_placeholder || 'e.g. ramesh@example.com'}
                value={signupEmail}
                onChange={(e) => setSignupEmail(e.target.value)}
                autoComplete="email"
              />
            </div>

            <div className="auth-input-group">
              <label className="auth-label">
                <Lock size={14} /> {t.create_password_label || 'Create Password'} *
              </label>
              <div className="auth-password-wrapper">
                <input
                  type={showSignupPassword ? 'text' : 'password'}
                  className="auth-input password-field"
                  placeholder={t.create_password_placeholder || 'Minimum 6 characters'}
                  value={signupPassword}
                  onChange={(e) => setSignupPassword(e.target.value)}
                  autoComplete="new-password"
                  required
                />
                <button
                  type="button"
                  className="auth-eye-btn"
                  onClick={() => setShowSignupPassword((prev) => !prev)}
                  tabIndex={-1}
                  aria-label={showSignupPassword ? 'Hide password' : 'Show password'}
                >
                  {showSignupPassword ? <EyeOff size={15} /> : <Eye size={15} />}
                </button>
              </div>
            </div>

            <div className="auth-input-group">
              <label className="auth-label">
                <ShieldCheck size={14} /> {t.confirm_password_label || 'Confirm Password'} *
              </label>
              <div className="auth-password-wrapper">
                <input
                  type={showSignupConfirmPassword ? 'text' : 'password'}
                  className="auth-input password-field"
                  placeholder={t.confirm_password_placeholder || 'Re-enter password'}
                  value={signupConfirmPassword}
                  onChange={(e) => setSignupConfirmPassword(e.target.value)}
                  autoComplete="new-password"
                  required
                />
                <button
                  type="button"
                  className="auth-eye-btn"
                  onClick={() => setShowSignupConfirmPassword((prev) => !prev)}
                  tabIndex={-1}
                  aria-label={showSignupConfirmPassword ? 'Hide password' : 'Show password'}
                >
                  {showSignupConfirmPassword ? <EyeOff size={15} /> : <Eye size={15} />}
                </button>
              </div>
            </div>

            <div className="auth-terms-row">
              <label className="terms-checkbox-label">
                <input
                  type="checkbox"
                  checked={agreeTerms}
                  onChange={(e) => setAgreeTerms(e.target.checked)}
                  required
                />
                <span className="terms-text">
                  {t.terms_agree_prefix || 'I agree to the'}{' '}
                  <button type="button" className="terms-link-btn" onClick={() => setPolicyView('terms')}>
                    {t.terms_of_service || 'Terms of Service'}
                  </button>{' '}
                  &{' '}
                  <button type="button" className="terms-link-btn" onClick={() => setPolicyView('privacy')}>
                    {t.privacy_policy || 'Privacy Policy'}
                  </button>
                </span>
              </label>
            </div>

            <button type="submit" className="btn-primary auth-submit-btn" disabled={isSubmitting}>
              <span>{isSubmitting ? (t.creating_account_label || 'Creating Account...') : (t.auth_tab_signup || 'Register Farmer Account')}</span>
              <Sparkles size={17} />
            </button>

            <div className="auth-footer-prompt">
              <span>{t.have_account_prompt || 'Already registered with AgriScan?'}</span>{' '}
              <button type="button" className="auth-switch-link" onClick={() => switchMode('login')}>
                {t.auth_tab_login || 'Log In'}
              </button>
            </div>
          </form>
        )}

        {/* Modal Policy Overlay */}
        {policyView && (
          <div className="modal-policy-overlay" onClick={() => setPolicyView(null)}>
            <div className="modal-policy-box card" onClick={(e) => e.stopPropagation()}>
              <div className="modal-policy-header">
                <h4>{policyView === 'terms' ? 'AgriScan Terms of Service' : 'AgriScan Farmer Privacy Policy'}</h4>
                <button type="button" className="policy-close-btn" onClick={() => setPolicyView(null)}>
                  <X size={16} />
                </button>
              </div>
              <div className="modal-policy-content">
                {policyView === 'terms' ? (
                  <p>
                    AgriScan provides image-based leaf screening, soil characterization, and agricultural dealer indexing.
                    AI diagnosis results are provisional recommendations and should be confirmed with local RSK/KVK agronomists.
                    Always observe chemical safety guidelines and CIBRC approved labels before applying any treatment.
                  </p>
                ) : (
                  <p>
                    Your privacy is protected. Farmer phone numbers are used solely for account authentication and personal scan history isolation.
                    AgriScan never sells or shares your data with commercial brokers or pesticide advertisers. You retain complete ownership and deletion rights over your scan records.
                  </p>
                )}
              </div>
              <div className="modal-policy-footer">
                <button
                  type="button"
                  className="btn-primary modal-policy-ok-btn"
                  onClick={() => {
                    setAgreeTerms(true);
                    setPolicyView(null);
                  }}
                >
                  <Check size={14} />
                  <span>I Understand & Agree</span>
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
