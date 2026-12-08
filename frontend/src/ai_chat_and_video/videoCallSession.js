/**
 * Pure session & audio lifecycle controller for AI Video Call.
 * Guarantees:
 * 1. Opening VideoCall starts in 'idle' standby — zero auto-speech, zero auto-mic, zero auto-camera.
 * 2. Pressing Start Call creates a monotonically increasing sessionId and greets ONCE per session.
 * 3. Each frame/vision assessment gets a monotonically increasing analysisRequestId so stale/slow
 *    no-target or failed responses can NEVER overwrite a newer valid assessment.
 * 4. Ending or closing the call aborts pending network requests, clears all timers, stops active speech,
 *    and invalidates both sessionId and analysisRequestId immediately.
 */
export class VideoCallSessionController {
  constructor() {
    this.status = 'idle'; // 'idle' | 'active' | 'ended'
    this.activeSessionId = 0;
    this.activeAnalysisId = 0;
    this.greetedSessions = new Set();
    this.abortController = null;
    this.timers = new Set();
    this.speechHandle = null;
    this.disposed = false;
  }

  canSpeak(sessionId) {
    return !this.disposed && this.status === 'active' && sessionId === this.activeSessionId;
  }

  isActiveSession(sessionId) {
    return this.canSpeak(sessionId);
  }

  startCall() {
    this._teardownAsyncWork();
    this.disposed = false;
    this.status = 'active';
    this.activeSessionId += 1;
    this.activeAnalysisId += 1;
    this.abortController = new AbortController();
    return this.activeSessionId;
  }

  beginAnalysis(sessionId) {
    if (!this.isActiveSession(sessionId)) return null;
    this.activeAnalysisId += 1;
    return this.activeAnalysisId;
  }

  isCurrentAnalysis(sessionId, analysisId) {
    return (
      this.isActiveSession(sessionId) &&
      analysisId !== null &&
      analysisId !== undefined &&
      analysisId === this.activeAnalysisId
    );
  }

  markGreetingDispatched(sessionId) {
    if (!this.canSpeak(sessionId)) return false;
    if (this.greetedSessions.has(sessionId)) return false;
    this.greetedSessions.add(sessionId);
    return true;
  }

  getRequestSignal() {
    return this.abortController ? this.abortController.signal : undefined;
  }

  trackSpeech(handle) {
    if (this.speechHandle && this.speechHandle !== handle) {
      try { this.speechHandle.stop(); } catch (_) {}
    }
    this.speechHandle = handle;
  }

  scheduleTimer(fn, delayMs, sessionId) {
    const id = setTimeout(() => {
      this.timers.delete(id);
      if (this.canSpeak(sessionId)) {
        fn();
      }
    }, delayMs);
    this.timers.add(id);
    return id;
  }

  _teardownAsyncWork() {
    for (const id of this.timers) {
      clearTimeout(id);
    }
    this.timers.clear();

    if (this.abortController) {
      try {
        this.abortController.abort();
      } catch (_) {}
      this.abortController = null;
    }

    if (this.speechHandle) {
      try {
        this.speechHandle.stop();
      } catch (_) {}
      this.speechHandle = null;
    }
  }

  endCall() {
    this.status = 'ended';
    this.activeSessionId += 1; // Invalidates every in-flight camera, Ollama, or TTS callback
    this.activeAnalysisId += 1;
    this._teardownAsyncWork();
    return this.activeSessionId;
  }

  dispose() {
    this.disposed = true;
    this.endCall();
  }
}

const NON_ASSESSABLE_PATHOGENS = new Set([
  '',
  'none',
  'no plant or soil detected',
  'target unclear',
  'ai diagnosis not configured',
  'invalid image',
  'no frame received',
  'ready for consultation',
  'analyzing frame...'
]);

export function isAssessableVideoResult(result) {
  if (!result || typeof result !== 'object') return false;
  const st = String(result.status || '').toLowerCase().trim();
  if (st === 'no_target' || st === 'unavailable' || st === 'processing' || st === 'ready' || st === 'no_frame') {
    return false;
  }
  const pathogen = String(result.detected_pathogen || '').toLowerCase().trim();
  if (NON_ASSESSABLE_PATHOGENS.has(pathogen)) {
    return false;
  }
  const scanTarget = String(result.scan_target || result.shared_diagnosis?.scan_target || 'leaf').toLowerCase().trim();
  const visScore = result.visual_severity_score ?? result.shared_diagnosis?.visual_severity_score ?? null;
  const visGrade = String(result.visual_severity_grade || result.shared_diagnosis?.visual_severity_grade || '').toLowerCase().trim();
  if (st === 'uncertain' && scanTarget !== 'soil' && (visScore === null || visGrade === 'not assessable')) {
    return false;
  }
  return st === 'success' || st === 'uncertain';
}
