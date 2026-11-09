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

export const APP_THEMES = [
  { id: 'system', name: 'System Default', icon: '🖥️', desc: 'Syncs automatically with device OS' },
  { id: 'light', name: 'Natural Light', icon: '☀️', desc: 'Warm botanical & crisp linen' },
  { id: 'dark', name: 'Forest Dark', icon: '🌙', desc: 'Night mode with glowing accents' },
  { id: 'emerald', name: 'Lush Emerald', icon: '🌿', desc: 'Vibrant crop fields & mint' },
  { id: 'harvest', name: 'Golden Harvest', icon: '🌾', desc: 'Warm amber wheat & agrarian sun' }
];

export function AppProvider({ children }) {
  // Session-based farmer profile: ALWAYS logged out automatically when application/tab/window is closed
  const [farmerUser, setFarmerUser] = useState(() => {
    try {
      const sessionActive = sessionStorage.getItem('agriscan_session_active');
      if (!sessionActive) {
        localStorage.removeItem('agriscan_farmer');
        sessionStorage.removeItem('agriscan_farmer_session');
        return null;
      }
      const saved = sessionStorage.getItem('agriscan_farmer_session');
      const parsed = saved ? JSON.parse(saved) : null;
      return parsed && parsed.isLoggedIn ? parsed : null;
    } catch (_) {
      return null;
    }
  });

  // Language preference
  const [selectedLang, setSelectedLang] = useState(() => {
    try {
      const savedSession = sessionStorage.getItem('agriscan_farmer_session');
      const parsed = savedSession ? JSON.parse(savedSession) : null;
      if (parsed?.preferred_lang) {
        return parsed.preferred_lang;
      }
      return localStorage.getItem('agriscan_lang') || 'en';
    } catch (_) {
      return 'en';
    }
  });

  // Language Gate requirement: Must ALWAYS open on Language Gate when application is closed & reopened
  const [hasChosenLang, setHasChosenLang] = useState(() => {
    try {
      return Boolean(sessionStorage.getItem('agriscan_session_active'));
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

  // Theme System: Supports System Default, Light, Dark, Emerald, and Harvest
  const [themeMode, setThemeMode] = useState(() => {
    return localStorage.getItem('agriscan_theme_mode') || 'system';
  });

  const [activeTheme, setActiveTheme] = useState(() => {
    const saved = localStorage.getItem('agriscan_theme_mode') || 'system';
    if (saved === 'system') {
      const isDark = typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
      return isDark ? 'dark' : 'light';
    }
    return saved;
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

  // Sync theme with document attribute & system listener
  useEffect(() => {
    const resolveAndApplyTheme = () => {
      let resolved = themeMode;
      if (themeMode === 'system') {
        const isDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
        resolved = isDark ? 'dark' : 'light';
      }
      setActiveTheme(resolved);
      document.documentElement.setAttribute('data-theme', resolved);
      document.documentElement.setAttribute('data-theme-mode', themeMode);
    };

    resolveAndApplyTheme();
    localStorage.setItem('agriscan_theme_mode', themeMode);
    localStorage.setItem('agriscan_theme', themeMode);

    if (themeMode === 'system' && window.matchMedia) {
      const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
      const listener = () => resolveAndApplyTheme();
      mediaQuery.addEventListener('change', listener);
      return () => mediaQuery.removeEventListener('change', listener);
    }
  }, [themeMode]);

  const selectThemeMode = (mode) => {
    setThemeMode(mode);
  };

  const toggleTheme = () => {
    setThemeMode((prev) => {
      if (prev === 'system') return 'light';
      if (prev === 'light') return 'dark';
      if (prev === 'dark') return 'emerald';
      if (prev === 'emerald') return 'harvest';
      return 'system';
    });
  };

  // Preview language without dismissing LanguageGate
  const setLanguagePreview = (langCode) => {
    setSelectedLang(langCode);
  };

  // Select language handler
  const chooseLanguage = (langCode) => {
    setSelectedLang(langCode);
    sessionStorage.setItem('agriscan_session_active', '1');
    localStorage.setItem('agriscan_lang', langCode);
    if (farmerUser) {
      const updatedUser = { ...farmerUser, preferred_lang: langCode };
      setFarmerUser(updatedUser);
      sessionStorage.setItem('agriscan_farmer_session', JSON.stringify(updatedUser));
    }
    setHasChosenLang(true);
  };

  // Farmer login handler (session-based)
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
    sessionStorage.setItem('agriscan_session_active', '1');
    sessionStorage.setItem('agriscan_farmer_session', JSON.stringify(profile));
    localStorage.removeItem('agriscan_farmer');
    setHasChosenLang(true);
  };

  // Farmer logout handler (clears session and returns to language gate)
  const logoutFarmer = () => {
    sessionStorage.removeItem('agriscan_session_active');
    sessionStorage.removeItem('agriscan_farmer_session');
    localStorage.removeItem('agriscan_farmer');
    setFarmerUser(null);
    setHasChosenLang(false);
  };

  // Change crop handler
  const chooseCrop = (cropName) => {
    setSelectedCrop(cropName);
    localStorage.setItem('agriscan_active_crop', cropName);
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
        theme: activeTheme,
        themeMode,
        selectThemeMode,
        toggleTheme,
        appThemes: APP_THEMES,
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
