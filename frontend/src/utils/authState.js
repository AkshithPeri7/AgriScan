/**
 * Explicit authentication state helpers for AgriScan.
 * Prevents logged-out or public visitors from silently entering Guest Mode.
 */

export function resolveAuthStatus(farmerUser, isAuthInitializing = false) {
  if (isAuthInitializing) return 'initializing';
  if (farmerUser && farmerUser.id && farmerUser.isGuest !== true) {
    return 'farmer';
  }
  if (farmerUser && farmerUser.isGuest === true) {
    return 'guest';
  }
  return 'public';
}

export function getProtectedRouteDecision(authStatus) {
  if (authStatus === 'initializing') return 'wait';
  if (authStatus === 'farmer' || authStatus === 'guest') return 'allow';
  return 'redirect_public';
}

export const LOGOUT_SESSION_KEYS = [
  'agriscan_session_active',
  'agriscan_session_lang_confirmed',
  'agriscan_farmer_session',
  'agriscan_latest_diagnosis',
  'agriscan_pending_vc_report',
  'agriscan_lang_return_url'
];

export const LOGOUT_LOCAL_KEYS = [
  'agriscan_auth_user',
  'agriscan_farmer'
];

export function clearAuthStorageKeepGuestQuota(sessionStore, localStore) {
  if (sessionStore) {
    for (const k of LOGOUT_SESSION_KEYS) {
      try {
        sessionStore.removeItem(k);
      } catch (_) {}
    }
  }
  if (localStore) {
    for (const k of LOGOUT_LOCAL_KEYS) {
      try {
        localStore.removeItem(k);
      } catch (_) {}
    }
  }
  // Intentionally preserves `agriscan_guest_session_id` across logout so 2-free-scans quota stays enforced.
}
