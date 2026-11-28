// Universal Platform-Aware Multilingual Speech Synthesis & Recognition Service
// Covers all 13 Indian languages across Android Native (Capacitor TextToSpeech + AgriScanVoice STT),
// Backend Neural TTS (/api/audio/tts), and Web Speech API with strict generation-token cancellation.
import { getApiBaseUrl } from '../config/api.js';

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

let currentSpeechGeneration = 0;
let currentAudioPlayer = null;
let currentAudioObjectUrl = null;
let currentFetchController = null;
let currentFetchTimeout = null;
let isSpeakingState = false;
let nativeTtsActive = false;

let _cachedTtsPlugin = null;
let _cachedVoicePlugin = null;
let _testNativeTtsOverride = null;
let _testNativeVoiceOverride = null;

/**
 * Optional unit-test seam for deterministic native Android TTS/STT verification under Node.js.
 */
export function _setNativeSpeechTestAdapters({ ttsPlugin = null, voicePlugin = null } = {}) {
  _testNativeTtsOverride = ttsPlugin;
  _testNativeVoiceOverride = voicePlugin;
}

/**
 * Detects runtime execution environment without fragile user-agent assumptions alone.
 * Returns: 'android_native' | 'ios_native' | 'mobile_browser' | 'desktop_browser'
 */
export function getSpeechPlatform() {
  if (typeof window === 'undefined') return 'desktop_browser';
  const cap = window.Capacitor;
  const isNative = Boolean(
    cap?.isNativePlatform?.() ||
    window.location?.origin?.includes('capacitor://') ||
    window.location?.protocol === 'capacitor:'
  );
  if (isNative) {
    const plat = (cap?.getPlatform?.() || 'android').toLowerCase();
    return plat === 'ios' ? 'ios_native' : 'android_native';
  }
  const ua = (typeof navigator !== 'undefined' && navigator.userAgent) || '';
  if (/android|iphone|ipad|ipod|mobile/i.test(ua)) {
    return 'mobile_browser';
  }
  return 'desktop_browser';
}

async function getNativeTtsPlugin() {
  if (_testNativeTtsOverride) return _testNativeTtsOverride;
  if (typeof window === 'undefined') return null;
  if (_cachedTtsPlugin) return _cachedTtsPlugin;
  if (window.Capacitor?.Plugins?.TextToSpeech) {
    _cachedTtsPlugin = window.Capacitor.Plugins.TextToSpeech;
    return _cachedTtsPlugin;
  }
  try {
    const mod = await import('@capacitor-community/text-to-speech');
    _cachedTtsPlugin = mod.TextToSpeech;
    return _cachedTtsPlugin;
  } catch (_) {
    return null;
  }
}

async function getNativeVoicePlugin() {
  if (_testNativeVoiceOverride) return _testNativeVoiceOverride;
  if (typeof window === 'undefined') return null;
  if (_cachedVoicePlugin) return _cachedVoicePlugin;
  if (window.Capacitor?.Plugins?.AgriScanVoice) {
    _cachedVoicePlugin = window.Capacitor.Plugins.AgriScanVoice;
    return _cachedVoicePlugin;
  }
  try {
    const { registerPlugin } = await import('@capacitor/core');
    _cachedVoicePlugin = registerPlugin('AgriScanVoice');
    return _cachedVoicePlugin;
  } catch (_) {
    return null;
  }
}

function cleanupAudioPlayer() {
  if (currentFetchTimeout) {
    clearTimeout(currentFetchTimeout);
    currentFetchTimeout = null;
  }
  if (currentFetchController) {
    try {
      currentFetchController.abort();
    } catch (_) {}
    currentFetchController = null;
  }
  if (currentAudioPlayer) {
    try {
      currentAudioPlayer.onplay = null;
      currentAudioPlayer.onended = null;
      currentAudioPlayer.onerror = null;
      currentAudioPlayer.pause();
      currentAudioPlayer.removeAttribute('src');
      currentAudioPlayer.load?.();
    } catch (_) {}
    currentAudioPlayer = null;
  }
  if (currentAudioObjectUrl) {
    try {
      URL.revokeObjectURL(currentAudioObjectUrl);
    } catch (_) {}
    currentAudioObjectUrl = null;
  }
}

/**
 * Stops all active or pending speech playback immediately (Native Android TTS, Backend Audio, Web Speech API)
 * and invalidates in-flight async callbacks.
 */
export function stopAllSpeech() {
  currentSpeechGeneration += 1;
  cleanupAudioPlayer();

  if (nativeTtsActive || _testNativeTtsOverride || getSpeechPlatform() === 'android_native' || getSpeechPlatform() === 'ios_native') {
    nativeTtsActive = false;
    const syncPlugin =
      _testNativeTtsOverride ||
      _cachedTtsPlugin ||
      (typeof window !== 'undefined' ? window.Capacitor?.Plugins?.TextToSpeech : null);
    if (syncPlugin?.stop) {
      try {
        Promise.resolve(syncPlugin.stop()).catch(() => {});
      } catch (_) {}
    }
  }

  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    try {
      window.speechSynthesis.cancel();
    } catch (_) {}
  }

  isSpeakingState = false;
}

export function isCurrentlySpeaking() {
  return isSpeakingState;
}

/**
 * Matches a BCP-47 tag strictly for the requested AgriScan language code.
 * Never maps regional Indian languages to English.
 */
export function matchLanguageTag(langCode = 'en', supportedTags = []) {
  const lang = (langCode || 'en').toLowerCase().trim();
  const cfg = LANG_SPEECH_MAP[lang] || LANG_SPEECH_MAP.en;
  const preferredBcp = cfg.bcp47.toLowerCase();
  const normalized = (supportedTags || [])
    .map((t) => (typeof t === 'string' ? t : t?.lang || t?.language || '').trim())
    .filter(Boolean);

  const exactPreferred = normalized.find((t) => t.toLowerCase().replace('_', '-') === preferredBcp);
  if (exactPreferred) return exactPreferred;

  const exactLang = normalized.find((t) => t.toLowerCase() === lang);
  if (exactLang) return exactLang;

  const regionalPrefix = normalized.find((t) => {
    const low = t.toLowerCase().replace('_', '-');
    return low.startsWith(`${lang}-`);
  });
  return regionalPrefix || null;
}

/**
 * Queries native Android/iOS TextToSpeech engine availability for the given AgriScan language code.
 */
export async function checkNativeVoiceAvailability(langCode = 'en') {
  const lang = (langCode || 'en').toLowerCase().trim();
  const cfg = LANG_SPEECH_MAP[lang] || LANG_SPEECH_MAP.en;
  const platform = getSpeechPlatform();
  if (platform !== 'android_native' && platform !== 'ios_native' && !_testNativeTtsOverride) {
    return { available: false, matchedLang: null, bcp47: cfg.bcp47, platform };
  }

  const tts = await getNativeTtsPlugin();
  if (!tts) {
    return { available: false, matchedLang: null, bcp47: cfg.bcp47, platform };
  }

  try {
    let tags = [];
    if (typeof tts.getSupportedLanguages === 'function') {
      const res = await tts.getSupportedLanguages();
      if (Array.isArray(res?.languages)) tags.push(...res.languages);
    }
    if (typeof tts.getSupportedVoices === 'function') {
      const resV = await tts.getSupportedVoices();
      if (Array.isArray(resV?.voices)) {
        for (const v of resV.voices) {
          if (v?.lang) tags.push(v.lang);
        }
      }
    }
    const matched = matchLanguageTag(lang, tags);
    if (matched) {
      return { available: true, matchedLang: matched, bcp47: cfg.bcp47, platform };
    }
    if (typeof tts.isLanguageSupported === 'function') {
      const direct = await tts.isLanguageSupported({ lang: cfg.bcp47 });
      if (direct?.supported) {
        return { available: true, matchedLang: cfg.bcp47, bcp47: cfg.bcp47, platform };
      }
    }
    return { available: false, matchedLang: null, bcp47: cfg.bcp47, platform };
  } catch (_) {
    return { available: false, matchedLang: null, bcp47: cfg.bcp47, platform };
  }
}

/**
 * Finds a browser Web Speech API voice matching the requested language code.
 * Never returns an English voice when a non-English regional language is requested.
 */
export function getMatchingBrowserVoice(langCode = 'en', explicitVoices = null) {
  const lang = (langCode || 'en').toLowerCase().trim();
  const ttsConfig = LANG_SPEECH_MAP[lang] || LANG_SPEECH_MAP.en;

  let voices = explicitVoices;
  if (!voices && typeof window !== 'undefined' && 'speechSynthesis' in window) {
    try {
      voices = window.speechSynthesis.getVoices() || [];
    } catch (_) {
      voices = [];
    }
  }
  if (!voices || voices.length === 0) return null;

  const isTargetLangVoice = (v) => {
    const vLang = (v.lang || '').toLowerCase();
    const vName = (v.name || '').toLowerCase();
    return (
      vLang === lang ||
      vLang.startsWith(`${lang}-`) ||
      vLang.startsWith(`${lang}_`) ||
      vLang === ttsConfig.bcp47.toLowerCase() ||
      (lang !== 'or' && vName.includes(ttsConfig.name.toLowerCase()))
    );
  };

  const neuralMatch = voices.find(
    (v) =>
      isTargetLangVoice(v) &&
      (v.name.includes('Natural') || v.name.includes('Online') || v.name.includes('Google') || v.name.includes('Neural'))
  );
  if (neuralMatch) return neuralMatch;

  return voices.find(isTargetLangVoice) || null;
}

/**
 * Synthesizes and speaks text aloud in the requested language.
 * Fallback order:
 * - Android/iOS Native: Native TextToSpeech (language-matched) -> Backend /api/audio/tts -> Localized text-only mode
 * - Browser: Optional instant local match -> Backend /api/audio/tts -> Web speechSynthesis match -> Localized text-only mode
 * Never plays two engines simultaneously and never falls back to English for regional languages.
 */
export function speakTextUniversal(text, langCode = 'en', callbacks = {}) {
  const {
    onStart,
    onEnd,
    onError,
    onVoiceUnavailable,
    onAudioSource,
    preferLocalFirst = false,
    rate = 0.92,
    backendTimeoutMs = null,
    signal = null
  } = callbacks;

  stopAllSpeech();
  const generationId = currentSpeechGeneration;
  const platform = getSpeechPlatform();
  const isNative = platform === 'android_native' || platform === 'ios_native' || Boolean(_testNativeTtsOverride);
  const effectiveTimeoutMs =
    typeof backendTimeoutMs === 'number'
      ? backendTimeoutMs
      : isNative || platform === 'mobile_browser'
      ? 6000
      : 4000;

  const isStale = () => generationId !== currentSpeechGeneration || Boolean(signal?.aborted);

  const handle = {
    generationId,
    isActive: () => !isStale(),
    stop: () => {
      if (generationId === currentSpeechGeneration) {
        stopAllSpeech();
      }
    }
  };

  if (signal) {
    if (signal.aborted) {
      return handle;
    }
    const onAbort = () => {
      handle.stop();
    };
    signal.addEventListener('abort', onAbort, { once: true });
  }

  if (!text || !text.trim()) {
    if (onEnd && !isStale()) onEnd();
    return handle;
  }

  const cleanText = text.replace(/[*#•_`~\[\]\(\)]/g, ' ').replace(/\s+/g, ' ').trim();
  const lang = (langCode || 'en').toLowerCase().trim();
  const ttsConfig = LANG_SPEECH_MAP[lang] || LANG_SPEECH_MAP.en;

  let hasStarted = false;
  const notifyStartOnce = (sourceTag = null) => {
    if (isStale()) return;
    if (sourceTag && onAudioSource) {
      onAudioSource(sourceTag);
    }
    if (!hasStarted) {
      hasStarted = true;
      isSpeakingState = true;
      if (onStart) onStart();
    }
  };

  const finishSilently = (notifyUnavailable = false, err = null) => {
    if (generationId === currentSpeechGeneration) {
      isSpeakingState = false;
    }
    if (isStale()) return;
    if (notifyUnavailable && onAudioSource) {
      onAudioSource('unavailable');
    }
    if (notifyUnavailable && onVoiceUnavailable) {
      onVoiceUnavailable(lang, { platform, bcp47: ttsConfig.bcp47 });
    }
    if (err && onError) {
      onError(err);
    }
    if (onEnd) {
      onEnd();
    }
  };

  const triggerBrowserSpeech = () => {
    if (isStale()) return false;

    if (typeof window === 'undefined' || !('speechSynthesis' in window) || typeof SpeechSynthesisUtterance === 'undefined') {
      return false;
    }

    const matchedVoice = getMatchingBrowserVoice(lang);
    // Never fall back to default English voice when user selected a non-English language
    if (lang !== 'en' && !matchedVoice) {
      return false;
    }

    try {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(cleanText);
      utterance.lang = ttsConfig.bcp47;
      utterance.rate = rate;
      utterance.pitch = 1.0;
      if (matchedVoice) {
        utterance.voice = matchedVoice;
      }

      utterance.onstart = () => {
        if (isStale()) {
          try { window.speechSynthesis.cancel(); } catch (_) {}
          return;
        }
        notifyStartOnce('browser_tts');
      };

      utterance.onend = () => {
        if (generationId === currentSpeechGeneration) {
          isSpeakingState = false;
        }
        if (!isStale() && onEnd) onEnd();
      };

      utterance.onerror = (e) => {
        if (generationId === currentSpeechGeneration) {
          isSpeakingState = false;
        }
        if (!isStale()) {
          if (onError) onError(e);
          if (onEnd) onEnd();
        }
      };

      notifyStartOnce('browser_tts');
      window.speechSynthesis.speak(utterance);
      return true;
    } catch (_) {
      return false;
    }
  };

  const triggerBackendTts = async () => {
    if (isStale()) return false;
    const baseUrl = getApiBaseUrl();
    const usePost = cleanText.length > 320;
    const ttsUrl = usePost
      ? `${baseUrl}/audio/tts`
      : `${baseUrl}/audio/tts?text=${encodeURIComponent(cleanText)}&lang=${encodeURIComponent(lang)}`;

    const controller = new AbortController();
    currentFetchController = controller;
    currentFetchTimeout = setTimeout(() => {
      try { controller.abort(); } catch (_) {}
    }, effectiveTimeoutMs);

    try {
      const resp = await fetch(
        ttsUrl,
        usePost
          ? {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ text: cleanText, lang }),
              signal: controller.signal
            }
          : { signal: controller.signal }
      );
      if (currentFetchTimeout) {
        clearTimeout(currentFetchTimeout);
        currentFetchTimeout = null;
      }
      if (isStale()) return false;
      if (!resp || !resp.ok) {
        throw new Error(`TTS HTTP ${resp?.status || 'error'}`);
      }

      const contentType = (resp.headers?.get?.('content-type') || '').toLowerCase();
      const blob = await resp.blob();
      if (isStale()) return false;
      if (!blob || blob.size === 0 || (!contentType.includes('audio') && blob.type && !blob.type.includes('audio'))) {
        throw new Error('Invalid TTS audio payload');
      }

      if (typeof URL === 'undefined' || typeof Audio === 'undefined') {
        throw new Error('Audio playback unsupported');
      }

      const objectUrl = URL.createObjectURL(blob);
      if (isStale()) {
        try { URL.revokeObjectURL(objectUrl); } catch (_) {}
        return false;
      }

      currentAudioObjectUrl = objectUrl;
      const audio = new Audio(objectUrl);
      currentAudioPlayer = audio;

      return await new Promise((resolve) => {
        audio.onplay = () => {
          if (isStale()) {
            cleanupAudioPlayer();
            resolve(false);
            return;
          }
          notifyStartOnce('backend_tts');
        };

        audio.onended = () => {
          cleanupAudioPlayer();
          if (generationId === currentSpeechGeneration) {
            isSpeakingState = false;
          }
          if (!isStale() && onEnd) onEnd();
          resolve(true);
        };

        audio.onerror = () => {
          cleanupAudioPlayer();
          resolve(false);
        };

        const playPromise = audio.play();
        if (playPromise && typeof playPromise.then === 'function') {
          playPromise.catch(() => {
            cleanupAudioPlayer();
            resolve(false);
          });
        }
      });
    } catch (_) {
      if (currentFetchTimeout) {
        clearTimeout(currentFetchTimeout);
        currentFetchTimeout = null;
      }
      return false;
    }
  };

  const triggerNativeAndroidTts = async () => {
    if (isStale()) return false;
    const check = await checkNativeVoiceAvailability(lang);
    if (isStale() || !check.available || !check.matchedLang) {
      return false;
    }
    const tts = await getNativeTtsPlugin();
    if (!tts || isStale()) return false;

    try {
      nativeTtsActive = true;
      notifyStartOnce('native_android');
      await tts.speak({
        text: cleanText,
        lang: check.matchedLang,
        rate,
        pitch: 1.0,
        volume: 1.0,
        category: 'ambient',
        queueStrategy: 0
      });
      nativeTtsActive = false;
      if (generationId === currentSpeechGeneration) {
        isSpeakingState = false;
      }
      if (!isStale() && onEnd) onEnd();
      return true;
    } catch (_) {
      nativeTtsActive = false;
      if (generationId === currentSpeechGeneration) {
        isSpeakingState = false;
      }
      return false;
    }
  };

  (async () => {
    if (isStale()) return;

    // Path A: Android / iOS Native App -> 1) Native TTS (language-matched), 2) Backend TTS, 3) Localized text-only
    if (isNative) {
      const spokeNative = await triggerNativeAndroidTts();
      if (spokeNative || isStale()) return;

      const spokeBackend = await triggerBackendTts();
      if (spokeBackend || isStale()) return;

      finishSilently(true, new Error('No localized native or backend audio available'));
      return;
    }

    // Path B: Web Browser -> Optional local first -> Backend TTS -> Web speechSynthesis -> Text-only
    if (preferLocalFirst) {
      const matchedVoice = getMatchingBrowserVoice(lang);
      if (matchedVoice && triggerBrowserSpeech()) {
        return;
      }
    }

    const spokeBackend = await triggerBackendTts();
    if (spokeBackend || isStale()) return;

    const spokeBrowser = triggerBrowserSpeech();
    if (spokeBrowser || isStale()) return;

    finishSilently(true, new Error('No localized voice available'));
  })();

  return handle;
}

/**
 * Ensures runtime Android CAMERA permission before getUserMedia when running on Capacitor native.
 */
export async function ensureNativeCameraPermission() {
  if (getSpeechPlatform() !== 'android_native') {
    return { granted: true };
  }
  const plugin = await getNativeVoicePlugin();
  if (!plugin?.ensureCameraPermission) {
    return { granted: true };
  }
  try {
    return await plugin.ensureCameraPermission();
  } catch (_) {
    return { granted: false };
  }
}

/**
 * Checks whether speech recognition (Native Android SpeechRecognizer or Web SpeechRecognition) is available.
 */
export async function checkSpeechRecognitionAvailable() {
  const platform = getSpeechPlatform();
  if (platform === 'android_native' || _testNativeVoiceOverride) {
    const plugin = await getNativeVoicePlugin();
    if (!plugin?.isRecognitionAvailable) return false;
    try {
      const res = await plugin.isRecognitionAvailable();
      return Boolean(res?.available);
    } catch (_) {
      return false;
    }
  }
  if (typeof window !== 'undefined') {
    return Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);
  }
  return false;
}

/**
 * Initializes legacy browser Web SpeechRecognition (preserved for Chat & existing callers).
 */
export function createSpeechRecognizer(langCode = 'en', options = {}) {
  if (typeof window === 'undefined') return null;

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) return null;

  const recognizer = new SpeechRecognition();
  const config = LANG_SPEECH_MAP[langCode] || LANG_SPEECH_MAP.en;
  recognizer.lang = config.bcp47;
  recognizer.interimResults = options.interimResults !== undefined ? options.interimResults : true;
  recognizer.continuous = options.continuous !== undefined ? options.continuous : true;
  recognizer.maxAlternatives = 1;

  return recognizer;
}

/**
 * Unified Native Android + Web Speech-to-Text session controller.
 * Safely prevents continuous capture leaks, enforces exact BCP-47 language tags,
 * handles permission-denied gracefully, and supports immediate synchronous stop().
 */
export function createUnifiedSpeechRecognizer(langCode = 'en', callbacks = {}) {
  const {
    onPartial,
    onFinal,
    onError,
    onEnd,
    continuous = true
  } = callbacks;

  const lang = (langCode || 'en').toLowerCase().trim();
  const config = LANG_SPEECH_MAP[lang] || LANG_SPEECH_MAP.en;
  const platform = getSpeechPlatform();

  let active = false;
  let webRec = null;
  let pluginHandles = [];

  const cleanupListeners = async () => {
    for (const h of pluginHandles) {
      try {
        await h?.remove?.();
      } catch (_) {}
    }
    pluginHandles = [];
  };

  if (platform === 'android_native' || _testNativeVoiceOverride) {
    return {
      isNative: true,
      start: async () => {
        if (active) return true;
        const plugin = await getNativeVoicePlugin();
        if (!plugin?.startListening) {
          onError?.('unavailable');
          return false;
        }
        active = true;
        await cleanupListeners();
        try {
          if (plugin.addListener) {
            pluginHandles.push(
              await plugin.addListener('speechPartialResults', (p) => {
                if (active && p?.transcript) onPartial?.(p.transcript);
              }),
              await plugin.addListener('speechResult', (p) => {
                if (active && p?.transcript) {
                  onFinal?.(p.transcript);
                }
                active = false;
                onEnd?.();
              }),
              await plugin.addListener('speechError', (p) => {
                const msg = p?.message || 'unknown_error';
                active = false;
                onError?.(msg);
                onEnd?.();
              }),
              await plugin.addListener('speechEnd', () => {
                if (!active) return;
                onEnd?.();
              })
            );
          }
          await plugin.startListening({ lang: config.bcp47, partialResults: true });
          return true;
        } catch (err) {
          active = false;
          await cleanupListeners();
          const code = err?.code || (String(err?.message || '').toLowerCase().includes('permission') ? 'permission_denied' : 'unavailable');
          onError?.(code);
          return false;
        }
      },
      stop: async () => {
        active = false;
        await cleanupListeners();
        const plugin = await getNativeVoicePlugin();
        if (plugin?.stopListening) {
          try {
            await plugin.stopListening();
          } catch (_) {}
        }
      }
    };
  }

  return {
    isNative: false,
    start: async () => {
      const rec = createSpeechRecognizer(lang, { continuous, interimResults: true });
      if (!rec) {
        onError?.('unavailable');
        return false;
      }
      webRec = rec;
      active = true;
      rec.onresult = (event) => {
        if (!active) return;
        let transcript = '';
        for (let i = event.resultIndex; i < event.results.length; ++i) {
          transcript += event.results[i][0].transcript;
        }
        const clean = transcript.trim();
        if (!clean) return;
        if (event.results[event.results.length - 1].isFinal) {
          onFinal?.(clean);
        } else {
          onPartial?.(clean);
        }
      };
      rec.onerror = (ev) => {
        const errCode = ev?.error === 'not-allowed' || ev?.error === 'service-not-allowed' ? 'permission_denied' : (ev?.error || 'unknown_error');
        onError?.(errCode);
      };
      rec.onend = () => {
        active = false;
        onEnd?.();
      };
      try {
        rec.start();
        return true;
      } catch (_) {
        active = false;
        onError?.('start_failed');
        return false;
      }
    },
    stop: async () => {
      active = false;
      if (webRec) {
        webRec.onresult = null;
        webRec.onend = null;
        webRec.onerror = null;
        try { webRec.abort(); } catch (_) {}
        try { webRec.stop(); } catch (_) {}
        webRec = null;
      }
    }
  };
}
