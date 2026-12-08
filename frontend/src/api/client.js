// API client for AgriScan FastAPI Backend
import { API_BASE_URL } from '../config/api';

function handleNetworkError(err) {
  const msg = err?.message || '';
  if (
    msg.includes('Failed to fetch') ||
    msg.includes('NetworkError') ||
    msg.includes('Load failed') ||
    msg.includes('net::ERR_')
  ) {
    return new Error('Cannot connect to the AgriScan server. Please ensure backend is running at http://localhost:8000.');
  }
  return err;
}

export function getStoredGuestSessionId() {
  return null;
}

export function setStoredGuestSessionId() {
  try {
    localStorage.removeItem('agriscan_guest_session_id');
  } catch (_) {}
}

/**
 * Uploads a leaf or soil image file and crop type to diagnose disease
 */
export async function diagnoseCrop(imageFile, cropName, langCode = 'en', scanTarget = 'leaf', options = {}) {
  const formData = new FormData();
  formData.append('image', imageFile);
  formData.append('crop', cropName || 'Tomato');
  formData.append('lang', langCode || 'en');
  formData.append('scan_target', scanTarget || 'leaf');
  if (options.state) formData.append('state', options.state);
  if (options.district) formData.append('district', options.district);
  if (options.plantingMonth) formData.append('planting_month', options.plantingMonth.toString());
  if (options.waterAvailability) formData.append('water_availability', options.waterAvailability);
  if (options.userId || options.user_id) {
    formData.append('user_id', (options.userId || options.user_id).toString());
  } else {
    try {
      const savedSession = typeof sessionStorage !== 'undefined' ? sessionStorage.getItem('agriscan_farmer_session') : null;
      const parsed = savedSession ? JSON.parse(savedSession) : null;
      if (parsed?.id && !parsed?.isGuest) {
        formData.append('user_id', parsed.id.toString());
      }
    } catch (_) {}
  }

  let response;
  try {
    const headers = {};
    const authHeaders = getAuthHeaders();
    if (authHeaders['Authorization']) {
      headers['Authorization'] = authHeaders['Authorization'];
    }
    response = await fetch(`${API_BASE_URL}/diagnose`, {
      method: 'POST',
      headers,
      credentials: 'include',
      body: formData,
      signal: options.signal,
    });
  } catch (err) {
    throw handleNetworkError(err);
  }

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    if (response.status === 403 && (errorData.detail?.code === 'GUEST_SCAN_LIMIT_REACHED' || errorData.code === 'GUEST_SCAN_LIMIT_REACHED')) {
      const quotaErr = new Error(typeof errorData.detail === 'object' ? errorData.detail.message : (errorData.detail || 'Guest scan limit reached.'));
      quotaErr.code = 'GUEST_SCAN_LIMIT_REACHED';
      quotaErr.quota = errorData.detail || errorData;
      throw quotaErr;
    }
    if (response.status === 429) {
      const msg = errorData.detail?.message || errorData.detail || 'AI service limit reached. Please wait a few moments and try again.';
      const busyErr = new Error(msg);
      busyErr.code = errorData.detail?.code || 'CONCURRENT_SCAN_IN_PROGRESS';
      throw busyErr;
    }
    if (response.status === 504 || response.status === 503) {
      throw new Error('AI request timed out or service is temporarily unavailable. Please try again.');
    }
    throw new Error(errorData.detail || `Diagnosis request failed with status ${response.status}`);
  }

  const data = await response.json();
  if (data.guest_quota?.session_id) {
    setStoredGuestSessionId(data.guest_quota.session_id);
  }
  return data;
}

/**
 * Progressive diagnosis client: streams Stage-1 crop & severity preview before Stage-2 finishes.
 * Automatically handles non-streaming fallback cleanly.
 */
export async function diagnoseCropProgressive(imageFile, cropName, langCode = 'en', scanTarget = 'leaf', options = {}, onStage1 = null) {
  const formData = new FormData();
  formData.append('image', imageFile);
  formData.append('crop', cropName || 'Tomato');
  formData.append('lang', langCode || 'en');
  formData.append('scan_target', scanTarget || 'leaf');
  if (options.state) formData.append('state', options.state);
  if (options.district) formData.append('district', options.district);
  if (options.plantingMonth) formData.append('planting_month', options.plantingMonth.toString());
  if (options.waterAvailability) formData.append('water_availability', options.waterAvailability);
  if (options.userId || options.user_id) {
    formData.append('user_id', (options.userId || options.user_id).toString());
  } else {
    try {
      const savedSession = typeof sessionStorage !== 'undefined' ? sessionStorage.getItem('agriscan_farmer_session') : null;
      const parsed = savedSession ? JSON.parse(savedSession) : null;
      if (parsed?.id && !parsed?.isGuest) {
        formData.append('user_id', parsed.id.toString());
      }
    } catch (_) {}
  }

  let response;
  try {
    const headers = {};
    const authHeaders = getAuthHeaders();
    if (authHeaders['Authorization']) {
      headers['Authorization'] = authHeaders['Authorization'];
    }
    response = await fetch(`${API_BASE_URL}/diagnose/stream`, {
      method: 'POST',
      headers,
      credentials: 'include',
      body: formData,
      signal: options.signal,
    });
  } catch (err) {
    throw handleNetworkError(err);
  }

  if (response.status === 404) {
    return diagnoseCrop(imageFile, cropName, langCode, scanTarget, options);
  }

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    if (response.status === 403 && (errorData.detail?.code === 'GUEST_SCAN_LIMIT_REACHED' || errorData.code === 'GUEST_SCAN_LIMIT_REACHED')) {
      const quotaErr = new Error(typeof errorData.detail === 'object' ? errorData.detail.message : (errorData.detail || 'Guest scan limit reached.'));
      quotaErr.code = 'GUEST_SCAN_LIMIT_REACHED';
      quotaErr.quota = errorData.detail || errorData;
      throw quotaErr;
    }
    if (response.status === 429) {
      const msg = errorData.detail?.message || errorData.detail || 'AI service limit reached. Please wait a few moments and try again.';
      const busyErr = new Error(msg);
      busyErr.code = errorData.detail?.code || 'CONCURRENT_SCAN_IN_PROGRESS';
      throw busyErr;
    }
    throw new Error(errorData.detail || `Diagnosis request failed with status ${response.status}`);
  }

  if (!response.body || typeof response.body.getReader !== 'function') {
    const data = await response.json();
    if (data.guest_quota?.session_id) setStoredGuestSessionId(data.guest_quota.session_id);
    return data;
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  let finalData = null;

  while (true) {
    const { value, done } = await reader.read();
    if (value) {
      buffer += decoder.decode(value, { stream: !done });
      const lines = buffer.split('\n');
      buffer = done ? '' : (lines.pop() || '');
      for (const line of lines) {
        const trimmed = line.trim();
        if (!trimmed) continue;
        let evt = null;
        try {
          evt = JSON.parse(trimmed);
        } catch (_) {
          continue;
        }
        if (evt?.event === 'stage1' && typeof onStage1 === 'function') {
          onStage1(evt.data);
        } else if (evt?.event === 'complete') {
          finalData = evt.data;
        } else if (evt?.event === 'error') {
          throw new Error(evt.detail || 'Diagnosis stream failed');
        } else if (evt && !evt.event && (evt.scan_id || evt.disease_name || evt.status)) {
          finalData = evt;
        }
      }
    }
    if (done) break;
  }

  if (!finalData) {
    throw new Error('Incomplete diagnosis stream received.');
  }
  if (finalData.guest_quota?.session_id) {
    setStoredGuestSessionId(finalData.guest_quota.session_id);
  }
  return finalData;
}

/**
 * Re-localizes an existing diagnosis result without re-running vision models (<5ms)
 */
export async function relocalizeDiagnosis(diagnosis, langCode = 'en') {
  if (!diagnosis) return null;
  try {
    const response = await fetch(`${API_BASE_URL}/diagnose/relocalize`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ diagnosis, lang: langCode || 'en' })
    });
    if (response.ok) {
      return await response.json();
    }
  } catch (err) {
    console.warn('[client] Failed to relocalize diagnosis:', err);
  }
  return diagnosis;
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
 * Fetches soil-based and seasonal crop recommendations from backend
 */
export async function fetchCropRecommendations(params = {}) {
  const soil_texture = params.soil_texture || params.soilTexture || 'loamy';
  const state = params.state || 'Karnataka';
  const district = params.district || 'Bengaluru Rural';
  const planting_month = params.planting_month !== undefined ? params.planting_month : (params.plantingMonth !== undefined ? params.plantingMonth : null);
  const water_availability = params.water_availability || params.waterAvailability || 'limited';
  const lang = params.lang || 'en';
  const previous_crop = params.previous_crop || params.previousCrop || null;

  const response = await fetch(`${API_BASE_URL}/recommend-crops`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      soil_texture,
      state,
      district,
      planting_month,
      water_availability,
      lang,
      previous_crop
    })
  });
  if (!response.ok) {
    throw new Error(`Failed to fetch crop recommendations: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Sends a chat message to the virtual agricultural doctor with conversation history, optional voice audio,
 * image attachment (leaf/soil), scan target, and recent diagnosis context.
 */
export async function sendChatMessage(
  message,
  crop = 'Tomato',
  langCode = 'en',
  history = [],
  audioBase64 = null,
  imageBase64 = null,
  scanTarget = 'leaf',
  diagnosisContext = null
) {
  let response;
  try {
    const headers = { 'Content-Type': 'application/json' };
    const authHeaders = getAuthHeaders();
    if (authHeaders['Authorization']) {
      headers['Authorization'] = authHeaders['Authorization'];
    }
    response = await fetch(`${API_BASE_URL}/chat`, {
      method: 'POST',
      headers,
      credentials: 'include',
      body: JSON.stringify({
        message,
        crop,
        lang_code: langCode,
        history,
        audio_base64: audioBase64,
        image_base64: imageBase64,
        scan_target: scanTarget,
        diagnosis_context: diagnosisContext,
      }),
    });
  } catch (err) {
    throw handleNetworkError(err);
  }

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    if (response.status === 403 && (errorData.detail?.code === 'GUEST_SCAN_LIMIT_REACHED' || errorData.code === 'GUEST_SCAN_LIMIT_REACHED')) {
      const quotaErr = new Error(typeof errorData.detail === 'object' ? errorData.detail.message : (errorData.detail || 'Guest scan limit reached.'));
      quotaErr.code = 'GUEST_SCAN_LIMIT_REACHED';
      quotaErr.quota = errorData.detail || errorData;
      throw quotaErr;
    }
    throw new Error(errorData.detail || `Chat request failed: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Gemini Live Multimodal AI Video Call: Sends live camera frame snapshot + voice query
 */
export async function sendVideoFrameChat(
  frameBase64,
  query,
  crop = 'Tomato',
  langCode = 'en',
  history = [],
  scanTarget = 'leaf',
  options = {}
) {
  let response;
  try {
    const headers = { 'Content-Type': 'application/json' };
    const authHeaders = getAuthHeaders();
    if (authHeaders['Authorization']) {
      headers['Authorization'] = authHeaders['Authorization'];
    }
    response = await fetch(`${API_BASE_URL}/video-chat`, {
      method: 'POST',
      headers,
      credentials: 'include',
      signal: options?.signal,
      body: JSON.stringify({
        frame_base64: frameBase64,
        query: query || 'What do you observe on this foliage?',
        crop,
        lang_code: langCode,
        scan_target: scanTarget,
        history
      }),
    });
  } catch (err) {
    if (err?.name === 'AbortError') {
      throw err;
    }
    throw handleNetworkError(err);
  }

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    if (response.status === 403 && (errorData.detail?.code === 'GUEST_SCAN_LIMIT_REACHED' || errorData.code === 'GUEST_SCAN_LIMIT_REACHED')) {
      const quotaErr = new Error(typeof errorData.detail === 'object' ? errorData.detail.message : (errorData.detail || 'Guest scan limit reached.'));
      quotaErr.code = 'GUEST_SCAN_LIMIT_REACHED';
      quotaErr.quota = errorData.detail || errorData;
      throw quotaErr;
    }
    if (response.status === 429) {
      throw new Error('AI service limit reached. Please wait a few moments and try again.');
    }
    if (response.status === 504 || response.status === 503) {
      throw new Error('AI request timed out or service is temporarily unavailable. Please try again.');
    }
    throw new Error(errorData.detail || `Video chat request failed: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Fetches user scan history log with authenticated session token
 */
export async function fetchHistory(userId = null, lang = 'en') {
  let url = `${API_BASE_URL}/history?lang=${encodeURIComponent(lang || 'en')}`;
  if (userId) {
    url += `&user_id=${encodeURIComponent(userId)}`;
  }
  const response = await fetch(url, {
    headers: getAuthHeaders()
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    const err = new Error(errorData.detail || `Failed to fetch history: ${response.statusText}`);
    err.status = response.status;
    throw err;
  }
  return response.json();
}

/**
 * Fetches single diagnosis report with full treatment details
 */
export async function fetchScanReport(scanId, lang = 'en') {
  const url = `${API_BASE_URL}/history/${encodeURIComponent(scanId)}?lang=${encodeURIComponent(lang || 'en')}`;
  const response = await fetch(url, {
    headers: getAuthHeaders()
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Failed to fetch scan report: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Deletes a scan report owned by the authenticated farmer
 */
export async function deleteScan(scanId) {
  const url = `${API_BASE_URL}/history/${encodeURIComponent(scanId)}`;
  const response = await fetch(url, {
    method: 'DELETE',
    headers: getAuthHeaders()
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Failed to delete scan report: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Saves a completed Video Call or offline assessment report to the authenticated farmer's private history.
 * Idempotent via assessment_id so repeated Save clicks never duplicate records.
 */
export async function saveReportToHistory(reportPayload, lang = 'en') {
  const response = await fetch(`${API_BASE_URL}/history/save`, {
    method: 'POST',
    headers: getAuthHeaders(),
    credentials: 'include',
    body: JSON.stringify({
      ...reportPayload,
      lang: lang || 'en'
    })
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    const err = new Error(errorData.detail || `Failed to save report: ${response.statusText}`);
    err.status = response.status;
    throw err;
  }
  return response.json();
}

/**
 * Farmer signup (Account creation)
 */
/**
 * Farmer signup (Account creation)
 * Supports either an options object or positional parameters.
 */
export async function signupFarmer(nameOrData, phone = null, password = '', preferredLang = 'en', email = null) {
  let payload = {};
  if (typeof nameOrData === 'object' && nameOrData !== null) {
    payload = {
      name: (nameOrData.name || '').trim(),
      phone: (nameOrData.phone || '').trim(),
      email: nameOrData.email ? nameOrData.email.trim().toLowerCase() : null,
      password: nameOrData.password,
      preferred_lang: nameOrData.preferred_lang || nameOrData.preferredLang || 'en'
    };
  } else {
    payload = {
      name: (nameOrData || '').trim(),
      phone: (phone || '').trim(),
      email: email ? email.trim().toLowerCase() : null,
      password,
      preferred_lang: preferredLang || 'en'
    };
  }

  const response = await fetch(`${API_BASE_URL}/users/signup`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Signup failed with status ${response.status}`);
  }
  return response.json();
}

/**
 * Farmer login with Name or Mobile Number and Password
 */
export async function loginFarmer(identifierOrName, passwordOrPhone = '', preferredLang = 'en') {
  const payload = {
    preferred_lang: preferredLang
  };
  if (typeof identifierOrName === 'string') {
    payload.identifier = identifierOrName.trim();
  }
  if (passwordOrPhone) {
    payload.password = passwordOrPhone;
  }
  const response = await fetch(`${API_BASE_URL}/users/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Login failed with status ${response.status}`);
  }
  return response.json();
}

function getAuthHeaders(explicitToken = null) {
  const headers = { 'Content-Type': 'application/json' };
  if (explicitToken) {
    headers['Authorization'] = `Bearer ${explicitToken}`;
    return headers;
  }
  try {
    const saved = typeof sessionStorage !== 'undefined' ? sessionStorage.getItem('agriscan_farmer_session') : null;
    const parsed = saved ? JSON.parse(saved) : null;
    if (parsed?.access_token) {
      headers['Authorization'] = `Bearer ${parsed.access_token}`;
      return headers;
    }
    const persistent = typeof localStorage !== 'undefined' ? localStorage.getItem('agriscan_auth_user') : null;
    const parsedPersist = persistent ? JSON.parse(persistent) : null;
    if (parsedPersist?.access_token) {
      headers['Authorization'] = `Bearer ${parsedPersist.access_token}`;
    }
  } catch (_) {}
  return headers;
}

/**
 * Fetches currently authenticated farmer profile from /users/me (token-verified)
 */
export async function fetchCurrentFarmer(token = null) {
  const response = await fetch(`${API_BASE_URL}/users/me`, {
    headers: getAuthHeaders(token)
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    const err = new Error(errorData.detail || `Failed to verify session: ${response.statusText}`);
    err.status = response.status;
    throw err;
  }
  return response.json();
}

/**
 * Fetches farmer profile details
 */
export async function fetchFarmerProfile(userId, token = null) {
  const response = await fetch(`${API_BASE_URL}/users/profile/${encodeURIComponent(userId)}`, {
    headers: getAuthHeaders(token)
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Failed to fetch profile: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Updates farmer profile details (name, phone, birthdate, farm_description, preferred_lang)
 */
export async function updateFarmerProfile(userId, profileData, token = null) {
  const response = await fetch(`${API_BASE_URL}/users/profile/${encodeURIComponent(userId)}`, {
    method: 'PUT',
    headers: getAuthHeaders(token),
    body: JSON.stringify(profileData)
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Failed to update profile: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Changes farmer password
 */
export async function changeFarmerPassword(userId, currentPassword, newPassword, token = null) {
  const response = await fetch(`${API_BASE_URL}/users/change-password/${encodeURIComponent(userId)}`, {
    method: 'POST',
    headers: getAuthHeaders(token),
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword
    })
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Failed to change password: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Fetches authentic agricultural weather updates from live Open-Meteo API
 */
export async function fetchWeatherUpdates(district = null, crop = 'Tomato', lat = null, lng = null, lang = 'en', state = null, accuracy = null) {
  const params = new URLSearchParams();
  // When coordinates are supplied, omit district so backend reverse-geocodes device coordinates truthfully
  if (district && (lat === null || lat === undefined)) {
    params.append('district', district);
  }
  if (crop) params.append('crop', crop);
  if (lat !== null && lat !== undefined) params.append('lat', lat.toString());
  if (lng !== null && lng !== undefined) params.append('lng', lng.toString());
  if (accuracy !== null && accuracy !== undefined) params.append('accuracy', accuracy.toString());
  if (lang) params.append('lang', lang);
  if (state) params.append('state', state);

  let response;
  try {
    response = await fetch(`${API_BASE_URL}/weather?${params.toString()}`);
  } catch (err) {
    throw handleNetworkError(err);
  }

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Failed to fetch weather updates: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Checks physical and chemical tank-mix compatibility between pesticides, foliar fertilizers, and adjuvants
 */
export async function checkTankMixCompatibility(product1, product2, product3 = 'None', crop = 'Tomato') {
  const response = await fetch(`${API_BASE_URL}/tankmix/check`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      product1,
      product2,
      product3,
      crop
    })
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Tank-mix evaluation failed: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Fetches common fungicides, fertilizers, and insecticides for tank-mix presets
 */
export async function fetchTankMixCommonProducts() {
  const response = await fetch(`${API_BASE_URL}/tankmix/common-products`);
  if (!response.ok) {
    throw new Error(`Failed to fetch common products: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Fetches government agricultural schemes, subsidies, and welfare benefits
 */
export async function fetchGovernmentSchemes(category = 'all', query = '', state = 'all', lang = 'en') {
  const params = new URLSearchParams();
  if (category && category !== 'all') params.append('category', category);
  if (query) params.append('q', query);
  if (state && state !== 'all') params.append('state', state);
  if (lang) params.append('lang', lang);

  const response = await fetch(`${API_BASE_URL}/schemes?${params.toString()}`);
  if (!response.ok) {
    throw new Error(`Failed to fetch schemes: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Fetches category filters for government schemes
 */
export async function fetchSchemeCategories(lang = 'en') {
  const qs = lang ? `?lang=${encodeURIComponent(lang)}` : '';
  const response = await fetch(`${API_BASE_URL}/schemes/categories${qs}`);
  if (!response.ok) {
    throw new Error(`Failed to fetch scheme categories: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Fetches full details for a specific scheme
 */
export async function fetchSchemeDetails(schemeId, lang = 'en') {
  const qs = lang ? `?lang=${encodeURIComponent(lang)}` : '';
  const response = await fetch(`${API_BASE_URL}/schemes/${encodeURIComponent(schemeId)}${qs}`);
  if (!response.ok) {
    throw new Error(`Failed to fetch scheme details: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Fetches stage-by-stage growth calendar milestones for a crop
 */
export async function fetchCropGrowthStages(crop = 'Tomato', lang = 'en') {
  const response = await fetch(`${API_BASE_URL}/calendar/stages?crop=${encodeURIComponent(crop)}&lang=${encodeURIComponent(lang)}`);
  if (!response.ok) {
    throw new Error(`Failed to fetch growth stages: ${response.statusText}`);
  }
  return response.json();
}

/**
 * Calculates exact dynamic fertilizer quantities tailored to farm size and growth stage
 */
export async function calculateFertilizerDosage(crop, acres, stageId, method = 'drip', lang = 'en') {
  const response = await fetch(`${API_BASE_URL}/calendar/calculate-dosage`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      crop,
      acres: parseFloat(acres) || 1.0,
      stage_id: stageId,
      method,
      lang
    })
  });
  if (!response.ok) {
    throw new Error(`Failed to calculate dosage: ${response.statusText}`);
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

/**
 * Fetches current authoritative guest scan quota from FastAPI backend
 */
export async function fetchGuestQuota() {
  const headers = {};
  const authHeaders = getAuthHeaders();
  if (authHeaders['Authorization']) {
    headers['Authorization'] = authHeaders['Authorization'];
  }
  try {
    const response = await fetch(`${API_BASE_URL}/guest/quota`, {
      headers,
      credentials: 'include'
    });
    if (response.ok) {
      return await response.json();
    }
  } catch (err) {
    console.warn('[client] Failed to fetch guest quota:', err);
  }
  return {
    is_guest: true,
    scan_limit: 2,
    scans_used: 0,
    scans_remaining: 2,
    can_scan: true
  };
}

/**
 * Securely transfers guest diagnosis reports to authenticated farmer account with confirmed consent
 */
export async function claimGuestScans(confirmConsent = true) {
  try {
    const response = await fetch(`${API_BASE_URL}/guest/claim`, {
      method: 'POST',
      headers: getAuthHeaders(),
      credentials: 'include',
      body: JSON.stringify({ confirm_consent: Boolean(confirmConsent) })
    });
    if (response.ok) {
      return await response.json();
    }
  } catch (err) {
    console.warn('[client] Failed to claim guest scans:', err);
  }
  return { claimed_scans: 0, message: '' };
}
