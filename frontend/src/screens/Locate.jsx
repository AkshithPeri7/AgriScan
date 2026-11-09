import React, { useState, useEffect, useRef } from 'react';
import { useApp } from '../context/AppContext';
import { fetchNearbyDealers } from '../api/client';
import {
  MapPin,
  Phone,
  Navigation,
  Compass,
  Filter,
  CheckCircle2,
  Building2,
  RefreshCw,
  Search
} from 'lucide-react';
import L from 'leaflet';
import './Locate.css';

// Fix Leaflet icon paths in Vite/Webpack build
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

export default function Locate() {
  const { t, userLocation, setUserLocation } = useApp();

  const [dealers, setDealers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [radiusKm, setRadiusKm] = useState(50);
  const [activeCategory, setActiveCategory] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [geoStatus, setGeoStatus] = useState(null);

  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const markersLayerRef = useRef(null);

  // 1. Fetch Dealers from Backend
  const loadDealers = async (lat, lng, radius, cat) => {
    setLoading(true);
    try {
      const data = await fetchNearbyDealers(lat, lng, radius, cat);
      if (data && Array.isArray(data.dealers)) {
        setDealers(data.dealers);
      }
    } catch (err) {
      console.warn('Dealers fetch failed:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDealers(userLocation.lat, userLocation.lng, radiusKm, activeCategory);
  }, [userLocation, radiusKm, activeCategory]);

  // 2. Initialize and Update Leaflet Map
  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (!mapInstanceRef.current) {
      const map = L.map(mapContainerRef.current, {
        zoomControl: false,
        attributionControl: false
      }).setView([userLocation.lat, userLocation.lng], 10);

      L.control.zoom({ position: 'topright' }).addTo(map);

      // OpenStreetMap Tiles
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 18,
      }).addTo(map);

      const markersGroup = L.layerGroup().addTo(map);
      markersLayerRef.current = markersGroup;
      mapInstanceRef.current = map;
    } else {
      mapInstanceRef.current.setView([userLocation.lat, userLocation.lng], 10);
    }

    // Refresh markers
    if (markersLayerRef.current) {
      markersLayerRef.current.clearLayers();

      // User location marker
      const userIcon = L.divIcon({
        className: 'user-map-marker',
        html: `<div class="user-pulse-dot"></div>`,
        iconSize: [20, 20],
        iconAnchor: [10, 10]
      });
      L.marker([userLocation.lat, userLocation.lng], { icon: userIcon })
        .bindPopup('<strong>Your Field Location</strong>')
        .addTo(markersLayerRef.current);

      // Dealer markers
      dealers.forEach((dealer) => {
        let pinColor = '#3F5828';
        if (dealer.dealer_type.includes('KVK')) pinColor = '#C99A2E';
        if (dealer.dealer_type.includes('Agro-Dealer')) pinColor = '#B5501C';

        const customIcon = L.divIcon({
          className: 'dealer-map-marker',
          html: `<div style="background-color: ${pinColor}; width: 28px; height: 28px; border-radius: 50%; border: 2px solid #FFF; display: flex; align-items: center; justify-content: center; color: #FFF; font-size: 13px; font-weight: bold; box-shadow: 0 2px 6px rgba(0,0,0,0.3);">📍</div>`,
          iconSize: [28, 28],
          iconAnchor: [14, 28]
        });

        const popupContent = `
          <div style="font-family: var(--font-sans); min-width: 180px;">
            <strong style="color: #22301C; font-size: 14px; display: block; margin-bottom: 4px;">${dealer.name}</strong>
            <span style="font-size: 11px; color: ${pinColor}; font-weight: bold; display: block; margin-bottom: 6px;">${dealer.dealer_type}</span>
            <p style="font-size: 12px; color: #4A5B42; margin-bottom: 8px;">${dealer.address}, ${dealer.district}</p>
            <div style="display: flex; gap: 8px;">
              <a href="tel:${dealer.phone}" style="background: #3F5828; color: #FFF; padding: 4px 8px; border-radius: 4px; font-size: 11px; text-decoration: none; font-weight: bold;">📞 Call</a>
              <a href="https://maps.google.com/?q=${dealer.lat},${dealer.lng}" target="_blank" style="background: #E2E8D7; color: #22301C; padding: 4px 8px; border-radius: 4px; font-size: 11px; text-decoration: none; font-weight: bold;">🗺️ Directions</a>
            </div>
          </div>
        `;

        L.marker([dealer.lat, dealer.lng], { icon: customIcon })
          .bindPopup(popupContent)
          .addTo(markersLayerRef.current);
      });
    }
  }, [dealers, userLocation]);

  // Geolocation trigger
  const handleUseMyLocation = () => {
    setGeoStatus('Locating your GPS coordinates...');
    if ('geolocation' in navigator) {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          const newCoords = {
            lat: Number(pos.coords.latitude.toFixed(4)),
            lng: Number(pos.coords.longitude.toFixed(4))
          };
          setUserLocation(newCoords);
          setGeoStatus('GPS location locked!');
          setTimeout(() => setGeoStatus(null), 3000);
        },
        (err) => {
          console.warn('Geolocation error:', err);
          setGeoStatus('GPS access denied. Showing Karnataka agricultural hub default.');
          setTimeout(() => setGeoStatus(null), 4000);
        },
        { enableHighAccuracy: true, timeout: 8000 }
      );
    } else {
      setGeoStatus('Browser geolocation not supported.');
      setTimeout(() => setGeoStatus(null), 3000);
    }
  };

  // Filter dealers by query
  const filteredDealers = dealers.filter((d) => {
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    return (
      d.name.toLowerCase().includes(q) ||
      d.district.toLowerCase().includes(q) ||
      d.dealer_type.toLowerCase().includes(q)
    );
  });

  return (
    <div className="locate-screen container">
      {/* Screen Header */}
      <div className="locate-header">
        <h2 className="locate-title">{t.locate_title || 'Agro-Dealer & RSK Locator'}</h2>
        <p className="locate-subtitle">
          {t.locate_subtitle ||
            'Locate nearby Raitha Samparka Kendras, KVKs, and certified agrochemical suppliers.'}
        </p>
      </div>

      {/* GPS Location Bar */}
      <div className="gps-bar card">
        <div className="gps-info">
          <Compass size={18} className="text-leaf" />
          <div className="gps-text">
            <span className="gps-label">Active Coordinates:</span>
            <span className="gps-coords">
              {userLocation.lat}° N, {userLocation.lng}° E (Karnataka)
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
          {[15, 30, 50, 100].map((r) => (
            <button
              key={r}
              className={`radius-pill ${radiusKm === r ? 'active' : ''}`}
              onClick={() => setRadiusKm(r)}
            >
              {r} km
            </button>
          ))}
        </div>

        {/* Text Search */}
        <div className="search-input-box">
          <Search size={16} className="search-icon" />
          <input
            type="text"
            className="search-field"
            placeholder={t.search_district_placeholder || "Search by district (e.g. Mandya, Mysuru, Belagavi)..."}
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

              return (
                <div key={dealer.id} className="dealer-card card">
                  <div className="dealer-card-top">
                    <div className="dealer-title-group">
                      <span
                        className={`dealer-type-tag ${
                          isRSK ? 'badge-green' : isKVK ? 'badge-gold' : 'badge-rust'
                        }`}
                      >
                        <Building2 size={12} />
                        {isRSK
                          ? (t.rsk_center || 'Raitha Seva Kendra')
                          : isKVK
                          ? (t.kvk_center || 'Krishi Vigyan Kendra')
                          : (t.certified_dealer || 'Certified Agro-Dealer')}
                      </span>
                      <h4 className="dealer-name">{dealer.name}</h4>
                    </div>

                    <div className="dealer-distance-badge">
                      <MapPin size={12} />
                      <span>{dealer.distance_km} km</span>
                    </div>
                  </div>

                  <p className="dealer-address">
                    {dealer.address}, {dealer.district}, {dealer.state}
                  </p>

                  <div className="dealer-card-footer">
                    <a href={`tel:${dealer.phone}`} className="btn-primary dealer-call-btn">
                      <Phone size={14} />
                      <span>{t.locate_call || 'Call'} {dealer.phone}</span>
                    </a>

                    <a
                      href={`https://www.google.com/maps/dir/?api=1&destination=${dealer.lat},${dealer.lng}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="btn-secondary dealer-dir-btn"
                    >
                      <Navigation size={14} />
                      <span>{t.locate_directions || 'Directions'}</span>
                    </a>
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <div className="no-dealers-card card">
            <p>No agricultural input dealers found in this range. Try expanding search radius to 100 km.</p>
          </div>
        )}
      </div>
    </div>
  );
}
