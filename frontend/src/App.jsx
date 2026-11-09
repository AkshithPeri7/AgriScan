import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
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
  const { hasChosenLang } = useApp();

  // If user hasn't chosen language or has closed/reopened the application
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
