import React, { useState, useEffect } from 'react';
import { Volume2, VolumeX } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { speakTextUniversal, stopAllSpeech } from '../utils/speech';
import './SpeechButton.css';

export default function SpeechButton({ textToRead }) {
  const { selectedLang, t } = useApp();
  const [isSpeaking, setIsSpeaking] = useState(false);

  useEffect(() => {
    return () => {
      stopAllSpeech();
    };
  }, []);

  const handleToggleSpeech = () => {
    if (isSpeaking) {
      stopAllSpeech();
      setIsSpeaking(false);
      return;
    }

    const cleanText = textToRead || 'Diagnosis report ready. Please inspect the prescribed cures.';

    speakTextUniversal(cleanText, selectedLang, {
      onStart: () => setIsSpeaking(true),
      onEnd: () => setIsSpeaking(false),
      onError: () => setIsSpeaking(false)
    });
  };

  return (
    <button
      type="button"
      className={`speech-btn ${isSpeaking ? 'speaking' : ''}`}
      onClick={handleToggleSpeech}
      title={isSpeaking ? (t.diagnose_stop_audio || 'Stop Audio') : (t.diagnose_listen || 'Listen (Audio)')}
    >
      {isSpeaking ? (
        <>
          <VolumeX size={18} className="spin-slow" />
          <span>{t.diagnose_stop_audio || 'Stop Audio'}</span>
          <span className="speech-pulse" />
        </>
      ) : (
        <>
          <Volume2 size={18} />
          <span>{t.diagnose_listen || 'Listen (Audio)'}</span>
        </>
      )}
    </button>
  );
}
