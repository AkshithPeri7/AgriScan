import React, { useEffect } from 'react';
import { Routes, Route, Navigate, useNavigate, useLocation } from 'react-router-dom';
import { useApp } from './context/AppContext';
import Navbar from './components/Navbar';
import LanguageGate from './screens/LanguageGate';
import Home from './screens/Home';
import Scan from './screens/Scan';
import Diagnose from './screens/Diagnose';
import Locate from './screens/Locate';
import History from './screens/History';
import Chat from './screens/Chat';

export default function App() {
  const { hasChosenLang, farmerUser } = useApp();
  const navigate = useNavigate();
  const location = useLocation();

  // On fresh app reopening (new browser session):
  // If user is logged in to their profile, direct them to the Home page
  useEffect(() => {
    if (farmerUser && farmerUser.isLoggedIn) {
      const sessionActive = sessionStorage.getItem('agriscan_session_active');
      if (!sessionActive) {
        sessionStorage.setItem('agriscan_session_active', '1');
        if (location.pathname !== '/') {
          navigate('/', { replace: true });
        }
      }
    }
  }, [farmerUser, navigate, location.pathname]);

  // If user hasn't chosen language or has not logged in on fresh launch
  if (!hasChosenLang) {
    return <LanguageGate />;
  }

  return (
    <div className="app-shell">
      <Navbar />
      <main className="app-content">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/scan" element={<Scan />} />
          <Route path="/diagnose" element={<Diagnose />} />
          <Route path="/locate" element={<Locate />} />
          <Route path="/history" element={<History />} />
          <Route path="/chat" element={<Chat />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}
