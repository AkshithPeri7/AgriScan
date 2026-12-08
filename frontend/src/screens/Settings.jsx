import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { speakTextUniversal, stopAllSpeech } from '../utils/speech';
import {
  Settings as SettingsIcon,
  Palette,
  Globe,
  Volume2,
  Check,
  ArrowLeft,
  Sparkles,
  Info,
  CheckCircle2,
  Sliders,
  Smartphone,
  User,
  LogOut
} from 'lucide-react';
import './Settings.css';

const SAMPLE_GREETINGS = {
  te: 'నమస్కారం! అగ్రిస్కాన్ కు స్వాగతం. మీ పంట రక్షణలో మేము తోడుంటాము.',
  kn: 'ನಮಸ್ಕಾರ! ಅಗ್ರಿಸ್ಕ್ಯಾನ್‌ಗೆ ಸ್ವಾಗತ. ನಿಮ್ಮ ಬೆಳೆ ರಕ್ಷಣೆಗೆ ನಾವು ಸದಾ ಸಿದ್ಧ.',
  hi: 'नमस्ते! एग्रीस्कैन में आपका स्वागत है। फसल रोग निदान और उपचार में हम आपके साथ हैं।',
  ta: 'வணக்கம்! அக்ரிஸ்கேன் உங்களை அன்புடன் வரவேற்கிறது.',
  ml: 'നമസ്കാരം! അഗ്രിസ്കാനിലേക്ക് സ്വാഗതം. വിള സംരക്ഷണത്തിന് ഞങ്ങൾ ഒപ്പമുണ്ട്.',
  mr: 'नमस्कार! ॲग्रीಸ್ಕॅन मध्ये आपले स्वागत आहे.',
  gu: 'નમસ્તે! એગ્રીસ્કેનમાં આપનું સ્વાગત છે.',
  pa: 'ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ! ਐਗਰੀਸਕੈਨ ਵਿੱਚ ਤੁਹਾਡਾ ਸਵਾਗਤ ਹੈ।',
  bn: 'নমস্কার! এগ্রিস্ক্যানে আপনাকে স্বাগতম।',
  or: 'ନମସ୍କାର! ଏଗ୍ରିସ୍କାନକୁ ଆପଣଙ୍କୁ ସ୍ୱାଗତ।',
  as: 'নমস্কাৰ! এগ্ৰিস্কেনলৈ আপোনাক স্বাগতম।',
  ur: 'السلام علیکم! ایگری اسکین میں خوش آمدید۔',
  en: 'Welcome to AgriScan. Your AI crop doctor and treatment locator.'
};

export default function Settings() {
  const {
    selectedLang,
    chooseLanguage,
    supportedLanguages,
    themeMode,
    selectThemeMode,
    appThemes,
    t,
    farmerUser,
    displayFarmerName,
    logoutFarmer,
    openAuthModal
  } = useApp();

  const navigate = useNavigate();
  const [playingAudioLang, setPlayingAudioLang] = useState(null);

  const handlePlayLanguageAudio = (e, langCode) => {
    e.stopPropagation();
    stopAllSpeech();

    if (playingAudioLang === langCode) {
      setPlayingAudioLang(null);
      return;
    }

    const greeting = SAMPLE_GREETINGS[langCode] || 'Welcome to AgriScan';
    setPlayingAudioLang(langCode);

    speakTextUniversal(greeting, langCode, {
      onStart: () => setPlayingAudioLang(langCode),
      onEnd: () => setPlayingAudioLang(null),
      onError: () => setPlayingAudioLang(null)
    });
  };

  return (
    <div className="settings-screen container">
      {/* Top Header */}
      <div className="settings-top-bar">
        <button className="settings-back-btn" onClick={() => navigate(-1)} title={t.back_btn || "Back"}>
          <ArrowLeft size={18} />
          <span>{t.back_btn || 'Back'}</span>
        </button>
        <div className="settings-title-group">
          <div className="settings-badge">
            <Sliders size={14} />
            <span>{t.preferences_badge || 'Preferences & Customization'}</span>
          </div>
          <h1 className="settings-heading">{t.settings_title || 'Application Settings'}</h1>
          <p className="settings-subheading">
            {t.settings_subtitle || 'Personalize your visual theme, native Indian language dialect, and audio accessibility readouts.'}
          </p>
        </div>
      </div>

      <div className="settings-content-stack">
        {/* ──────────────────────────────────────────────────────────── */}
        {/* SECTION 0: FARMER ACCOUNT & SECURITY                         */}
        {/* ──────────────────────────────────────────────────────────── */}
        <section className="settings-card card">
          <div className="settings-section-header">
            <div className="settings-icon-box" style={{ background: 'var(--leaf-green-glow)', color: 'var(--leaf-green-dark)' }}>
              <User size={20} />
            </div>
            <div>
              <h2 className="settings-section-title">{t.farmer_account_sync || 'Farmer Account & Data Sync'}</h2>
              <p className="settings-section-desc">
                {t.farmer_account_sync_desc || 'Manage your credentials, farm soil specifications, and encrypted diagnosis history.'}
              </p>
            </div>
          </div>

          {!farmerUser || farmerUser.isGuest ? (
            <div className="settings-account-guest-box">
              <div className="account-guest-details">
                <span className="guest-badge-pill">{t.guest_mode_badge || t.guest_badge || 'Guest Mode'}</span>
                <p className="account-guest-desc">
                  {t.account_guest_desc || 'You are currently using AgriScan as an anonymous guest. Log in or create a farmer account to sync your field history and soil profile to the cloud.'}
                </p>
              </div>
              <button
                type="button"
                className="btn-primary account-auth-btn"
                onClick={() => openAuthModal('login')}
              >
                <User size={15} />
                <span>{t.login_or_signup || 'Log In / Sign Up'}</span>
              </button>
            </div>
          ) : (
            <div className="settings-account-logged-box">
              <div className="account-logged-meta">
                <span className="account-logged-avatar">👨‍🌾</span>
                <div>
                  <h4 className="account-logged-name">{displayFarmerName || farmerUser.name}</h4>
                  <span className="account-logged-phone">{farmerUser.phone ? `+91 ${farmerUser.phone}` : (t.registered_farmer || 'Registered Farmer')}</span>
                </div>
              </div>
              <div className="account-logged-actions">
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => navigate('/profile')}
                >
                  <User size={14} />
                  <span>{t.profile_farm_details || 'Profile & Farm Details'}</span>
                </button>
                <button
                  type="button"
                  className="btn-logout-settings"
                  onClick={() => {
                    if (window.confirm(t.logout_confirm || 'Are you sure you want to log out?')) {
                      navigate('/', { replace: true });
                      logoutFarmer();
                    }
                  }}
                >
                  <LogOut size={14} />
                  <span>{t.logout_btn || 'Logout'}</span>
                </button>
              </div>
            </div>
          )}
        </section>

        {/* ──────────────────────────────────────────────────────────── */}
        {/* SECTION 1: THEME APPEARANCE                                  */}
        {/* ──────────────────────────────────────────────────────────── */}
        <section className="settings-card card">
          <div className="settings-section-header">
            <div className="settings-icon-box theme-box">
              <Palette size={20} />
            </div>
            <div>
              <h2 className="settings-section-title">{t.theme_section_title || 'Color Theme & Appearance'}</h2>
              <p className="settings-section-desc">
                {t.theme_section_desc || 'Select your preferred color palette optimized for high-glare sunlight or indoor night use.'}
              </p>
            </div>
          </div>

          <div className="theme-grid-options">
            {appThemes.map((th) => {
              const isSelected = themeMode === th.id;
              const localizedThemeName = t[`theme_${th.id}_name`] || th.name;
              const localizedThemeDesc = t[`theme_${th.id}_desc`] || th.desc;
              return (
                <div
                  key={th.id}
                  className={`theme-selection-card ${isSelected ? 'active' : ''}`}
                  onClick={() => selectThemeMode(th.id)}
                  role="button"
                  tabIndex={0}
                >
                  <div className="theme-card-left">
                    <span className="theme-card-icon">{th.icon}</span>
                    <div>
                      <strong className="theme-card-name">{localizedThemeName}</strong>
                      <p className="theme-card-desc">{localizedThemeDesc}</p>
                    </div>
                  </div>
                  {isSelected && (
                    <div className="theme-selected-check">
                      <Check size={14} />
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </section>

        {/* ──────────────────────────────────────────────────────────── */}
        {/* SECTION 2: LANGUAGE & DIALECT                                */}
        {/* ──────────────────────────────────────────────────────────── */}
        <section className="settings-card card">
          <div className="settings-section-header">
            <div className="settings-icon-box lang-box">
              <Globe size={20} />
            </div>
            <div>
              <h2 className="settings-section-title">{t.language_section_title || 'Language & Regional Dialect (13 Indian Languages)'}</h2>
              <p className="settings-section-desc">
                {t.language_section_desc || 'Choose your native language for AI diagnostic prescriptions, UI labels, and voice advisory readouts.'}
              </p>
            </div>
          </div>

          <div className="language-grid-options">
            {supportedLanguages.map((lang) => {
              const isSelected = selectedLang === lang.code;
              const isPlaying = playingAudioLang === lang.code;

              return (
                <div
                  key={lang.code}
                  className={`lang-selection-card ${isSelected ? 'active' : ''}`}
                  onClick={() => chooseLanguage(lang.code)}
                  role="button"
                  tabIndex={0}
                >
                  <div className="lang-card-text">
                    <span className="lang-native-text">{lang.nativeName}</span>
                    <span className="lang-eng-text">{lang.name}</span>
                  </div>

                  <div className="lang-card-actions">
                    <button
                      type="button"
                      className={`lang-listen-btn ${isPlaying ? 'playing' : ''}`}
                      onClick={(e) => handlePlayLanguageAudio(e, lang.code)}
                      title={`Listen to sample in ${lang.name}`}
                      aria-label={`Listen in ${lang.name}`}
                    >
                      <Volume2 size={14} />
                    </button>

                    {isSelected && (
                      <div className="lang-check-pill">
                        <Check size={12} />
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* ──────────────────────────────────────────────────────────── */}
        {/* SECTION 3: SYSTEM & APP INFO                                 */}
        {/* ──────────────────────────────────────────────────────────── */}
        <section className="settings-card card info-card">
          <div className="settings-section-header">
            <div className="settings-icon-box info-box">
              <Smartphone size={20} />
            </div>
            <div>
              <h2 className="settings-section-title">{t.about_agriscan || 'About AgriScan'}</h2>
              <p className="settings-section-desc">
                {t.about_agriscan_desc || 'AI-powered crop pathology detection, soil screening, and agrarian advisory across 13 languages.'}
              </p>
            </div>
          </div>

          <div className="app-info-grid">
            <div className="app-info-item">
              <span className="app-info-label">{t.version_label || 'Version'}</span>
              <span className="app-info-value">{t.version_value || '1.0.0 (Production Build)'}</span>
            </div>
            <div className="app-info-item">
              <span className="app-info-label">{t.ai_engine_label || 'AI Engine'}</span>
              <span className="app-info-value">{t.ai_engine_value || 'PyTorch CNN Pathology Model'}</span>
            </div>
            <div className="app-info-item">
              <span className="app-info-label">{t.spatial_db_label || 'Spatial Database'}</span>
              <span className="app-info-value">{t.spatial_db_value || 'SQLite Spatial / PostGIS RSK Locator'}</span>
            </div>
            <div className="app-info-item">
              <span className="app-info-label">{t.voice_engine_label || 'Voice Engine'}</span>
              <span className="app-info-value">{t.voice_engine_value || '13-Language Responsive Native TTS'}</span>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
