// Central API Base URL Configuration with Mobile LAN IP auto-detection

export function getApiBaseUrl() {
  if (typeof window !== 'undefined') {
    const custom = localStorage.getItem('agriscan_api_url');
    if (custom) return custom.replace(/\/+$/, '');

    // In Capacitor Android WebView, window.location is https://localhost or capacitor://localhost
    const isCapacitor =
      Boolean(window.Capacitor) ||
      window.location.origin.includes('capacitor://') ||
      (window.location.protocol === 'https:' && window.location.hostname === 'localhost');

    if (isCapacitor) {
      // Direct connection to host PC running backend service
      return 'http://192.168.88.13:8000/api';
    }
  }
  return import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';
}

export const API_BASE_URL = getApiBaseUrl();
