import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { speakTextUniversal, stopAllSpeech } from '../utils/speech';
import { detectRegionalLanguage } from '../utils/locationLanguage';
import { getLocalizedDistrict, getLocalizedState } from '../utils/localizedData';
import { Check, Sparkles, Volume2, ArrowRight, ArrowLeft, Globe } from 'lucide-react';
import './LanguageGate.css';

const SAMPLE_GREETINGS = {
  te: 'నమస్కారం! అగ్రిస్కాన్ కు స్వాಗతం. మీ పంట రక్షణలో మేము తోడుంటాము.',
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

const CONTINUE_LABELS = {
  kn: 'ಕನ್ನಡದಲ್ಲಿ ಮುಂದುವರಿಯಿರಿ',
  hi: 'हिन्दी में आगे बढ़ें',
  te: 'తెలుగులో కొనసాగించండి',
  ta: 'தமிழில் தொடரவும்',
  ml: 'മലയാളത്തിൽ തുടരുക',
  mr: 'मराठीत पुढे सुरू ठेवा',
  gu: 'ગુજરાતીમાં આગળ વધો',
  pa: 'ਪੰਜਾਬੀ ਵਿੱਚ ਅੱਗੇ ਵਧੋ',
  bn: 'বাংলায় এগিয়ে যান',
  or: 'ଓଡ଼ିଆରେ ଆଗକୁ ବଢ଼ନ୍ତୁ',
  as: 'অসমীয়াত আগবাঢ়ক',
  ur: 'اردو میں آگے بڑھیں',
  en: 'Continue to AgriScan'
};

export default function LanguageGate({ onComplete, onBack }) {
  const navigate = useNavigate();
  const {
    t = {},
    selectedLang,
    chooseLanguage,
    setLanguagePreview,
    supportedLanguages,
    setUserLocation,
    languageReturnUrl,
    clearLanguageReturnUrl
  } = useApp();

  const [activeLang, setActiveLang] = useState(selectedLang || 'en');
  const [playingAudioLang, setPlayingAudioLang] = useState(null);
  const [detectedRegion, setDetectedRegion] = useState(null);

  // Auto-detect farmer location and identify local regional language (suggested only, never auto-selected)
  useEffect(() => {
    let isMounted = true;
    detectRegionalLanguage().then((info) => {
      if (isMounted) {
        setDetectedRegion(info);
        if (info?.coords) {
          setUserLocation(info.coords);
        }
      }
    });

    return () => {
      isMounted = false;
    };
  }, []);

  const handleConfirmLanguage = (langToUse) => {
    stopAllSpeech();
    const finalLang = langToUse || activeLang;
    chooseLanguage(finalLang);
    window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
    if (document.documentElement) document.documentElement.scrollTop = 0;
    if (document.body) document.body.scrollTop = 0;
    if (onComplete) {
      onComplete(finalLang);
    } else if (languageReturnUrl) {
      const target = languageReturnUrl;
      clearLanguageReturnUrl();
      navigate(target, { replace: true });
    } else {
      // Ensure post-logout or fresh language confirmation lands cleanly on public Landing Page without auto-guest login
      navigate('/', { replace: true });
    }
  };

  const handleBack = () => {
    stopAllSpeech();
    if (onBack) {
      onBack();
    } else if (languageReturnUrl) {
      const target = languageReturnUrl;
      clearLanguageReturnUrl();
      chooseLanguage(activeLang);
      navigate(target);
    }
  };

  const handleSelectLanguage = (langCode) => {
    setActiveLang(langCode);
    setLanguagePreview(langCode);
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

  const currentLangObj = supportedLanguages.find((l) => l.code === activeLang) || {
    name: 'English',
    nativeName: 'English'
  };

  const continueButtonText = CONTINUE_LABELS[activeLang] || 'Continue';

  return (
    <div className="language-gate-page">
      <div className="language-gate-container">
        {(onBack || languageReturnUrl) && (
          <button
            type="button"
            className="language-gate-back-btn"
            onClick={handleBack}
            aria-label={t.back_btn || 'Back'}
            title={t.back_btn || 'Back'}
          >
            <ArrowLeft size={18} />
            <span>{t.back_btn || 'Back'}</span>
          </button>
        )}

        {/* Header */}
        <div className="language-gate-header">
          <div className="hero-emblem">🌿</div>
          <h1 className="gate-title">{t.brand_name || t.app_title || 'AgriScan'}</h1>
          <p className="gate-tagline">{t.app_tagline || 'AI Crop Disease Detection & Local Treatment Locator'}</p>
          <div className="gate-instructions">
            <Globe size={15} className="sparkle-icon" />
            <span>Select Your Language • ನಿಮ್ಮ ಭಾಷೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ • अपनी भाषा चुनें • మీ భాషను ఎంచుకోండి</span>
          </div>
        </div>

        {/* Location-based Language Detection Banner */}
        {detectedRegion && (
          <div className="location-detected-banner">
            <div className="banner-left">
              <span className="banner-pin-pulse">📍</span>
              <div className="banner-info">
                <span className="banner-location-title">
                  {detectedRegion.isDetected
                    ? (t.gate_detected_location_label || 'Detected Location')
                    : (t.gate_recommended_location_label || 'Regional Recommendation')}:{' '}
                  <strong>
                    {detectedRegion.city ? `${getLocalizedDistrict(detectedRegion.city, activeLang)}, ` : ''}
                    {getLocalizedState(detectedRegion.state, activeLang)}
                  </strong>
                </span>
                <span className="banner-lang-hint">
                  {t.gate_local_lang_label || 'Local Language:'} <strong>{detectedRegion.nativeName} ({detectedRegion.name})</strong>
                </span>
              </div>
            </div>
            <button
              type="button"
              className={`btn-apply-detected ${activeLang === detectedRegion.code ? 'active' : ''}`}
              onClick={() => handleSelectLanguage(detectedRegion.code)}
            >
              {activeLang === detectedRegion.code
                ? (t.gate_selected_badge || '✓ Selected')
                : `${t.gate_select_prefix || 'Select'} ${detectedRegion.nativeName}`}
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
                      <span className="local-language-badge" title={t.gate_local_lang_label || 'Local regional language for your location'}>
                        {t.gate_local_badge || '📍 Local'}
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

        {/* Clean, Prominent Language Confirmation Bar (Login form removed) */}
        <div className="language-confirm-bar">
          <div className="selected-language-display">
            <span className="lang-status-dot" />
            <div className="selected-lang-meta">
              <span className="selected-lang-label">{t.gate_selected_lang_label || 'Selected Language:'}</span>
              <span className="selected-lang-names">
                <strong>{currentLangObj.nativeName}</strong> ({currentLangObj.name})
              </span>
            </div>
          </div>

          <button
            type="button"
            className="btn-primary language-continue-btn"
            onClick={() => handleConfirmLanguage(activeLang)}
          >
            <span className="btn-native-text">{continueButtonText}</span>
            <span className="btn-english-hint">({currentLangObj.name})</span>
            <ArrowRight size={18} />
          </button>
        </div>

        <p className="gate-footnote">
          {t.gate_footnote || 'Supports 13 Indian Languages with Native Voice Guidance'}
        </p>
      </div>
    </div>
  );
}
