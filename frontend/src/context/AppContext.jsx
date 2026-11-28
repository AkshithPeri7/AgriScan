import React, { createContext, useContext, useState, useEffect } from 'react';
import { getTranslationsForLang, getBundledTranslations, FALLBACK_LANGUAGES } from '../i18n';
import { fetchLanguages, relocalizeDiagnosis, fetchGuestQuota, claimGuestScans } from '../api/client';
import { DASHBOARD_CROPS } from '../utils/cropRegistry';
import { getLocalizedFarmerName, getFarmerNameOverrides, saveFarmerNameOverride } from '../utils/farmerName';

const AppContext = createContext();

export const CROPS_CATALOG = DASHBOARD_CROPS;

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

  // Language preference - strict priority: 1) Active/user session, 2) localStorage, 3) Default 'en'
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

  // Language Gate: Strictly requires explicit confirmation on every fresh application launch.
  // Uses sessionStorage ('agriscan_session_lang_confirmed') which is cleared when the tab/browser is closed,
  // but persists across page refreshes within the active session.
  const [hasChosenLang, setHasChosenLang] = useState(() => {
    try {
      return sessionStorage.getItem('agriscan_session_lang_confirmed') === '1';
    } catch (_) {
      return false;
    }
  });

  // Active crop selected app-wide
  const [selectedCrop, setSelectedCrop] = useState(() => {
    return localStorage.getItem('agriscan_active_crop') || 'Tomato';
  });

  // Current translation dictionary - initialized synchronously with bundled catalog
  const [t, setT] = useState(() => getBundledTranslations(
    (() => {
      try {
        const savedSession = sessionStorage.getItem('agriscan_farmer_session');
        const parsed = savedSession ? JSON.parse(savedSession) : null;
        return parsed?.preferred_lang || localStorage.getItem('agriscan_lang') || 'en';
      } catch (_) {
        return 'en';
      }
    })()
  ));
  const [isLoadingLang, setIsLoadingLang] = useState(false);

  // Supported languages list
  const [supportedLanguages, setSupportedLanguages] = useState(FALLBACK_LANGUAGES);

  // Latest diagnosis result (persisted in sessionStorage across refresh)
  const [latestDiagnosis, setLatestDiagnosisState] = useState(() => {
    try {
      const saved = sessionStorage.getItem('agriscan_latest_diagnosis');
      return saved ? JSON.parse(saved) : null;
    } catch (_) {
      return null;
    }
  });

  const setLatestDiagnosis = (diag) => {
    setLatestDiagnosisState(diag);
    try {
      if (diag) {
        sessionStorage.setItem('agriscan_latest_diagnosis', JSON.stringify(diag));
      } else {
        sessionStorage.removeItem('agriscan_latest_diagnosis');
      }
    } catch (_) {}
  };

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

  // Guest Scan Quota State (Strict 2 free scans for unauthenticated guest, enforced by FastAPI backend)
  const MAX_GUEST_SCANS = 2;
  const [guestQuota, setGuestQuota] = useState(() => {
    try {
      const stored = localStorage.getItem('agriscan_guest_quota_cache');
      return stored ? JSON.parse(stored) : {
        is_guest: true,
        scan_limit: MAX_GUEST_SCANS,
        scans_used: 0,
        scans_remaining: MAX_GUEST_SCANS,
        can_scan: true
      };
    } catch (_) {
      return {
        is_guest: true,
        scan_limit: MAX_GUEST_SCANS,
        scans_used: 0,
        scans_remaining: MAX_GUEST_SCANS,
        can_scan: true
      };
    }
  });

  const [isGuestLimitModalOpen, setIsGuestLimitModalOpen] = useState(false);
  const openGuestLimitModal = () => setIsGuestLimitModalOpen(true);
  const closeGuestLimitModal = () => setIsGuestLimitModalOpen(false);
  const [isVideoCallActive, setIsVideoCallActive] = useState(false);

  useEffect(() => {
    const handleOpen = () => setIsGuestLimitModalOpen(true);
    const handleClose = () => setIsGuestLimitModalOpen(false);
    window.addEventListener('agriscan_open_guest_limit', handleOpen);
    window.addEventListener('agriscan_close_guest_limit', handleClose);
    return () => {
      window.removeEventListener('agriscan_open_guest_limit', handleOpen);
      window.removeEventListener('agriscan_close_guest_limit', handleClose);
    };
  }, []);

  const isGuest = !farmerUser || !farmerUser.id || farmerUser.isGuest === true;
  const guestScanCount = isGuest ? (guestQuota?.scans_used || 0) : 0;
  const guestScansRemaining = isGuest ? (guestQuota?.scans_remaining ?? Math.max(0, MAX_GUEST_SCANS - guestScanCount)) : null;
  const isGuestLimitReached = isGuest && (guestQuota?.can_scan === false || guestScanCount >= MAX_GUEST_SCANS);

  const refreshGuestQuota = async () => {
    try {
      const quota = await fetchGuestQuota();
      if (quota) {
        setGuestQuota(quota);
        try {
          localStorage.setItem('agriscan_guest_quota_cache', JSON.stringify(quota));
        } catch (_) {}
        return quota;
      }
    } catch (err) {
      console.warn('[AppContext] Failed to refresh guest quota:', err);
    }
    return null;
  };

  const updateGuestQuotaState = (updated) => {
    if (!updated) return;
    setGuestQuota((prev) => {
      const next = { ...prev, ...updated };
      try {
        localStorage.setItem('agriscan_guest_quota_cache', JSON.stringify(next));
      } catch (_) {}
      return next;
    });
  };

  const incrementGuestScanCount = () => {
    setGuestQuota((prev) => {
      const used = Math.min(MAX_GUEST_SCANS, (prev?.scans_used || 0) + 1);
      const remaining = Math.max(0, MAX_GUEST_SCANS - used);
      const next = {
        ...prev,
        scans_used: used,
        scans_remaining: remaining,
        can_scan: used < MAX_GUEST_SCANS
      };
      try {
        localStorage.setItem('agriscan_guest_quota_cache', JSON.stringify(next));
      } catch (_) {}
      return next;
    });
  };

  const resetGuestScanCount = () => {
    refreshGuestQuota();
  };

  useEffect(() => {
    refreshGuestQuota();
  }, [farmerUser?.id]);

  // Load language strings whenever selectedLang changes
  useEffect(() => {
    let isMounted = true;
    // Immediately set bundled strings synchronously to prevent any English flicker
    setT(getBundledTranslations(selectedLang));
    setIsLoadingLang(true);

    // Apply document direction and language code for accessibility and Urdu RTL
    if (typeof document !== 'undefined') {
      document.documentElement.setAttribute('dir', selectedLang === 'ur' ? 'rtl' : 'ltr');
      document.documentElement.setAttribute('lang', selectedLang);
    }

    getTranslationsForLang(selectedLang).then((strings) => {
      if (isMounted) {
        setT(strings);
        setIsLoadingLang(false);
      }
    });

    // Re-localize active diagnosis in-place (<5ms) without re-running vision models
    if (latestDiagnosis) {
      relocalizeDiagnosis(latestDiagnosis, selectedLang).then((newDiag) => {
        if (isMounted && newDiag) {
          setLatestDiagnosisState(newDiag);
          try {
            sessionStorage.setItem('agriscan_latest_diagnosis', JSON.stringify(newDiag));
          } catch (_) {}
        }
      });
    }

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
    sessionStorage.setItem('agriscan_session_lang_confirmed', '1');
    localStorage.setItem('agriscan_lang', langCode);
    if (farmerUser) {
      const updatedUser = { ...farmerUser, preferred_lang: langCode };
      setFarmerUser(updatedUser);
      sessionStorage.setItem('agriscan_farmer_session', JSON.stringify(updatedUser));
    }
    setHasChosenLang(true);
  };

  // Auth Modal State (allows seamless login/signup from any screen or navbar)
  const [isAuthModalOpen, setIsAuthModalOpen] = useState(false);
  const [authModalMode, setAuthModalMode] = useState('login');

  const openAuthModal = (mode = 'login') => {
    setAuthModalMode(mode);
    setIsAuthModalOpen(true);
  };

  const closeAuthModal = () => {
    setIsAuthModalOpen(false);
  };

  // Farmer login handler (session-based)
  const loginFarmerProfile = (userData) => {
    // Clear previous user's in-memory diagnosis to prevent data leakage
    setLatestDiagnosisState(null);
    try {
      sessionStorage.removeItem('agriscan_latest_diagnosis');
    } catch (_) {}

    const profile = {
      id: userData?.id || Date.now(),
      name: userData?.name || 'Farmer',
      phone: userData?.phone || null,
      email: userData?.email || null,
      birthdate: userData?.birthdate || null,
      farm_description: userData?.farm_description || null,
      primary_crop: userData?.primary_crop || null,
      state: userData?.state || null,
      district: userData?.district || null,
      irrigation_type: userData?.irrigation_type || null,
      preferred_lang: userData?.preferred_lang || selectedLang,
      access_token: userData?.access_token || null,
      isLoggedIn: true,
      isGuest: false
    };
    setFarmerUser(profile);
    setFarmerNameOverrides(getFarmerNameOverrides(profile.id));
    setSelectedLang(profile.preferred_lang);
    sessionStorage.setItem('agriscan_session_active', '1');
    sessionStorage.setItem('agriscan_session_lang_confirmed', '1');
    localStorage.setItem('agriscan_lang', profile.preferred_lang);
    sessionStorage.setItem('agriscan_farmer_session', JSON.stringify(profile));
    localStorage.removeItem('agriscan_farmer');
    setIsAuthModalOpen(false);
    setHasChosenLang(true);

    // Refresh quota and claim guest scans to account
    refreshGuestQuota();
    claimGuestScans().catch(() => {});
  };

  // Update existing farmer profile in state and session
  const updateFarmerProfileData = (updatedData) => {
    setFarmerUser((prev) => {
      const merged = { ...prev, ...updatedData };
      sessionStorage.setItem('agriscan_farmer_session', JSON.stringify(merged));
      return merged;
    });
    if (updatedData?.preferred_lang) {
      chooseLanguage(updatedData.preferred_lang);
    }
  };

  // Farmer logout handler (clears session, resets history state, and returns to language gate)
  const logoutFarmer = () => {
    sessionStorage.removeItem('agriscan_session_active');
    sessionStorage.removeItem('agriscan_session_lang_confirmed');
    sessionStorage.removeItem('agriscan_farmer_session');
    sessionStorage.removeItem('agriscan_latest_diagnosis');
    localStorage.removeItem('agriscan_farmer');
    setLatestDiagnosisState(null);
    setFarmerNameOverrides({});
    setFarmerUser(null);
    setHasChosenLang(false);
  };

  // Change crop handler
  const chooseCrop = (cropName) => {
    setSelectedCrop(cropName);
    localStorage.setItem('agriscan_active_crop', cropName);
  };

  const [languageReturnUrl, setLanguageReturnUrl] = useState(() => {
    try {
      return sessionStorage.getItem('agriscan_lang_return_url') || null;
    } catch (_) {
      return null;
    }
  });

  const openLanguageGate = (returnUrl) => {
    if (returnUrl && typeof returnUrl === 'string') {
      setLanguageReturnUrl(returnUrl);
      try {
        sessionStorage.setItem('agriscan_lang_return_url', returnUrl);
      } catch (_) {}
    }
    setHasChosenLang(false);
  };

  const clearLanguageReturnUrl = () => {
    setLanguageReturnUrl(null);
    try {
      sessionStorage.removeItem('agriscan_lang_return_url');
    } catch (_) {}
  };

  const continueAsGuest = () => {
    const guest = {
      id: null,
      name: 'Guest Farmer',
      phone: null,
      preferred_lang: selectedLang,
      isLoggedIn: true,
      isGuest: true
    };
    setFarmerUser(guest);
    setFarmerNameOverrides({});
    sessionStorage.setItem('agriscan_session_active', '1');
    sessionStorage.setItem('agriscan_session_lang_confirmed', '1');
    sessionStorage.setItem('agriscan_farmer_session', JSON.stringify(guest));
  };

  const [farmerNameOverrides, setFarmerNameOverrides] = useState(() => {
    try {
      const saved = sessionStorage.getItem('agriscan_farmer_session');
      const parsed = saved ? JSON.parse(saved) : null;
      return parsed?.id ? getFarmerNameOverrides(parsed.id) : {};
    } catch (_) {
      return {};
    }
  });

  const setLocalizedNameOverride = (langCode, customSpelling) => {
    const uid = farmerUser?.id;
    if (!uid) return;
    const updated = saveFarmerNameOverride(uid, langCode, customSpelling);
    setFarmerNameOverrides(updated);
  };

  const displayFarmerName = farmerUser?.name
    ? getLocalizedFarmerName(farmerUser.name, selectedLang, farmerNameOverrides)
    : '';

  return (
    <AppContext.Provider
      value={{
        selectedLang,
        hasChosenLang,
        setLanguagePreview,
        chooseLanguage,
        openLanguageGate,
        languageReturnUrl,
        clearLanguageReturnUrl,
        continueAsGuest,
        farmerUser,
        displayFarmerName,
        farmerNameOverrides,
        setLocalizedNameOverride,
        loginFarmerProfile,
        updateFarmerProfileData,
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
        setUserLocation,
        isAuthModalOpen,
        authModalMode,
        openAuthModal,
        closeAuthModal,
        isGuest,
        guestQuota,
        guestScanCount,
        guestScansRemaining,
        isGuestLimitReached,
        maxGuestScans: MAX_GUEST_SCANS,
        refreshGuestQuota,
        updateGuestQuotaState,
        incrementGuestScanCount,
        resetGuestScanCount,
        isGuestLimitModalOpen,
        openGuestLimitModal,
        closeGuestLimitModal,
        claimGuestScans,
        isVideoCallActive,
        setIsVideoCallActive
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
