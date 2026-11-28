import React, { useState } from 'react';
import { useNavigate, useLocation, useSearchParams } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { loginFarmer, signupFarmer } from '../api/client';
import {
  ArrowLeft,
  ArrowRight,
  ScanLine,
  User,
  Lock,
  Phone,
  Mail,
  Eye,
  EyeOff,
  Sparkles,
  ShieldCheck,
  Globe,
  FileText,
  X,
  AlertCircle,
  Check
} from 'lucide-react';
import './Auth.css';

export default function Auth() {
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();

  const {
    t = {},
    selectedLang,
    openLanguageGate,
    farmerUser,
    loginFarmerProfile,
    continueAsGuest
  } = useApp();

  const modeParam = searchParams.get('mode');
  const redirectTarget = searchParams.get('redirect') || '/dashboard';

  const isSignupIntent =
    location.pathname === '/signup' ||
    modeParam === 'signup' ||
    modeParam === 'register';

  const [activeTab, setActiveTab] = useState(isSignupIntent ? 'signup' : 'login');

  // Login Form States
  const [loginIdentifier, setLoginIdentifier] = useState('');
  const [loginPin, setLoginPin] = useState('');
  const [showLoginPin, setShowLoginPin] = useState(false);

  // Signup Form States (Required & Optional Fields Only)
  const [fullName, setFullName] = useState('');
  const [mobileNumber, setMobileNumber] = useState('');
  const [emailAddress, setEmailAddress] = useState('');
  const [signupPassword, setSignupPassword] = useState('');
  const [signupConfirmPassword, setSignupConfirmPassword] = useState('');
  const [showSignupPassword, setShowSignupPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [agreeTerms, setAgreeTerms] = useState(false);

  // Authentic Policy Modal State: null | 'terms' | 'privacy'
  const [activePolicyModal, setActivePolicyModal] = useState(null);

  // Submission & Feedback States
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [successMessage, setSuccessMessage] = useState('');

  // Auto-redirect already authenticated farmers
  React.useEffect(() => {
    if (farmerUser && !farmerUser.isGuest) {
      navigate('/dashboard', { replace: true });
    }
  }, [farmerUser, navigate]);

  React.useEffect(() => {
    const currentMode = searchParams.get('mode');
    if (location.pathname === '/signup' || currentMode === 'signup' || currentMode === 'register') {
      setActiveTab('signup');
    } else if (location.pathname === '/login' && (!currentMode || currentMode === 'login')) {
      setActiveTab('login');
    }
  }, [searchParams, location.pathname]);

  // 1. Fast Guest Access (No account required)
  const handleGuestAccess = () => {
    continueAsGuest();
    window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
    navigate(redirectTarget === '/' ? '/dashboard' : redirectTarget);
  };

  // 2. Farmer Login Handler (Identifier = Mobile, Name, or Email)
  const handleLoginSubmit = async (e) => {
    e.preventDefault();
    setErrorMessage('');
    setSuccessMessage('');

    const cleanIdentifier = loginIdentifier.trim();
    const cleanPassword = loginPin.trim();

    if (!cleanIdentifier || !cleanPassword) {
      setErrorMessage(t.fill_all_fields || 'Please fill in all required fields.');
      return;
    }

    setIsSubmitting(true);

    try {
      const user = await loginFarmer(cleanIdentifier, cleanPassword, selectedLang);
      setSuccessMessage(t.login_success || 'Login successful! Entering AgriScan...');
      loginFarmerProfile(user);
      setTimeout(() => {
        window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
        navigate(redirectTarget === '/' ? '/dashboard' : redirectTarget);
      }, 350);
    } catch (err) {
      console.error('Login error:', err);
      setErrorMessage(err.message || t.account_not_found || 'Login failed. Please verify your credentials.');
    } finally {
      setIsSubmitting(false);
    }
  };

  // 3. Farmer Registration Handler (Simplified: Name, Mobile, Optional Email, Password)
  const handleSignUpSubmit = async (e) => {
    e.preventDefault();
    setErrorMessage('');
    setSuccessMessage('');

    const cleanName = fullName.trim();
    const rawMobileDigits = mobileNumber.replace(/\D/g, '');
    const cleanEmail = emailAddress.trim().toLowerCase();
    const cleanPassword = signupPassword;
    const cleanConfirmPassword = signupConfirmPassword;

    // Field 1: Full Name validation (Unicode letters/spaces, min 2 chars)
    if (!cleanName || cleanName.length < 2) {
      setErrorMessage(t.name_min_length || 'Full name is required (minimum 2 letters).');
      return;
    }

    // Field 2: Mobile Number validation (Required, 10 digits, standard Indian prefix 6-9)
    if (!rawMobileDigits) {
      setErrorMessage(t.mobile_required || 'Mobile number is required.');
      return;
    }
    if (rawMobileDigits.length < 10) {
      setErrorMessage(t.phone_10_digits || 'Please provide a valid 10-digit mobile number.');
      return;
    }
    const normalizedMobile = rawMobileDigits.slice(-10);
    if (!/^[6-9]\d{9}$/.test(normalizedMobile)) {
      setErrorMessage(
        t.mobile_invalid || 'Please enter a valid 10-digit Indian mobile number (starting with 6, 7, 8, or 9).'
      );
      return;
    }

    // Field 3: Email Address validation (Optional, validate format when provided)
    if (cleanEmail && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(cleanEmail)) {
      setErrorMessage(t.email_invalid || 'Please enter a valid email address.');
      return;
    }

    // Field 4: Password validation (Min 6 characters, supports passphrases)
    if (!cleanPassword || cleanPassword.length < 6) {
      setErrorMessage(t.password_min_length || 'Password must be at least 6 characters long.');
      return;
    }

    // Field 5: Confirm Password match
    if (cleanPassword !== cleanConfirmPassword) {
      setErrorMessage(t.passwords_do_not_match || 'Password confirmation does not match. Please re-enter.');
      return;
    }

    // Field 6: Genuine Terms & Privacy Acknowledgement
    if (!agreeTerms) {
      setErrorMessage(
        t.terms_required || 'Please acknowledge the Terms of Service and Privacy Policy to continue.'
      );
      return;
    }

    setIsSubmitting(true);

    try {
      const user = await signupFarmer({
        name: cleanName,
        phone: normalizedMobile,
        email: cleanEmail || null,
        password: cleanPassword,
        preferred_lang: selectedLang
      });

      setSuccessMessage(t.account_created_success || 'Account created successfully! Welcome to AgriScan.');
      loginFarmerProfile(user);

      setTimeout(() => {
        window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
        navigate(redirectTarget === '/' ? '/dashboard' : redirectTarget);
      }, 400);
    } catch (err) {
      console.error('Sign up error:', err);
      setErrorMessage(err.message || 'Registration failed. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="auth-page" dir={selectedLang === 'ur' ? 'rtl' : 'ltr'}>
      {/* Ambient background glow */}
      <div className="auth-ambient-glow" />

      <div className="auth-shell">
        {/* Top bar with back to home and language switch */}
        <header className="auth-top-bar">
          <button
            type="button"
            className="auth-back-btn"
            onClick={() => navigate('/')}
            aria-label={t.back_to_home || 'Back to Home'}
            title={t.back_to_home || 'Back to Home'}
          >
            <ArrowLeft size={16} />
            <span className="auth-back-label">{t.back_to_home || 'Back to Home'}</span>
          </button>

          <div className="auth-brand-badge" onClick={() => navigate('/')} role="button" tabIndex={0}>
            <span className="auth-brand-leaf" aria-hidden="true">🌿</span>
            <span className="auth-brand-name">{t.brand_name || t.app_title || 'AgriScan'}</span>
          </div>

          <button
            type="button"
            className="auth-lang-btn"
            onClick={() => openLanguageGate(`/login?mode=${activeTab}`)}
            aria-label={t.change_language || 'Change Language'}
            title={t.change_language || 'Change Language'}
          >
            <Globe size={14} />
            <span>{selectedLang?.toUpperCase() || 'EN'}</span>
          </button>
        </header>

        {/* Sleek Guest Quick-Access Banner */}
        <section className="auth-guest-banner">
          <div className="guest-banner-left">
            <span className="guest-pill-badge">
              <Sparkles size={12} />
              <span>{t.guest_fast_label || 'FASTEST OPTION'}</span>
            </span>
            <span className="guest-banner-text">
              <strong>{t.guest_continue_btn || 'Continue as Guest'}:</strong>{' '}
              {t.guest_scan_desc ||
                'Instant access to AI camera scanner, disease diagnosis & local dealer locator without signing in.'}
            </span>
          </div>
          <button
            type="button"
            className="guest-action-pill"
            onClick={handleGuestAccess}
          >
            <span>{t.guest_action_btn || 'Start Free Scan'}</span>
            <ArrowRight size={14} />
          </button>
        </section>

        {/* DIVIDER */}
        <div className="auth-divider">
          <span className="divider-line" />
          <span className="divider-text">
            {t.or_login_save_label || 'OR SIGN IN / REGISTER TO SAVE YOUR CROPS & RECORDS'}
          </span>
          <span className="divider-line" />
        </div>

        {/* Mobile-Only Tab Switcher */}
        <div className="auth-mobile-tabs" role="tablist" aria-label="Authentication Mode">
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'login'}
            className={`auth-mobile-tab ${activeTab === 'login' ? 'active' : ''}`}
            onClick={() => { setActiveTab('login'); setErrorMessage(''); setSuccessMessage(''); }}
          >
            <User size={15} />
            <span>{t.login_btn_short || t.login_tab_short || 'Login'}</span>
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'signup'}
            className={`auth-mobile-tab ${activeTab === 'signup' ? 'active' : ''}`}
            onClick={() => { setActiveTab('signup'); setErrorMessage(''); setSuccessMessage(''); }}
          >
            <ShieldCheck size={15} />
            <span>{t.signup_btn_short || t.signup_tab_short || 'Sign Up'}</span>
          </button>
        </div>

        {/* Alerts */}
        {errorMessage && (
          <div className="auth-error-banner" role="alert">
            <AlertCircle size={16} className="auth-alert-icon" />
            <span>{errorMessage}</span>
          </div>
        )}

        {successMessage && (
          <div className="auth-success-banner" role="status">
            <Check size={16} className="auth-alert-icon" />
            <span>{successMessage}</span>
          </div>
        )}

        {/* BALANCED TWO-COLUMN AUTH CARD */}
        {activeTab === 'signup' ? (
          /* ================================================================== */
          /* 1. SIGNUP VIEW: Left = Existing Farmer | Right = Registration Form */
          /* ================================================================== */
          <div className="auth-card-container signup-view">
            {/* LEFT PANEL: EXISTING FARMER */}
            <div className="auth-info-panel existing-farmer-panel">
              <div className="auth-info-content">
                <div className="auth-info-badge">
                  <Sparkles size={14} />
                  <span>{t.welcome_back || 'WELCOME BACK'}</span>
                </div>
                <h2 className="auth-info-title">{t.already_registered || 'Already Registered?'}</h2>
                <p className="auth-info-desc">
                  {t.already_registered_desc ||
                    'Sign in with your mobile number to view your private field scans, customized organic remedies, and saved crop histories.'}
                </p>
                <button
                  type="button"
                  className="auth-ghost-btn"
                  onClick={() => { setActiveTab('login'); setErrorMessage(''); setSuccessMessage(''); }}
                >
                  <ArrowLeft size={16} />
                  <span>{t.farmer_signin_btn || 'Farmer Sign In'}</span>
                </button>
              </div>
            </div>

            {/* RIGHT PANEL: NEW FARMER REGISTRATION */}
            <div className="auth-form-panel signup-form-panel">
              <div className="auth-panel-header">
                <div className="auth-title-row">
                  <div className="panel-emblem">
                    <ShieldCheck size={18} />
                  </div>
                  <h2 className="auth-panel-title">{t.auth_tab_signup || 'New Farmer Sign Up'}</h2>
                </div>
                <p className="auth-panel-tagline">
                  {t.signup_subtitle || 'Create your farmer account to securely save crop diagnoses and access personalized agricultural tools.'}
                </p>
              </div>

              <form className="auth-form-inner" onSubmit={handleSignUpSubmit}>
                {/* 1. Full Name (Required, Indian Scripts Accepted) */}
                <div className="form-group">
                  <label className="form-label">
                    <User size={14} />
                    <span>
                      {t.full_name_label || 'Full Name'} <span className="auth-req-star">*</span>
                    </span>
                  </label>
                  <input
                    type="text"
                    className="auth-input"
                    placeholder={t.full_name_placeholder || 'e.g. Ramesh Kumar'}
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    autoComplete="name"
                    enterKeyHint="next"
                    required
                  />
                </div>

                {/* 2. Mobile Number (Required, 10-Digit Indian Mobile) */}
                <div className="form-group">
                  <label className="form-label">
                    <Phone size={14} />
                    <span>
                      {t.mobile_number_label || 'Mobile Number'} <span className="auth-req-star">*</span>
                    </span>
                  </label>
                  <input
                    type="tel"
                    inputMode="numeric"
                    maxLength={15}
                    className="auth-input"
                    placeholder={t.mobile_number_placeholder || 'e.g. 9876543210'}
                    value={mobileNumber}
                    onChange={(e) => setMobileNumber(e.target.value)}
                    autoComplete="tel"
                    enterKeyHint="next"
                    required
                  />
                </div>

                {/* 3. Email Address (Optional) */}
                <div className="form-group">
                  <label className="form-label">
                    <Mail size={14} />
                    <span>
                      {t.email_address_label || 'Email Address'} <span className="auth-optional-tag">{t.optional_field || '(Optional)'}</span>
                    </span>
                  </label>
                  <input
                    type="email"
                    inputMode="email"
                    className="auth-input"
                    placeholder={t.email_address_placeholder || 'e.g. ramesh@example.com'}
                    value={emailAddress}
                    onChange={(e) => setEmailAddress(e.target.value)}
                    autoComplete="email"
                    enterKeyHint="next"
                  />
                </div>

                {/* 4. Password (Required, Min 6 chars) */}
                <div className="form-group">
                  <label className="form-label">
                    <Lock size={14} />
                    <span>
                      {t.create_password_label || 'Create Password'} <span className="auth-req-star">*</span>
                    </span>
                  </label>
                  <div className="auth-input-wrapper">
                    <input
                      type={showSignupPassword ? 'text' : 'password'}
                      className="auth-input has-toggle"
                      placeholder={t.create_password_placeholder || 'Create a password (min 6 characters)'}
                      value={signupPassword}
                      onChange={(e) => setSignupPassword(e.target.value)}
                      autoComplete="new-password"
                      enterKeyHint="next"
                      required
                    />
                    <button
                      type="button"
                      className="auth-input-toggle-btn"
                      onClick={() => setShowSignupPassword((prev) => !prev)}
                      title={showSignupPassword ? (t.hide_password || 'Hide Password') : (t.show_password || 'Show Password')}
                      aria-label={showSignupPassword ? 'Hide password' : 'Show password'}
                    >
                      {showSignupPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                    </button>
                  </div>
                </div>

                {/* 5. Confirm Password (Required in Frontend, Must Match) */}
                <div className="form-group">
                  <label className="form-label">
                    <ShieldCheck size={14} />
                    <span>
                      {t.confirm_password_label || 'Confirm Password'} <span className="auth-req-star">*</span>
                    </span>
                  </label>
                  <div className="auth-input-wrapper">
                    <input
                      type={showConfirmPassword ? 'text' : 'password'}
                      className="auth-input has-toggle"
                      placeholder={t.confirm_password_placeholder || 'Re-enter your password'}
                      value={signupConfirmPassword}
                      onChange={(e) => setSignupConfirmPassword(e.target.value)}
                      autoComplete="new-password"
                      enterKeyHint="done"
                      required
                    />
                    <button
                      type="button"
                      className="auth-input-toggle-btn"
                      onClick={() => setShowConfirmPassword((prev) => !prev)}
                      title={showConfirmPassword ? (t.hide_password || 'Hide Password') : (t.show_password || 'Show Password')}
                      aria-label={showConfirmPassword ? 'Hide password' : 'Show password'}
                    >
                      {showConfirmPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                    </button>
                  </div>
                </div>

                {/* 6. Terms of Service & Privacy Policy Acknowledgement */}
                <div className="terms-container">
                  <label className="terms-checkbox-label">
                    <input
                      type="checkbox"
                      className="terms-checkbox"
                      checked={agreeTerms}
                      onChange={(e) => setAgreeTerms(e.target.checked)}
                      required
                    />
                    <span className="terms-text">
                      {t.terms_agree_prefix || 'I agree to the'}{' '}
                      <button
                        type="button"
                        className="terms-link-btn"
                        onClick={() => setActivePolicyModal('terms')}
                      >
                        {t.terms_of_service || 'Terms of Service'}
                      </button>{' '}
                      {t.and_label || '&'}{' '}
                      <button
                        type="button"
                        className="terms-link-btn"
                        onClick={() => setActivePolicyModal('privacy')}
                      >
                        {t.privacy_policy || 'Privacy Policy'}
                      </button>
                    </span>
                  </label>
                </div>

                {/* Submit Button */}
                <button
                  type="submit"
                  className="btn-primary auth-submit-btn"
                  disabled={isSubmitting}
                >
                  <span>
                    {isSubmitting
                      ? (t.creating_account_label || 'Creating Account...')
                      : (t.signup_and_scan_btn || 'Create Account & Start Free Scan')}
                  </span>
                  <ArrowRight size={16} />
                </button>

                {/* Bottom Switch Link */}
                <div className="auth-bottom-switch">
                  <span>{t.already_have_account || 'Already have an account?'} </span>
                  <button
                    type="button"
                    className="auth-switch-link"
                    onClick={() => { setActiveTab('login'); setErrorMessage(''); setSuccessMessage(''); }}
                  >
                    {t.signin_here || 'Login here'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        ) : (
          /* ================================================================= */
          /* 2. LOGIN VIEW: Left = Login Form | Right = New Farmer Info Panel  */
          /* ================================================================= */
          <div className="auth-card-container login-view">
            {/* LEFT PANEL: FARMER LOGIN FORM */}
            <div className="auth-form-panel login-form-panel">
              <div className="auth-panel-header">
                <div className="auth-title-row">
                  <div className="panel-emblem">
                    <ScanLine size={18} />
                  </div>
                  <h2 className="auth-panel-title">{t.auth_tab_login || 'Farmer Login'}</h2>
                </div>
                <p className="auth-panel-tagline">
                  {t.login_subtitle || 'Sign in with your Farmer Name, Mobile Number, or Email to access saved field scans.'}
                </p>
              </div>

              <form className="auth-form-inner" onSubmit={handleLoginSubmit}>
                <div className="form-group">
                  <label className="form-label">
                    <User size={14} />
                    <span>
                      {t.login_identifier_label || 'Farmer Name, Mobile, or Email'} <span className="auth-req-star">*</span>
                    </span>
                  </label>
                  <input
                    type="text"
                    className="auth-input"
                    placeholder={t.login_identifier_placeholder || 'e.g. Ramesh Kumar, 9876543210, or email'}
                    value={loginIdentifier}
                    onChange={(e) => setLoginIdentifier(e.target.value)}
                    autoComplete="username"
                    enterKeyHint="next"
                    required
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">
                    <Lock size={14} />
                    <span>
                      {t.password_label || 'Password'} <span className="auth-req-star">*</span>
                    </span>
                  </label>
                  <div className="auth-input-wrapper">
                    <input
                      type={showLoginPin ? 'text' : 'password'}
                      className="auth-input has-toggle"
                      placeholder={t.password_placeholder || 'Enter your password'}
                      value={loginPin}
                      onChange={(e) => setLoginPin(e.target.value)}
                      autoComplete="current-password"
                      enterKeyHint="done"
                      required
                    />
                    <button
                      type="button"
                      className="auth-input-toggle-btn"
                      onClick={() => setShowLoginPin((prev) => !prev)}
                      title={showLoginPin ? (t.hide_password || 'Hide Password') : (t.show_password || 'Show Password')}
                      aria-label={showLoginPin ? 'Hide password' : 'Show password'}
                    >
                      {showLoginPin ? <EyeOff size={16} /> : <Eye size={16} />}
                    </button>
                  </div>
                </div>

                <button
                  type="submit"
                  className="btn-primary auth-submit-btn"
                  disabled={isSubmitting}
                >
                  <span>
                    {isSubmitting
                      ? (t.signing_in_label || 'Signing in...')
                      : (t.login_btn_short || 'Login')}
                  </span>
                  <ArrowRight size={16} />
                </button>

                <div className="auth-bottom-switch">
                  <span>{t.dont_have_account || "Don't have an account?"} </span>
                  <button
                    type="button"
                    className="auth-switch-link"
                    onClick={() => { setActiveTab('signup'); setErrorMessage(''); setSuccessMessage(''); }}
                  >
                    {t.create_one_now || 'Create one now'}
                  </button>
                </div>
              </form>
            </div>

            {/* RIGHT PANEL: NEW TO AGRISCAN? */}
            <div className="auth-info-panel new-farmer-panel">
              <div className="auth-info-content">
                <div className="auth-info-badge">
                  <ShieldCheck size={14} />
                  <span>{t.join_agriscan || 'JOIN AGRISCAN'}</span>
                </div>
                <h2 className="auth-info-title">{t.new_to_agriscan || 'New to AgriScan?'}</h2>
                <p className="auth-info-desc">
                  {t.join_agriscan_desc ||
                    'Join thousands of smallholder farmers protecting their harvest with instant AI diagnostics, local weather, and nearby agro-dealer locator.'}
                </p>
                <button
                  type="button"
                  className="auth-ghost-btn"
                  onClick={() => { setActiveTab('signup'); setErrorMessage(''); setSuccessMessage(''); }}
                >
                  <span>{t.auth_tab_signup || 'New Farmer Sign Up'}</span>
                  <ArrowRight size={16} />
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Footer */}
        <footer className="auth-footer">
          <span>{t.auth_footer || 'AgriScan • AI-Powered Agriculture • 13 Languages'}</span>
        </footer>
      </div>

      {/* ===================================================================== */}
      {/* AUTHENTIC POLICY MODAL: TERMS OF SERVICE & FARMER PRIVACY POLICY     */}
      {/* ===================================================================== */}
      {activePolicyModal && (
        <div className="policy-modal-overlay" onClick={() => setActivePolicyModal(null)}>
          <div
            className="policy-modal-card card"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
          >
            <div className="policy-modal-header">
              <div className="policy-header-title-wrap">
                <FileText size={20} className="text-leaf" />
                <h3>
                  {activePolicyModal === 'terms'
                    ? (t.terms_modal_title || 'AgriScan Terms of Service')
                    : (t.privacy_modal_title || 'AgriScan Farmer Privacy Policy')}
                </h3>
              </div>
              <button
                type="button"
                className="policy-close-btn"
                onClick={() => setActivePolicyModal(null)}
                title={t.close_modal || 'Close'}
              >
                <X size={18} />
              </button>
            </div>

            <div className="policy-modal-body">
              {activePolicyModal === 'terms' ? (
                <div className="policy-text-block">
                  <div className="policy-section">
                    <h4>1. Agricultural Diagnostic Scope & Purpose</h4>
                    <p>
                      AgriScan is an edge-first AI-powered agrarian decision-support platform supporting 13 languages.
                      It provides image-based leaf disease screening, soil surface characterization, regional weather updates,
                      and agro-input dealer indexing (Raitha Samparka Kendras, Krishi Vigyan Kendras, and certified dealers).
                    </p>
                  </div>
                  <div className="policy-section">
                    <h4>2. Provisional Guidance Disclaimer</h4>
                    <p>
                      All artificial intelligence diagnostics, severity ratings, and treatment suggestions are advisory
                      screening aids. They do not constitute statutory phytosanitary certification or formal laboratory
                      soil testing. Farmers are strongly encouraged to confirm persistent field outbreaks with licensed
                      extension agronomists.
                    </p>
                  </div>
                  <div className="policy-section">
                    <h4>3. Agrochemical & Tank-Mix Safety</h4>
                    <p>
                      Recommended dosages and tank-mix compatibility checks must always be cross-referenced with Central
                      Insecticides Board & Registration Committee (CIBRC) approved manufacturer labels. Never apply chemicals
                      during high wind or immediately prior to harvest without observing mandated pre-harvest intervals (PHI).
                    </p>
                  </div>
                  <div className="policy-section">
                    <h4>4. Account Security & Fair Usage</h4>
                    <p>
                      Farmers are responsible for maintaining the confidentiality of their login credentials. Automated scraping
                      or reverse-engineering of AgriScan services is strictly prohibited.
                    </p>
                  </div>
                </div>
              ) : (
                <div className="policy-text-block">
                  <div className="policy-section">
                    <h4>1. Zero Commercial Brokerage / No Data Selling</h4>
                    <p>
                      AgriScan never sells, rents, or distributes farmer names, mobile numbers, or diagnostic scan records to
                      chemical advertisers, commercial input distributors, or third-party data brokers.
                    </p>
                  </div>
                  <div className="policy-section">
                    <h4>2. Purpose of Account Information</h4>
                    <p>
                      The mobile number collected during registration is used exclusively for account authentication, password
                      recovery, and isolating private field scan history so that only you have access to your crops and diagnostic slips.
                      Email address is entirely optional and used solely for account notifications if provided.
                    </p>
                  </div>
                  <div className="policy-section">
                    <h4>3. Edge AI Processing & Photo Privacy</h4>
                    <p>
                      Plant foliage and soil photographs captured through your device are processed by local Ollama AI vision models.
                      Field images are not harvested or commercialized.
                    </p>
                  </div>
                  <div className="policy-section">
                    <h4>4. Farmer Data Ownership & Erasure Rights</h4>
                    <p>
                      You retain full ownership of all diagnostic records. You may view, download as A4 PDF assessment slips,
                      or permanently delete individual scans or your entire account history at any time through the History interface.
                    </p>
                  </div>
                  <div className="policy-section">
                    <h4>5. Geolocation Transparency</h4>
                    <p>
                      GPS coordinates are utilized on-demand solely to calculate real-time distances to nearest Raitha Samparka Kendras
                      and fetch hyper-local Open-Meteo weather data. Device location is never tracked in the background.
                    </p>
                  </div>
                </div>
              )}
            </div>

            <div className="policy-modal-footer">
              <button
                type="button"
                className="btn-primary policy-ack-btn"
                onClick={() => {
                  setAgreeTerms(true);
                  setActivePolicyModal(null);
                }}
              >
                <Check size={16} />
                <span>{t.i_understand_agree || 'I Understand & Agree'}</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
