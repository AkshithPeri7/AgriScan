// Universal Multilingual Speech Synthesis & Recognition Service
// Covers all 13 supported Indian languages with dual-engine fallback:
// Engine 1: AgriScan Native Indian Audio Stream (via backend gTTS)
// Engine 2: Browser Web Speech API (SpeechSynthesis & webkitSpeechRecognition)
import { getApiBaseUrl } from '../config/api';

export const LANG_SPEECH_MAP = {
  en: { bcp47: 'en-IN', name: 'English', native: 'English' },
  kn: { bcp47: 'kn-IN', name: 'Kannada', native: 'ಕನ್ನಡ' },
  hi: { bcp47: 'hi-IN', name: 'Hindi', native: 'हिन्दी' },
  ta: { bcp47: 'ta-IN', name: 'Tamil', native: 'தமிழ்' },
  te: { bcp47: 'te-IN', name: 'Telugu', native: 'తెలుగు' },
  ml: { bcp47: 'ml-IN', name: 'Malayalam', native: 'മലയാളം' },
  mr: { bcp47: 'mr-IN', name: 'Marathi', native: 'मराठी' },
  gu: { bcp47: 'gu-IN', name: 'Gujarati', native: 'ગુજરાતી' },
  pa: { bcp47: 'pa-IN', name: 'Punjabi', native: 'ਪੰਜਾਬੀ' },
  bn: { bcp47: 'bn-IN', name: 'Bengali', native: 'বাংলা' },
  or: { bcp47: 'or-IN', name: 'Odia', native: 'ଓଡ଼ିଆ' },
  as: { bcp47: 'as-IN', name: 'Assamese', native: 'অসমীয়া' },
  ur: { bcp47: 'ur-IN', name: 'Urdu', native: 'اردو' }
};

let currentAudioPlayer = null;
let isSpeakingState = false;

/**
 * Stops any ongoing audio playback across backend streams and browser synthesis
 */
export function stopAllSpeech() {
  if (currentAudioPlayer) {
    try {
      currentAudioPlayer.pause();
      currentAudioPlayer.currentTime = 0;
    } catch (_) {}
    currentAudioPlayer = null;
  }

  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    window.speechSynthesis.cancel();
  }

  isSpeakingState = false;
}

/**
 * Checks if audio or speech synthesis is currently active
 */
export function isCurrentlySpeaking() {
  return isSpeakingState;
}

/**
 * Synthesizes and speaks text aloud in the requested language.
 * Tries the high-fidelity native neural audio stream first, falling back to Web Speech Synthesis.
 */
export function speakTextUniversal(text, langCode = 'en', callbacks = {}) {
  const { onStart, onEnd, onError } = callbacks;
  stopAllSpeech();

  if (!text || !text.trim()) {
    if (onEnd) onEnd();
    return;
  }

  // Strip markdown, asterisks, brackets, and symbols for clean spoken speech
  const cleanText = text.replace(/[*#•_`~\[\]\(\)]/g, ' ').replace(/\s+/g, ' ').trim();
  const lang = (langCode || 'en').toLowerCase().trim();
  const ttsConfig = LANG_SPEECH_MAP[lang] || LANG_SPEECH_MAP['en'];

  let hasStarted = false;
  const notifyStartOnce = () => {
    if (!hasStarted) {
      hasStarted = true;
      isSpeakingState = true;
      if (onStart) onStart();
    }
  };

  const baseUrl = getApiBaseUrl();
  const ttsUrl = `${baseUrl}/audio/tts?text=${encodeURIComponent(cleanText)}&lang=${encodeURIComponent(lang)}`;
  
  const audio = new Audio();
  currentAudioPlayer = audio;
  audio.preload = 'auto';
  audio.src = ttsUrl;

  let fallbackTriggered = false;

  const triggerBrowserFallback = () => {
    if (fallbackTriggered) return;
    fallbackTriggered = true;

    if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
      isSpeakingState = false;
      if (onError) onError(new Error('Speech not supported'));
      if (onEnd) onEnd();
      return;
    }

    try {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(cleanText);
      utterance.lang = ttsConfig.bcp47;
      utterance.rate = 0.90; // Natural pacing
      utterance.pitch = 1.0;

      const voices = window.speechSynthesis.getVoices();
      // Prioritize natural/online neural human voices
      const naturalVoice = voices.find(
        (v) =>
          (v.name.includes('Natural') || v.name.includes('Online') || v.name.includes('Google') || v.name.includes('Neural')) &&
          (v.lang.toLowerCase().startsWith(lang) || v.lang.toLowerCase().startsWith(ttsConfig.bcp47.toLowerCase()))
      );
      const standardVoice = voices.find(
        (v) =>
          v.lang.toLowerCase().startsWith(lang) ||
          v.lang.toLowerCase().startsWith(ttsConfig.bcp47.toLowerCase()) ||
          v.name.toLowerCase().includes(ttsConfig.name.toLowerCase())
      );

      if (naturalVoice) {
        utterance.voice = naturalVoice;
      } else if (standardVoice) {
        utterance.voice = standardVoice;
      }

      utterance.onstart = () => {
        notifyStartOnce();
      };

      utterance.onend = () => {
        isSpeakingState = false;
        if (onEnd) onEnd();
      };

      utterance.onerror = (e) => {
        isSpeakingState = false;
        if (onError) onError(e);
        if (onEnd) onEnd();
      };

      window.speechSynthesis.speak(utterance);
    } catch (err) {
      isSpeakingState = false;
      if (onError) onError(err);
      if (onEnd) onEnd();
    }
  };

  audio.onplay = () => {
    notifyStartOnce();
  };

  audio.onended = () => {
    isSpeakingState = false;
    currentAudioPlayer = null;
    if (onEnd) onEnd();
  };

  audio.onerror = (err) => {
    console.warn('Backend Neural TTS error, falling back to browser speech synthesis:', err);
    currentAudioPlayer = null;
    triggerBrowserFallback();
  };

  // Play audio stream
  const playPromise = audio.play();
  if (playPromise !== undefined) {
    playPromise.catch((err) => {
      console.warn('Audio play auto-policy notice, using speech synthesis fallback:', err);
      triggerBrowserFallback();
    });
  }
}

/**
 * Initializes SpeechRecognition with exact BCP47 code for the selected language
 */
export function createSpeechRecognizer(langCode = 'en', options = {}) {
  if (typeof window === 'undefined') return null;

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) return null;

  const recognizer = new SpeechRecognition();
  const config = LANG_SPEECH_MAP[langCode] || LANG_SPEECH_MAP['en'];
  recognizer.lang = config.bcp47;
  recognizer.interimResults = options.interimResults !== undefined ? options.interimResults : true;
  recognizer.continuous = options.continuous !== undefined ? options.continuous : true;
  recognizer.maxAlternatives = 1;

  return recognizer;
}
