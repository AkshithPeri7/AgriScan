import React, { createContext, useContext, useState, useEffect } from 'react';
import { getTranslationsForLang, FALLBACK_LANGUAGES } from '../i18n';
import { fetchLanguages } from '../api/client';

const AppContext = createContext();

export const CROPS_CATALOG = [
  { id: 'Tomato', name: 'Tomato', icon: '🍅', scientific: 'Solanum lycopersicum' },
  { id: 'Potato', name: 'Potato', icon: '🥔', scientific: 'Solanum tuberosum' },
  { id: 'Maize', name: 'Maize', icon: '🌽', scientific: 'Zea mays' },
  { id: 'Rice', name: 'Rice', icon: '🌾', scientific: 'Oryza sativa' },
  { id: 'Cotton', name: 'Cotton', icon: '🌱', scientific: 'Gossypium hirsutum' },
  { id: 'Chilli', name: 'Chilli', icon: '🌶️', scientific: 'Capsicum annuum' },
  { id: 'Wheat', name: 'Wheat', icon: '🌾', scientific: 'Triticum aestivum' },
  { id: 'Sugarcane', name: 'Sugarcane', icon: '🎋', scientific: 'Saccharum officinarum' }
];

export function AppProvider({ children }) {
  // Check localStorage for logged-in farmer profile
  const [farmerUser, setFarmerUser] = useState(() => {
    try {
      const saved = localStorage.getItem('agriscan_farmer');
      const parsed = saved ? JSON.parse(saved) : null;
      return parsed && parsed.isLoggedIn ? parsed : null;
    } catch (_) {
      return null;
    }
  });

  // Check persisted language from farmer profile or local cache
  const [selectedLang, setSelectedLang] = useState(() => {
    try {
      const saved = localStorage.getItem('agriscan_farmer');
      const parsed = saved ? JSON.parse(saved) : null;
      if (parsed?.preferred_lang) {
        return parsed.preferred_lang;
      }
      return localStorage.getItem('agriscan_lang') || 'en';
    } catch (_) {
      return 'en';
    }
  });

  // Requirement: App must open with Language Gate if user has not logged in.
  // If they have logged in, previously selected language is auto-selected and gate is bypassed.
  const [hasChosenLang, setHasChosenLang] = useState(() => {
    try {
      const saved = localStorage.getItem('agriscan_farmer');
      const parsed = saved ? JSON.parse(saved) : null;
      return Boolean(parsed && parsed.isLoggedIn);
    } catch (_) {
      return false;
    }
  });

  // Active crop selected app-wide
  const [selectedCrop, setSelectedCrop] = useState(() => {
    return localStorage.getItem('agriscan_active_crop') || 'Tomato';
  });

  // Current translation dictionary
  const [t, setT] = useState({});
  const [isLoadingLang, setIsLoadingLang] = useState(true);

  // Supported languages list
  const [supportedLanguages, setSupportedLanguages] = useState(FALLBACK_LANGUAGES);

  // Latest diagnosis result
  const [latestDiagnosis, setLatestDiagnosis] = useState(null);

  // Dark/Light theme mode
  const [theme, setTheme] = useState(() => {
    return localStorage.getItem('agriscan_theme') || 'light';
  });

  // User coordinates (defaults to Bengaluru/Karnataka)
  const [userLocation, setUserLocation] = useState({ lat: 12.9716, lng: 77.5946 });

  // Load language strings whenever selectedLang changes
  useEffect(() => {
    let isMounted = true;
    setIsLoadingLang(true);

    getTranslationsForLang(selectedLang).then((strings) => {
      if (isMounted) {
        setT(strings);
        setIsLoadingLang(false);
      }
    });

    return () => {
      isMounted = false;
    };
  }, [selectedLang]);

  // Attempt to fetch fresh languages from backend
  useEffect(() => {
    fetchLanguages()
      .then((data) => {
        if (data?.languages?.length) {
          setSupportedLanguages(data.languages);
        }
      })
      .catch(() => {});
  }, []);

  // Update theme attribute on root element
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('agriscan_theme', theme);
  }, [theme]);

  // Preview language without dismissing LanguageGate
  const setLanguagePreview = (langCode) => {
    setSelectedLang(langCode);
  };

  // Select language handler
  const chooseLanguage = (langCode) => {
    setSelectedLang(langCode);
    if (farmerUser) {
      const updatedUser = { ...farmerUser, preferred_lang: langCode };
      setFarmerUser(updatedUser);
      localStorage.setItem('agriscan_farmer', JSON.stringify(updatedUser));
    }
    setHasChosenLang(true);
  };

  // Farmer login handler
  const loginFarmerProfile = (userData) => {
    const profile = {
      id: userData?.id || Date.now(),
      name: userData?.name || 'Farmer',
      phone: userData?.phone || null,
      preferred_lang: userData?.preferred_lang || selectedLang,
      isLoggedIn: true
    };
    setFarmerUser(profile);
    setSelectedLang(profile.preferred_lang);
    setHasChosenLang(true);
    localStorage.setItem('agriscan_farmer', JSON.stringify(profile));
  };

  // Farmer logout handler (clears login state so app returns to language gate)
  const logoutFarmer = () => {
    localStorage.removeItem('agriscan_farmer');
    sessionStorage.removeItem('agriscan_session_active');
    setFarmerUser(null);
    setHasChosenLang(false);
  };

  // Change crop handler
  const chooseCrop = (cropName) => {
    setSelectedCrop(cropName);
    localStorage.setItem('agriscan_active_crop', cropName);
  };

  const toggleTheme = () => {
    setTheme((prev) => (prev === 'light' ? 'dark' : 'light'));
  };

  const openLanguageGate = () => {
    setHasChosenLang(false);
  };

  return (
    <AppContext.Provider
      value={{
        selectedLang,
        hasChosenLang,
        setLanguagePreview,
        chooseLanguage,
        openLanguageGate,
        farmerUser,
        loginFarmerProfile,
        logoutFarmer,
        selectedCrop,
        chooseCrop,
        cropsCatalog: CROPS_CATALOG,
        t,
        isLoadingLang,
        supportedLanguages,
        latestDiagnosis,
        setLatestDiagnosis,
        theme,
        toggleTheme,
        userLocation,
        setUserLocation
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within an AppProvider');
  }
  return context;
}
