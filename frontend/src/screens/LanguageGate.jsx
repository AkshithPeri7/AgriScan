import React, { useState, useEffect } from 'react';
import { useApp } from '../context/AppContext';
import { loginFarmer } from '../api/client';
import { speakTextUniversal, stopAllSpeech } from '../utils/speech';
import { detectRegionalLanguage } from '../utils/locationLanguage';
import { Check, Sparkles, Volume2, User, Phone, MapPin, ArrowRight, ShieldCheck, Compass } from 'lucide-react';
import './LanguageGate.css';

const SAMPLE_GREETINGS = {
  te: 'నమస్కారం! అగ్రిస్కాన్ కు స్వాగతం. మీ పంట రక్షణలో మేము తోడుంటాము.',
  kn: 'ನಮಸ್ಕಾರ! ಅಗ್ರಿಸ್ಕ್ಯಾನ್‌ಗೆ ಸ್ವಾಗತ. ನಿಮ್ಮ ಬೆಳೆ ರಕ್ಷಣೆಗೆ ನಾವು ಸದಾ ಸಿದ್ಧ.',
  hi: 'नमस्ते! एग्रीस्कैन में आपका स्वागत है। फसल रोग निदान और उपचार में हम आपके साथ हैं।',
  ta: 'வணக்கம்! அக்ரிஸ்கேன் உங்களை அன்புடன் வரவேற்கிறது.',
  ml: 'നമസ്കാരം! അഗ്രിസ്കാനിലേക്ക് സ്വാഗതം. വിള സംരക്ഷണത്തിന് ഞങ്ങൾ ഒപ്പമുണ്ട്.',
  mr: 'नमस्कार! ॲग्रीस्कॅन मध्ये आपले स्वागत आहे.',
  gu: 'નમસ્તે! એગ્રીસ્કેનમાં આપનું સ્વાગત છે.',
  pa: 'ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ! ਐਗਰੀਸਕੈਨ ਵਿੱਚ ਤੁਹਾਡਾ ਸਵਾਗਤ ਹੈ।',
  bn: 'নমস্কার! এগ্রিস্ক্যানে আপনাকে স্বাগতম।',
  or: 'ନମସ୍କାର! ଏଗ୍ରିସ୍କାନକୁ ଆପଣଙ୍କୁ ସ୍ୱାଗତ।',
  as: 'নমস্কাৰ! এগ্ৰিস্কেনলৈ আপোনাক স্বাগতম।',
  ur: 'السلام علیکم! ایگری اسکین میں خوش آمدید۔',
  en: 'Welcome to AgriScan. Your AI crop doctor and treatment locator.'
};

export default function LanguageGate({ onComplete }) {
  const {
    selectedLang,
    chooseLanguage,
    setLanguagePreview,
    supportedLanguages,
    t,
    farmerUser,
    loginFarmerProfile,
    setUserLocation
  } = useApp();

  const [activeLang, setActiveLang] = useState(selectedLang || 'kn');
  const [playingAudioLang, setPlayingAudioLang] = useState(null);
  const [farmerName, setFarmerName] = useState(farmerUser?.name || '');
  const [farmerPhone, setFarmerPhone] = useState(farmerUser?.phone || '');
  const [farmerLocation, setFarmerLocation] = useState('Karnataka');
  const [detectedRegion, setDetectedRegion] = useState(null);
  const [isLocating, setIsLocating] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Auto-detect farmer location and identify local regional language
  useEffect(() => {
    let isMounted = true;
    detectRegionalLanguage().then((info) => {
      if (isMounted) {
        setDetectedRegion(info);
        setIsLocating(false);
        if (info?.code) {
          setActiveLang(info.code);
          setLanguagePreview(info.code);
        }
        if (info?.coords) {
          setUserLocation(info.coords);
        }
        if (info?.state) {
          setFarmerLocation(info.city ? `${info.city}, ${info.state}` : info.state);
        }
      }
    });

    return () => {
      isMounted = false;
    };
  }, []);

  const handleSelectLanguage = (langCode) => {
    setActiveLang(langCode);
    setLanguagePreview(langCode);
  };

  const handleGuestContinue = () => {
    stopAllSpeech();
    chooseLanguage(activeLang);
    if (onComplete) {
      onComplete();
    }
  };

  const handlePlayLanguageAudio = (e, langCode) => {
    e.stopPropagation();
    if (playingAudioLang === langCode) {
      stopAllSpeech();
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

  const handleEnterApp = async (e) => {
    e?.preventDefault();
    setIsSubmitting(true);
    stopAllSpeech();

    const nameToSave = farmerName.trim() || 'Farmer';
    const phoneToSave = farmerPhone.trim() || null;

    try {
      // Sync with backend API
      const backendUser = await loginFarmer(nameToSave, phoneToSave, activeLang).catch(() => null);

      // Save to React Context & sessionStorage
      loginFarmerProfile({
        id: backendUser?.id || Date.now(),
        name: nameToSave,
        phone: phoneToSave,
        location: farmerLocation,
        preferred_lang: activeLang,
        isLoggedIn: true
      });

      if (onComplete) {
        onComplete();
      }
    } catch (err) {
      console.warn('Error during login, using local profile:', err);
      loginFarmerProfile({
        name: nameToSave,
        phone: phoneToSave,
        preferred_lang: activeLang,
        isLoggedIn: true
      });
      if (onComplete) {
        onComplete();
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="language-gate-page">
      <div className="language-gate-container">
        {/* Header */}
        <div className="language-gate-header">
          <div className="hero-emblem">🌿</div>
          <h1 className="gate-title">AgriScan</h1>
          <p className="gate-tagline">AI Crop Disease Detection & Local Treatment Locator</p>
          <div className="gate-instructions">
            <Sparkles size={16} className="sparkle-icon" />
            <span>Select Your Language & Farmer Login</span>
          </div>
        </div>

        {/* Location-based Language Detection Banner */}
        {detectedRegion && (
          <div className="location-detected-banner">
            <div className="banner-left">
              <span className="banner-pin-pulse">📍</span>
              <div className="banner-info">
                <span className="banner-location-title">
                  {detectedRegion.isDetected ? 'Detected Location' : 'Regional Recommendation'}:{' '}
                  <strong>{detectedRegion.city ? `${detectedRegion.city}, ` : ''}{detectedRegion.state}</strong>
                </span>
                <span className="banner-lang-hint">
                  Local Language: <strong>{detectedRegion.nativeName} ({detectedRegion.name})</strong>
                </span>
              </div>
            </div>
            <button
              type="button"
              className={`btn-apply-detected ${activeLang === detectedRegion.code ? 'active' : ''}`}
              onClick={() => handleSelectLanguage(detectedRegion.code)}
            >
              {activeLang === detectedRegion.code ? '✓ Selected' : `Select ${detectedRegion.nativeName}`}
            </button>
          </div>
        )}

        {/* 13 Language Grid */}
        <div className="languages-grid">
          {supportedLanguages.map((lang) => {
            const isSelected = activeLang === lang.code;
            const isDetected = detectedRegion?.code === lang.code;
            const isAudioPlaying = playingAudioLang === lang.code;

            return (
              <div
                key={lang.code}
                className={`language-card ${isSelected ? 'selected' : ''} ${isDetected ? 'detected-local-language' : ''}`}
                onClick={() => handleSelectLanguage(lang.code)}
                role="button"
                tabIndex={0}
              >
                <div className="lang-text-group">
                  <div className="lang-name-row">
                    <span className="native-name">{lang.nativeName}</span>
                    {isDetected && (
                      <span className="local-language-badge" title="Local regional language for your location">
                        📍 Local
                      </span>
                    )}
                  </div>
                  <span className="english-name">{lang.name}</span>
                </div>

                <div className="lang-card-actions">
                  {/* Listen to Language Sample Audio */}
                  <button
                    type="button"
                    className={`lang-audio-sample-btn ${isAudioPlaying ? 'playing' : ''}`}
                    onClick={(e) => handlePlayLanguageAudio(e, lang.code)}
                    title={`Listen in ${lang.name}`}
                    aria-label={`Listen to ${lang.name} pronunciation`}
                  >
                    <Volume2 size={15} />
                  </button>

                  {isSelected && (
                    <div className="selected-check">
                      <Check size={14} />
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {/* Farmer Profile / Quick Login Card */}
        <form className="farmer-login-card" onSubmit={handleEnterApp}>
          <div className="login-card-header">
            <User size={18} className="text-leaf" />
            <h4 className="login-card-title">{t.farmer_profile_title || 'Farmer Details'}</h4>
          </div>

          <div className="farmer-inputs-row">
            <div className="input-group">
              <label className="input-label">
                <User size={14} /> {t.farmer_name_label || 'Farmer Name'}
              </label>
              <input
                type="text"
                className="farmer-text-input"
                placeholder={t.farmer_name_placeholder || 'e.g. Ramesh Kumar'}
                value={farmerName}
                onChange={(e) => setFarmerName(e.target.value)}
              />
            </div>

            <div className="input-group">
              <label className="input-label">
                <Phone size={14} /> {t.farmer_phone_label || 'Mobile (Optional)'}
              </label>
              <input
                type="tel"
                maxLength={10}
                className="farmer-text-input"
                placeholder="e.g. 9876543210"
                value={farmerPhone}
                onChange={(e) => setFarmerPhone(e.target.value)}
              />
            </div>
          </div>

          <div className="login-benefits-badge">
            <ShieldCheck size={14} className="text-leaf" />
            <span>{t.login_benefits_tip || 'Your session stays active while using the app; closing the app logs out securely and returns to Language Gate.'}</span>
          </div>

          <div className="login-actions-group">
            <button
              type="submit"
              className="btn-primary continue-btn"
              disabled={isSubmitting}
            >
              <span>{isSubmitting ? (t.entering_label || 'Entering AgriScan...') : (t.login_and_enter_btn || t.continue_btn || 'Login & Enter AgriScan')}</span>
              <ArrowRight size={18} />
            </button>

            <button
              type="button"
              className="guest-continue-btn"
              onClick={handleGuestContinue}
            >
              <span>{t.guest_continue_btn || 'Continue as Guest'}</span>
            </button>
          </div>
        </form>

        <p className="gate-footnote">
          VTU 5th-Semester CSE Mini Project • Supports 13 Indian Languages with Native Voice Audio
        </p>
      </div>
    </div>
  );
}
