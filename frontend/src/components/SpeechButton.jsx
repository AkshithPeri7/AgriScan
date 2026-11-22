import React, { useState, useEffect } from 'react';
import { Volume2, VolumeX } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { speakTextUniversal, stopAllSpeech } from '../utils/speech';
import './SpeechButton.css';

export default function SpeechButton({ textToRead, text, label, title, className = '' }) {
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

    const cleanText = textToRead || text || 'Diagnosis report ready. Please inspect the prescribed cures.';

    speakTextUniversal(cleanText, selectedLang, {
      onStart: () => setIsSpeaking(true),
      onEnd: () => setIsSpeaking(false),
      onError: () => setIsSpeaking(false)
    });
  };

  const defaultIdleLabel = t.diagnose_listen || 'Listen (Audio)';
  const defaultSpeakingLabel = t.diagnose_stop_audio || 'Stop Audio';
  const buttonLabel = label || (isSpeaking ? defaultSpeakingLabel : defaultIdleLabel);
  const buttonTitle = title || (isSpeaking ? defaultSpeakingLabel : defaultIdleLabel);

  return (
    <button
      type="button"
      className={`speech-btn ${isSpeaking ? 'speaking' : ''} ${className}`}
      onClick={handleToggleSpeech}
      title={buttonTitle}
    >
      {isSpeaking ? (
        <>
          <VolumeX size={18} className="spin-slow" />
          <span>{buttonLabel}</span>
          <span className="speech-pulse" />
        </>
      ) : (
        <>
          <Volume2 size={18} />
          <span>{buttonLabel}</span>
        </>
      )}
    </button>
  );
}
