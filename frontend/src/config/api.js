// Central API Base URL Configuration

export function getApiBaseUrl() {
  if (typeof window !== 'undefined') {
    const custom = typeof localStorage !== 'undefined' ? localStorage.getItem('agriscan_api_url') : null;

    // Clean up stale legacy LAN IP if stored in browser localStorage
    if (custom && custom.includes('192.168.88.13')) {
      try {
        localStorage.removeItem('agriscan_api_url');
      } catch (_) {}
    } else if (custom && custom.trim()) {
      return custom.trim().replace(/\/+$/, '');
    }

    // In Capacitor native mobile container (Android/iOS)
    const isCapacitorNative = Boolean(
      window.Capacitor?.isNativePlatform?.() ||
      window.location.origin.includes('capacitor://')
    );
    if (isCapacitorNative) {
      return import.meta?.env?.VITE_API_BASE_URL || 'http://10.0.2.2:8000/api';
    }

    // Explicit environment variable provided at build or runtime
    if (import.meta?.env?.VITE_API_BASE_URL) {
      return import.meta.env.VITE_API_BASE_URL.replace(/\/+$/, '');
    }

    // In Vite dev server or local browser session, route through the relative /api proxy.
    // This completely eliminates CORS preflight overhead, port mismatch (e.g. 5173 vs 5174),
    // and Windows IPv6 localhost resolution failures.
    if (window.location.port && window.location.port !== '8000') {
      return '/api';
    }

    // Browser running on standard web host or direct connection: connect to FastAPI on 127.0.0.1:8000
    const protocol = window.location.protocol === 'https:' ? 'https:' : 'http:';
    const hostname = window.location.hostname === 'localhost' ? '127.0.0.1' : (window.location.hostname || '127.0.0.1');
    return `${protocol}//${hostname}:8000/api`;
  }

  return import.meta?.env?.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api';
}

export const API_BASE_URL = getApiBaseUrl();
