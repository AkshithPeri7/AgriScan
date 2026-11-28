import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useApp } from '../context/AppContext';
import { fetchWeatherUpdates } from '../api/client';
import {
  getLocalizedSprayStatus,
  getLocalizedSprayWindowNote,
  getLocalizedAdvisory,
  getLocalizedWeatherMetric,
  getCropLocalizedName,
  getLocalizedState,
  getLocalizedDistrict,
  getLocalizedWeatherCondition,
  getLocalizedDayName,
  getLocalizedWindDirection
} from '../utils/localizedData';
import { getCropDisplayName } from '../utils/cropNames';
import SpeechButton from '../components/SpeechButton';
import {
  CloudSun,
  CloudRain,
  Sun,
  Cloud,
  Thermometer,
  Droplets,
  Wind,
  Gauge,
  AlertTriangle,
  ShieldAlert,
  ShieldCheck,
  CheckCircle2,
  Calendar,
  MapPin,
  RefreshCw,
  Sparkles,
  Info,
  Clock,
  Compass,
  Navigation,
  Check,
  AlertCircle
} from 'lucide-react';
import './Updates.css';

// Pre-curated list of major agricultural districts with verified coordinates
const AVAILABLE_DISTRICTS = [
  // Karnataka
  { key: 'bengaluru', name: 'Bengaluru Rural & Urban', state: 'Karnataka' },
  { key: 'mandya', name: 'Mandya', state: 'Karnataka' },
  { key: 'mysuru', name: 'Mysuru', state: 'Karnataka' },
  { key: 'belagavi', name: 'Belagavi', state: 'Karnataka' },
  { key: 'dharwad', name: 'Dharwad / Hubballi', state: 'Karnataka' },
  { key: 'shivamogga', name: 'Shivamogga', state: 'Karnataka' },
  { key: 'ballari', name: 'Ballari', state: 'Karnataka' },
  { key: 'kalaburagi', name: 'Kalaburagi', state: 'Karnataka' },
  { key: 'hassan', name: 'Hassan', state: 'Karnataka' },
  { key: 'kolar', name: 'Kolar', state: 'Karnataka' },
  { key: 'raichur', name: 'Raichur', state: 'Karnataka' },
  { key: 'tumakuru', name: 'Tumakuru', state: 'Karnataka' },
  { key: 'davangere', name: 'Davangere', state: 'Karnataka' },
  // Maharashtra
  { key: 'pune', name: 'Pune', state: 'Maharashtra' },
  { key: 'nashik', name: 'Nashik', state: 'Maharashtra' },
  { key: 'nagpur', name: 'Nagpur', state: 'Maharashtra' },
  { key: 'aurangabad', name: 'Chhatrapati Sambhajinagar', state: 'Maharashtra' },
  { key: 'kolhapur', name: 'Kolhapur', state: 'Maharashtra' },
  // Telangana
  { key: 'hyderabad', name: 'Hyderabad / Ranga Reddy', state: 'Telangana' },
  { key: 'warangal', name: 'Warangal', state: 'Telangana' },
  { key: 'nizamabad', name: 'Nizamabad', state: 'Telangana' },
  // Andhra Pradesh
  { key: 'vijayawada', name: 'Vijayawada / Krishna', state: 'Andhra Pradesh' },
  { key: 'visakhapatnam', name: 'Visakhapatnam', state: 'Andhra Pradesh' },
  { key: 'guntur', name: 'Guntur', state: 'Andhra Pradesh' },
  // Tamil Nadu
  { key: 'chennai', name: 'Chennai', state: 'Tamil Nadu' },
  { key: 'coimbatore', name: 'Coimbatore', state: 'Tamil Nadu' },
  { key: 'thanjavur', name: 'Thanjavur (Cauvery Delta)', state: 'Tamil Nadu' },
  // Kerala
  { key: 'thiruvananthapuram', name: 'Thiruvananthapuram', state: 'Kerala' },
  { key: 'kochi', name: 'Kochi / Ernakulam', state: 'Kerala' },
  { key: 'wayanad', name: 'Wayanad', state: 'Kerala' },
  // Gujarat
  { key: 'ahmedabad', name: 'Ahmedabad', state: 'Gujarat' },
  { key: 'surat', name: 'Surat', state: 'Gujarat' },
  // Punjab
  { key: 'ludhiana', name: 'Ludhiana', state: 'Punjab' },
  { key: 'amritsar', name: 'Amritsar', state: 'Punjab' },
  // Uttar Pradesh
  { key: 'lucknow', name: 'Lucknow', state: 'Uttar Pradesh' },
  { key: 'varanasi', name: 'Varanasi', state: 'Uttar Pradesh' },
  // West Bengal
  { key: 'kolkata', name: 'Kolkata', state: 'West Bengal' },
  { key: 'siliguri', name: 'Siliguri / Darjeeling', state: 'West Bengal' },
  // Odisha
  { key: 'bhubaneswar', name: 'Bhubaneswar', state: 'Odisha' },
  // Assam
  { key: 'guwahati', name: 'Guwahati / Kamrup', state: 'Assam' },
  // Delhi
  { key: 'delhi', name: 'NCR Delhi', state: 'Delhi' }
];

export default function Updates() {
  const { selectedCrop, selectedLang, t, cropsCatalog } = useApp();

  // Default district is Bengaluru (state capital & primary academic context), NOT Mandya
  const [activeDistrict, setActiveDistrict] = useState('bengaluru');
  const [activeCrop, setActiveCrop] = useState(selectedCrop || 'Tomato');
  const [customCoords, setCustomCoords] = useState(null); // { lat, lng, accuracy, isApproximate, label }
  const [weatherData, setWeatherData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [gpsStatus, setGpsStatus] = useState(null); // 'locating' | 'success' | 'denied'

  // Ref counter to prevent outdated asynchronous requests from replacing newer selections
  const reqIdRef = useRef(0);

  const loadData = useCallback(async (districtKey, cropName, coords = null) => {
    const thisRequestId = ++reqIdRef.current;
    setLoading(true);
    setError(null);
    try {
      const lat = coords?.lat || null;
      const lng = coords?.lng || null;
      const accuracy = coords?.accuracy || null;
      // When GPS coordinates are passed, pass null for districtKey so backend truthfully reverse-geocodes the coordinates
      const effectiveDistrict = (lat !== null && lng !== null) ? null : districtKey;

      const data = await fetchWeatherUpdates(
        effectiveDistrict,
        cropName,
        lat,
        lng,
        selectedLang,
        null,
        accuracy
      );

      // Guard against race conditions: if a newer request was dispatched, ignore this response
      if (thisRequestId !== reqIdRef.current) return;

      setWeatherData(data);
    } catch (err) {
      if (thisRequestId !== reqIdRef.current) return;
      console.warn('Live weather fetch failed:', err);
      const rawMsg = err?.message || '';
      const localizedFallback = t.weather_server_error_msg || 'Live weather service is currently unreachable. Please check connection and retry.';
      setError(!rawMsg || /cannot connect|agriscan server|failed to fetch|network|unreachable|load failed|timed out|unavailable/i.test(rawMsg) ? localizedFallback : rawMsg);
    } finally {
      if (thisRequestId === reqIdRef.current) {
        setLoading(false);
      }
    }
  }, [selectedLang]);

  useEffect(() => {
    loadData(activeDistrict, activeCrop, customCoords);
  }, [activeDistrict, activeCrop, customCoords, loadData]);

  // Handle Manual District Selection
  const handleDistrictChange = (e) => {
    const key = e.target.value;
    if (!key) return;
    setActiveDistrict(key);
    setCustomCoords(null);
    setGpsStatus(null);
  };

  // Handle Crop Focus Change
  const handleCropChange = (cropName) => {
    setActiveCrop(cropName);
  };

  // Handle Device GPS Geolocation
  const handleRequestGPSLocation = () => {
    if (!navigator.geolocation) {
      alert(t.gps_unsupported || 'Geolocation is not supported by your browser.');
      return;
    }
    setGpsStatus('locating');
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const lat = pos.coords.latitude;
        const lng = pos.coords.longitude;
        const accuracy = pos.coords.accuracy || 0; // reported in meters
        const isApproximate = accuracy > 500; // Desktop Wi-Fi/IP location is approximate

        const coordsObj = {
          lat,
          lng,
          accuracy,
          isApproximate,
          timestamp: pos.timestamp,
          label: isApproximate
            ? `Approximate (±${Math.round(accuracy > 1000 ? accuracy / 1000 : accuracy)}${accuracy > 1000 ? 'km' : 'm'})`
            : `GPS (±${Math.round(accuracy)}m)`
        };

        setCustomCoords(coordsObj);
        setGpsStatus('success');
      },
      (err) => {
        console.warn('GPS location request denied or failed:', err);
        setGpsStatus('denied');
        setTimeout(() => setGpsStatus(null), 6000);
      },
      {
        timeout: 10000,
        enableHighAccuracy: true,
        maximumAge: 0 // Explicit fresh-location request, never reuse stale cached coordinates
      }
    );
  };

  // Localized display values reactively derived from canonical codes & selectedLang
  const localizedDistrictName =
    getLocalizedDistrict(weatherData?.location?.district, selectedLang) ||
    weatherData?.location?.district ||
    t.selected_district ||
    'Selected District';
  const localizedStateName =
    getLocalizedState(weatherData?.location?.state, selectedLang) ||
    weatherData?.location?.state ||
    getLocalizedState('India', selectedLang);
  const localizedConditionMain =
    getLocalizedWeatherCondition(
      weatherData?.current?.condition_code || weatherData?.current?.condition,
      selectedLang
    ) ||
    weatherData?.current?.condition ||
    '';
  const localizedSprayStatus = getLocalizedSprayStatus(weatherData?.rain_forecast?.spray_viability, selectedLang);

  // Format date in active language locale when timestamp available
  let formattedDateLabel = weatherData?.location?.date_str || '';
  if (weatherData?.last_updated && selectedLang !== 'en') {
    try {
      formattedDateLabel = new Intl.DateTimeFormat(`${selectedLang}-IN`, {
        weekday: 'long',
        month: 'long',
        day: 'numeric',
        year: 'numeric'
      }).format(new Date(weatherData.last_updated));
    } catch {
      formattedDateLabel = weatherData?.location?.date_str || '';
    }
  }

  // Build audio summary for SpeechButton (Truthful weather update in active language)
  const weatherSummarySpeech = weatherData?.location && weatherData?.current && weatherData?.rain_forecast
    ? (t.weather_speech_template || 'Weather update for {district}, {state}. Current temperature is {temp} degrees Celsius with {condition}. Relative humidity is {humidity} percent, and rain probability is {rain} percent. Wind speed is {wind} kilometers per hour. Spray window status is {spray}.')
        .replace('{district}', localizedDistrictName)
        .replace('{state}', localizedStateName)
        .replace('{temp}', String(weatherData.current.temp_c ?? 25))
        .replace('{condition}', localizedConditionMain)
        .replace('{humidity}', String(weatherData.current.humidity_pct ?? 60))
        .replace('{rain}', String(weatherData.rain_forecast.chance_pct ?? 0))
        .replace('{wind}', String(weatherData.current.wind_kmh ?? 10))
        .replace('{spray}', localizedSprayStatus)
    : '';

  return (
    <div className="updates-screen container">
      {/* Header Bar */}
      <header className="updates-header-card card">
        <div className="updates-header-top">
          <div className="updates-header-left">
            <div className="updates-badge">
              <CloudSun size={15} />
              <span>{t.updates_eyebrow || 'Agro-Climate Intelligence'}</span>
            </div>
            <h1 className="updates-page-title">{t.updates_title || 'Live Weather & Farm Advisory'}</h1>
            <p className="updates-page-desc">
              {t.updates_subtitle || 'Authentic meteorological readings powered by Open-Meteo, spray window viability, hourly forecasts, and localized field precautions.'}
            </p>

            {/* Provider Provenance & Location Source Badge */}
            <div className="provider-provenance-strip">
              <span className="live-dot" />
              <span>
                <strong>{t.weather_live_label || 'Live Weather:'}</strong> {t.weather_powered_by_openmeteo || 'Powered by Open-Meteo API'} ({weatherData?.is_cached ? (t.weather_cached || 'Cached') : (t.weather_direct_obs || 'Direct Observation')})
              </span>
              {customCoords ? (
                customCoords.isApproximate ? (
                  <span className="gps-active-badge approximate" title={`Reported Accuracy: ±${Math.round(customCoords.accuracy)} meters`}>
                    <Compass size={12} /> {t.approx_location_badge || 'Approximate Device Location'} (±{Math.round(customCoords.accuracy > 1000 ? customCoords.accuracy / 1000 : customCoords.accuracy)}{customCoords.accuracy > 1000 ? 'km' : 'm'})
                  </span>
                ) : (
                  <span className="gps-active-badge" title={`Reported Accuracy: ±${Math.round(customCoords.accuracy)} meters`}>
                    <Navigation size={12} /> {t.device_gps_badge || 'Device Location'}
                  </span>
                )
              ) : (
                <span className="manual-active-badge">
                  <MapPin size={12} /> {t.manual_location_badge || 'Manual Selection'}
                </span>
              )}
            </div>

            {/* Approximate Desktop Geolocation Helper Tip */}
            {customCoords?.isApproximate && (
              <div className="approx-location-banner">
                <Info size={14} className="text-amber" />
                <span>
                  {t.approx_location_notice || 'Desktop browsers estimate position via network Wi-Fi/IP. If this differs from your farm, choose your district manually from the dropdown.'}
                </span>
              </div>
            )}
          </div>

          <div className="updates-header-controls">
            {/* Manual District Dropdown */}
            <div className="district-select-wrapper">
              <MapPin size={16} className="district-icon" />
              <select
                className="district-select"
                value={customCoords ? '' : activeDistrict}
                onChange={handleDistrictChange}
                aria-label={t.select_district_label || 'Select Agricultural District'}
              >
                {customCoords && <option value="">{t.using_device_location || 'Using Device Location'}</option>}
                <optgroup label={getLocalizedState('Karnataka', selectedLang)}>
                  {AVAILABLE_DISTRICTS.filter((d) => d.state === 'Karnataka').map((d) => (
                    <option key={d.key} value={d.key}>{getLocalizedDistrict(d.name, selectedLang)}</option>
                  ))}
                </optgroup>
                <optgroup label={getLocalizedState('Maharashtra', selectedLang)}>
                  {AVAILABLE_DISTRICTS.filter((d) => d.state === 'Maharashtra').map((d) => (
                    <option key={d.key} value={d.key}>{getLocalizedDistrict(d.name, selectedLang)}</option>
                  ))}
                </optgroup>
                <optgroup label={`${getLocalizedState('Telangana', selectedLang)} & ${getLocalizedState('Andhra Pradesh', selectedLang)}`}>
                  {AVAILABLE_DISTRICTS.filter((d) => d.state === 'Telangana' || d.state === 'Andhra Pradesh').map((d) => (
                    <option key={d.key} value={d.key}>{getLocalizedDistrict(d.name, selectedLang)} ({getLocalizedState(d.state, selectedLang)})</option>
                  ))}
                </optgroup>
                <optgroup label={`${getLocalizedState('Tamil Nadu', selectedLang)} & ${getLocalizedState('Kerala', selectedLang)}`}>
                  {AVAILABLE_DISTRICTS.filter((d) => d.state === 'Tamil Nadu' || d.state === 'Kerala').map((d) => (
                    <option key={d.key} value={d.key}>{getLocalizedDistrict(d.name, selectedLang)} ({getLocalizedState(d.state, selectedLang)})</option>
                  ))}
                </optgroup>
                <optgroup label={t.weather_state_group_other || 'Other States'}>
                  {AVAILABLE_DISTRICTS.filter((d) => !['Karnataka', 'Maharashtra', 'Telangana', 'Andhra Pradesh', 'Tamil Nadu', 'Kerala'].includes(d.state)).map((d) => (
                    <option key={d.key} value={d.key}>{getLocalizedDistrict(d.name, selectedLang)} ({getLocalizedState(d.state, selectedLang)})</option>
                  ))}
                </optgroup>
              </select>
            </div>

            {/* GPS Geolocation Button */}
            <button
              type="button"
              className={`gps-btn ${customCoords ? 'active' : ''}`}
              onClick={handleRequestGPSLocation}
              disabled={gpsStatus === 'locating'}
              title={t.use_gps_title || 'Acquire Device Location'}
            >
              <Navigation size={15} className={gpsStatus === 'locating' ? 'spin' : ''} />
              <span>{gpsStatus === 'locating' ? (t.locating_btn || 'Locating...') : (t.use_gps_btn || 'Use GPS')}</span>
            </button>

            {/* Refresh Button */}
            <button
              type="button"
              className="refresh-btn"
              onClick={() => loadData(customCoords ? null : activeDistrict, activeCrop, customCoords)}
              disabled={loading}
              title={t.refresh_btn || 'Refresh Live Weather'}
            >
              <RefreshCw size={15} className={loading ? 'spin' : ''} />
              <span>{t.refresh_btn || 'Refresh'}</span>
            </button>

            {/* Audio Speech Readout (Correctly labeled for weather updates) */}
            {weatherSummarySpeech && (
              <SpeechButton 
                textToRead={weatherSummarySpeech}
                label={t.listen_weather_audio || 'Listen to Weather Update'}
                title={t.listen_weather_audio || 'Listen to Weather Update'} 
              />
            )}
          </div>
        </div>

        {/* GPS Denied Notice */}
        {gpsStatus === 'denied' && (
          <div className="gps-denied-notice">
            <AlertCircle size={14} />
            <span>{t.gps_denied_msg || 'Location permission denied or unavailable. Please select your agricultural district manually from the dropdown.'}</span>
          </div>
        )}

        {/* Crop Focus Selector Bar */}
        <div className="crop-focus-bar">
          <span className="crop-focus-label">{t.focus_crop || 'Focus Crop:'}</span>
          <div className="crop-focus-chips">
            {cropsCatalog.map((c) => (
              <button
                key={c.id}
                type="button"
                className={`crop-focus-pill ${activeCrop === c.name ? 'active' : ''}`}
                onClick={() => handleCropChange(c.name)}
              >
                <span>{c.icon}</span>
                <span>{getCropDisplayName(c.name, selectedLang)}</span>
              </button>
            ))}
          </div>
        </div>
      </header>

      {/* Loading Skeleton State (Never leave section blank during fetch) */}
      {loading && !weatherData && (
        <div className="weather-skeleton-container" aria-label="Loading live weather data">
          <div className="skeleton-hero card">
            <div className="skeleton-line shimmer title-line" />
            <div className="skeleton-row">
              <div className="skeleton-box shimmer temp-box" />
              <div className="skeleton-box shimmer cond-box" />
            </div>
            <div className="skeleton-pills-row">
              <div className="skeleton-pill shimmer" />
              <div className="skeleton-pill shimmer" />
              <div className="skeleton-pill shimmer" />
            </div>
          </div>

          <div className="metrics-grid">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="skeleton-metric card">
                <div className="skeleton-line shimmer header-line" />
                <div className="skeleton-box shimmer val-box" />
                <div className="skeleton-line shimmer bar-line" />
              </div>
            ))}
          </div>

          <div className="skeleton-forecast card">
            <div className="skeleton-line shimmer header-line" />
            <div className="skeleton-forecast-row">
              {[1, 2, 3, 4, 5, 6].map((i) => (
                <div key={i} className="skeleton-forecast-col shimmer" />
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Background Updating Indicator (when refreshing already loaded data) */}
      {loading && weatherData && (
        <div className="weather-updating-pill">
          <RefreshCw size={14} className="spin" />
          <span>{t.updating_live_weather || 'Refreshing live meteorological readings...'}</span>
        </div>
      )}

      {/* Error / Outage State */}
      {error && !weatherData && (
        <div className="weather-error-card card">
          <AlertTriangle size={36} className="text-rust" />
          <h3>{t.weather_unavailable_title || 'Live Weather Unavailable'}</h3>
          <p>{error}</p>
          <button
            type="button"
            className="btn-primary"
            onClick={() => loadData(customCoords ? null : activeDistrict, activeCrop, customCoords)}
          >
            <RefreshCw size={15} />
            <span>{t.retry_connection_btn || 'Retry Connection'}</span>
          </button>
        </div>
      )}

      {weatherData && (
        <>
          {/* Hero Climate Overview */}
          <section className="hero-weather-card card">
            <div className="hero-weather-main">
              <div className="weather-temp-block">
                <span className="weather-temp-value">
                  {weatherData.current?.temp_c != null ? `${Math.round(weatherData.current.temp_c)}°C` : '--°C'}
                </span>
                <div className="weather-temp-meta">
                  <span className="weather-temp-sub">
                    {t.feels_like || 'Feels like'} {weatherData.current?.feels_like_c != null ? `${Math.round(weatherData.current.feels_like_c)}°C` : '--'}
                  </span>
                  <span className="weather-temp-range">
                    {t.weather_high || 'High'}: {weatherData.current?.temp_high_c != null ? `${weatherData.current.temp_high_c}°C` : '--'} • {t.weather_low || 'Low'}: {weatherData.current?.temp_low_c != null ? `${weatherData.current.temp_low_c}°C` : '--'}
                  </span>
                </div>
              </div>

              <div className="weather-condition-block">
                <div className="weather-condition-icon-box">
                  {(weatherData.rain_forecast?.chance_pct ?? 0) >= 50 ? (
                    <CloudRain size={44} className="text-blue" />
                  ) : (weatherData.current?.humidity_pct ?? 0) > 75 ? (
                    <CloudSun size={44} className="text-amber" />
                  ) : (
                    <Sun size={44} className="text-gold" />
                  )}
                </div>
                <div className="weather-condition-text">
                  <span className="condition-main">{localizedConditionMain}</span>
                  <span className="condition-location">
                    <MapPin size={13} /> {localizedDistrictName}, {localizedStateName}
                  </span>
                  <span className="condition-date">
                    <Clock size={12} /> {formattedDateLabel} • {t.weather_observation_label || 'Observation:'} {weatherData.observation_time && weatherData.observation_time !== 'Real-time' ? weatherData.observation_time : (t.weather_realtime || 'Real-time')}
                  </span>
                </div>
              </div>
            </div>

            {/* Key Indicators Badges */}
            <div className="hero-weather-badges">
              <div className={`status-pill ${(weatherData.rain_forecast?.chance_pct ?? 0) >= 50 ? 'danger' : 'success'}`}>
                <CloudRain size={14} />
                <span>{t.rain_chance || 'Rain Chance'}: {weatherData.rain_forecast?.chance_pct ?? 0}%</span>
              </div>

              <div className={`status-pill ${(weatherData.current?.humidity_pct ?? 0) >= 75 ? 'danger' : 'info'}`}>
                <Droplets size={14} />
                <span>{t.humidity_label || 'Humidity'}: {weatherData.current?.humidity_pct ?? 0}%</span>
              </div>

              <div className={`status-pill ${weatherData.rain_forecast?.spray_viability === 'Favorable' ? 'success' : 'warning'}`}>
                <ShieldAlert size={14} />
                <span>{t.spray_window_title || 'Spray Window'}: {getLocalizedSprayStatus(weatherData.rain_forecast?.spray_viability, selectedLang)}</span>
              </div>
            </div>
          </section>

          {/* Core Weather & Climate Metrics Grid */}
          <section className="metrics-grid">
            {/* Metric 1: Rain & Precipitation */}
            <div className="metric-card card">
              <div className="metric-header">
                <div className="metric-icon-box rain">
                  <CloudRain size={20} />
                </div>
                <span className="metric-title">{t.weather_rain_precip_title || 'Rain & Precipitation'}</span>
              </div>

              <div className="metric-body">
                <div className="metric-primary-val">
                  {weatherData.rain_forecast?.chance_pct ?? 0}%
                  <span className="metric-unit">{t.weather_chance_unit || 'Chance'}</span>
                </div>

                <div className="metric-progress-bar">
                  <div
                    className="metric-progress-fill rain-fill"
                    style={{ width: `${weatherData.rain_forecast?.chance_pct ?? 0}%` }}
                  />
                </div>

                <p className="metric-subtext">
                  <strong>{t.expected_rain || 'Expected Rain'}:</strong> {weatherData.rain_forecast?.expected_amount_mm ?? 0} mm
                </p>
                <div className={`metric-tag ${(weatherData.rain_forecast?.chance_pct ?? 0) >= 40 ? 'warning' : 'success'}`}>
                  <Clock size={12} />
                  <span>{getLocalizedSprayWindowNote(weatherData.rain_forecast?.chance_pct, weatherData.current?.wind_kmh, selectedLang) || weatherData.rain_forecast?.spray_window_note || 'Inspect canopy moisture.'}</span>
                </div>
              </div>
            </div>

            {/* Metric 2: Humidity & Fungal Risk */}
            <div className="metric-card card">
              <div className="metric-header">
                <div className="metric-icon-box humidity">
                  <Droplets size={20} />
                </div>
                <span className="metric-title">{t.weather_rel_humidity_title || 'Relative Humidity'}</span>
              </div>

              <div className="metric-body">
                <div className="metric-primary-val">
                  {weatherData.current?.humidity_pct ?? 0}%
                  <span className="metric-unit">{t.weather_humidity_rh_unit || 'RH'}</span>
                </div>

                <div className="metric-progress-bar">
                  <div
                    className="metric-progress-fill humidity-fill"
                    style={{ width: `${weatherData.current?.humidity_pct ?? 0}%` }}
                  />
                </div>

                <p className="metric-subtext">
                  <strong>{getLocalizedWeatherMetric('dew_point', selectedLang) || 'Dew Point'}:</strong> {weatherData.current?.dew_point_c ?? '--'}°C
                </p>
                <div className={`metric-tag ${(weatherData.current?.humidity_pct ?? 0) >= 75 ? 'danger' : 'info'}`}>
                  <ShieldAlert size={12} />
                  <span>
                    {(weatherData.current?.humidity_pct ?? 0) >= 75
                      ? (getLocalizedWeatherMetric('high_fungal_risk', selectedLang) || 'High Fungal Spore Pressure (>75% RH)')
                      : (getLocalizedWeatherMetric('moderate_dry_foliar', selectedLang) || 'Moderate / Dry Foliar Microclimate')}
                  </span>
                </div>
              </div>
            </div>

            {/* Metric 3: Wind & Drift Control */}
            <div className="metric-card card">
              <div className="metric-header">
                <div className="metric-icon-box wind">
                  <Wind size={20} />
                </div>
                <span className="metric-title">{getLocalizedWeatherMetric('wind_drift_title', selectedLang) || 'Wind & Spray Drift'}</span>
              </div>

              <div className="metric-body">
                <div className="metric-primary-val">
                  {weatherData.current?.wind_kmh ?? 0}
                  <span className="metric-unit">{t.weather_wind_unit || 'km/h'}</span>
                </div>

                <div className="metric-progress-bar">
                  <div
                    className="metric-progress-fill wind-fill"
                    style={{ width: `${Math.min(100, ((weatherData.current?.wind_kmh ?? 0) / 35) * 100)}%` }}
                  />
                </div>

                <p className="metric-subtext">
                  <strong>{getLocalizedWeatherMetric('direction_label', selectedLang) || 'Direction'}:</strong> {getLocalizedWindDirection(weatherData.current?.wind_direction, selectedLang) || (t.calm_label || 'Calm')} • {t.weather_pressure_label || 'Pressure'}: {weatherData.current?.pressure_hpa ?? 1013} hPa
                </p>
                <div className={`metric-tag ${(weatherData.current?.wind_kmh ?? 0) > 15 ? 'warning' : 'success'}`}>
                  <Compass size={12} />
                  <span>{(weatherData.current?.wind_kmh ?? 0) > 15 ? (getLocalizedWeatherMetric('drift_caution', selectedLang) || 'Drift Caution (>15 km/h)') : (getLocalizedWeatherMetric('safe_application', selectedLang) || 'Calm / Safe for Application')}</span>
                </div>
              </div>
            </div>

            {/* Metric 4: UV Index & Sunshine */}
            <div className="metric-card card">
              <div className="metric-header">
                <div className="metric-icon-box soil">
                  <Gauge size={20} />
                </div>
                <span className="metric-title">{getLocalizedWeatherMetric('solar_uv_title', selectedLang) || 'Solar & UV Intensity'}</span>
              </div>

              <div className="metric-body">
                <div className="metric-primary-val">
                  {weatherData.current?.uv_index ?? 0}
                  <span className="metric-unit">{t.weather_uv_unit || 'UV Index'}</span>
                </div>

                <div className="metric-progress-bar">
                  <div
                    className="metric-progress-fill soil-fill"
                    style={{ width: `${Math.min(100, ((weatherData.current?.uv_index ?? 0) / 12) * 100)}%` }}
                  />
                </div>

                <p className="metric-subtext">
                  <strong>{getLocalizedWeatherMetric('solar_intensity_label', selectedLang) || 'Solar Intensity'}:</strong> {(weatherData.current?.uv_index ?? 0) >= 8 ? (t.weather_solar_very_high || 'Very High') : ((weatherData.current?.uv_index ?? 0) >= 6 ? (t.weather_solar_high || 'High') : (t.weather_solar_moderate || 'Moderate'))}
                </p>
                <div className="metric-tag success">
                  <CheckCircle2 size={12} />
                  <span>{getLocalizedWeatherMetric('adequate_radiation', selectedLang) || 'Adequate Photosynthetic Radiation'}</span>
                </div>
              </div>
            </div>
          </section>

          {/* Hourly Weather Forecast Strip */}
          {weatherData.hourly_forecast && weatherData.hourly_forecast.length > 0 && (
            <section className="updates-section card">
              <div className="section-title-row">
                <div className="section-title-left">
                  <Clock size={18} className="text-leaf" />
                  <h2 className="section-heading">{t.hourly_forecast_heading || 'Hourly Forecast (Open-Meteo Model)'}</h2>
                </div>
                <span className="section-badge-counter">{t.modeled_trend || 'NWP Modeled'}</span>
              </div>

              <div className="hourly-forecast-scroll">
                {weatherData.hourly_forecast.map((hf, idx) => (
                  <div key={idx} className="hourly-card">
                    <span className="hourly-time">{hf.time}</span>
                    <div className="hourly-icon">
                      {hf.rain_chance_pct > 40 ? <CloudRain size={22} className="text-blue" /> : <Sun size={22} className="text-gold" />}
                    </div>
                    <strong className="hourly-temp">{hf.temp_c}°C</strong>
                    <span className="hourly-rain">🌧️ {hf.rain_chance_pct}%</span>
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* 7-Day Agricultural Weather Forecast */}
          {weatherData.daily_forecast && weatherData.daily_forecast.length > 0 && (
            <section className="updates-section card">
              <div className="section-title-row">
                <div className="section-title-left">
                  <Calendar size={18} className="text-leaf" />
                  <h2 className="section-heading">{t.daily_forecast_heading || '7-Day Farming Weather Forecast (Open-Meteo Model)'}</h2>
                </div>
                <span className="section-badge-counter">{t.modeled_7day || '7-Day Outlook'}</span>
              </div>

              <div className="daily-forecast-grid">
                {weatherData.daily_forecast.map((df, idx) => (
                  <div key={idx} className="daily-forecast-card">
                    <span className="daily-day">{getLocalizedDayName(df.day, selectedLang)}</span>
                    <span className="daily-date">{df.date.slice(5)}</span>
                    <div className="daily-icon">
                      {df.rain_chance_pct > 40 ? <CloudRain size={24} className="text-blue" /> : <CloudSun size={24} className="text-amber" />}
                    </div>
                    <div className="daily-temps">
                      <span className="temp-high">{df.temp_max_c}°</span>
                      <span className="temp-low">{df.temp_min_c}°</span>
                    </div>
                    <span className="daily-rain-chance">🌧️ {df.rain_chance_pct}%</span>
                    <span className="daily-cond-text">{getLocalizedWeatherCondition(df.condition_code || df.condition_name, selectedLang)}</span>
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* Actionable Agronomic Guidance */}
          <section className="updates-section">
            <div className="section-title-row">
              <div className="section-title-left">
                <Sparkles size={20} className="text-leaf" />
                <h2 className="section-heading">
                  {t.general_advisory_heading || 'General Agricultural Weather Advisory for'} {getCropLocalizedName(activeCrop, selectedLang)}
                </h2>
              </div>
              <span className="section-badge-tip">{t.field_guidance || 'Field Guidance'}</span>
            </div>

            <div className="suggestions-grid">
              {(weatherData.suggestions || []).map((sug, idx) => {
                const localizedSug = getLocalizedAdvisory(
                  sug,
                  selectedLang,
                  activeCrop,
                  weatherData.current?.humidity_pct,
                  weatherData.rain_forecast?.chance_pct
                );

                return (
                  <div key={idx} className="suggestion-card card">
                    <div className="suggestion-card-top">
                      <span className="suggestion-category">{localizedSug.category}</span>
                      <span className="suggestion-pill">{localizedSug.badge}</span>
                    </div>

                    <h3 className="suggestion-title">{localizedSug.title}</h3>
                    <p className="suggestion-detail">{localizedSug.detail}</p>

                    <div className="suggestion-footer">
                      <Clock size={14} className="text-leaf" />
                      <span className="suggestion-timing">{t.timing_label || 'Timing'}: <strong>{localizedSug.timing}</strong></span>
                    </div>
                  </div>
                );
              })}
            </div>
          </section>

          {/* Legal / Agronomic Disclaimer & Spray Safeguard */}
          <footer className="weather-footer-disclaimer">
            <Info size={16} />
            <div>
              <p>
                <strong>{t.weather_data_provenance_title || 'Data Provenance & Scientific Notice:'}</strong> {t.weather_data_provenance_body || 'Current weather and hourly/daily forecasts are powered by Open-Meteo numerical weather prediction (NWP) models.'}
              </p>
              <p style={{ marginTop: '4px', fontSize: '0.78rem', color: 'var(--ink-secondary)' }}>
                <strong>{t.weather_spray_safeguard_title || 'Spray Safeguard Notice:'}</strong> {t.weather_spray_safeguard_body || 'Modeled forecasts and viability indicators are for informational field planning only and do not authorize pesticide application. Never apply unverified chemical mixtures based solely on weather forecasts. Always inspect ground canopy moisture and follow official Raitha Samparka Kendra (RSK) written bulletins.'}
              </p>
            </div>
          </footer>
        </>
      )}
    </div>
  );
}
