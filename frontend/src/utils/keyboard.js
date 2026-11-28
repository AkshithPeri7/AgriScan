/**
 * Pure keyboard visibility & viewport height helper compatible with both
 * Android Capacitor WebView single-source resize and mobile browsers.
 */

const EDITABLE_NON_TEXT_TYPES = new Set([
  'checkbox',
  'radio',
  'file',
  'button',
  'submit',
  'reset',
  'range',
  'color',
  'hidden',
  'image'
]);

export function isEditableFormElement(el) {
  if (!el || !el.tagName) return false;
  const tag = String(el.tagName).toUpperCase();
  if (tag === 'TEXTAREA') return !el.readOnly && !el.disabled;
  if (tag === 'INPUT') {
    const type = String(el.type || 'text').toLowerCase();
    return !EDITABLE_NON_TEXT_TYPES.has(type) && !el.readOnly && !el.disabled;
  }
  return Boolean(el.isContentEditable);
}

/**
 * Determines whether an on-screen software keyboard is open without hardcoding
 * device-specific heights: combines real viewport shrink (> 110px vs baseline for
 * the current orientation) and editable focus state.
 */
export function detectKeyboardOpenState({
  currentHeight,
  baselineHeight,
  hasEditableFocus,
  viewportShrinkThreshold = 110
}) {
  if (!Number.isFinite(currentHeight) || currentHeight <= 0) return false;
  if (!Number.isFinite(baselineHeight) || baselineHeight <= 0) return false;
  const delta = baselineHeight - currentHeight;
  if (delta >= viewportShrinkThreshold && hasEditableFocus) return true;
  if (delta >= viewportShrinkThreshold + 40) return true;
  return false;
}

/**
 * Installs listeners for visualViewport / window resize and focus transitions so:
 * - body.keyboard-open is applied ONLY while the soft keyboard is genuinely open
 * - body.keyboard-open is cleared immediately when Android Back / Done closes IME
 * - newly focused text fields stay visible without aggressive full-page jumps
 */
export function initViewportKeyboardHandler() {
  if (typeof window === 'undefined' || typeof document === 'undefined') {
    return () => {};
  }

  let lastOrientation = window.innerWidth > window.innerHeight ? 'land' : 'port';
  let baselineHeight = Math.max(
    window.innerHeight || 0,
    window.visualViewport?.height || 0
  );
  let focusScrollTimer = null;

  const getCurrentViewportHeight = () => {
    const vvHeight = window.visualViewport?.height;
    const winHeight = window.innerHeight;
    if (vvHeight && winHeight) return Math.min(vvHeight, winHeight);
    return vvHeight || winHeight || 0;
  };

  const syncState = () => {
    const orientation = window.innerWidth > window.innerHeight ? 'land' : 'port';
    const currentHeight = getCurrentViewportHeight();

    if (orientation !== lastOrientation) {
      lastOrientation = orientation;
      baselineHeight = currentHeight;
    } else if (!isEditableFormElement(document.activeElement) && currentHeight > baselineHeight) {
      baselineHeight = currentHeight;
    } else if (currentHeight > baselineHeight) {
      baselineHeight = currentHeight;
    }

    const activeEditable = isEditableFormElement(document.activeElement);
    const open = detectKeyboardOpenState({
      currentHeight,
      baselineHeight,
      hasEditableFocus: activeEditable
    });

    document.body.classList.toggle('keyboard-open', open);
  };

  const scheduleGentleScroll = (target) => {
    if (!isEditableFormElement(target)) return;
    if (focusScrollTimer) clearTimeout(focusScrollTimer);
    focusScrollTimer = setTimeout(() => {
      try {
        const rect = target.getBoundingClientRect();
        const vv = window.visualViewport;
        const visibleBottom = vv ? vv.height : window.innerHeight;
        // Only nudge gently if field sits near or below the bottom 16px margin above keyboard
        if (rect.bottom > visibleBottom - 16 || rect.top < 12) {
          target.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: 'smooth' });
        }
      } catch (_) {}
    }, 180);
  };

  const onFocusIn = (e) => {
    syncState();
    scheduleGentleScroll(e.target);
  };

  const onFocusOut = () => {
    setTimeout(syncState, 60);
  };

  const onResize = () => {
    syncState();
    if (isEditableFormElement(document.activeElement)) {
      scheduleGentleScroll(document.activeElement);
    }
  };

  window.addEventListener('resize', onResize, { passive: true });
  window.visualViewport?.addEventListener('resize', onResize, { passive: true });
  document.addEventListener('focusin', onFocusIn, true);
  document.addEventListener('focusout', onFocusOut, true);
  syncState();

  return () => {
    if (focusScrollTimer) clearTimeout(focusScrollTimer);
    window.removeEventListener('resize', onResize);
    window.visualViewport?.removeEventListener('resize', onResize);
    document.removeEventListener('focusin', onFocusIn, true);
    document.removeEventListener('focusout', onFocusOut, true);
    document.body.classList.remove('keyboard-open');
  };
}
