/**
 * AgriScan Location & Regional Language Detector
 * Detects farmer GPS coordinates and maps them to the local regional Indian language.
 */

export const STATE_LANGUAGE_MAP = {
  karnataka: { code: 'kn', name: 'Kannada', nativeName: 'ಕನ್ನಡ', state: 'Karnataka' },
  'tamil nadu': { code: 'ta', name: 'Tamil', nativeName: 'தமிழ்', state: 'Tamil Nadu' },
  puducherry: { code: 'ta', name: 'Tamil', nativeName: 'தமிழ்', state: 'Puducherry' },
  'andhra pradesh': { code: 'te', name: 'Telugu', nativeName: 'తెలుగు', state: 'Andhra Pradesh' },
  telangana: { code: 'te', name: 'Telugu', nativeName: 'తెలుగు', state: 'Telangana' },
  maharashtra: { code: 'mr', name: 'Marathi', nativeName: 'मराठी', state: 'Maharashtra' },
  goa: { code: 'mr', name: 'Marathi', nativeName: 'मराठी', state: 'Goa' },
  kerala: { code: 'ml', name: 'Malayalam', nativeName: 'മലയാളം', state: 'Kerala' },
  gujarat: { code: 'gu', name: 'Gujarati', nativeName: 'ગુજરાતી', state: 'Gujarat' },
  punjab: { code: 'pa', name: 'Punjabi', nativeName: 'ਪੰਜਾਬੀ', state: 'Punjab' },
  'west bengal': { code: 'bn', name: 'Bengali', nativeName: 'বাংলা', state: 'West Bengal' },
  tripura: { code: 'bn', name: 'Bengali', nativeName: 'বাংলা', state: 'Tripura' },
  odisha: { code: 'or', name: 'Odia', nativeName: 'ଓଡ଼ିଆ', state: 'Odisha' },
  assam: { code: 'as', name: 'Assamese', nativeName: 'অসমীয়া', state: 'Assam' },
  bihar: { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी', state: 'Bihar' },
  'uttar pradesh': { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी', state: 'Uttar Pradesh' },
  'madhya pradesh': { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी', state: 'Madhya Pradesh' },
  rajasthan: { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी', state: 'Rajasthan' },
  haryana: { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी', state: 'Haryana' },
  delhi: { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी', state: 'Delhi' },
  jharkhand: { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी', state: 'Jharkhand' },
  chhattisgarh: { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी', state: 'Chhattisgarh' },
  uttarakhand: { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी', state: 'Uttarakhand' },
  'himachal pradesh': { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी', state: 'Himachal Pradesh' },
  'jammu and kashmir': { code: 'ur', name: 'Urdu', nativeName: 'اردو', state: 'Jammu & Kashmir' },
};

/**
 * Fast geographic bounding box coordinate mapper for India
 */
export function getLanguageFromCoordinates(lat, lng) {
  // Karnataka (VTU core area)
  if (lat >= 11.5 && lat <= 18.5 && lng >= 74.0 && lng <= 78.6) {
    return { code: 'kn', name: 'Kannada', nativeName: 'ಕನ್ನಡ', state: 'Karnataka' };
  }
  // Tamil Nadu
  if (lat >= 8.0 && lat <= 13.5 && lng >= 76.2 && lng <= 80.4) {
    return { code: 'ta', name: 'Tamil', nativeName: 'தமிழ்', state: 'Tamil Nadu' };
  }
  // Kerala
  if (lat >= 8.2 && lat <= 12.8 && lng >= 74.8 && lng <= 77.5) {
    return { code: 'ml', name: 'Malayalam', nativeName: 'മലയാളം', state: 'Kerala' };
  }
  // Andhra Pradesh & Telangana
  if (lat >= 12.6 && lat <= 19.9 && lng >= 76.7 && lng <= 84.8) {
    return { code: 'te', name: 'Telugu', nativeName: 'తెలుగు', state: 'Andhra Pradesh / Telangana' };
  }
  // Maharashtra & Goa
  if (lat >= 15.2 && lat <= 22.0 && lng >= 72.6 && lng <= 80.9) {
    return { code: 'mr', name: 'Marathi', nativeName: 'मराठी', state: 'Maharashtra' };
  }
  // Gujarat
  if (lat >= 20.1 && lat <= 24.7 && lng >= 68.1 && lng <= 74.5) {
    return { code: 'gu', name: 'Gujarati', nativeName: 'ગુજરાતી', state: 'Gujarat' };
  }
  // West Bengal
  if (lat >= 21.5 && lat <= 27.2 && lng >= 85.8 && lng <= 89.9) {
    return { code: 'bn', name: 'Bengali', nativeName: 'বাংলা', state: 'West Bengal' };
  }
  // Odisha
  if (lat >= 17.8 && lat <= 22.6 && lng >= 81.4 && lng <= 87.5) {
    return { code: 'or', name: 'Odia', nativeName: 'ଓଡ଼ିଆ', state: 'Odisha' };
  }
  // Punjab
  if (lat >= 29.5 && lat <= 32.5 && lng >= 73.8 && lng <= 76.9) {
    return { code: 'pa', name: 'Punjabi', nativeName: 'ਪੰਜਾਬੀ', state: 'Punjab' };
  }
  // Assam
  if (lat >= 24.1 && lat <= 28.2 && lng >= 89.7 && lng <= 96.0) {
    return { code: 'as', name: 'Assamese', nativeName: 'অসমীয়া', state: 'Assam' };
  }
  // General Hindi Belt (Northern & Central India)
  if (lat >= 21.0 && lat <= 32.5 && lng >= 74.0 && lng <= 88.0) {
    return { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी', state: 'North India' };
  }

  // Fallback to Kannada / Karnataka (primary region for this project)
  return { code: 'kn', name: 'Kannada', nativeName: 'ಕನ್ನಡ', state: 'Karnataka' };
}

/**
 * Detects user position using Geolocation API and matches with regional language
 */
export async function detectRegionalLanguage() {
  return new Promise((resolve) => {
    if (!('geolocation' in navigator)) {
      // Default fallback
      resolve({
        coords: { lat: 12.9716, lng: 77.5946 },
        ...STATE_LANGUAGE_MAP['karnataka'],
        isDetected: false,
        source: 'default'
      });
      return;
    }

    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const lat = Number(pos.coords.latitude.toFixed(4));
        const lng = Number(pos.coords.longitude.toFixed(4));

        // 1. Try reverse geocoding via OpenStreetMap Nominatim with strict timeout
        try {
          const controller = new AbortController();
          const timer = setTimeout(() => controller.abort(), 2500);

          const res = await fetch(
            `https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lng}&zoom=10`,
            { signal: controller.signal }
          );
          clearTimeout(timer);

          if (res.ok) {
            const data = await res.json();
            const state = (data.address?.state || data.address?.province || '').toLowerCase();
            const matched = STATE_LANGUAGE_MAP[state];
            if (matched) {
              resolve({
                coords: { lat, lng },
                code: matched.code,
                name: matched.name,
                nativeName: matched.nativeName,
                state: data.address?.state || matched.state,
                city: data.address?.city || data.address?.town || data.address?.county || '',
                isDetected: true,
                source: 'gps_osm'
              });
              return;
            }
          }
        } catch (_) {
          // Network or timeout, fallback to coordinate calculation
        }

        // 2. Coordinate bounding box fallback
        const geoLang = getLanguageFromCoordinates(lat, lng);
        resolve({
          coords: { lat, lng },
          code: geoLang.code,
          name: geoLang.name,
          nativeName: geoLang.nativeName,
          state: geoLang.state,
          isDetected: true,
          source: 'gps_coords'
        });
      },
      () => {
        // Geolocation denied or unavailable -> fallback to Karnataka
        resolve({
          coords: { lat: 12.9716, lng: 77.5946 },
          ...STATE_LANGUAGE_MAP['karnataka'],
          isDetected: false,
          source: 'default_fallback'
        });
      },
      { enableHighAccuracy: true, timeout: 6000, maximumAge: 300000 }
    );
  });
}

