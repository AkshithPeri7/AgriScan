import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { sendVideoFrameChat, saveReportToHistory } from '../api/client';
import PrescriptionSlipModal from '../components/PrescriptionSlipModal';
import {
  buildUnifiedDiagnosisReport,
  exportReportPdfUniversal,
  shareReportUniversal
} from '../utils/reportExport';
import {
  speakTextUniversal,
  stopAllSpeech,
  createUnifiedSpeechRecognizer,
  checkNativeVoiceAvailability,
  ensureNativeCameraPermission,
  getSpeechPlatform,
  LANG_SPEECH_MAP
} from '../utils/speech';
import { VideoCallSessionController, isAssessableVideoResult } from './videoCallSession';
import { getCropDisplayName } from '../utils/cropNames';
import { getLocalizedSeverityLabel } from '../utils/localizedData';
import {
  Camera,
  RefreshCw,
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  PhoneOff,
  CheckCircle2,
  AlertCircle,
  Sparkles,
  SwitchCamera,
  Radio,
  Image as ImageIcon,
  ArrowLeft,
  ChevronDown,
  ChevronUp,
  Send,
  RotateCcw,
  Square,
  FileText,
  BookmarkCheck,
  BookmarkPlus,
  FileDown,
  Share2,
  LogIn,
  UserPlus
} from 'lucide-react';
import './VideoCall.css';

const OPEN_VIDEO_GREETINGS = {
  te: 'అగ్రిస్కాన్‌కు స్వాగతం. ఈ రోజు మీ వ్యవసాయ ప్రశ్నలలో నేను ఎలా సహాయపడగలను?',
  kn: 'ಅಗ್ರಿಸ್ಕ್ಯಾನ್‌ಗೆ ಸ್ವಾಗತ. ಇಂದು ನಿಮ್ಮ ಕೃಷಿ ಪ್ರಶ್ನೆಗಳಿಗೆ ನಾನು ಹೇಗೆ ಸಹಾಯ ಮಾಡಬಹುದು?',
  hi: 'एग्रीस्कैन में आपका स्वागत है। आज मैं आपके खेती से जुड़े सवालों में कैसे मदद कर सकता हूँ?',
  ta: 'அக்ரிஸ்கேனுக்கு வரவேற்கிறோம். இன்று உங்கள் விவசாய கேள்விகளுக்கு நான் எவ்வாறு உதவ முடியும்?',
  ml: 'അഗ്രിസ്കാനിലേക്ക് സ്വാഗതം. ഇന്ന് നിങ്ങളുടെ കൃഷി ചോദ്യങ്ങളിൽ എനിക്ക് എങ്ങനെ സഹായിക്കാനാകും?',
  mr: 'ॲग्रीस्कॅनमध्ये आपले स्वागत आहे. आज मी तुमच्या शेतीविषयक प्रश्नांमध्ये कशी मदत करू शकतो?',
  gu: 'એગ્રીસ્કેનમાં તમારું સ્વાગત છે. આજે હું તમારા ખેતીના પ્રશ્નોમાં કેવી રીતે મદદ કરી શકું?',
  pa: 'ਐਗਰੀਸਕੈਨ ਵਿੱਚ ਤੁਹਾਡਾ ਸਵਾਗਤ ਹੈ। ਅੱਜ ਮੈਂ ਤੁਹਾਡੇ ਖੇਤੀਬਾੜੀ ਸਵਾਲਾਂ ਵਿੱਚ ਕਿਵੇਂ ਮਦਦ ਕਰ ਸਕਦਾ ਹਾਂ?',
  bn: 'এগ্রিস্ক্যানে আপনাকে স্বাগতম। আজ আমি আপনার চাষাবাদ সংক্রান্ত প্রশ্নে কীভাবে সাহায্য করতে পারি?',
  or: 'ଏଗ୍ରିସ୍କାନକୁ ସ୍ୱಾಗତ। ଆଜି ମୁଁ ଆପଣଙ୍କ ଚାଷ ସମ୍ବନ୍ଧୀୟ ପ୍ରଶ୍ନରେ କିପରି ସାହାଯ୍ୟ କରିପାରିବି?',
  as: 'এগ্ৰিস্কেনলৈ স্বাগতম। আজি মই আপোনাৰ খেতিৰ প্ৰশ্নবোৰত কেনেকৈ সহায় কৰিব পাৰোঁ?',
  ur: 'ایگری اسکین میں خوش آمدید۔ آج میں آپ کے کاشتکاری کے سوالات میں کس طرح مدد کر سکتا ہوں؟',
  en: 'Welcome to AgriScan. How can I help you with your crops today?'
};

const CLARIFYING_OPTIONS = {
  te: [
    { label: '🔍 మొక్కను గుర్తించండి', query: 'ఈ మొక్క లేదా పంట ఏమిటి? దయచేసి గుర్తించండి.', target: 'leaf' },
    { label: '🌿 ఆకు ఆరోగ్యం & తెగుళ్లు', query: 'ఈ పంట ఆకును పరిశీలించి తెగుళ్లు మరియు నివారణ చర్యలు చెప్పండి.', target: 'leaf' },
    { label: '🌱 నేల / మట్టి విశ్లేషణ', query: 'ఈ వ్యవసాయ నేల మరియు మట్టి పరిస్థితిని విశ్లేషించండి.', target: 'soil' }
  ],
  kn: [
    { label: '🔍 ಸಸ್ಯವನ್ನು ಗುರುತಿಸಿ', query: 'ಇದು ಯಾವ ಬೆಳೆ ಅಥವಾ ಸಸ್ಯ? ದಯವಿಟ್ಟು ಗುರುತಿಸಿ.', target: 'leaf' },
    { label: '🌿 ಎಲೆ ಆರೋಗ್ಯ & ರೋಗ', query: 'ಈ ಬೆಳೆಯ ಎಲೆಯ ರೋಗ ಲಕ್ಷಣಗಳನ್ನು ಪರಿಶೀಲಿಸಿ ಮತ್ತು ಔಷಧ ತಿಳಿಸಿ.', target: 'leaf' },
    { label: '🌱 ಮಣ್ಣಿನ ಗುಣ ವಿಶ್ಲೇಷಣೆ', query: 'ಈ ಹೊಲದ ಮಣ್ಣಿನ ಸ್ಥಿತಿಯನ್ನು ವಿಶ್ಲೇಷಿಸಿ.', target: 'soil' }
  ],
  hi: [
    { label: '🔍 पौधा पहचानें', query: 'यह कौन सा पौधा या फसल है? कृपया पहचानें।', target: 'leaf' },
    { label: '🌿 पत्ती स्वास्थ्य व रोग', query: 'इस पत्ती के रोग लक्षणों की जांच करें और उपचार बताएं।', target: 'leaf' },
    { label: '🌱 मिट्टी परीक्षण', query: 'खेत की इस मिट्टी की बनावट और स्वास्थ्य की जांच करें।', target: 'soil' }
  ],
  ta: [
    { label: '🔍 தாவரத்தை அடையாளம் காணவும்', query: 'இது என்ன பயிர்? அடையாளம் காணவும்.', target: 'leaf' },
    { label: '🌿 இலை நோய் பரிசோதனை', query: 'இந்த இலையில் உள்ள நோய் அறிகுறிகளை ஆய்வு செய்யவும்.', target: 'leaf' },
    { label: '🌱 மண் பரிசோதனை', query: 'விவசாய நிலத்தின் மண்ணை ஆய்வு செய்யவும்.', target: 'soil' }
  ],
  en: [
    { label: '🔍 Identify Plant', query: 'What plant or crop is this? Please identify the species.', target: 'leaf' },
    { label: '🌿 Check Leaf Health', query: 'Examine this plant leaf for any diseases, lesions or deficiency symptoms.', target: 'leaf' },
    { label: '🌱 Analyze Soil', query: 'Analyze this agricultural soil surface texture and moisture condition.', target: 'soil' }
  ]
};

const LOCALIZED_VOICE_QUESTIONS = {
  te: [
    'ఈ ఆకుపై ఏ తెగులు కనిపిస్తోంది?',
    'ఈ పంట నేల మరియు మట్టి ఆరోగ్యం ఎలా ఉంది?',
    'సేంద్రీయ పిచికారీ మందు ఏమిటి?',
    'దీనికి నివారణ చర్యలు ఏమిటి?'
  ],
  kn: [
    'ಈ ಎಲೆಗೆ ಯಾವ ರೋಗ ಬಂದಿದೆ?',
    'ಈ ಬೆಳೆಯ ಮಣ್ಣು ಹೇಗಿದೆ?',
    'ಯಾವ ಸಾವಯವ ಔಷಧಿ ಸಿಂಪಡಿಸಬೇಕು?',
    'ರೋಗ ತಡೆಗಟ್ಟುವುದು ಹೇಗೆ?'
  ],
  hi: [
    'इस पत्ती पर कौन सा रोग है?',
    'इस फसल की मिट्टी कैसी है?',
    'जैविक उपचार क्या है?',
    'रोकथाम के उपाय क्या हैं?'
  ],
  ta: [
    'இந்த இலையில் என்ன நோய் உள்ளது?',
    'இந்த பயிரின் மண் நிலை என்ன?',
    'இயற்கை மருந்து என்ன?',
    'கட்டுப்படுத்துவது எப்படி?'
  ],
  ml: [
    'ഈ ഇലയിൽ എന്ത് രോഗമാണ് ഉള്ളത്?',
    'മണ്ണിന്റെ ആരോഗ്യം എങ്ങനെയുണ്ട്?',
    'ജൈവ സ്പ്രേ ഏതാണ്?',
    'ഇത് എങ്ങനെ തടയാം?'
  ],
  mr: [
    'या पानावर कोणता रोग आहे?',
    'मातीचे आरोग्य कसे आहे?',
    'सेंद्रिय उपाय कोणता आहे?',
    'रोग कसा रोखावा?'
  ],
  gu: [
    'આ પાંદડા પર કયો રોગ છે?',
    'જમીન અને માટી કેવી છે?',
    'સેન્દ્રીય ઉપાય કયો છે?',
    'રોગ નિયંત્રણ કેવી રીતે કરવું?'
  ],
  pa: [
    'ਇਸ ਪੱਤੇ ਤੇ ਕਿਹੜੀ ਬਿਮਾਰੀ ਹੈ?',
    'ਮਿੱਟੀ ਦੀ ਸਿਹਤ ਕਿਵੇਂ ਹੈ?',
    'ਜੈਵਿਕ ਸਪਰੇਅ ਕਿਹੜੀ ਹੈ?',
    'ਰੋਕਥਾਮ ਕਿਵੇਂ ਕਰੀਏ?'
  ],
  bn: [
    'এই পাতায় কী রোগ হয়েছে?',
    'মাটির স্বাস্থ্য কেমন?',
    'জৈব স্প্রে কোনটি?',
    'কীভাবে রোগ প্রতিরোধ করব?'
  ],
  or: [
    'ଏହି ପତ୍ରରେ କେଉଁ ରୋଗ ଅଛି?',
    'ମାଟିର ସ୍ୱାସ୍ଥ୍ୟ କିପରି ଅଛି?',
    'ଜୈବିକ ସ୍ପ୍ରେ କଣ?',
    'ରୋଗ କିପରି ରୋକିବେ?'
  ],
  as: [
    'এই পাতত কি ৰোগ হৈছে?',
    'মাটিৰ স্বাস্থ্য কেনেকুৱা?',
    'জৈৱিক স্প্ৰে’ কি?',
    'ৰোগ কেনেকৈ প্ৰতিৰোধ কৰিব?'
  ],
  ur: [
    'اس پتے پر کون سی بیماری ہے؟',
    'مٹی کی صحت کیسی ہے؟',
    'نامیاتی سپرے کون سا ہے؟',
    'بچاؤ کی تدابیر کیا ہیں؟'
  ],
  en: [
    'What disease is on this leaf?',
    'How is the soil health?',
    'What organic care helps?',
    'How to prevent spread?'
  ]
};

/**
 * Resizes captured Video Call specimen JPEG cleanly so full reports & DB history thumbnails stay fast.
 */
function compressDataUrlThumbnail(dataUrl, maxDim = 480) {
  return new Promise((resolve) => {
    if (!dataUrl || typeof dataUrl !== 'string' || !dataUrl.startsWith('data:image/')) {
      resolve(null);
      return;
    }
    try {
      const img = new Image();
      img.onload = () => {
        try {
          const w = img.width || maxDim;
          const h = img.height || maxDim;
          const scale = Math.min(1, maxDim / Math.max(w, h));
          const canvas = document.createElement('canvas');
          canvas.width = Math.max(1, Math.round(w * scale));
          canvas.height = Math.max(1, Math.round(h * scale));
          const ctx = canvas.getContext('2d');
          ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
          resolve(canvas.toDataURL('image/jpeg', 0.78));
        } catch (_) {
          resolve(dataUrl);
        }
      };
      img.onerror = () => resolve(dataUrl);
      img.src = dataUrl;
    } catch (_) {
      resolve(dataUrl);
    }
  });
}

/**
 * Checks whether an offscreen canvas frame actually contains an illuminated initialized picture
 * rather than an uninitialized black/blank camera hardware frame.
 */
function sampleCanvasFrameLuminance(canvas) {
  try {
    const ctx = canvas.getContext('2d');
    if (!ctx || canvas.width < 16 || canvas.height < 16) return 0;
    const stepX = Math.max(1, Math.floor(canvas.width / 6));
    const stepY = Math.max(1, Math.floor(canvas.height / 6));
    let sum = 0;
    let count = 0;
    for (let y = stepY; y < canvas.height - stepY; y += stepY) {
      for (let x = stepX; x < canvas.width - stepX; x += stepX) {
        const px = ctx.getImageData(x, y, 1, 1).data;
        sum += 0.299 * px[0] + 0.587 * px[1] + 0.114 * px[2];
        count++;
      }
    }
    return count > 0 ? sum / count : 0;
  } catch (_) {
    return 128; // Cannot inspect pixels -> do not block capture
  }
}

export default function VideoCall({ isModal = false, isOpen = true, onClose = null }) {
  const {
    t,
    selectedCrop,
    selectedLang,
    setLatestDiagnosis,
    farmerUser,
    displayFarmerName,
    userLocation,
    isGuest,
    isGuestLimitReached,
    openGuestLimitModal,
    refreshGuestQuota,
    setIsVideoCallActive
  } = useApp();
  const navigate = useNavigate();

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const recognizerRef = useRef(null);
  const streamRef = useRef(null);
  const fileInputRef = useRef(null);
  const isOpenRef = useRef(isOpen);
  const isMutedRef = useRef(false);
  const isAiMutedRef = useRef(false);
  const isAnalyzingRef = useRef(false);
  const isMountedRef = useRef(true);
  const cameraRequestIdRef = useRef(0);
  const sessionRef = useRef(new VideoCallSessionController());
  const selectedLangRef = useRef(selectedLang);
  const durationTimerRef = useRef(null);
  const isAiSpeakingRef = useRef(false);

  const [callStatus, setCallStatus] = useState('idle'); // 'idle' | 'active' | 'ended'
  const [voiceNotice, setVoiceNotice] = useState(null);
  const [analysisError, setAnalysisError] = useState(null);
  const [stream, setStream] = useState(null);
  const [cameraError, setCameraError] = useState(null);
  const [callDuration, setCallDuration] = useState(0);
  const [isMuted, setIsMuted] = useState(false);
  const [isAiMuted, setIsAiMuted] = useState(false);
  const [facingMode, setFacingMode] = useState('environment');

  // Scan target & upload state
  const [scanTarget, setScanTarget] = useState('leaf'); // 'leaf' | 'soil'
  const scanTargetRef = useRef('leaf');
  const [uploadedImage, setUploadedImage] = useState(null);
  const uploadedImageRef = useRef(null);

  // Real-time AI & response drawer state
  const [isAiThinking, setIsAiThinking] = useState(false);
  const [aiThinkingElapsed, setAiThinkingElapsed] = useState(0);
  const [isAiSpeaking, setIsAiSpeaking] = useState(false);
  const [userTranscript, setUserTranscript] = useState('');
  const [textQuery, setTextQuery] = useState('');
  const [micWarning, setMicWarning] = useState(null);
  const [showDetails, setShowDetails] = useState(false);
  const [detectedData, setDetectedData] = useState(null);
  const [lastValidDiagnosis, setLastValidDiagnosis] = useState(null);

  // Assessment Report, History Save & Export states
  const [isReportModalOpen, setIsReportModalOpen] = useState(false);
  const [savedReportMap, setSavedReportMap] = useState({});
  const [isSavingReport, setIsSavingReport] = useState(false);
  const [saveNotice, setSaveNotice] = useState(null); // { type: 'success'|'error'|'guest'|'pdf', text }
  const isSavingReportRef = useRef(false);

  const getGreeting = (langCode = selectedLangRef.current) =>
    OPEN_VIDEO_GREETINGS[langCode] || OPEN_VIDEO_GREETINGS.en;

  const [aiSpokenText, setAiSpokenText] = useState(getGreeting);

  useEffect(() => {
    selectedLangRef.current = selectedLang;
  }, [selectedLang]);

  useEffect(() => {
    isAiMutedRef.current = isAiMuted;
  }, [isAiMuted]);

  useEffect(() => {
    isOpenRef.current = isOpen;
  }, [isOpen]);

  useEffect(() => {
    isMutedRef.current = isMuted;
  }, [isMuted]);

  useEffect(() => {
    scanTargetRef.current = scanTarget;
  }, [scanTarget]);

  useEffect(() => {
    uploadedImageRef.current = uploadedImage;
  }, [uploadedImage]);

  // Synchronize global mobile bottom-navigation visibility cleanly with active Video Call state
  useEffect(() => {
    const active = callStatus === 'active' && isOpen;
    setIsVideoCallActive?.(active);
    return () => {
      setIsVideoCallActive?.(false);
    };
  }, [callStatus, isOpen, setIsVideoCallActive]);

  useEffect(() => {
    let timer = null;
    if (isAiThinking) {
      setAiThinkingElapsed(0);
      timer = setInterval(() => {
        setAiThinkingElapsed((prev) => prev + 1);
      }, 1000);
    } else {
      setAiThinkingElapsed(0);
    }
    return () => {
      if (timer) clearInterval(timer);
    };
  }, [isAiThinking]);

  const stopCamera = () => {
    cameraRequestIdRef.current++;

    if (streamRef.current) {
      try {
        (streamRef.current.getTracks() || []).forEach((track) => {
          try {
            track.stop();
            track.enabled = false;
          } catch (_) {}
        });
      } catch (_) {}
      streamRef.current = null;
    }

    if (videoRef.current) {
      try {
        const activeStream = videoRef.current.srcObject;
        if (activeStream?.getTracks) {
          activeStream.getTracks().forEach((track) => {
            try {
              track.stop();
              track.enabled = false;
            } catch (_) {}
          });
        }
        videoRef.current.pause();
        videoRef.current.srcObject = null;
      } catch (_) {}
    }

    setStream(null);
  };

  const stopDurationTimer = () => {
    if (durationTimerRef.current) {
      clearInterval(durationTimerRef.current);
      durationTimerRef.current = null;
    }
  };

  const stopSpeechRecognition = async () => {
    if (recognizerRef.current) {
      const rec = recognizerRef.current;
      recognizerRef.current = null;
      try {
        await rec.stop();
      } catch (_) {}
    }
  };

  const cleanupResources = (nextStatus = 'idle') => {
    sessionRef.current.endCall();
    stopDurationTimer();
    isAnalyzingRef.current = false;
    isMutedRef.current = true;
    isAiSpeakingRef.current = false;
    uploadedImageRef.current = null;

    stopSpeechRecognition();
    stopCamera();
    stopAllSpeech();

    if (isMountedRef.current) {
      setCallStatus(nextStatus);
      setIsVideoCallActive?.(false);
      setUploadedImage(null);
      setScanTarget('leaf');
      scanTargetRef.current = 'leaf';
      setCallDuration(0);
      setIsAiSpeaking(false);
      setIsAiThinking(false);
      setUserTranscript('');
      setShowDetails(false);
      setAnalysisError(null);
      setMicWarning(null);
    }
  };

  const handleEndCall = () => {
    cleanupResources('ended');
  };

  const handleClose = () => {
    cleanupResources('idle');
    isOpenRef.current = false;
    if (onClose) {
      onClose();
    } else {
      navigate('/dashboard');
    }
  };

  const speakAiResponse = (
    text,
    onFinish = null,
    expectedSessionId = sessionRef.current.activeSessionId,
    preferInstantLocal = false,
    forcePlay = false
  ) => {
    const session = sessionRef.current;
    if (!isOpenRef.current || !session.canSpeak(expectedSessionId) || !text) return;
    if (isAiMutedRef.current && !forcePlay) {
      if (onFinish) onFinish();
      return;
    }

    // Suspend STT cleanly BEFORE speech begins to prevent audio echo feedback loops
    stopSpeechRecognition();
    isAiSpeakingRef.current = true;
    setIsAiSpeaking(true);
    setVoiceNotice(null);
    stopAllSpeech();

    const finishSpeech = (endedSessionId) => {
      if (!isMountedRef.current || !session.isActiveSession(endedSessionId)) {
        isAiSpeakingRef.current = false;
        return;
      }
      setIsAiSpeaking(false);
      isAiSpeakingRef.current = false;
      if (onFinish) onFinish();
      session.scheduleTimer(
        () => {
          if (
            isOpenRef.current &&
            session.isActiveSession(endedSessionId) &&
            !isMutedRef.current &&
            !isAiSpeakingRef.current &&
            !isAnalyzingRef.current
          ) {
            startLiveSpeechRecognition();
          }
        },
        380,
        endedSessionId
      );
    };

    const handle = speakTextUniversal(text, selectedLangRef.current, {
      preferLocalFirst: preferInstantLocal,
      signal: session.getRequestSignal(),
      onStart: () => {
        if (isMountedRef.current && session.canSpeak(expectedSessionId)) {
          setIsAiSpeaking(true);
          isAiSpeakingRef.current = true;
        }
      },
      onVoiceUnavailable: (lang) => {
        if (isMountedRef.current && session.canSpeak(expectedSessionId)) {
          const langMeta = LANG_SPEECH_MAP[lang] || LANG_SPEECH_MAP.en;
          setVoiceNotice(
            t.video_voice_unavailable ||
              `Localized voice audio unavailable for ${langMeta.native} (${langMeta.bcp47}). Install the Android Speech Services pack or verify backend connection.`
          );
        }
      },
      onEnd: () => finishSpeech(expectedSessionId),
      onError: () => finishSpeech(expectedSessionId)
    });

    session.trackSpeech(handle);
  };

  const handleStartCall = async () => {
    if (!isOpenRef.current || !isMountedRef.current) return;

    const session = sessionRef.current;
    const sessionId = session.startCall();
    stopDurationTimer();

    isAnalyzingRef.current = false;
    isMutedRef.current = false;
    isAiMutedRef.current = false;
    isAiSpeakingRef.current = false;
    uploadedImageRef.current = null;

    setVoiceNotice(null);
    setAnalysisError(null);
    setMicWarning(null);
    setCameraError(null);
    setUploadedImage(null);
    setDetectedData(null);
    setLastValidDiagnosis(null);
    setShowDetails(false);
    setIsMuted(false);
    setIsAiMuted(false);
    setCallDuration(0);
    setCallStatus('active');
    setIsVideoCallActive?.(true);

    const greeting = getGreeting(selectedLangRef.current);
    setAiSpokenText(greeting);

    durationTimerRef.current = setInterval(() => {
      if (isMountedRef.current && session.isActiveSession(sessionId)) {
        setCallDuration((prev) => prev + 1);
      }
    }, 1000);

    // Pre-check native TTS availability passively without blocking greeting speech
    if (getSpeechPlatform() === 'android_native') {
      checkNativeVoiceAvailability(selectedLangRef.current).catch(() => {});
    }

    // Start live camera asynchronously (never blocks immediate welcome speech)
    startCamera(facingMode, sessionId);

    // Greet ONCE per call session immediately upon pressing Start Call
    if (session.markGreetingDispatched(sessionId)) {
      speakAiResponse(greeting, null, sessionId, true);
    }
  };

  // Lifecycle listeners: Web popstate/beforeunload/visibilitychange + Capacitor Android Back/Background
  useEffect(() => {
    isMountedRef.current = true;
    const onExternalLeave = () => {
      sessionRef.current.dispose();
      stopDurationTimer();
      stopSpeechRecognition();
      stopCamera();
      stopAllSpeech();
      setIsVideoCallActive?.(false);
    };

    const onVisibilityChange = () => {
      if (document.hidden && sessionRef.current.status === 'active') {
        cleanupResources('idle');
      }
    };

    const onLogoutCleanup = () => {
      onExternalLeave();
      if (isMountedRef.current) {
        setDetectedData(null);
        setLastValidDiagnosis(null);
        setAnalysisError(null);
        setShowDetails(false);
        setSaveNotice(null);
        setSavedReportMap({});
      }
    };

    window.addEventListener('popstate', onExternalLeave);
    window.addEventListener('beforeunload', onExternalLeave);
    window.addEventListener('pagehide', onExternalLeave);
    window.addEventListener('agriscan_logout', onLogoutCleanup);
    document.addEventListener('visibilitychange', onVisibilityChange);

    let capAppStateHandle = null;
    let capBackHandle = null;
    let cancelled = false;

    if (typeof window !== 'undefined' && window.Capacitor?.isNativePlatform?.()) {
      import('@capacitor/app')
        .then(async ({ App }) => {
          if (cancelled) return;
          capAppStateHandle = await App.addListener('appStateChange', ({ isActive }) => {
            if (!isActive && sessionRef.current.status === 'active') {
              cleanupResources('idle');
            }
          });
          capBackHandle = await App.addListener('backButton', () => {
            if (sessionRef.current.status === 'active') {
              cleanupResources('idle');
              if (onClose) onClose();
              else navigate('/dashboard');
            }
          });
        })
        .catch(() => {});
    }

    return () => {
      cancelled = true;
      window.removeEventListener('popstate', onExternalLeave);
      window.removeEventListener('beforeunload', onExternalLeave);
      window.removeEventListener('pagehide', onExternalLeave);
      window.removeEventListener('agriscan_logout', onLogoutCleanup);
      document.removeEventListener('visibilitychange', onVisibilityChange);
      try { capAppStateHandle?.remove?.(); } catch (_) {}
      try { capBackHandle?.remove?.(); } catch (_) {}
      isMountedRef.current = false;
      isOpenRef.current = false;
      onExternalLeave();
    };
  }, []);

  useEffect(() => {
    isOpenRef.current = isOpen;
    if (!isOpen) {
      cleanupResources('idle');
    }
  }, [isOpen]);

  // Synchronize greeting preview when idle; update STT language cleanly when active
  useEffect(() => {
    if (callStatus !== 'active') {
      setAiSpokenText(getGreeting(selectedLang));
    } else if (!isMutedRef.current && !isAiSpeakingRef.current && !isAnalyzingRef.current) {
      startLiveSpeechRecognition();
    }
  }, [selectedLang]);

  const startCamera = async (facing = 'environment', expectedSessionId = sessionRef.current.activeSessionId) => {
    stopCamera();
    const requestId = ++cameraRequestIdRef.current;
    setCameraError(null);

    if (
      !isMountedRef.current ||
      !isOpenRef.current ||
      !sessionRef.current.isActiveSession(expectedSessionId) ||
      uploadedImageRef.current
    ) {
      return;
    }

    // Request native Android CAMERA runtime permission cleanly if on Capacitor Android
    const perm = await ensureNativeCameraPermission();
    if (!perm?.granted) {
      if (sessionRef.current.isActiveSession(expectedSessionId)) {
        setCameraError(t.video_cam_error_fallback || 'Camera permission denied. You can still upload a crop or soil photo.');
      }
      return;
    }

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      if (sessionRef.current.isActiveSession(expectedSessionId)) {
        setCameraError(t.video_cam_error_fallback || 'Camera access unavailable. You can still upload a crop or soil photo to analyze.');
      }
      return;
    }

    try {
      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: facing, width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: false
      });

      if (
        requestId !== cameraRequestIdRef.current ||
        !isOpenRef.current ||
        !isMountedRef.current ||
        !sessionRef.current.isActiveSession(expectedSessionId) ||
        uploadedImageRef.current
      ) {
        mediaStream.getTracks().forEach((tr) => {
          try {
            tr.stop();
            tr.enabled = false;
          } catch (_) {}
        });
        return;
      }

      streamRef.current = mediaStream;
      setStream(mediaStream);
      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
        videoRef.current.play().catch(() => {});
      }
    } catch (err) {
      if (
        requestId === cameraRequestIdRef.current &&
        isOpenRef.current &&
        isMountedRef.current &&
        sessionRef.current.isActiveSession(expectedSessionId)
      ) {
        console.warn('Camera access error:', err);
        setCameraError(t.video_cam_error_fallback || 'Camera access unavailable. You can still upload a crop or soil photo to analyze.');
      }
    }
  };

  useEffect(() => {
    if (videoRef.current && stream) {
      videoRef.current.srcObject = stream;
      videoRef.current.play().catch(() => {});
    }
  }, [stream]);

  const handleToggleFacingMode = () => {
    const next = facingMode === 'environment' ? 'user' : 'environment';
    setFacingMode(next);
    if (!uploadedImageRef.current && sessionRef.current.status === 'active') {
      startCamera(next, sessionRef.current.activeSessionId);
    }
  };

  const startLiveSpeechRecognition = async () => {
    await stopSpeechRecognition();

    const session = sessionRef.current;
    const recognitionSessionId = session.activeSessionId;
    if (
      !isOpenRef.current ||
      !session.canSpeak(recognitionSessionId) ||
      isMutedRef.current ||
      isAiSpeakingRef.current
    ) {
      return;
    }

    const recognizer = createUnifiedSpeechRecognizer(selectedLangRef.current, {
      continuous: true,
      onPartial: (transcript) => {
        if (
          !session.isActiveSession(recognitionSessionId) ||
          isMutedRef.current ||
          isAiSpeakingRef.current
        ) {
          setUserTranscript('');
          return;
        }
        setUserTranscript(transcript);
      },
      onFinal: (transcript) => {
        if (
          !session.isActiveSession(recognitionSessionId) ||
          isMutedRef.current ||
          isAiSpeakingRef.current
        ) {
          setUserTranscript('');
          return;
        }
        const finalQuery = transcript.trim();
        setUserTranscript(finalQuery);
        if (finalQuery.length >= 3 && !isAnalyzingRef.current) {
          captureAndAnalyzeFrame(finalQuery);
        }
      },
      onError: (errCode) => {
        if (!isMountedRef.current || !session.isActiveSession(recognitionSessionId)) return;
        if (errCode === 'permission_denied') {
          setIsMuted(true);
          isMutedRef.current = true;
          setMicWarning(
            t.mic_permission_denied || 'Microphone permission denied. Type your question below instead.'
          );
        } else if (errCode === 'unavailable') {
          setMicWarning(
            t.mic_unavailable_hint || 'Speech recognition unavailable on this device. Type your question below.'
          );
        }
      },
      onEnd: () => {
        // Re-arm Android/Web recognizer only when session remains active, unmuted, idle, and AI is silent
        if (
          isMountedRef.current &&
          isOpenRef.current &&
          session.isActiveSession(recognitionSessionId) &&
          !isMutedRef.current &&
          !isAiSpeakingRef.current &&
          !isAnalyzingRef.current
        ) {
          session.scheduleTimer(
            () => {
              if (
                session.isActiveSession(recognitionSessionId) &&
                !isMutedRef.current &&
                !isAiSpeakingRef.current &&
                !isAnalyzingRef.current
              ) {
                startLiveSpeechRecognition();
              }
            },
            300,
            recognitionSessionId
          );
        }
      }
    });

    recognizerRef.current = recognizer;
    await recognizer.start();
  };

  const handleToggleMute = () => {
    const nextMute = !isMuted;
    setIsMuted(nextMute);
    isMutedRef.current = nextMute;
    setMicWarning(null);

    if (nextMute) {
      setUserTranscript('');
      stopSpeechRecognition();
    } else if (sessionRef.current.status === 'active' && !isAiSpeakingRef.current) {
      startLiveSpeechRecognition();
    }
  };

  const handleToggleSpeaker = () => {
    const nextAiMuted = !isAiMuted;
    setIsAiMuted(nextAiMuted);
    isAiMutedRef.current = nextAiMuted;

    if (nextAiMuted) {
      stopAllSpeech();
      isAiSpeakingRef.current = false;
      setIsAiSpeaking(false);
    }
  };

  const handleReplayOrStopVoice = () => {
    const sessionId = sessionRef.current.activeSessionId;
    if (!sessionRef.current.isActiveSession(sessionId)) return;

    if (isAiSpeaking) {
      stopAllSpeech();
      isAiSpeakingRef.current = false;
      setIsAiSpeaking(false);
      return;
    }

    if (isAiMutedRef.current) {
      setIsAiMuted(false);
      isAiMutedRef.current = false;
    }
    if (aiSpokenText) {
      speakAiResponse(aiSpokenText, null, sessionId, false, true);
    }
  };

  const captureStableLiveFrame = async (reqSessionId) => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (
      !video ||
      !canvas ||
      !streamRef.current ||
      video.readyState < 2 ||
      video.videoWidth < 160 ||
      video.videoHeight < 120
    ) {
      return null;
    }

    const drawToCanvas = () => {
      canvas.width = video.videoWidth || 640;
      canvas.height = video.videoHeight || 480;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    };

    drawToCanvas();
    // Guard against uninitialized dark hardware exposure frames on mobile WebView
    if (sampleCanvasFrameLuminance(canvas) < 8) {
      await new Promise((r) => setTimeout(r, 280));
      if (!sessionRef.current.isActiveSession(reqSessionId)) return null;
      drawToCanvas();
    }
    return canvas.toDataURL('image/jpeg', 0.88);
  };

  const captureAndAnalyzeFrame = async (question, overrideBase64 = null, overrideTarget = null) => {
    const session = sessionRef.current;
    const reqSessionId = session.activeSessionId;
    if (!isOpenRef.current || !session.isActiveSession(reqSessionId) || isAnalyzingRef.current) return;

    if (isGuest && isGuestLimitReached) {
      const limitMsg = t.guest_limit_desc || 'Your 2 free AI scans are complete. Please create an account or log in to continue.';
      setAnalysisError(limitMsg);
      setAiSpokenText(limitMsg);
      if (!isAiMutedRef.current && session.canSpeak(reqSessionId)) {
        speakAiResponse(limitMsg, null, reqSessionId);
      }
      openGuestLimitModal();
      return;
    }

    const analysisId = session.beginAnalysis(reqSessionId);
    if (!analysisId) return;

    // Clear outdated errors and previous diagnosis card cleanly whenever a new assessment starts
    setAnalysisError(null);
    setVoiceNotice(null);
    setDetectedData(null);
    setLastValidDiagnosis(null);
    setSaveNotice(null);
    setShowDetails(false);
    isAnalyzingRef.current = true;
    setIsAiThinking(true);

    stopAllSpeech();
    stopSpeechRecognition();
    isAiSpeakingRef.current = false;
    setIsAiSpeaking(false);

    const activeTarget = overrideTarget || scanTargetRef.current || 'leaf';
    let frameBase64 = overrideBase64 || uploadedImageRef.current || '';

    if (!frameBase64) {
      frameBase64 = await captureStableLiveFrame(reqSessionId);
      if (!frameBase64) {
        if (session.isCurrentAnalysis(reqSessionId, analysisId) && isMountedRef.current) {
          const noCamMsg = t.video_cam_error_fallback || 'Camera frame not ready yet. Point clearly at crop foliage or upload a photo.';
          setAnalysisError(noCamMsg);
          setAiSpokenText(noCamMsg);
          setIsAiThinking(false);
        }
        isAnalyzingRef.current = false;
        return;
      }
    }

    const defaultQ =
      activeTarget === 'soil'
        ? `Analyze the agricultural soil and ground condition for ${selectedCrop}`
        : 'Diagnose any visible symptoms in this plant leaf';

    try {
      const result = await sendVideoFrameChat(
        frameBase64,
        question || defaultQ,
        selectedCrop,
        selectedLangRef.current,
        [],
        activeTarget,
        { signal: session.getRequestSignal() }
      );

      // Discard stale inference results cleanly if superseded by a newer request or ended session
      if (!isMountedRef.current || !isOpenRef.current || !session.isCurrentAnalysis(reqSessionId, analysisId)) {
        return;
      }

      refreshGuestQuota();
      setAnalysisError(null);
      setSaveNotice(null);
      setAiSpokenText(result.spoken_response);

      const compactThumb = await compressDataUrlThumbnail(frameBase64, 480);
      if (!isMountedRef.current || !session.isCurrentAnalysis(reqSessionId, analysisId)) {
        return;
      }

      const enrichedResult = {
        ...result,
        assessment_id: analysisId,
        scan_id: analysisId,
        source_type: 'video_call',
        image_preview: compactThumb || frameBase64,
        timestamp: new Date().toISOString()
      };

      if (!isAssessableVideoResult(result)) {
        setDetectedData(null);
        setLastValidDiagnosis(null);
        setShowDetails(false);
        setAnalysisError(result.spoken_response);
      } else {
        setDetectedData(enrichedResult);
        setLastValidDiagnosis(enrichedResult);
      }

      if (!isAiMutedRef.current && session.isCurrentAnalysis(reqSessionId, analysisId)) {
        speakAiResponse(result.spoken_response, null, reqSessionId);
      } else if (!isMutedRef.current && session.isCurrentAnalysis(reqSessionId, analysisId)) {
        startLiveSpeechRecognition();
      }
    } catch (err) {
      if (err?.name === 'AbortError' || !session.isCurrentAnalysis(reqSessionId, analysisId)) {
        return;
      }
      if (err.code === 'GUEST_SCAN_LIMIT_REACHED') {
        refreshGuestQuota();
        openGuestLimitModal();
        return;
      }
      console.warn('Video frame AI inference error:', err);
      if (!isMountedRef.current || !isOpenRef.current || !session.isCurrentAnalysis(reqSessionId, analysisId)) {
        return;
      }

      const errMsg =
        t.weather_server_error_msg || 'AI service is temporarily unavailable. Check backend connection and retry.';
      setAnalysisError(errMsg);
      // Preserve last valid diagnosis card reference cleanly while surfacing retry notice
      if (lastValidDiagnosis && !detectedData) {
        setDetectedData(lastValidDiagnosis);
      }
    } finally {
      if (isMountedRef.current && session.isCurrentAnalysis(reqSessionId, analysisId)) {
        setIsAiThinking(false);
        setUserTranscript('');
      }
      isAnalyzingRef.current = false;
    }
  };

  const handlePhotoUpload = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const session = sessionRef.current;
    const uploadSessionId = session.activeSessionId;
    const reader = new FileReader();
    reader.onload = (ev) => {
      if (!session.isActiveSession(uploadSessionId) || !isMountedRef.current) return;
      const b64 = ev.target?.result;
      if (b64) {
        stopCamera();
        setAnalysisError(null);
        uploadedImageRef.current = b64;
        setUploadedImage(b64);
        captureAndAnalyzeFrame(
          scanTargetRef.current === 'soil'
            ? `Analyze the agricultural soil and ground condition for ${selectedCrop}`
            : 'Examine this plant leaf for crop species and health status',
          b64,
          scanTargetRef.current
        );
      }
    };
    reader.readAsDataURL(file);
    e.target.value = '';
  };

  const handleTextQuestionSubmit = (e) => {
    e.preventDefault();
    const q = textQuery.trim();
    if (!q || isAiThinking) return;
    setTextQuery('');
    captureAndAnalyzeFrame(q);
  };

  const activeSummaryData = detectedData && isAssessableVideoResult(detectedData) ? detectedData : null;
  const activeUnifiedReport = activeSummaryData
    ? buildUnifiedDiagnosisReport(activeSummaryData, {
        selectedCrop,
        assessmentId: activeSummaryData.assessment_id || activeSummaryData.scan_id
        })
      : null;

  const currentAssessmentKey = activeUnifiedReport?.assessment_id || activeUnifiedReport?.scan_id || null;
  const isCurrentReportSaved = Boolean(currentAssessmentKey && savedReportMap[currentAssessmentKey]);

  const handleViewFullReport = () => {
    if (!activeUnifiedReport) return;
    // Opening full report must never replay audio or trigger a second Ollama scan
    stopSpeechRecognition();
    stopAllSpeech();
    isAiSpeakingRef.current = false;
    setIsAiSpeaking(false);
    setLatestDiagnosis(activeUnifiedReport);
    setIsReportModalOpen(true);
  };

  const handleSaveReport = async () => {
    if (!activeUnifiedReport || isSavingReportRef.current || isCurrentReportSaved) return;

    if (isGuest || !farmerUser || farmerUser.isGuest) {
      try {
        sessionStorage.setItem('agriscan_pending_vc_report', JSON.stringify(activeUnifiedReport));
      } catch (_) {}
      setSaveNotice({
        type: 'guest',
        text: t.save_guest_login_hint || 'Sign in or create a farmer account to save Video Call assessments permanently to History.'
      });
      return;
    }

    isSavingReportRef.current = true;
    setIsSavingReport(true);
    setSaveNotice(null);

    try {
      const saved = await saveReportToHistory(
        {
          assessment_id: currentAssessmentKey,
          crop_name: activeUnifiedReport.crop || selectedCrop || 'Unknown',
          disease_name: activeUnifiedReport.disease_name || 'Visual AI Assessment',
          latin_name: activeUnifiedReport.latin_name || 'Provisional Visual Screening',
          severity: activeUnifiedReport.severity || 'Provisional',
          scan_target: activeUnifiedReport.scan_target || scanTarget,
          source_type: 'video_call',
          image_data_url: activeUnifiedReport.image_preview || null,
          diagnosis_data: {
            crop: activeUnifiedReport.crop,
            detected_crop: activeUnifiedReport.detected_crop,
            selected_crop: activeUnifiedReport.selected_crop,
            disease_name: activeUnifiedReport.disease_name,
            latin_name: activeUnifiedReport.latin_name,
            severity: activeUnifiedReport.severity,
            visual_severity_score: activeUnifiedReport.visual_severity_score,
            visual_severity_grade: activeUnifiedReport.visual_severity_grade,
            visual_severity_label: activeUnifiedReport.visual_severity_label,
            severity_evidence: activeUnifiedReport.severity_evidence,
            image_observations: activeUnifiedReport.image_observations,
            differential_possibilities: activeUnifiedReport.differential_possibilities,
            organic_cures: activeUnifiedReport.organic_cures,
            chemical_cures: activeUnifiedReport.chemical_cures,
            prevention_tip: activeUnifiedReport.prevention_tip,
            provisional_notes: activeUnifiedReport.provisional_notes,
            scan_target: activeUnifiedReport.scan_target,
            source_type: 'video_call',
            spoken_response: activeUnifiedReport.spoken_response,
            is_provisional: true,
            timestamp: activeUnifiedReport.timestamp
          }
        },
        selectedLang
      );

      setSavedReportMap((prev) => ({
        ...prev,
        [currentAssessmentKey]: saved?.id || currentAssessmentKey
      }));
      triggerHistoryRefresh?.();
      setSaveNotice({
        type: 'success',
        text: t.report_saved_to_history || 'Saved to your private History as AI Video Call Assessment.'
      });
    } catch (err) {
      setSaveNotice({
        type: 'error',
        text: err?.message || t.unable_to_save_report || 'Unable to save report.'
      });
    } finally {
      isSavingReportRef.current = false;
      setIsSavingReport(false);
    }
  };

  const handleSavePdfFromCall = async () => {
    if (!activeUnifiedReport) return;
    if (getSpeechPlatform() === 'android_native' || window.Capacitor?.isNativePlatform?.()) {
      try {
        const res = await exportReportPdfUniversal(
          activeUnifiedReport,
          {
            selectedLang,
            farmerName: displayFarmerName || farmerUser?.name || (t.guest_farmer || 'Guest Farmer'),
            regionName: userLocation?.city ? `${userLocation.city}, ${userLocation.state || 'Karnataka'}` : 'India',
            strings: {
              report_title: t.report_title || 'AgriScan — AI-Generated Agricultural Assessment',
              brand_footer: t.auth_footer || 'AgriScan • AI-Powered Agriculture • 13 Languages'
            }
          },
          'save'
        );
        if (res?.ok) {
          setSaveNotice({
            type: 'success',
            text: `${t.report_downloaded || 'Report Downloaded'}: ${res.fileName || 'Downloads/AgriScan'}`
          });
          return;
        }
      } catch (err) {
        setSaveNotice({
          type: 'error',
          text: err?.message || 'PDF export failed.'
        });
        return;
      }
    }
    // On desktop/mobile web browsers, open the printable A4 report sheet directly for Save PDF
    handleViewFullReport();
  };

  const handleShareFromCall = async () => {
    if (!activeUnifiedReport) return;
    const shareText = [
      `🌿 AgriScan (${t.ai_video_call_assessment || 'AI Video Call Assessment'})`,
      `${t.crop_label || 'Crop'}: ${getCropDisplayName(activeUnifiedReport.crop || selectedCrop, selectedLang)}`,
      `${t.diagnosis_label || 'Condition'}: ${activeUnifiedReport.disease_name} (${activeUnifiedReport.visual_severity_grade || 'Provisional'})`,
      activeUnifiedReport.prevention_tip || '',
      `Provisional AI screening only — verify with local RSK/KVK agronomist.`
    ]
      .filter(Boolean)
      .join('\n');

    const res = await shareReportUniversal(
      activeUnifiedReport,
      {
        selectedLang,
        farmerName: displayFarmerName || farmerUser?.name || (t.guest_farmer || 'Guest Farmer'),
        regionName: userLocation?.city ? `${userLocation.city}, ${userLocation.state || 'Karnataka'}` : 'India',
        strings: {
          brand_footer: t.auth_footer || 'AgriScan • AI-Powered Agriculture • 13 Languages'
        }
      },
      shareText
    );

    if (res?.fallbackDialog) {
      handleViewFullReport();
    }
  };

  const handleSaveToPrescription = () => {
    handleViewFullReport();
  };

  if (!isOpen) return null;

  const formatTime = (secs) => {
    const mins = Math.floor(secs / 60);
    const rem = secs % 60;
    return `${mins.toString().padStart(2, '0')}:${rem.toString().padStart(2, '0')}`;
  };

  const isCallActive = callStatus === 'active';
  const questionChips = LOCALIZED_VOICE_QUESTIONS[selectedLang] || LOCALIZED_VOICE_QUESTIONS.en;
  const speakingTextRaw = t.ai_speaking || 'AI Speaking';
  const speakingDisplay = /\bin$/i.test(speakingTextRaw.trim())
    ? `${speakingTextRaw} ${LANG_SPEECH_MAP[selectedLang]?.native || selectedLang.toUpperCase()}`
    : speakingTextRaw;
  const statusBadgeText = isAiThinking
    ? `${scanTarget === 'soil' ? (t.analyzing_soil || 'Analyzing Soil') : (t.analyzing_leaf || 'Analyzing Leaf')} (${aiThinkingElapsed}s)`
    : isAiSpeaking
    ? speakingDisplay
    : isMuted
    ? `${t.mic_muted || 'Mic Muted'}`
    : `${t.listening || 'Listening'}`;

  return (
    <div className={isModal ? 'video-modal-overlay' : 'video-page-wrapper container'}>
      <div className={`video-call-shell ${isCallActive ? 'is-call-active' : 'is-call-standby'} ${isModal ? 'is-modal-shell' : ''}`}>
        {/* Hidden Canvas for Live Video Frame Capture */}
        <canvas ref={canvasRef} style={{ display: 'none' }} />

        {/* Dedicated Top Call Header (never overlaps camera preview or truncates title) */}
        <header className="vc-header">
          <div className="vc-header-left">
            <button
              type="button"
              className="vc-header-back-btn"
              onClick={isCallActive ? handleEndCall : handleClose}
              aria-label={isCallActive ? (t.end_call || 'End Call') : (t.back_btn || 'Back')}
            >
              <ArrowLeft size={18} />
            </button>
            <div className="vc-header-title-group">
              <div className="vc-header-title-row">
                <span className={`live-dot ${isCallActive ? '' : 'standby-dot'}`} />
                <h1 className="vc-header-title">{t.video_call_title_short || 'AgriScan AI'}</h1>
                <span className="vc-lang-pill">{selectedLang.toUpperCase()}</span>
              </div>
              <span className="vc-header-sub">
                {isCallActive
                  ? `${statusBadgeText} • ${formatTime(callDuration)}`
                  : (t.live_video_call || 'AI Video Call')}
              </span>
            </div>
          </div>

          {isCallActive && (
            <button
              type="button"
              className="vc-header-icon-btn"
              onClick={handleToggleFacingMode}
              title={t.switch_camera || 'Switch Camera'}
              aria-label={t.switch_camera || 'Switch Camera'}
            >
              <SwitchCamera size={18} />
            </button>
          )}
        </header>

        {/* Standby Screen */}
        {!isCallActive ? (
          <div className="video-standby-stage">
            <div className="standby-card">
              <div className="standby-orb">
                <Camera size={32} />
              </div>
              <h2 className="standby-title">
                {callStatus === 'ended'
                  ? (t.video_call_ended || 'Call ended. Camera and audio stopped.')
                  : (t.ready_to_connect_title || 'Live AI Video Consultation')}
              </h2>
              <p className="standby-desc">
                {t.ready_to_connect_desc || 'Tap Start Call to activate camera & voice assistance in your selected language.'}
              </p>
              <div className="standby-lang-badge">
                <Sparkles size={14} />
                <span>
                  {LANG_SPEECH_MAP[selectedLang]?.native || selectedLang.toUpperCase()} ({LANG_SPEECH_MAP[selectedLang]?.bcp47})
                </span>
              </div>
              <button type="button" className="start-call-primary-btn" onClick={handleStartCall}>
                <Camera size={18} />
                <span>{t.start_video_call_btn || 'Start Call'}</span>
              </button>
              <button type="button" className="standby-back-btn" onClick={handleClose}>
                <span>{t.guest_limit_back_to_home || t.back_btn || 'Back to Home'}</span>
              </button>

              {callStatus === 'ended' && activeUnifiedReport && (
                <div className="vc-assessment-card vc-ended-report-card">
                  <div className="vc-assessment-header">
                    <span className="vc-assessment-badge">
                      {t.assessment_complete || 'Assessment Complete'}
                    </span>
                    <span className="vc-grade-pill">{activeUnifiedReport.visual_severity_grade}</span>
                  </div>
                  <div className="vc-assessment-main">
                    {activeUnifiedReport.image_preview && (
                      <img src={activeUnifiedReport.image_preview} alt="Captured specimen" className="vc-assessment-thumb" />
                    )}
                    <div className="vc-assessment-meta">
                      <strong>{activeUnifiedReport.disease_name}</strong>
                      <span>
                        {getCropDisplayName(activeUnifiedReport.crop || selectedCrop, selectedLang)}
                      </span>
                    </div>
                  </div>
                  <div className="vc-report-actions-grid">
                    <button type="button" className="vc-action-btn primary" onClick={handleViewFullReport}>
                      <FileText size={14} />
                      <span>{t.view_full_report || 'View Full Report'}</span>
                    </button>
                    <button
                      type="button"
                      className={`vc-action-btn ${isCurrentReportSaved ? 'saved' : ''}`}
                      onClick={handleSaveReport}
                      disabled={isSavingReport || isCurrentReportSaved}
                    >
                      {isCurrentReportSaved ? <BookmarkCheck size={14} /> : <BookmarkPlus size={14} />}
                      <span>
                        {isCurrentReportSaved
                          ? (t.report_saved_btn || 'Report Saved')
                          : (t.save_report_btn || 'Save Report')}
                      </span>
                    </button>
                    <button type="button" className="vc-action-btn" onClick={handleSavePdfFromCall}>
                      <FileDown size={14} />
                      <span>{t.save_pdf_btn || 'Save PDF'}</span>
                    </button>
                    <button type="button" className="vc-action-btn" onClick={handleShareFromCall}>
                      <Share2 size={14} />
                      <span>{t.share_report_btn || 'Share Report'}</span>
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="vc-active-body">
            <div className="vc-stage-stack">
              {/* 1. Responsive Camera Preview (Main visual focus — clean with minimal overlays) */}
            <div className="vc-camera-stage">
              {uploadedImage ? (
                <div className="uploaded-photo-container">
                  <img src={uploadedImage} alt="Uploaded specimen" className="video-element uploaded-photo" />
                </div>
              ) : stream ? (
                <video ref={videoRef} autoPlay playsInline muted className="video-element" />
              ) : (
                <div className="simulated-camera-feed">
                  <div className="simulated-leaf-mesh">
                    <span className="simulated-leaf-icon">{scanTarget === 'soil' ? '🟫' : '🌿'}</span>
                    <p className="simulated-caption">
                      {scanTarget === 'soil'
                        ? (t.video_soil_cam_active || 'Soil Camera Active')
                        : (t.video_cam_active || 'Leaf Camera Active')}
                    </p>
                    {cameraError && <p className="simulated-subtext">{cameraError}</p>}
                  </div>
                </div>
              )}

              {/* Subtle Top-Left Scan Target Pill */}
              <div className="vc-cam-badge">
                <span>{scanTarget === 'soil' ? '🟫' : '🌿'}</span>
                <span>{scanTarget === 'soil' ? (t.scan_target_soil || 'Soil Scan') : (t.scan_target_leaf || 'Leaf Scan')}</span>
              </div>

              {/* Clean Corner Target Reticle */}
              <div className={`ar-reticle ${detectedData?.status === 'success' ? 'detected' : 'scanning'}`}>
                <div className="corner-tl" />
                <div className="corner-tr" />
                <div className="corner-bl" />
                <div className="corner-br" />
                {isAiThinking && <div className="scanning-beam" />}
              </div>

              {/* Compact Non-Blocking Inference Pill (never covers specimen) */}
              {isAiThinking && (
                <div className="vc-analyzing-pill" role="status">
                  <RefreshCw size={13} className="spin-slow" />
                  <span>{statusBadgeText}</span>
                </div>
              )}
            </div>

            {/* 2. Equal-Width Localized Scan Mode Controls */}
            <div className="vc-mode-strip">
              <button
                type="button"
                className={`vc-mode-btn ${scanTarget === 'leaf' && !uploadedImage ? 'active' : ''}`}
                onClick={() => {
                  setScanTarget('leaf');
                  scanTargetRef.current = 'leaf';
                  setAnalysisError(null);
                  const wasPhoto = Boolean(uploadedImageRef.current);
                  uploadedImageRef.current = null;
                  setUploadedImage(null);
                  if (wasPhoto) startCamera(facingMode, sessionRef.current.activeSessionId);
                }}
              >
                <span>🌿</span>
                <span>{t.scan_target_leaf || 'Leaf Scan'}</span>
              </button>

              <button
                type="button"
                className={`vc-mode-btn ${scanTarget === 'soil' && !uploadedImage ? 'active' : ''}`}
                onClick={() => {
                  setScanTarget('soil');
                  scanTargetRef.current = 'soil';
                  setAnalysisError(null);
                  const wasPhoto = Boolean(uploadedImageRef.current);
                  uploadedImageRef.current = null;
                  setUploadedImage(null);
                  if (wasPhoto) startCamera(facingMode, sessionRef.current.activeSessionId);
                }}
              >
                <span>🟫</span>
                <span>{t.scan_target_soil || 'Soil Scan'}</span>
              </button>

              {uploadedImage ? (
                <button
                  type="button"
                  className="vc-mode-btn active"
                  onClick={() => {
                    uploadedImageRef.current = null;
                    setUploadedImage(null);
                    setAnalysisError(null);
                    startCamera(facingMode, sessionRef.current.activeSessionId);
                  }}
                >
                  <Camera size={14} />
                  <span>{t.live_camera || 'Live Camera'}</span>
                </button>
              ) : (
                <button
                  type="button"
                  className="vc-mode-btn"
                  onClick={() => fileInputRef.current?.click()}
                >
                  <ImageIcon size={14} />
                  <span>{t.upload_photo || t.upload_tab || 'Upload'}</span>
                </button>
              )}

              <input
                type="file"
                ref={fileInputRef}
                style={{ display: 'none' }}
                accept="image/*"
                onChange={handlePhotoUpload}
              />
            </div>

            {/* 3. Dedicated Scrollable AI Response Panel Below Camera */}
            <div className="vc-response-panel">
              <div className="vc-response-top-row">
                <div className="ai-orb-container">
                  <div className={`gemini-orb ${isAiSpeaking ? 'orb-speaking' : isAiThinking ? 'orb-thinking' : isMuted ? 'orb-muted' : 'orb-listening'}`}>
                    <Sparkles size={13} />
                  </div>
                  <span className="orb-status-text">{statusBadgeText}</span>
                </div>

                <div className="vc-response-actions">
                  <button
                    type="button"
                    className="vc-replay-btn"
                    onClick={handleReplayOrStopVoice}
                    title={isAiSpeaking ? (t.stop_audio_btn || 'Stop') : (t.replay_audio_btn || 'Replay')}
                  >
                    {isAiSpeaking ? <Square size={12} /> : <RotateCcw size={12} />}
                    <span>{isAiSpeaking ? (t.stop_audio_btn || 'Stop') : (t.replay_audio_btn || 'Replay')}</span>
                  </button>

                  {activeUnifiedReport && (
                    <button
                      type="button"
                      className="vc-details-toggle-btn"
                      onClick={() => setShowDetails((prev) => !prev)}
                    >
                      <span>{showDetails ? (t.hide_details_btn || 'Hide') : (t.view_details_btn || 'Details')}</span>
                      {showDetails ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                    </button>
                  )}
                </div>
              </div>

              {voiceNotice && (
                <div className="vc-notice-banner" role="status">
                  <AlertCircle size={13} />
                  <span>{voiceNotice}</span>
                </div>
              )}

              {micWarning && (
                <div className="vc-notice-banner" role="status">
                  <MicOff size={13} />
                  <span>{micWarning}</span>
                </div>
              )}

              {analysisError && (
                <div className="vc-error-banner" role="alert">
                  <AlertCircle size={13} />
                  <span>{analysisError}</span>
                </div>
              )}

              {!isMuted && userTranscript && (
                <div className="user-live-transcript-bubble">
                  <span className="user-label">{t.you_label || 'You'}:</span> &ldquo;{userTranscript}&rdquo;
                </div>
              )}

              <div className="vc-response-scroll">
                <p className="vc-response-text">{aiSpokenText}</p>

                {activeUnifiedReport && (
                  <div className="vc-assessment-card">
                    <div className="vc-assessment-header">
                      <span className="vc-assessment-badge">
                        <CheckCircle2 size={13} />
                        <span>{t.assessment_complete || 'Assessment Complete'}</span>
                      </span>
                      <span className="vc-grade-pill">{activeUnifiedReport.visual_severity_grade}</span>
                    </div>

                    <div className="vc-assessment-main">
                      {activeUnifiedReport.image_preview && (
                        <img
                          src={activeUnifiedReport.image_preview}
                          alt="Captured field specimen"
                          className="vc-assessment-thumb"
                        />
                      )}
                      <div className="vc-assessment-meta">
                        <strong className="vc-assessment-title">{activeUnifiedReport.disease_name}</strong>
                        <span className="vc-assessment-crop">
                          {activeUnifiedReport.scan_target === 'soil'
                            ? (t.soil_specimen || 'Farm Soil Structure Analysis')
                            : getCropDisplayName(activeUnifiedReport.crop || selectedCrop, selectedLang)}
                          {activeUnifiedReport.severity
                            ? ` • ${getLocalizedSeverityLabel(activeUnifiedReport.visual_severity_label || activeUnifiedReport.severity, selectedLang)}`
                            : ''}
                        </span>
                        <span className="vc-assessment-time">
                          {new Date(activeUnifiedReport.timestamp).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })}
                        </span>
                      </div>
                    </div>

                    {showDetails && (
                      <div className="vc-details-card">
                        {activeUnifiedReport.image_observations?.length > 0 && (
                          <div className="vc-details-block">
                            <span className="vc-details-heading">{t.observed_symptoms || 'Observed Symptoms'}</span>
                            <ul className="vc-details-list">
                              {activeUnifiedReport.image_observations.map((obs, idx) => (
                                <li key={idx}>{obs}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                        {activeUnifiedReport.differential_possibilities?.length > 0 && (
                          <p className="vc-details-meta">
                            <strong>{t.alternative_possibilities || 'Differential Possibilities'}</strong>{' '}
                            {activeUnifiedReport.differential_possibilities.join(', ')}
                          </p>
                        )}
                        {activeUnifiedReport.organic_cures?.length > 0 && (
                          <p className="vc-details-care">
                            <strong>{t.care_guidance || 'Care Guidance'}:</strong>{' '}
                            {activeUnifiedReport.organic_cures[0].action || activeUnifiedReport.cure_recommendation}
                          </p>
                        )}
                        {activeUnifiedReport.prevention_tip && (
                          <p className="vc-details-care">
                            <strong>{t.prevention_label || 'Prevention'}:</strong> {activeUnifiedReport.prevention_tip}
                          </p>
                        )}
                        <p className="vc-details-meta">{activeUnifiedReport.provisional_notes}</p>
                      </div>
                    )}

                    {saveNotice && (
                      <div className={`vc-save-feedback type-${saveNotice.type}`} role="status">
                        <span>{saveNotice.text}</span>
                        {saveNotice.type === 'guest' && (
                          <div className="vc-guest-auth-links">
                            <button
                              type="button"
                              className="vc-mini-auth-btn"
                              onClick={() => {
                                cleanupResources('idle');
                                navigate('/login?redirect=/history');
                              }}
                            >
                              <LogIn size={12} />
                              <span>{t.login_btn_short || 'Login'}</span>
                            </button>
                            <button
                              type="button"
                              className="vc-mini-auth-btn accent"
                              onClick={() => {
                                cleanupResources('idle');
                                navigate('/signup?redirect=/history');
                              }}
                            >
                              <UserPlus size={12} />
                              <span>{t.signup_btn_short || 'Sign Up'}</span>
                            </button>
                          </div>
                        )}
                      </div>
                    )}

                    <div className="vc-report-actions-grid">
                      <button type="button" className="vc-action-btn primary" onClick={handleViewFullReport}>
                        <FileText size={14} />
                        <span>{t.view_full_report || 'View Full Report'}</span>
                      </button>

                      <button
                        type="button"
                        className={`vc-action-btn ${isCurrentReportSaved ? 'saved' : ''}`}
                        onClick={handleSaveReport}
                        disabled={isSavingReport || isCurrentReportSaved}
                      >
                        {isCurrentReportSaved ? <BookmarkCheck size={14} /> : <BookmarkPlus size={14} />}
                        <span>
                          {isSavingReport
                            ? (t.saving_label || 'Saving...')
                            : isCurrentReportSaved
                            ? (t.report_saved_btn || 'Report Saved')
                            : (t.save_report_btn || 'Save Report')}
                        </span>
                      </button>

                      <button type="button" className="vc-action-btn" onClick={handleSavePdfFromCall}>
                        <FileDown size={14} />
                        <span>{t.save_pdf_btn || 'Save PDF'}</span>
                      </button>

                      <button type="button" className="vc-action-btn" onClick={handleShareFromCall}>
                        <Share2 size={14} />
                        <span>{t.share_report_btn || 'Share Report'}</span>
                      </button>

                      <button type="button" className="vc-action-btn full-span" onClick={handleReplayOrStopVoice}>
                        {isAiSpeaking ? <Square size={14} /> : <RotateCcw size={14} />}
                        <span>
                          {isAiSpeaking
                            ? (t.stop_audio_btn || 'Stop Audio')
                            : (t.replay_response_btn || 'Replay Response')}
                        </span>
                      </button>
                    </div>
                  </div>
                )}
              </div>

              {/* Accessible Quick Question Chips + Text Query Input */}
              <div className="live-question-chips-strip">
                {questionChips.map((q, idx) => (
                  <button
                    key={idx}
                    type="button"
                    className="live-chip-btn"
                    onClick={() => captureAndAnalyzeFrame(q)}
                    disabled={isAiThinking}
                  >
                    <Radio size={11} />
                    <span>{q}</span>
                  </button>
                ))}
              </div>

              <form className="vc-text-query-row" onSubmit={handleTextQuestionSubmit}>
                <input
                  type="text"
                  className="vc-text-input"
                  value={textQuery}
                  onChange={(e) => setTextQuery(e.target.value)}
                  placeholder={t.type_question_placeholder || 'Type a crop question...'}
                  disabled={isAiThinking}
                />
                <button
                  type="submit"
                  className="vc-send-btn"
                  disabled={!textQuery.trim() || isAiThinking}
                  aria-label={t.ask_btn || 'Ask'}
                >
                  <Send size={15} />
                </button>
              </form>
            </div>
            </div>

            {/* 4. Fixed Safe-Area Bottom Call Controls Bar */}
            <div className="video-bottom-drawer">
              <div className="video-controls-row">
                <button
                  type="button"
                  className={`control-btn ${isMuted ? 'active-mute' : ''}`}
                  onClick={handleToggleMute}
                  title={isMuted ? (t.unmute_voice || 'Unmute Mic') : (t.mic_label || 'Mute Mic')}
                >
                  {isMuted ? <MicOff size={19} /> : <Mic size={19} />}
                  <span className="control-btn-sublabel">{isMuted ? (t.muted_label || 'Muted') : (t.mic_label || 'Mic')}</span>
                </button>

                <button
                  type="button"
                  className="control-btn"
                  onClick={handleToggleFacingMode}
                  title={t.switch_camera || 'Flip'}
                >
                  <SwitchCamera size={19} />
                  <span className="control-btn-sublabel">{t.switch_camera_short || 'Flip'}</span>
                </button>

                <button
                  type="button"
                  className={`control-btn scan-trigger-btn ${isAiThinking ? 'thinking' : ''}`}
                  onClick={() => {
                    const q =
                      scanTargetRef.current === 'soil'
                        ? `Analyze the agricultural soil and ground condition for ${selectedCrop}`
                        : 'Examine this leaf and identify any crop or visible symptoms';
                    captureAndAnalyzeFrame(q);
                  }}
                  title={t.scan_tab || 'Scan'}
                  disabled={isAiThinking}
                >
                  <RefreshCw size={19} className={isAiThinking ? 'spin-slow' : ''} />
                  <span className="control-btn-sublabel">
                    {scanTarget === 'soil' ? (t.scan_target_soil || 'Soil') : (t.scan_tab || 'Scan')}
                  </span>
                </button>

                <button
                  type="button"
                  className={`control-btn ${isAiMuted ? 'active-mute' : ''}`}
                  onClick={handleToggleSpeaker}
                  title={isAiMuted ? (t.speaker_muted_label || 'Unmute Speaker') : (t.speaker_on_label || 'Mute Speaker')}
                >
                  {isAiMuted ? <VolumeX size={19} /> : <Volume2 size={19} />}
                  <span className="control-btn-sublabel">
                    {isAiMuted ? (t.speaker_muted_label || 'Muted') : (t.speaker_on_label || 'Speaker')}
                  </span>
                </button>

                <button
                  type="button"
                  className="control-btn end-call-btn"
                  onClick={handleEndCall}
                  title={t.end_call || 'End Call'}
                >
                  <PhoneOff size={19} />
                  <span className="control-btn-sublabel">{t.end_call || 'End'}</span>
                </button>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Full Agricultural Assessment Report Modal (opens over Video Call without losing session or re-scanning) */}
      <PrescriptionSlipModal
        isOpen={isReportModalOpen}
        onClose={() => setIsReportModalOpen(false)}
        diagnosis={activeUnifiedReport}
      />
    </div>
  );
}
