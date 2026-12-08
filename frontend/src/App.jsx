import React from 'react';
import { Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { useApp } from './context/AppContext';
import { initViewportKeyboardHandler } from './utils/keyboard';
import Navbar from './components/Navbar';
import Sidebar from './components/Sidebar';
import ScrollToTop from './components/ScrollToTop';
import AuthModal from './components/AuthModal';
import GuestLimitModal from './components/GuestLimitModal';
import LanguageGate from './screens/LanguageGate';
import Home from './screens/Home';
import LandingPage from './screens/LandingPage';
import Auth from './screens/Auth';
import Scan from './screens/Scan';
import Diagnose from './screens/Diagnose';
import Locate from './screens/Locate';
import History from './screens/History';
import CropPlanner from './screens/CropPlanner';
import Updates from './screens/Updates';
import Schemes from './screens/Schemes';
import Calendar from './screens/Calendar';
import Profile from './screens/Profile';
import Settings from './screens/Settings';
import { Chat, VideoCall } from './ai_chat_and_video';
import './theme/agriscan-glass.css';

/**
 * Route Guard for Authenticated / Guest Farmers.
 * Guests with or without remaining quota are permitted to explore agricultural features.
 * Automatically activates a guest session if farmerUser is not yet initialized.
 */
function ProtectedRoute({ children }) {
  const { authStatus, hasProtectedAccess } = useApp();
  const location = useLocation();

  if (authStatus === 'initializing') {
    return null;
  }

  if (!hasProtectedAccess) {
    return <Navigate to={`/?from=${encodeURIComponent(location.pathname)}`} replace />;
  }

  return children;
}

export default function App() {
  const { hasChosenLang, hasProtectedAccess, isVideoCallActive } = useApp();
  const location = useLocation();

  React.useEffect(() => {
    return initViewportKeyboardHandler();
  }, []);

  // Standalone routes without App Shell (no Navbar or Sidebar)
  const isStandaloneRoute =
    location.pathname === '/' ||
    location.pathname === '/landing' ||
    location.pathname === '/login' ||
    location.pathname === '/signup' ||
    location.pathname === '/auth';

  return (
    <>
      <ScrollToTop />
      <AuthModal />
      <GuestLimitModal />
      {!hasChosenLang ? (
        <LanguageGate />
      ) : isStandaloneRoute ? (
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/landing" element={<LandingPage />} />
          <Route path="/login" element={<Auth />} />
          <Route path="/signup" element={<Auth />} />
          <Route path="/auth" element={<Navigate to="/login" replace />} />
          <Route path="*" element={<Navigate to={hasProtectedAccess ? '/dashboard' : '/'} replace />} />
        </Routes>
      ) : !hasProtectedAccess ? (
        <Navigate to="/" replace />
      ) : (
        <div className={`app-shell ${isVideoCallActive ? 'video-call-active-shell' : ''}`}>
          <Navbar />
          <div className="app-layout">
            <Sidebar />
            <main className="app-content">
              <Routes>
                <Route path="/dashboard" element={<ProtectedRoute><Home /></ProtectedRoute>} />
                <Route path="/home" element={<Navigate to="/dashboard" replace />} />
                <Route path="/updates" element={<ProtectedRoute><Updates /></ProtectedRoute>} />
                <Route path="/scan" element={<ProtectedRoute><Scan /></ProtectedRoute>} />
                <Route path="/diagnose" element={<ProtectedRoute><Diagnose /></ProtectedRoute>} />
                <Route path="/crop-planner" element={<ProtectedRoute><CropPlanner /></ProtectedRoute>} />
                <Route path="/calendar" element={<ProtectedRoute><Calendar /></ProtectedRoute>} />
                <Route path="/locate" element={<ProtectedRoute><Locate /></ProtectedRoute>} />
                <Route path="/schemes" element={<ProtectedRoute><Schemes /></ProtectedRoute>} />
                <Route path="/history" element={<ProtectedRoute><History /></ProtectedRoute>} />
                <Route path="/chat" element={<ProtectedRoute><Chat /></ProtectedRoute>} />
                <Route path="/video-call" element={<ProtectedRoute><VideoCall /></ProtectedRoute>} />
                <Route path="/profile" element={<ProtectedRoute><Profile /></ProtectedRoute>} />
                <Route path="/settings" element={<ProtectedRoute><Settings /></ProtectedRoute>} />
                <Route path="*" element={<Navigate to={hasProtectedAccess ? '/dashboard' : '/'} replace />} />
              </Routes>
            </main>
          </div>
        </div>
      )}
    </>
  );
}
