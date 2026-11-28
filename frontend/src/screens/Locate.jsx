import React, { useState, useEffect, useRef } from 'react';
import { useApp } from '../context/AppContext';
import { fetchNearbyDealers } from '../api/client';
import {
  getLocalizedDealerType,
  getLocalizedDistrict,
  getLocalizedState,
  getDistrictSearchTokens
} from '../utils/localizedData';
import {
  MapPin,
  Phone,
  Navigation,
  Compass,
  Building2,
  RefreshCw,
  Search,
  ExternalLink,
  CheckCircle2,
  X
} from 'lucide-react';
import L from 'leaflet';
import './Locate.css';

// Fix Leaflet icon paths in Vite build
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

// Authentic baseline dealers across Karnataka districts
const ACCURATE_SEED_DEALERS = [
  {
    id: 1,
    name: 'Raitha Samparka Kendra (RSK) - Yelahanka',
    dealer_type: 'Raitha Samparka Kendra',
    address: 'Near Old Bus Stand, Yelahanka Main Road',
    district: 'Bengaluru Urban',
    state: 'Karnataka',
    phone: '+91 80 2856 1204',
    lat: 13.1007,
    lng: 77.5963
  },
  {
    id: 2,
    name: 'Krishi Vigyan Kendra (KVK) - UAS Bengaluru',
    dealer_type: 'Krishi Vigyan Kendra',
    address: 'GKVK Campus, Bellary Road, Bengaluru',
    district: 'Bengaluru Urban',
    state: 'Karnataka',
    phone: '+91 80 2363 6826',
    lat: 13.0768,
    lng: 77.5753
  },
  {
    id: 3,
    name: 'Karnataka Agro Chemicals & Seeds',
    dealer_type: 'Certified Agro-Dealer',
    address: 'APMC Yard, Shop #14, Yeshwanthpur',
    district: 'Bengaluru Urban',
    state: 'Karnataka',
    phone: '+91 94481 22341',
    lat: 13.0238,
    lng: 77.5519
  },
  {
    id: 4,
    name: 'Raitha Samparka Kendra (RSK) - Mandya',
    dealer_type: 'Raitha Samparka Kendra',
    address: 'Taluk Office Road, Mandya City',
    district: 'Mandya',
    state: 'Karnataka',
    phone: '+91 8232 224018',
    lat: 12.5234,
    lng: 76.8967
  },
  {
    id: 5,
    name: 'Krishi Vigyan Kendra (KVK) - V.C. Farm',
    dealer_type: 'Krishi Vigyan Kendra',
    address: 'Zonal Agricultural Research Station, VC Farm, Mandya',
    district: 'Mandya',
    state: 'Karnataka',
    phone: '+91 8232 274030',
    lat: 12.5732,
    lng: 76.8421
  },
  {
    id: 6,
    name: 'Cauvery Kisan Seva Kendra',
    dealer_type: 'Certified Agro-Dealer',
    address: 'M.C. Road, Opp. APMC Market, Mandya',
    district: 'Mandya',
    state: 'Karnataka',
    phone: '+91 98452 77102',
    lat: 12.5280,
    lng: 76.9012
  },
  {
    id: 7,
    name: 'Raitha Samparka Kendra (RSK) - Mysuru South',
    dealer_type: 'Raitha Samparka Kendra',
    address: 'Kadur-Mangalore Road, Saraswathipuram, Mysuru',
    district: 'Mysuru',
    state: 'Karnataka',
    phone: '+91 821 241 9302',
    lat: 12.3051,
    lng: 76.6432
  },
  {
    id: 8,
    name: 'Krishi Vigyan Kendra (KVK) - Suttur',
    dealer_type: 'Krishi Vigyan Kendra',
    address: 'JSS MVP Campus, Suttur, Nanjangud Taluk, Mysuru',
    district: 'Mysuru',
    state: 'Karnataka',
    phone: '+91 8221 232218',
    lat: 12.2215,
    lng: 76.8391
  },
  {
    id: 9,
    name: 'Chamundi Agro Agency & Bio-Inputs',
    dealer_type: 'Certified Agro-Dealer',
    address: 'Santhepet Market, Sayyaji Rao Road, Mysuru',
    district: 'Mysuru',
    state: 'Karnataka',
    phone: '+91 98860 34112',
    lat: 12.3120,
    lng: 76.6540
  },
  {
    id: 10,
    name: 'Raitha Samparka Kendra (RSK) - Belagavi',
    dealer_type: 'Raitha Samparka Kendra',
    address: 'Club Road, Near Deputy Commissioner Office, Belagavi',
    district: 'Belagavi',
    state: 'Karnataka',
    phone: '+91 831 240 7215',
    lat: 15.8497,
    lng: 74.4977
  },
  {
    id: 11,
    name: 'Krishi Vigyan Kendra (KVK) - Mattikopp',
    dealer_type: 'Krishi Vigyan Kendra',
    address: 'Bailhongal Taluk, Belagavi District',
    district: 'Belagavi',
    state: 'Karnataka',
    phone: '+91 8288 234120',
    lat: 15.7142,
    lng: 74.6512
  },
  {
    id: 12,
    name: 'Raitha Samparka Kendra (RSK) - Hassan',
    dealer_type: 'Raitha Samparka Kendra',
    address: 'B.M. Road, Near Mini Vidhana Soudha, Hassan',
    district: 'Hassan',
    state: 'Karnataka',
    phone: '+91 8172 268401',
    lat: 13.0033,
    lng: 76.1004
  },
  {
    id: 13,
    name: 'Krishi Vigyan Kendra (KVK) - Kandali',
    dealer_type: 'Krishi Vigyan Kendra',
    address: 'Agricultural Research Station, Kandali, Hassan',
    district: 'Hassan',
    state: 'Karnataka',
    phone: '+91 8172 256240',
    lat: 13.0211,
    lng: 76.0821
  },
  {
    id: 14,
    name: 'Raitha Samparka Kendra (RSK) - Tumakuru',
    dealer_type: 'Raitha Samparka Kendra',
    address: 'Ashoka Road, Mandipet, Tumakuru',
    district: 'Tumakuru',
    state: 'Karnataka',
    phone: '+91 816 227 8219',
    lat: 13.3392,
    lng: 77.1015
  },
  {
    id: 15,
    name: 'Krishi Vigyan Kendra (KVK) - Hirehalli',
    dealer_type: 'Krishi Vigyan Kendra',
    address: 'NH-48, Hirehalli Post, Tumakuru',
    district: 'Tumakuru',
    state: 'Karnataka',
    phone: '+91 816 224 3214',
    lat: 13.2541,
    lng: 77.1822
  }
];

// Helper to compute haversine distance
function computeHaversineDistance(lat1, lon1, lat2, lon2) {
  const R = 6371; // Earth radius in km
  const dLat = ((lat2 - lat1) * Math.PI) / 180;
  const dLon = ((lon2 - lon1) * Math.PI) / 180;
  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos((lat1 * Math.PI) / 180) *
      Math.cos((lat2 * Math.PI) / 180) *
      Math.sin(dLon / 2) *
      Math.sin(dLon / 2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return Number((R * c).toFixed(1));
}

export default function Locate() {
  const { t, selectedLang, userLocation, setUserLocation } = useApp();

  const [dealers, setDealers] = useState(() => {
    return ACCURATE_SEED_DEALERS.map((d) => ({
      ...d,
      distance_km: computeHaversineDistance(userLocation.lat, userLocation.lng, d.lat, d.lng)
    })).sort((a, b) => a.distance_km - b.distance_km);
  });

  const [selectedDealer, setSelectedDealer] = useState(null);
  const [loading, setLoading] = useState(false);
  const [radiusKm, setRadiusKm] = useState(100);
  const [activeCategory, setActiveCategory] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [geoStatus, setGeoStatus] = useState(null);

  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const markersLayerRef = useRef(null);
  const selectedPanelRef = useRef(null);

  // Fetch Dealers from Backend API or compute with baseline
  const loadDealers = async (lat, lng, radius, cat) => {
    setLoading(true);
    try {
      const data = await fetchNearbyDealers(lat, lng, radius, cat);
      if (data && Array.isArray(data.dealers) && data.dealers.length > 0) {
        setDealers(data.dealers);
      } else {
        // Fallback with live distance calculation
        const computed = ACCURATE_SEED_DEALERS.map((d) => ({
          ...d,
          distance_km: computeHaversineDistance(lat, lng, d.lat, d.lng)
        }))
          .filter((d) => {
            if (cat !== 'all') {
              if (cat === 'RSK' && !d.dealer_type.includes('Raitha')) return false;
              if (cat === 'KVK' && !d.dealer_type.includes('KVK')) return false;
              if (cat === 'Agro-Dealer' && !d.dealer_type.includes('Agro-Dealer')) return false;
            }
            return d.distance_km <= radius;
          })
          .sort((a, b) => a.distance_km - b.distance_km);

        setDealers(computed);
      }
    } catch (_) {
      // Local fallback calculation
      const computed = ACCURATE_SEED_DEALERS.map((d) => ({
        ...d,
        distance_km: computeHaversineDistance(lat, lng, d.lat, d.lng)
      }))
        .filter((d) => {
          if (cat !== 'all') {
            if (cat === 'RSK' && !d.dealer_type.includes('Raitha')) return false;
            if (cat === 'KVK' && !d.dealer_type.includes('KVK')) return false;
            if (cat === 'Agro-Dealer' && !d.dealer_type.includes('Agro-Dealer')) return false;
          }
          return d.distance_km <= radius;
        })
        .sort((a, b) => a.distance_km - b.distance_km);

      setDealers(computed);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDealers(userLocation.lat, userLocation.lng, radiusKm, activeCategory);
  }, [userLocation, radiusKm, activeCategory]);

  // Handler for selecting an outlet
  const handleSelectOutlet = (dealer) => {
    setSelectedDealer(dealer);
    if (mapInstanceRef.current) {
      mapInstanceRef.current.flyTo([dealer.lat, dealer.lng], 13, { duration: 1 });
    }
    // Scroll selected outlet drawer into view if needed
    setTimeout(() => {
      if (selectedPanelRef.current) {
        selectedPanelRef.current.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }
    }, 150);
  };

  // Build Google Maps turn-by-turn directions link
  const getGoogleMapsDirectionsUrl = (destLat, destLng) => {
    return `https://www.google.com/maps/dir/?api=1&origin=${userLocation.lat},${userLocation.lng}&destination=${destLat},${destLng}&travelmode=driving`;
  };

  // Initialize and Update Leaflet Map
  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (!mapInstanceRef.current) {
      const map = L.map(mapContainerRef.current, {
        zoomControl: false,
        attributionControl: false
      }).setView([userLocation.lat, userLocation.lng], 9);

      L.control.zoom({ position: 'topright' }).addTo(map);

      // OpenStreetMap Tiles
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 18,
      }).addTo(map);

      const markersGroup = L.layerGroup().addTo(map);
      markersLayerRef.current = markersGroup;
      mapInstanceRef.current = map;
    } else {
      mapInstanceRef.current.setView([userLocation.lat, userLocation.lng], mapInstanceRef.current.getZoom());
    }

    // Refresh markers on layer
    if (markersLayerRef.current) {
      markersLayerRef.current.clearLayers();

      // Farmer field marker
      const userIcon = L.divIcon({
        className: 'user-map-marker',
        html: `<div class="user-pulse-dot" title="Your Field Coordinates"></div>`,
        iconSize: [22, 22],
        iconAnchor: [11, 11]
      });
      L.marker([userLocation.lat, userLocation.lng], { icon: userIcon })
        .bindPopup(`
          <div style="font-family: sans-serif; font-size: 12px; padding: 4px;">
            <strong style="color: #2F421D;">📍 ${t.your_field_location || t.locate_your_field || 'Your Field Location'}</strong><br/>
            <span>${userLocation.lat.toFixed(4)}° N, ${userLocation.lng.toFixed(4)}° E</span>
          </div>
        `)
        .addTo(markersLayerRef.current);

      // Dealer markers
      dealers.forEach((dealer) => {
        let pinColor = '#3F5828';
        if (dealer.dealer_type.includes('KVK')) pinColor = '#C99A2E';
        if (dealer.dealer_type.includes('Agro-Dealer')) pinColor = '#B5501C';

        const isCurrentlySelected = selectedDealer && selectedDealer.id === dealer.id;

        const customIcon = L.divIcon({
          className: `dealer-map-marker ${isCurrentlySelected ? 'selected-marker' : ''}`,
          html: `<div style="background-color: ${pinColor}; width: ${isCurrentlySelected ? '34px' : '28px'}; height: ${isCurrentlySelected ? '34px' : '28px'}; border-radius: 50%; border: 3px solid #FFF; display: flex; align-items: center; justify-content: center; color: #FFF; font-size: 14px; font-weight: bold; box-shadow: 0 3px 8px rgba(0,0,0,0.35); transition: all 0.2s;">📍</div>`,
          iconSize: [32, 32],
          iconAnchor: [16, 32]
        });

        const directionsUrl = getGoogleMapsDirectionsUrl(dealer.lat, dealer.lng);

        const callText = t.locate_call || 'Call';
        const dirText = t.locate_directions || 'Get Directions';
        const distText = t.distance_label || 'Distance';
        const kmText = t.unit_km || 'km';
        const localizedType = getLocalizedDealerType(dealer.dealer_type, selectedLang);
        const localizedDist = getLocalizedDistrict(dealer.district, selectedLang);
        const localizedState = getLocalizedState(dealer.state, selectedLang);

        const popupContent = `
          <div style="font-family: system-ui, -apple-system, sans-serif; min-width: 220px; padding: 4px;">
            <strong style="color: #22301C; font-size: 14px; display: block; margin-bottom: 3px; font-weight: 700;">${dealer.name}</strong>
            <span style="font-size: 11px; color: ${pinColor}; font-weight: 700; display: block; margin-bottom: 6px; text-transform: uppercase;">${localizedType}</span>
            <p style="font-size: 12px; color: #4A5B42; margin-bottom: 6px; line-height: 1.3;">${dealer.address}, ${localizedDist}, ${localizedState}</p>
            <div style="font-size: 11px; color: #6E7D66; margin-bottom: 10px;">${distText}: <strong>${dealer.distance_km || 0} ${kmText}</strong></div>
            <div style="display: flex; gap: 8px;">
              <a href="tel:${dealer.phone}" style="background: #E2E8D7; color: #22301C; padding: 6px 10px; border-radius: 6px; font-size: 11px; text-decoration: none; font-weight: 700; flex: 1; text-align: center;">📞 ${callText}</a>
              <a href="${directionsUrl}" target="_blank" rel="noopener noreferrer" style="background: #3F5828; color: #FFF; padding: 6px 12px; border-radius: 6px; font-size: 11px; text-decoration: none; font-weight: 700; flex: 1.4; text-align: center;">🧭 ${dirText}</a>
            </div>
          </div>
        `;

        const marker = L.marker([dealer.lat, dealer.lng], { icon: customIcon });
        marker.on('click', () => {
          handleSelectOutlet(dealer);
        });
        marker.bindPopup(popupContent);
        marker.addTo(markersLayerRef.current);
      });
    }
  }, [dealers, userLocation, selectedDealer, selectedLang, t]);

  // Geolocation trigger
  const handleUseMyLocation = () => {
    setGeoStatus(t.locating_gps || 'Locating your GPS coordinates...');
    if ('geolocation' in navigator) {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          const newCoords = {
            lat: Number(pos.coords.latitude.toFixed(4)),
            lng: Number(pos.coords.longitude.toFixed(4))
          };
          setUserLocation(newCoords);
          setGeoStatus(t.gps_locked || 'GPS location locked!');
          setTimeout(() => setGeoStatus(null), 3000);
        },
        () => {
          setGeoStatus(t.gps_denied || 'GPS access denied. Using regional agricultural center default.');
          setTimeout(() => setGeoStatus(null), 4000);
        },
        { enableHighAccuracy: true, timeout: 8000 }
      );
    } else {
      setGeoStatus(t.browser_geo_unsupported || 'Browser geolocation not supported.');
      setTimeout(() => setGeoStatus(null), 3000);
    }
  };

  // Filter dealers by query (supports canonical English & localized district/state/type names)
  const filteredDealers = dealers.filter((d) => {
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    const locTokens = getDistrictSearchTokens(d.district, d.state);
    const locType = getLocalizedDealerType(d.dealer_type, selectedLang).toLowerCase();
    return (
      d.name.toLowerCase().includes(q) ||
      d.district.toLowerCase().includes(q) ||
      d.dealer_type.toLowerCase().includes(q) ||
      locType.includes(q) ||
      locTokens.some((tok) => tok.includes(q))
    );
  });

  return (
    <div className="locate-screen">
      {/* Screen Header */}
      <div className="locate-header">
        <h2 className="locate-title">{t.locate_title || 'Agro-Dealer & RSK Locator'}</h2>
        <p className="locate-subtitle">
          {t.locate_subtitle ||
            'Locate nearby Raitha Samparka Kendras, KVKs, and certified agrochemical suppliers.'}
        </p>
      </div>

      <div className="locate-dashboard-grid">
        {/* Left Column: Filter Controls & Outlets List */}
        <div className="locate-sidebar-col">
          {/* Filter and Radius Controls */}
          <div className="locate-controls-bar">
            {/* Category Filter Tabs */}
            <div className="category-tabs">
              <button
                className={`cat-tab ${activeCategory === 'all' ? 'active' : ''}`}
                onClick={() => setActiveCategory('all')}
              >
                {t.all_outlets || 'All Outlets'} ({dealers.length})
              </button>
              <button
                className={`cat-tab ${activeCategory === 'RSK' ? 'active' : ''}`}
                onClick={() => setActiveCategory('RSK')}
              >
                {t.rsk_govt || 'RSK (Govt)'}
              </button>
              <button
                className={`cat-tab ${activeCategory === 'KVK' ? 'active' : ''}`}
                onClick={() => setActiveCategory('KVK')}
              >
                {t.kvk_icar || 'KVK (ICAR)'}
              </button>
              <button
                className={`cat-tab ${activeCategory === 'Agro-Dealer' ? 'active' : ''}`}
                onClick={() => setActiveCategory('Agro-Dealer')}
              >
                {t.agro_dealers || 'Agro-Dealers'}
              </button>
            </div>

            {/* Radius Selector */}
            <div className="radius-selector-row">
              <span className="radius-label">{t.search_range || 'Search Range:'}</span>
              {[15, 30, 50, 100, 200].map((r) => (
                <button
                  key={r}
                  className={`radius-pill ${radiusKm === r ? 'active' : ''}`}
                  onClick={() => setRadiusKm(r)}
                >
                  {r} {t.unit_km || 'km'}
                </button>
              ))}
            </div>

            {/* Text Search */}
            <div className="search-input-box">
              <Search size={16} className="search-icon" />
              <input
                type="text"
                className="search-field"
                placeholder={t.search_district_placeholder || 'Search by district (e.g. Mandya, Mysuru, Belagavi)...'}
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>
          </div>

          {/* Dealers Sorted List */}
          <div className="dealers-list-section">
            <div className="list-status-header">
              <span className="found-count">
                {t.found_outlets
                  ? t.found_outlets.replace('{count}', filteredDealers.length)
                  : `Found ${filteredDealers.length} verified agricultural outlets`}
              </span>
              {loading && <RefreshCw size={14} className="spin-slow" />}
            </div>

            {filteredDealers.length > 0 ? (
              <div className="dealers-cards-grid">
                {filteredDealers.map((dealer) => {
                  const isRSK = dealer.dealer_type.includes('Raitha');
                  const isKVK = dealer.dealer_type.includes('KVK');
                  const isSelected = selectedDealer && selectedDealer.id === dealer.id;
                  const directionsUrl = getGoogleMapsDirectionsUrl(dealer.lat, dealer.lng);

                  return (
                    <div
                      key={dealer.id}
                      className={`dealer-card card ${isSelected ? 'active-selected-card' : ''}`}
                      onClick={() => handleSelectOutlet(dealer)}
                      role="button"
                      tabIndex={0}
                    >
                      <div className="dealer-card-top">
                        <div className="dealer-title-group">
                          <span
                            className={`dealer-type-tag ${
                              isRSK ? 'badge-green' : isKVK ? 'badge-gold' : 'badge-rust'
                            }`}
                          >
                            <Building2 size={12} />
                            {getLocalizedDealerType(dealer.dealer_type, selectedLang)}
                          </span>
                          <h4 className="dealer-name">{dealer.name}</h4>
                        </div>

                        <div className="dealer-distance-badge">
                          <MapPin size={12} />
                          <span>{dealer.distance_km} {t.unit_km || 'km'}</span>
                        </div>
                      </div>

                      <p className="dealer-address">
                        {dealer.address}, {getLocalizedDistrict(dealer.district, selectedLang)}, {getLocalizedState(dealer.state, selectedLang)}
                      </p>

                      <div className="dealer-card-footer" onClick={(e) => e.stopPropagation()}>
                        <a href={`tel:${dealer.phone}`} className="btn-secondary dealer-call-btn">
                          <Phone size={14} />
                          <span>{t.locate_call || 'Call'}</span>
                        </a>

                        <a
                          href={directionsUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="btn-primary dealer-dir-btn"
                          title={t.locate_directions_hint || 'Open turn-by-turn directions in Google Maps'}
                        >
                          <Navigation size={14} />
                          <span>{t.locate_directions || 'Get Directions'}</span>
                          <ExternalLink size={12} />
                        </a>
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="no-dealers-card card">
                <p>{t.no_dealers_found || 'No agricultural input dealers found in this range. Try expanding search radius to 200 km.'}</p>
              </div>
            )}
          </div>
        </div>

        {/* Right Column: GPS Bar, Interactive Map & Selected Outlet Drawer */}
        <div className="locate-map-col">
          {/* GPS Location Bar */}
          <div className="gps-bar card">
            <div className="gps-info">
              <Compass size={18} className="text-leaf" />
              <div className="gps-text">
                <span className="gps-label">{t.active_gps_coords || 'Active GPS Field Coordinates:'}</span>
                <span className="gps-coords">
                  {userLocation.lat}° N, {userLocation.lng}° E
                </span>
              </div>
            </div>

            <button className="btn-secondary gps-btn" onClick={handleUseMyLocation}>
              <Navigation size={14} />
              <span>{t.locate_use_gps || 'Use My GPS'}</span>
            </button>
          </div>

          {geoStatus && <div className="geo-status-toast">{geoStatus}</div>}

          {/* Interactive Leaflet Map */}
          <div className="map-wrapper card">
            <div ref={mapContainerRef} className="leaflet-map-element" />
          </div>

          {/* SELECTED OUTLET ACTION DRAWER (User Requirement 4) */}
          {selectedDealer && (
            <div ref={selectedPanelRef} className="selected-outlet-panel card">
              <div className="selected-outlet-top">
                <div className="selected-badge-group">
                  <span className="selected-pill">📍 {t.locate_selected_outlet || 'SELECTED OUTLET'}</span>
                  <span className="selected-distance-tag">
                    {selectedDealer.distance_km || computeHaversineDistance(userLocation.lat, userLocation.lng, selectedDealer.lat, selectedDealer.lng)} {t.locate_km_away || 'km away'}
                  </span>
                </div>
                <button
                  type="button"
                  className="btn-close-selected"
                  onClick={() => setSelectedDealer(null)}
                  title={t.close_btn || 'Close'}
                >
                  <X size={16} />
                </button>
              </div>

              <div className="selected-outlet-content">
                <div className="selected-title-wrap">
                  <h3 className="selected-outlet-name">{selectedDealer.name}</h3>
                  <span className="selected-outlet-type">{getLocalizedDealerType(selectedDealer.dealer_type, selectedLang)}</span>
                </div>

                <p className="selected-outlet-address">
                  <MapPin size={14} className="addr-pin" />
                  <span>{selectedDealer.address}, {getLocalizedDistrict(selectedDealer.district, selectedLang)}, {getLocalizedState(selectedDealer.state, selectedLang)}</span>
                </p>

                <div className="selected-outlet-actions">
                  {selectedDealer.phone && (
                    <a href={`tel:${selectedDealer.phone}`} className="btn-secondary outlet-call-action">
                      <Phone size={15} />
                      <span>{t.locate_call || 'Call'} {selectedDealer.phone}</span>
                    </a>
                  )}

                  <a
                    href={getGoogleMapsDirectionsUrl(selectedDealer.lat, selectedDealer.lng)}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn-primary outlet-directions-action"
                  >
                    <Navigation size={16} />
                    <span>{t.locate_directions_gmaps || 'Get Directions in Google Maps'}</span>
                    <ExternalLink size={14} />
                  </a>
                </div>

                <p className="directions-hint-text">
                  {t.locate_directions_hint || 'Opens Google Maps in a new tab with turn-by-turn driving directions from your field location.'}
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
