import test from 'node:test';
import assert from 'node:assert/strict';
import { VideoCallSessionController } from '../src/ai_chat_and_video/videoCallSession.js';
import {
  getMatchingBrowserVoice,
  speakTextUniversal,
  stopAllSpeech,
  getSpeechPlatform,
  checkNativeVoiceAvailability,
  createUnifiedSpeechRecognizer,
  matchLanguageTag,
  _setNativeSpeechTestAdapters
} from '../src/utils/speech.js';
import {
  buildUnifiedDiagnosisReport,
  buildReportHtmlDocument
} from '../src/utils/reportExport.js';
import {
  isEditableFormElement,
  detectKeyboardOpenState
} from '../src/utils/keyboard.js';

test('VideoCall starts idle with zero auto-greeting or active session', () => {
  const ctrl = new VideoCallSessionController();
  assert.equal(ctrl.status, 'idle');
  assert.equal(ctrl.activeSessionId, 0);
  assert.equal(ctrl.canSpeak(0), false);
  assert.equal(ctrl.markGreetingDispatched(0), false);
});

test('Start Call greets once per session and rejects duplicate greetings on rerender or lang change', () => {
  const ctrl = new VideoCallSessionController();
  const s1 = ctrl.startCall();
  assert.equal(s1, 1);
  assert.equal(ctrl.status, 'active');
  assert.equal(ctrl.canSpeak(s1), true);
  assert.equal(ctrl.markGreetingDispatched(s1), true);
  // Duplicate call within same session (e.g., mode switch / language change / rerender) is blocked
  assert.equal(ctrl.markGreetingDispatched(s1), false);
});

test('End Call synchronously aborts requests, stops speech, clears timers, and drops late async replies', async () => {
  const ctrl = new VideoCallSessionController();
  const s1 = ctrl.startCall();
  const signal = ctrl.getRequestSignal();
  let speechStopped = false;
  let timerFired = false;

  ctrl.trackSpeech({
    stop: () => {
      speechStopped = true;
    }
  });
  ctrl.scheduleTimer(() => {
    timerFired = true;
  }, 50, s1);

  assert.equal(signal.aborted, false);
  ctrl.endCall();

  assert.equal(ctrl.status, 'ended');
  assert.equal(signal.aborted, true);
  assert.equal(speechStopped, true);
  assert.equal(ctrl.canSpeak(s1), false);

  // Wait past timer interval — timer must never fire and slow Ollama response for s1 must be discarded
  await new Promise((r) => setTimeout(r, 70));
  assert.equal(timerFired, false);
  assert.equal(ctrl.isActiveSession(s1), false);

  // Starting a second call grants a new greeting for session 2 while keeping session 1 dead
  const s2 = ctrl.startCall();
  assert.ok(s2 > s1);
  assert.equal(ctrl.isActiveSession(s1), false);
  assert.equal(ctrl.markGreetingDispatched(s2), true);
  ctrl.dispose();
  assert.equal(ctrl.isActiveSession(s2), false);
});

test('getMatchingBrowserVoice never selects an English voice for Telugu/Kannada/Hindi', () => {
  const mockVoices = [
    { name: 'Microsoft David Desktop - English (United States)', lang: 'en-US' },
    { name: 'Google UK English Female', lang: 'en-GB' }
  ];
  assert.equal(getMatchingBrowserVoice('te', mockVoices), null);
  assert.equal(getMatchingBrowserVoice('kn', mockVoices), null);
  assert.equal(getMatchingBrowserVoice('hi', mockVoices), null);
  assert.ok(getMatchingBrowserVoice('en', mockVoices));

  const teVoices = [...mockVoices, { name: 'Google తెలుగు', lang: 'te-IN' }];
  assert.equal(getMatchingBrowserVoice('te', teVoices)?.lang, 'te-IN');
});

test('speakTextUniversal cancels stale slow TTS responses without speaking English fallback', async () => {
  const spokenCalls = [];
  let unavailableCount = 0;

  globalThis.window = {
    location: { protocol: 'http:', origin: 'http://localhost:5173', hostname: 'localhost' },
    speechSynthesis: {
      cancel: () => {},
      getVoices: () => [{ name: 'English US', lang: 'en-US' }],
      speak: (u) => spokenCalls.push(u.text)
    }
  };
  globalThis.SpeechSynthesisUtterance = class {
    constructor(text) {
      this.text = text;
    }
  };

  // Case 1: Backend TTS fails and no Telugu browser voice exists -> report unavailable, do NOT speak English
  globalThis.fetch = async () => ({ ok: false, status: 503, headers: new Headers() });
  await new Promise((resolve) => {
    speakTextUniversal('అగ్రిస్కాన్‌కు స్వాగతం', 'te', {
      backendTimeoutMs: 200,
      onVoiceUnavailable: () => {
        unavailableCount += 1;
      },
      onEnd: resolve
    });
  });
  assert.equal(unavailableCount, 1);
  assert.equal(spokenCalls.length, 0);

  // Case 2: Backend TTS responds slowly AFTER call is terminated -> aborted, zero speech, zero callbacks
  let lateEndFired = false;
  let fetchAborted = false;
  globalThis.fetch = (_url, opts) =>
    new Promise((_resolve, reject) => {
      opts.signal.addEventListener('abort', () => {
        fetchAborted = true;
        const err = new Error('Aborted');
        err.name = 'AbortError';
        reject(err);
      });
    });

  const handle = speakTextUniversal('Hello farmer', 'en', {
    backendTimeoutMs: 5000,
    onEnd: () => {
      lateEndFired = true;
    }
  });
  stopAllSpeech();
  await new Promise((r) => setTimeout(r, 20));
  assert.equal(handle.isActive(), false);
  assert.equal(fetchAborted, true);
  assert.equal(lateEndFired, false);
  assert.equal(spokenCalls.length, 0);

  delete globalThis.window;
  delete globalThis.SpeechSynthesisUtterance;
});

test('Analysis request tracking discards stale no-target or outdated frame results cleanly', () => {
  const ctrl = new VideoCallSessionController();
  const s1 = ctrl.startCall();
  const req1 = ctrl.beginAnalysis(s1);
  assert.ok(req1 > 0);
  assert.equal(ctrl.isCurrentAnalysis(s1, req1), true);

  // New frame captured -> req1 becomes stale immediately
  const req2 = ctrl.beginAnalysis(s1);
  assert.equal(ctrl.isCurrentAnalysis(s1, req1), false);
  assert.equal(ctrl.isCurrentAnalysis(s1, req2), true);

  // Ending call invalidates req2 as well
  ctrl.endCall();
  assert.equal(ctrl.isCurrentAnalysis(s1, req2), false);
});

test('Android native TTS speaks matching regional tag, falls back to backend if missing, never speaks English, and stops synchronously', async () => {
  const spokenNative = [];
  let nativeStopCount = 0;

  globalThis.window = {
    location: { protocol: 'capacitor:', origin: 'capacitor://localhost', hostname: 'localhost' },
    Capacitor: { isNativePlatform: () => true, getPlatform: () => 'android' }
  };
  assert.equal(getSpeechPlatform(), 'android_native');

  _setNativeSpeechTestAdapters({
    ttsPlugin: {
      getSupportedLanguages: async () => ({ languages: ['en-US', 'en-IN', 'te-IN', 'hi-IN'] }),
      getSupportedVoices: async () => ({ voices: [{ lang: 'te-IN', name: 'Google te-in' }, { lang: 'en-IN', name: 'Google en-in' }] }),
      speak: async (opts) => {
        spokenNative.push(opts);
      },
      stop: async () => {
        nativeStopCount += 1;
      }
    }
  });

  // 1) Matching native Telugu voice exists -> uses native TTS directly without hitting backend
  let sourceUsed = null;
  await new Promise((resolve) => {
    speakTextUniversal('అగ్రిస్కాన్‌కు స్వాగతం', 'te', {
      onAudioSource: (src) => {
        sourceUsed = src;
      },
      onEnd: resolve
    });
  });
  assert.equal(sourceUsed, 'native_android');
  assert.equal(spokenNative.length, 1);
  assert.equal(spokenNative[0].lang, 'te-IN');

  // 2) Kannada voice missing natively AND backend fails -> notifies unavailable, NEVER speaks English fallback
  let unavailableCount = 0;
  globalThis.fetch = async () => ({ ok: false, status: 503, headers: new Headers() });
  await new Promise((resolve) => {
    speakTextUniversal('ಅಗ್ರಿಸ್ಕ್ಯಾನ್‌ಗೆ ಸ್ವಾಗತ', 'kn', {
      backendTimeoutMs: 150,
      onVoiceUnavailable: () => {
        unavailableCount += 1;
      },
      onEnd: resolve
    });
  });
  assert.equal(unavailableCount, 1);
  assert.equal(spokenNative.length, 1);
  assert.equal(matchLanguageTag('kn', ['en-IN', 'hi-IN']), null);

  // 3) Stopping speech calls native TTS stop synchronously
  stopAllSpeech();
  assert.ok(nativeStopCount >= 1);

  _setNativeSpeechTestAdapters({ ttsPlugin: null, voicePlugin: null });
  delete globalThis.window;
});

test('Native Android STT enforces exact BCP-47 tag and handles permission-denied + stop cleanly', async () => {
  const startedLangs = [];
  let stopCalled = 0;

  globalThis.window = {
    location: { protocol: 'capacitor:', origin: 'capacitor://localhost', hostname: 'localhost' },
    Capacitor: { isNativePlatform: () => true, getPlatform: () => 'android' }
  };

  _setNativeSpeechTestAdapters({
    voicePlugin: {
      startListening: async (opts) => {
        startedLangs.push(opts.lang);
      },
      stopListening: async () => {
        stopCalled += 1;
      }
    }
  });

  const rec = createUnifiedSpeechRecognizer('kn');
  assert.equal(rec.isNative, true);
  await rec.start();
  assert.deepEqual(startedLangs, ['kn-IN']);
  await rec.stop();
  assert.equal(stopCalled, 1);

  // Permission-denied surfacing
  let errReported = null;
  _setNativeSpeechTestAdapters({
    voicePlugin: {
      startListening: async () => {
        const err = new Error('Microphone permission denied');
        err.code = 'permission_denied';
        throw err;
      },
      stopListening: async () => {}
    }
  });
  const deniedRec = createUnifiedSpeechRecognizer('te', {
    onError: (code) => {
      errReported = code;
    }
  });
  const ok = await deniedRec.start();
  assert.equal(ok, false);
  assert.equal(errReported, 'permission_denied');

  _setNativeSpeechTestAdapters({ ttsPlugin: null, voicePlugin: null });
  delete globalThis.window;
});

test('buildUnifiedDiagnosisReport and buildReportHtmlDocument preserve fields, support Urdu RTL, and omit VTU branding', () => {
  const normalized = buildUnifiedDiagnosisReport(
    {
      detected_crop: 'Tomato',
      detected_pathogen: 'Suspected Early Blight',
      severity: 'Medium',
      visual_severity_score: 2,
      visual_severity_grade: '2/4',
      visual_severity_label: 'Moderate visible damage',
      cure_recommendation: 'Remove infected lower leaves and spray neem oil.',
      image_preview: 'data:image/jpeg;base64,/9j/4AAQ',
      shared_diagnosis: {
        image_observations: ['Concentric dark lesions on older foliage.'],
        diagnosis: { alternatives: ['Septoria leaf spot'] },
        care: { prevention: ['Avoid overhead irrigation late in the evening.'] }
      }
    },
    { selectedCrop: 'Tomato', assessmentId: 'vc_unit_01' }
  );

  assert.equal(normalized.source_type, 'video_call');
  assert.equal(normalized.crop, 'Tomato');
  assert.equal(normalized.confidence, null);
  assert.equal(normalized.visual_severity_grade, '2/4');
  assert.equal(normalized.image_observations[0], 'Concentric dark lesions on older foliage.');
  assert.equal(normalized.differential_possibilities[0], 'Septoria leaf spot');
  assert.ok(normalized.organic_cures.length >= 1);

  const htmlUr = buildReportHtmlDocument(normalized, {
    selectedLang: 'ur',
    farmerName: 'رمیش کمار',
    regionName: 'Bengaluru, Karnataka'
  });
  assert.ok(htmlUr.includes('dir="rtl"'));
  assert.ok(htmlUr.includes('Suspected Early Blight'));
  assert.ok(htmlUr.includes('data:image/jpeg;base64,/9j/4AAQ'));
  assert.equal(/VTU|5th-Semester|Mini Project/i.test(htmlUr), false);
});

test('Keyboard detector opens cleanly on viewport shrink, restores on Android Back, and ignores non-text inputs', () => {
  assert.equal(isEditableFormElement({ tagName: 'INPUT', type: 'text', readOnly: false, disabled: false }), true);
  assert.equal(isEditableFormElement({ tagName: 'INPUT', type: 'password', readOnly: false, disabled: false }), true);
  assert.equal(isEditableFormElement({ tagName: 'TEXTAREA', readOnly: false, disabled: false }), true);
  assert.equal(isEditableFormElement({ tagName: 'INPUT', type: 'checkbox', readOnly: false, disabled: false }), false);
  assert.equal(isEditableFormElement({ tagName: 'INPUT', type: 'file', readOnly: false, disabled: false }), false);

  // Baseline 844 -> single Android adjustResize shrink to 500 with focused input -> opens cleanly
  assert.equal(detectKeyboardOpenState({ currentHeight: 500, baselineHeight: 844, hasEditableFocus: true }), true);
  // Restored via Android Back / Done back to 844 even if input retains focus -> closes immediately
  assert.equal(detectKeyboardOpenState({ currentHeight: 844, baselineHeight: 844, hasEditableFocus: true }), false);
  // Small URL bar fluctuation (< 110px) does not trigger false keyboard-open state
  assert.equal(detectKeyboardOpenState({ currentHeight: 790, baselineHeight: 844, hasEditableFocus: true }), false);
});
