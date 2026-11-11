// API client for AgriScan FastAPI Backend
import { API_BASE_URL } from '../config/api';

/**
 * Uploads a leaf image file and crop type to diagnose disease
 */
export async function diagnoseCrop(imageFile, cropName, langCode = 'en') {
  const formData = new FormData();
  formData.append('image', imageFile);
  formData.append('crop', cropName || 'Tomato');
  formData.append('lang', langCode || 'en');

  const response = await fetch(`${API_BASE_URL}/diagnose`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Diagnosis request failed with status ${response.status}`);
  }

  return response.json();
}

/**
 * Fetches disease and treatment knowledge base entry for a crop
 */
export async function fetchDiseaseKnowledge(cropName, langCode = 'en') {
  const response = await fetch(`${API_BASE_URL}/diseases?crop=${encodeURIComponent(cropName || 'Tomato')}&lang=${encodeURIComponent(langCode || 'en')}`);
  if (!response.ok) {
    throw new Error(`Failed to fetch disease knowledge: ${response.statusText}`);
  }
  return response.json();
}

/**
 * PostGIS spatial query returning nearby agro-dealers, RSKs, and KVKs
 */
export async function fetchNearbyDealers(lat, lng, radiusKm = 50, dealerType = 'all') {
  const params = new URLSearchParams({
    lat: lat.toString(),
    lng: lng.toString(),
    radius_km: radiusKm.toString(),
    dealer_type: dealerType,
  });

  const response = await fetch(`${API_BASE_URL}/dealers?${params.toString()}`);
  if (!response.ok) {
    throw new Error(`Failed to fetch dealers: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Fetches UI string translations for a given language code
 */
export async function fetchTranslations(langCode = 'en') {
  const response = await fetch(`${API_BASE_URL}/translations/${encodeURIComponent(langCode)}`);
  if (!response.ok) {
    throw new Error(`Failed to fetch translations: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Fetches list of 13 supported languages with native names
 */
export async function fetchLanguages() {
  const response = await fetch(`${API_BASE_URL}/languages`);
  if (!response.ok) {
    throw new Error(`Failed to fetch languages list: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Sends a chat message to the virtual agricultural doctor with conversation history and optional voice audio
 */
export async function sendChatMessage(message, crop = 'Tomato', langCode = 'en', history = [], audioBase64 = null) {
  const response = await fetch(`${API_BASE_URL}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      message,
      crop,
      lang_code: langCode,
      history,
      audio_base64: audioBase64
    }),
  });

  if (!response.ok) {
    throw new Error(`Chat request failed: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Gemini Live Multimodal AI Video Call: Sends live camera frame snapshot + voice query
 */
export async function sendVideoFrameChat(frameBase64, query, crop = 'Tomato', langCode = 'en', history = [], scanTarget = 'leaf') {
  const response = await fetch(`${API_BASE_URL}/video-chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      frame_base64: frameBase64,
      query: query || 'What do you observe on this foliage?',
      crop,
      lang_code: langCode,
      scan_target: scanTarget,
      history
    }),
  });

  if (!response.ok) {
    throw new Error(`Video chat request failed: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Fetches user scan history log
 */
export async function fetchHistory(userId = null, lang = 'en') {
  let url = `${API_BASE_URL}/history?lang=${encodeURIComponent(lang || 'en')}`;
  if (userId) {
    url += `&user_id=${encodeURIComponent(userId)}`;
  }
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Failed to fetch history: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Farmer login or profile creation
 */
export async function loginFarmer(name, phone = null, preferredLang = 'en') {
  const response = await fetch(`${API_BASE_URL}/users/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      name: name || 'Farmer',
      phone: phone || null,
      preferred_lang: preferredLang
    })
  });
  if (!response.ok) {
    throw new Error(`Farmer login failed: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Construct URL for streaming native Indian language speech audio
 */
export function getAudioTTSUrl(text, lang = 'en') {
  return `${API_BASE_URL}/audio/tts?text=${encodeURIComponent(text)}&lang=${encodeURIComponent(lang)}`;
}

/**
 * Checks backend health and database connectivity
 */
export async function fetchHealth() {
  const response = await fetch(`${API_BASE_URL}/health`);
  if (!response.ok) {
    throw new Error(`Health check failed: ${response.statusText}`);
  }
  return response.json();
}
