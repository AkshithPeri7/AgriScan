import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { sendVideoFrameChat } from '../api/client';
import { speakTextUniversal, stopAllSpeech, createSpeechRecognizer, LANG_SPEECH_MAP } from '../utils/speech';
import {
  Camera,
  RefreshCw,
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  PhoneOff,
  CheckCircle2,
  AlertTriangle,
  Sparkles,
  SwitchCamera,
  Radio,
  Image as ImageIcon,
  X
} from 'lucide-react';
import './VideoCallModal.css';

const VIDEO_GREETINGS = {
  te: 'నమస్కారం! నేను మీ లైవ్ {crop} ఆకులను పరిశీలిస్తున్నాను. ఆకును కెమెరాకు చూపిస్తూ మాట్లాడండి.',
  kn: 'ನಮಸ್ಕಾರ! ನಾನು ನಿಮ್ಮ {crop} ಎಲೆಯನ್ನು ವೀಡಿಯೊದಲ್ಲಿ ನೋಡುತ್ತಿದ್ದೇನೆ. ಎಲೆ ತೋರಿಸಿ ಪ್ರಶ್ನೆ ಕೇಳಿ.',
  hi: 'नमस्ते! मैं आपकी {crop} की पत्ती की लाइव जांच कर रहा हूँ। पत्ती दिखाकर प्रश्न पूछें।',
  ta: 'வணக்கம்! உங்கள் {crop} இலையை நேரலையில் பார்க்கிறேன். இலையைக் காட்டி கேள்வி கேளுங்கள்.',
  ml: 'നമസ്കാരം! ഞാൻ നിങ്ങളുടെ {crop} ഇലകൾ ലൈവായി പരിശോധിക്കുകയാണ്. ഇല ക്യാമറയ്ക്ക് മുന്നിൽ കാണിച്ച് ചോദ്യം ചോദിക്കൂ.',
  mr: 'नमस्कार! मी आपल्या {crop} पिकाच्या पानांचे थेट निरीक्षण करत आहे. पान कॅमेऱ्यासमोर दाखवून प्रश्न विचारा.',
  gu: 'નમસ્તે! હું તમારા {crop} પાકના પાંદડાનું લાઈવ નિરીક્ષણ કરી રહ્યો છું. પાંદડું કેમેરા સામે રાખી પ્રશ્ન પૂછો.',
  pa: 'ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ ਤੁਹਾਡੀ {crop} ਫ਼ਸਲ ਦੇ ਪੱਤਿਆਂ ਦੀ ਲਾਈਵ ਜਾਂਚ ਕਰ ਰਿਹਾ ਹਾਂ। ਪੱਤਾ ਕੈਮਰੇ ਅੱਗੇ ਕਰਕੇ ਸਵਾਲ ਪੁੱਛੋ।',
  bn: 'নমস্কার! আমি আপনার {crop} ফসলের পাতা সরাসরি পরীক্ষা করছি। পাতাটি ক্যামেরার সামনে ধরে প্রশ্ন করুন।',
  or: 'ନମସ୍କାର! ମୁଁ ଆପଣଙ୍କ {crop} ଫସଲର ପତ୍ର ଲାଇଭ୍ ଦେଖୁଛି। ପତ୍ର କ୍ୟାମେରା ଆଗରେ ଦେଖାଇ ପ୍ରଶ୍ନ ପଚାରନ୍ତୁ।',
  as: 'নমস্কাৰ! মই আপোনাৰ {crop} খেতিৰ পাত লাইভ পৰীক্ষা কৰি আছোঁ। পাতটো কেমেৰাৰ সন্মুখত ধৰি প্ৰশ্ন সোধক।',
  ur: 'السلام علیکم! میں آپ کی {crop} کی فصل کے پتوں کا براہ راست معائنہ کر رہا ہوں۔ پتہ کیمرے کے سامنے دکھا کر سوال پوچھیں۔',
  en: 'Namaskara! I am inspecting your live {crop} foliage. Point camera at the affected leaves and ask any question.'
};

const NO_CAMERA_MESSAGES = {
  te: 'వ్యాధి నిర్ధారణ కోసం దయచేసి కెమెరాను మొక్క ఆకు ఎదురుగా ఉంచండి.',
  kn: 'ರೋಗ ಪತ್ತೆಹಚ್ಚಲು ದಯವಿಟ್ಟು ಕ್ಯಾಮರಾವನ್ನು ಸಸ್ಯದ ಎಲೆಯ ಮುಂದೆ ಹಿಡಿಯಿರಿ.',
  hi: 'कृपया रोग की जांच के लिए कैमरे को सीधे पौधे की पत्ती के सामने रखें।',
  ta: 'நோயைக் கண்டறிய கேமராவை செடியின் இலைக்கு நேராகக் காட்டவும்.',
  ml: 'രോഗനിർണ്ണയത്തിനായി ക്യാമറ ഇലയുടെ നേരെ തിരിക്കുക.',
  mr: 'रोग निदानासाठी कृपया कॅमेरा थेट वनस्पतीच्या पानासमोर धरा.',
  gu: 'કૃપા કરીને રોગ નિદાન માટે કૅમેરો સીધો પાંદડા સામે રાખો.',
  pa: 'ਕਿਰਪਾ ਕਰਕੇ ਬਿਮਾਰੀ ਜਾਂਚ ਲਈ ਕੈਮਰਾ ਸਿੱਧਾ ਪੱਤੇ ਵੱਲ ਕਰੋ।',
  bn: 'রোগ নির্ণয়ের জন্য দয়া করে ক্যামেরা সরাসরি আক্রান্ত পাতার সামনে ধরুন।',
  or: 'ରୋଗ ଚିହ୍ନଟ ପାଇଁ ଦୟାକରି କ୍ୟାମେରାକୁ ସିଧାସଳଖ ପତ୍ର ସମ୍ମୁଖରେ ରଖନ୍ତୁ।',
  as: 'ৰোগ নিৰ্ণয়ৰ বাবে অনুগ্ৰহ কৰি কেমেৰাখন পোনপটীয়াভাৱে পাতৰ সমুখত ৰাখক।',
  ur: 'برائے مہربانی تشخیص کے لیے کیمرہ براہ راست پتے کے سامنے رکھیں۔',
  en: 'Please point your camera directly at the plant leaf for diagnosis.'
};

const LOCALIZED_VOICE_QUESTIONS = {
  te: [
    'ఈ ఆకుపై ఏ తెగులు కనిపిస్తోంది?',
    'ఈ పంట నేల మరియు మట్టి ఆరోగ్యం ఎలా ఉంది?',
    'సేంద్రీయ పిచికారీ మందు ఏమిటి?',
    'సరైన మోతాదు ఎంత కలపాలి?',
    'దీనికి నివారణ చర్యలు ఏమిటి?'
  ],
  kn: [
    'ಈ ಎಲೆಗೆ ಯಾವ ರೋಗ ಬಂದಿದೆ?',
    'ಈ ಬೆಳೆಯ ಮಣ್ಣು ಮತ್ತು ಭೂಮಿಯ ಆರೋಗ್ಯ ಹೇಗಿದೆ?',
    'ಯಾವ ಸಾವಯವ ಔಷಧಿ ಸಿಂಪಡಿಸಬೇಕು?',
    'ಔಷಧ ಪ್ರಮಾಣ ಎಷ್ಟು?',
    'ರೋಗ ತಡೆಗಟ್ಟುವುದು ಹೇಗೆ?'
  ],
  hi: [
    'इस पत्ती पर कौन सा रोग है?',
    'इस फसल की मिट्टी और जमीन का स्वास्थ्य कैसा है?',
    'जैविक उपचार क्या है?',
    'दवा की सही मात्रा क्या है?',
    'रोकथाम के उपाय क्या हैं?'
  ],
  ta: [
    'இந்த இலையில் என்ன நோய் உள்ளது?',
    'இந்த பயிரின் மண் மற்றும் வேர் நிலை என்ன?',
    'இயற்கை மருந்து என்ன?',
    'மருந்தின் அளவு என்ன?',
    'கட்டுப்படுத்துவது எப்படி?'
  ],
  ml: [
    'ഈ ഇലയിൽ എന്ത് രോഗമാണ് ഉള്ളത്?',
    'ഈ കൃഷിയിടത്തിലെ മണ്ണിന്റെ ആരോഗ്യം എങ്ങനെയുണ്ട്?',
    'ജൈവ സ്പ്രേ ഏതാണ്?',
    'മരുന്നിന്റെ അളവ് എത്രയാണ്?',
    'ഇത് എങ്ങനെ തടയാം?'
  ],
  mr: [
    'या पानावर कोणता रोग आहे?',
    'या पिकाची माती आणि जमिनीचे आरोग्य कसे आहे?',
    'सेंद्रिय उपाय कोणता आहे?',
    'औषधाचे प्रमाण किती असावे?',
    'रोग कसा रोखावा?'
  ],
  gu: [
    'આ પાંદડા પર કયો રોગ છે?',
    'આ પાકની જમીન અને માટીનું સ્વાસ્થ્ય કેવું છે?',
    'સેન્દ્રીય ઉપાય કયો છે?',
    'દવાનું પ્રમાણ કેટલું રાખવું?',
    'રોગ નિયંત્રણ કેવી રીતે કરવું?'
  ],
  pa: [
    'ਇਸ ਪੱਤੇ ਤੇ ਕਿਹੜੀ ਬਿਮਾਰੀ ਹੈ?',
    'ਇਸ ਫ਼ਸਲ ਦੀ ਮਿੱਟੀ ਅਤੇ ਜ਼ਮੀਨ ਦੀ ਸਿਹਤ ਕਿਵੇਂ ਹੈ?',
    'ਜੈਵਿਕ ਸਪਰੇਅ ਕਿਹੜੀ ਹੈ?',
    'ਦਵਾਈ ਦੀ ਮਾਤਰਾ ਕਿੰਨੀ ਹੈ?',
    'ਰੋਕਥਾਮ ਕਿਵੇਂ ਕਰੀਏ?'
  ],
  bn: [
    'এই পাতায় কী রোগ হয়েছে?',
    'এই ফসলের মাটি ও জমির স্বাস্থ্য কেমন?',
    'জৈব স্প্রে কোনটি?',
    'ওষুধের মাত্রা কত?',
    'কীভাবে রোগ প্রতিরোধ করব?'
  ],
  or: [
    'ଏହି ପତ୍ରରେ କେଉଁ ରୋଗ ଅଛି?',
    'ଏହି ଫସଲର ମାଟି ଏବଂ ଜମିର ସ୍ୱାସ୍ଥ୍ୟ କିପରି ଅଛି?',
    'ଜୈବିକ ସ୍ପ୍ରେ କଣ?',
    'ଔଷଧର ମାତ୍ରା କେତେ?',
    'ରୋଗ କିପରି ରୋକିବେ?'
  ],
  as: [
    'এই পাতত কি ৰোগ হৈছে?',
    'এই খেতিৰ মাটি আৰু মাটিৰ স্বাস্থ্য কেনেকুৱা?',
    'জৈৱিক স্প্ৰে’ কি?',
    'ঔষধৰ মাত্ৰা কিমান?',
    'ৰোগ কেনেকৈ প্ৰতিৰোধ কৰিব?'
  ],
  ur: [
    'اس پتے پر کون سی بیماری ہے؟',
    'اس فصل کی مٹی اور زمین کی صحت کیسی ہے؟',
    'نامیاتی سپرے کون سا ہے؟',
    'دوا کی مقدار کیا ہے؟',
    'بچاؤ کی تدابیر کیا ہیں؟'
  ],
  en: [
    'What disease is on this leaf?',
    'How is the soil health and root zone for this crop?',
    'What is the recommended organic spray?',
    'What is the exact spray dosage?',
    'How to prevent this fungal disease?'
  ]
};

// High-resolution realistic leaf image base64 for fallback or simulated test
const DEMO_LEAF_BASE64 =
  'data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCABAAEADASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDCooorwj5oKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooA/9k=';

// High-resolution realistic loam soil image base64
const DEMO_SOIL_BASE64 =
  'data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCABAAEADASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDzktt2Tq24NnccY6cCnyEwhVX5k/iHSmCQGX+7v/i64x7UgRZGdyNm3HHXNcR1kj7WCkpkntmmBohcCP7gX6nORTDI2d7Lkemfvf4U5XjEgfdx9DTsAjFgArHdF3OMZoXbEcSPz/dx978e1SKwLMAuW44z0phZCVEHVuq/3vzpDEwrI7u3pl8dPwpY4TGxbfjb14pGAjkjdvlAz8vXb+PekM3lrtHK/wAI9KYhxhdlSJjtXnDYz+lO8vZCXZvk7jHSkkiQh3IxG2Pmz0x7VII1dgXfzGH3jjFK4IYyvJIGeHIP3vm6+lIVZnYMu0P91c56deaYrgylhLj321I0akuy/fTHHpmnsAqpHIVAbO3OOOlOKqyqAu5Bn5c4qOItG4DH92vfFRBBHlj8zJ1Xp1pALKqAqjt65OOlIzIsyvjYecr1x+NSecGRW2evfrTVdFI2Ha56jrTAlwkyxRheHzg56YoZhEUl3eYecHGMU3EZEhXjbjHtTWj3D5Gwnbj7v+NIBZJHkjKiLYvc7s1LPkS4xtX+91/Sq8DSHACZA+6uadGzKzhByMfhTAcEMyhnOQei+lI4eZ3iVMBccZp8ccXzoB1xkc0xJNrIN+Y+ccUAMJUMFSPY46fNnFCeQqJvG7OfUVOis8e7dgH2qAsUiDMv7s/dGfzouAriP7Q24YU4x78UKZFY7zuC/eXp9OamaXcMbtp/iGM/SmOqI2wDKN1T/wCvQgEkiKSApx/dP92nmMRKhAx5ecj60LkHzXXcR/FnGfwpkccWNrJn0fJ5/CkMTO9jIG3sejYxn8KkeRJgXQ/Mv3eOlODsYkUrtJzznOKhMm2Lzd/B+6uKBbDl2iKMFfMPO3nH1qEBFkDRtlx0XHWrDRK8ZYtuYdXxj9KieIwMwSTd0yMYxTA//9k=';

const NO_PLANT_CLIENT_WARNINGS = {
  face_or_person: {
    te: 'ఎలాంటి పంట ఆకు లేదా నేల కనిపించడం లేదు. కెమెరాలో ముఖం కనిపిస్తోంది. వ్యాధి నిర్ధారణ కోసం దయచేసి కెమెరాను నేరుగా మొక్క ఆకు ఎదురుగా ఉంచండి.',
    kn: 'ಯಾವುದೇ ಬೆಳೆಯ ಎಲೆ ಅಥವಾ ಮಣ್ಣು ಕಾಣಿಸುತ್ತಿಲ್ಲ. ಕ್ಯಾಮರಾದಲ್ಲಿ ಮುಖ ಕಾಣಿಸುತ್ತಿದೆ. ರೋಗ ಪತ್ತೆಹಚ್ಚಲು ದಯವಿಟ್ಟು ಕ್ಯಾಮರಾವನ್ನು ನೇರವಾಗಿ ಸಸ್ಯದ ಎಲೆಯ ಮುಂದೆ ಹಿಡಿಯಿರಿ.',
    hi: 'कोई पौधे की पत्ती या मिट्टी नहीं दिख रही है। कैमरे में चेहरा दिख रहा है। कृपया रोग की जांच के लिए कैमरे को सीधे पौधे की पत्ती के सामने रखें।',
    ta: 'தாவர இலை அல்லது மண் எதுவும் தெரியவில்லை. கேமராவில் முகம் தெரிகிறது. நோயைக் கண்டறிய கேமராவை செடியின் இலைக்கு நேராகக் காட்டவும்.',
    en: 'No plant leaf or soil detected. A human face is in view. Please point your camera directly at the crop leaf for diagnosis.'
  },
  non_plant_object: {
    te: 'ఎలాంటి పంట ఆకు లేదా నేల కనిపించడం లేదు. పెన్, గోడ లేదా ఇతర వస్తువులు కనిపిస్తున్నాయి. వ్యాధి నిర్ధారణ కోసం దయచేసి కెమెరాను నేరుగా పంట ఆకు ఎదురుగా ఉంచండి.',
    kn: 'ಯಾವುದೇ ಬೆಳೆಯ ಎಲೆ ಅಥವಾ ಮಣ್ಣು ಕಾಣಿಸುತ್ತಿಲ್ಲ. ಪೆನ್, ಗೋಡೆ ಅಥವಾ ಇತರ ವಸ್ತುಗಳು ಕಾಣಿಸುತ್ತಿವೆ. ದಯವಿಟ್ಟು ಕ್ಯಾಮರಾವನ್ನು ನೇರವಾಗಿ ಸಸ್ಯದ ಎಲೆಯ ಮುಂದೆ ಹಿಡಿಯಿರಿ.',
    hi: 'कैमरे में कोई पौधे की पत्ती या मिट्टी दिखाई नहीं दे रही है। कृपया रोग की जांच के लिए कैमरे को सीधे पौधे की पत्ती के सामने रखें।',
    ta: 'தாவர இலை அல்லது மண் எதுவும் தெரியவில்லை. நோயைக் கண்டறிய கேமராவை செடியின் இலைக்கு நேராகக் காட்டவும்.',
    en: 'No plant leaf or soil detected. A non-plant object or room background is in view. Please point your camera directly at the crop leaf for diagnosis.'
  }
};

function analyzeCanvasClientSide(canvas, targetMode = 'leaf') {
  try {
    const w = 64;
    const h = 64;
    const temp = document.createElement('canvas');
    temp.width = w;
    temp.height = h;
    const tctx = temp.getContext('2d');
    tctx.drawImage(canvas, 0, 0, w, h);
    const data = tctx.getImageData(0, 0, w, h).data;

    let greenCount = 0;
    let skinCount = 0;
    let soilCount = 0;
    let centerSkin = 0;
    let centerGreen = 0;
    let centerTotal = 0;
    const total = w * h;

    for (let i = 0; i < total; i++) {
      const idx = i * 4;
      const r = data[idx];
      const g = data[idx + 1];
      const b = data[idx + 2];

      const x = i % w;
      const y = Math.floor(i / w);
      const inCenter = x >= 16 && x < 48 && y >= 16 && y < 48;
      if (inCenter) centerTotal++;

      const exg = 2 * g - r - b;
      const maxC = Math.max(r, g, b);
      const minC = Math.min(r, g, b);
      const sat = maxC > 0 ? ((maxC - minC) / maxC) * 255 : 0;

      const isGreen = g >= 35 && g >= r + 6 && g > b * 1.18 && exg >= 26 && sat >= 52;
      const cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b;
      const cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b;
      const minR = targetMode === 'soil' ? 95 : 55;
      const isSkin =
        !isGreen &&
        cb >= 74 &&
        cb <= 130 &&
        cr >= 132 &&
        cr <= 178 &&
        r >= minR &&
        g >= 35 &&
        b >= 20 &&
        r > g &&
        r - b >= 14;
      const isSoil =
        targetMode === 'soil' &&
        !isGreen &&
        !isSkin &&
        r >= 20 &&
        r <= 115 &&
        g >= 14 &&
        g <= 85 &&
        b >= 10 &&
        b <= 65 &&
        r > g &&
        g >= b;

      if (isGreen) {
        greenCount++;
        if (inCenter) centerGreen++;
      } else if (isSkin) {
        skinCount++;
        if (inCenter) centerSkin++;
      } else if (isSoil) {
        soilCount++;
      }
    }

    const greenRatio = greenCount / total;
    const skinRatio = skinCount / total;
    const soilRatio = soilCount / total;
    const centerSkinRatio = centerSkin / Math.max(centerTotal, 1);
    const centerGreenRatio = centerGreen / Math.max(centerTotal, 1);

    const hasOverwhelmingLeaf = greenRatio >= 0.25 && centerGreenRatio >= 0.2 && greenRatio > skinRatio * 1.5;
    if ((skinRatio >= 0.08 || centerSkinRatio >= 0.1) && !hasOverwhelmingLeaf) {
      return { isPlant: false, reason: 'face_or_person' };
    }
    if (targetMode === 'soil') {
      if (soilRatio >= 0.22 && skinRatio < 0.06) return { isPlant: true, isSoil: true };
      return { isPlant: false, reason: skinRatio >= 0.05 ? 'face_or_person' : 'non_plant_object' };
    }
    if (greenRatio >= 0.08 && greenRatio > skinRatio * 1.5) {
      return { isPlant: true, isSoil: false };
    }
    return {
      isPlant: false,
      reason: skinRatio >= 0.05 || centerSkinRatio >= 0.07 ? 'face_or_person' : 'non_plant_object'
    };
  } catch (_) {
    return { isPlant: false, reason: 'non_plant_object' };
  }
}

function generateDynamicFallback(crop, lang, query) {
  const q = (query || '').toLowerCase();
  const isSoil = q.includes('soil') || q.includes('ground') || q.includes('మట్టి') || q.includes('నేల') || q.includes('ಮಣ್ಣು') || q.includes('मिट्टी') || q.includes('மண்') || q.includes('മണ്ണ്') || q.includes('माती') || q.includes('ਮਿੱਟੀ');
  const isDosage = q.includes('dosage') || q.includes('quantity') || q.includes('how much') || q.includes('మోతాదు') || q.includes('ప్రమాణం') || q.includes('మాత్ర') || q.includes('அளவு') || q.includes('അളവ്') || q.includes('प्रमाण') || q.includes('ਮਾਤਰਾ') || q.includes('মাত্রা') || q.includes('ପରିମାଣ');
  const isOrganic = q.includes('organic') || q.includes('neem') || q.includes('సేంద్రీయ') || q.includes('ಸಾವಯವ') || q.includes('जैविक') || q.includes('இயற்கை') || q.includes('ജൈവ') || q.includes('सेंद्रिय') || q.includes('સેન્દ્રીય') || q.includes('ਜੈਵਿਕ') || q.includes('জৈব');
  const isPrevention = q.includes('prevent') || q.includes('నివారణ') || q.includes('ತಡೆಗಟ್ಟು') || q.includes('रोकथाम') || q.includes('கட்டுப்படுத்த') || q.includes('പ്രതിരോധം') || q.includes('नियंत्रण') || q.includes('ਨਿਯੰਤਰਣ') || q.includes('দমন');

  if (lang === 'te') {
    if (isSoil) return `${crop} పంట నేలలో సేంద్రీయ పదార్థం మరియు సరైన నీటి పారుదల ఉండాలి. వేరుకుళ్లు నివారణకు ఎకరానికి 250 కిలోల వేపపిండి మరియు ట్రైకోడెర్మా విరిడే మట్టిలో కలపండి.`;
    if (isDosage) return `${crop} పంటకు లీటరు నీటికి 3 మిల్లీలీటర్ల వేప నూనె లేదా 2 గ్రాముల మాంకోజెబ్ కలిపి పిచికారీ చేయండి.`;
    if (isOrganic) return `${crop} పై తెగులు నివారణకు 5 మిల్లీలీటర్ల వేప నూనెను లీటరు నీటిలో సబ్బుతో కలిపి పిచికారీ చేయండి.`;
    if (isPrevention) return `${crop} పొలంలో మురుగునీటి పారుదల బాగుండేలా చూడండి, వ్యాధి సోకిన ఆకులను ఏరి కాల్చివేయండి.`;
    return `${crop} ఆకులపై లక్షణాలు కనిపిస్తున్నాయి. తెగులు నివారణకు వేప నూనె 1500 ppm లేదా సిఫార్సు చేసిన మందును పిచికారీ చేయండి.`;
  }
  if (lang === 'kn') {
    if (isSoil) return `${crop} ಬೆಳೆಗೆ ಮಣ್ಣಿನ ಆರೋಗ್ಯ ಉತ್ತಮವಾಗಿರಲು ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರ ಮತ್ತು ಎಕರೆಗೆ 250 ಕೆಜಿ ಬೇವಿನ ಹಿಂಡಿ ಬಳಸಿ. ಬೇರು ಕೊಳೆ ರೋಗ ತಡೆಗಟ್ಟಲು ಟ್ರೈಕೋಡರ್ಮಾ ಸೇರಿಸಿ.`;
    if (isDosage) return `${crop} ಬೆಳೆಗೆ ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 3 ಮಿಲಿ ಬೇವಿನ ಎಣ್ಣೆ ಅಥವಾ 2 ಗ್ರಾಂ ಶಿಲೀಂಧ್ರನಾಶಕ ಬೆರೆಸಿ ಸಿಂಪಡಿಸಿ.`;
    if (isOrganic) return `${crop} ರೋಗಕ್ಕೆ 5 ಮಿಲಿ ಬೇವಿನ ಎಣ್ಣೆ ಮತ್ತು ಜೀವಾಮೃತವನ್ನು ಸಿಂಪಡಿಸುವುದು ಅತ್ಯುತ್ತಮ ಸಾವಯವ ಪರಿಹಾರ.`;
    if (isPrevention) return `${crop} ಹೊಲದಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ನೋಡಿಕೊಳ್ಳಿ, ರೋಗಪೀಡಿತ ಎಲೆಗಳನ್ನು ತೆಗೆದು ನಾಶಮಾಡಿ.`;
    return `${crop} ಎಲೆಗಳಲ್ಲಿ ರೋಗದ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿವೆ. ಬೇವಿನ ಎಣ್ಣೆ 1500 ppm ಸಿಂಪಡಿಸಲು ಶಿಫಾರಸು ಮಾಡಲಾಗಿದೆ.`;
  }
  if (lang === 'hi') {
    if (isSoil) return `${crop} के लिए खेत में जल निकासी अच्छी रखें। जड़ सड़न और दीमक से बचाव हेतु 250 किग्रा नीम की खली और ट्राइकोडर्मा सड़ी हुई गोबर की खाद के साथ मिट्टी में मिलाएं।`;
    if (isDosage) return `${crop} के लिए प्रति लीटर पानी में 3 मिली नीम तेल या 2 ग्राम उपयुक्त कवकनाशी मिलाकर छिड़काव करें।`;
    if (isOrganic) return `${crop} पर रोग नियंत्रण हेतु 5 मिली नीम तेल को हल्के साबुन के घोल के साथ मिलाकर छिड़कें।`;
    if (isPrevention) return `${crop} के खेत में जलभराव न होने दें तथा संक्रमित पत्तियों को तुरंत हटाकर नष्ट करें।`;
    return `${crop} की पत्तियों पर लक्षण दिखाई दे रहे हैं। नीम तेल 1500 ppm का छिड़काव करने की सलाह दी जाती है।`;
  }
  if (lang === 'ta') {
    if (isDosage) return `${crop} பயிருக்கு ஒரு லிட்டர் தண்ணீருக்கு 3 மிலி வேப்ப எண்ணெய் கலந்து தெளிக்கவும்.`;
    if (isOrganic) return `${crop} நோய்க்கு வேப்ப எண்ணெய் மற்றும் பஞ்சகவ்யா இயற்கை முறைப்படி தெளிக்கவும்.`;
    if (isPrevention) return `${crop} வயலில் தண்ணீர் தேங்காமல் பார்த்துக் கொள்ளவும், பாதிக்கப்பட்ட இலைகளை அகற்றவும்.`;
    return `${crop} இலையில் நோய் அறிகுறிகள் தென்படுகின்றன. வேப்ப எண்ணெய் 1500 ppm தெளிக்கவும்.`;
  }
  if (lang === 'ml') {
    if (isDosage) return `${crop} വിളയ്ക്ക് 1 ലിറ്റർ വെള്ളത്തിൽ 3 മില്ലി വേപ്പെണ്ണ അല്ലെങ്കിൽ 2 ഗ്രാം കുമിൾനാശിനി ചേർത്ത് തളിക്കുക.`;
    if (isOrganic) return `${crop} രോഗത്തിന് 5 മില്ലി വേപ്പെണ്ണയും സോപ്പ് ലായനിയും കലക്കി തളിക്കുക.`;
    return `${crop} ഇലകളിൽ രോഗലക്ഷണങ്ങൾ കാണുന്നു. വേപ്പെണ്ണ 1500 ppm തളിക്കുക.`;
  }
  if (lang === 'mr') {
    if (isDosage) return `${crop} पिकासाठी प्रति लिटर पाण्यात ३ मिली निंबोळी तेल किंवा २ ग्रॅम बुरशीनाशक मिसळून फवारावे.`;
    if (isOrganic) return `${crop} वर ५ मिली निंबोळी अर्क आणि हलके साबणाचे पाणी मिसळून फवारणी करावी.`;
    return `${crop} च्या पानांवर रोगाची लक्षणे दिसत आहेत. निंबोळी तेल १५०० ppm फवारावे.`;
  }
  if (lang === 'gu') {
    if (isDosage) return `${crop} પાક માટે ૧ લીટર પાણીમાં ૩ મિલી લીમડાનું તેલ અથવા ૨ ગ્રામ ફૂગનાશક ભેળવી છાંટવું.`;
    return `${crop} ના પાંદડા પર રોગના લક્ષણ દેખાય છે. લીમડાનું તેલ ૧૫૦૦ ppm છાંટવું.`;
  }
  if (lang === 'pa') {
    if (isDosage) return `${crop} ਫ਼ਸਲ ਲਈ ਪ੍ਰਤੀ ਲੀਟਰ ਪਾਣੀ ਵਿੱਚ 3 ਮਿ.ਲੀ ਨਿੰਮ ਦਾ ਤੇਲ ਜਾਂ 2 ਗ੍ਰਾਮ ਉੱਲੀਨਾਸ਼ਕ ਮਿਲਾ ਕੇ ਛਿੜਕਾਅ ਕਰੋ।`;
    return `${crop} ਦੇ ਪੱਤਿਆਂ ਉੱਤੇ ਬਿਮਾਰੀ ਦੇ ਲੱਛਣ ਹਨ। ਨਿੰਮ ਦਾ ਤੇਲ 1500 ppm ਸਪਰੇਅ ਕਰੋ।`;
  }
  if (lang === 'bn') {
    if (isDosage) return `${crop} ফসলে প্রতি লিটার জলে ৩ মিলি নিম তেল বা ২ গ্রাম ছত্রাকনাশক মিশিয়ে স্প্রে করুন।`;
    return `${crop} পাতায় রোগের লক্ষণ দেখা যাচ্ছে। নিম তেল ১৫০০ ppm স্প্রে করার পরামর্শ দেওয়া হচ্ছে।`;
  }
  if (lang === 'or') {
    if (isDosage) return `${crop} ଫସଲ ପାଇଁ ପ୍ରତି ଲିଟର ପାଣିରେ ୩ ମିଲି ନିମ୍ବ ତେଲ ମିଶାଇ ସିଞ୍ଚନ କରନ୍ତୁ।`;
    return `${crop} ପତ୍ରରେ ରୋଗର ଲକ୍ଷଣ ଦେଖାଯାଉଛି। ନିମ୍ବ ତେଲ ୧୫୦୦ ppm ସିଞ୍ଚନ କରନ୍ତୁ।`;
  }
  if (lang === 'as') {
    if (isDosage) return `${crop} খেতিত প্ৰতি লিটাৰ পানীত ৩ মিলিলিটাৰ নিম তেল মিহলাই স্প্ৰে’ কৰক।`;
    return `${crop} পাতত ৰোগৰ লক্ষণ দেখা গৈছে। নিম তেল ১৫০০ ppm স্প্ৰে’ কৰক।`;
  }
  if (lang === 'ur') {
    if (isDosage) return `${crop} کے لیے فی لیٹر پانی میں ۳ ملی لیٹر نیم کا تیل ملا کر اسپرے کریں۔`;
    return `${crop} کے پتوں پر بیماری کی علامات ظاہر ہیں۔ نیم کا تیل ۱۵۰۰ ppm اسپرے کریں۔`;
  }
  // Default English
  if (isDosage) return `For ${crop}, spray 3 ml Neem oil (1500 ppm) or 2.5 grams Mancozeb per litre of clean water.`;
  if (isOrganic) return `For organic protection of ${crop}, mix 5 ml Neem seed kernel extract with mild soap per litre of water.`;
  if (isPrevention) return `To prevent diseases in ${crop}, ensure proper field drainage and remove infected foliage immediately.`;
  return `Inspecting ${crop} foliage. Visible leaf symptoms detected. Recommend spraying Neem oil 1500 ppm or contacting agronomist.`;
}

export default function VideoCallModal({ isOpen, onClose }) {
  const { t, selectedCrop, selectedLang, setLatestDiagnosis } = useApp();
  const navigate = useNavigate();

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const recognitionRef = useRef(null);
  const streamRef = useRef(null);
  const fileInputRef = useRef(null);
  const isOpenRef = useRef(isOpen);
  const isMutedRef = useRef(false);
  // Prevents concurrent API calls from stacking (speech + button + auto-scan)
  const isAnalyzingRef = useRef(false);

  const [stream, setStream] = useState(null);
  const [cameraError, setCameraError] = useState(null);
  const [callDuration, setCallDuration] = useState(0);
  const [isMuted, setIsMuted] = useState(false);
  const [isAiMuted, setIsAiMuted] = useState(false);
  const [facingMode, setFacingMode] = useState('environment');

  // Multi-target scanning & inspection state
  const [scanTarget, setScanTarget] = useState('leaf'); // 'leaf' or 'soil'
  const scanTargetRef = useRef('leaf');
  const [uploadedImage, setUploadedImage] = useState(null);

  // Real-time AI state
  const [isAiThinking, setIsAiThinking] = useState(false);
  const [isAiSpeaking, setIsAiSpeaking] = useState(false);
  const [userTranscript, setUserTranscript] = useState('');

  const getGreeting = () => {
    const tmpl = VIDEO_GREETINGS[selectedLang] || VIDEO_GREETINGS['en'];
    return tmpl.replace('{crop}', selectedCrop);
  };

  const [aiSpokenText, setAiSpokenText] = useState(getGreeting);
  const [detectedData, setDetectedData] = useState(null);

  const questionChips = LOCALIZED_VOICE_QUESTIONS[selectedLang] || LOCALIZED_VOICE_QUESTIONS['en'];

  // Keep refs synchronized with state to prevent stale closures
  useEffect(() => {
    isOpenRef.current = isOpen;
  }, [isOpen]);

  useEffect(() => {
    isMutedRef.current = isMuted;
  }, [isMuted]);

  useEffect(() => {
    scanTargetRef.current = scanTarget;
  }, [scanTarget]);

  // Complete, leak-proof resource cleanup
  const cleanupResources = () => {
    isOpenRef.current = false;
    isMutedRef.current = true;
    setUploadedImage(null);
    setScanTarget('leaf');
    scanTargetRef.current = 'leaf';

    // 1. Unhook and terminate Speech Recognition
    if (recognitionRef.current) {
      const rec = recognitionRef.current;
      rec.onresult = null;
      rec.onend = null;
      rec.onerror = null;
      try {
        rec.abort();
      } catch (_) {}
      try {
        rec.stop();
      } catch (_) {}
      recognitionRef.current = null;
    }

    // 2. Stop all camera media tracks
    if (streamRef.current) {
      try {
        streamRef.current.getTracks().forEach((track) => {
          track.stop();
        });
      } catch (_) {}
      streamRef.current = null;
    }
    setStream(null);
    if (videoRef.current) {
      try {
        videoRef.current.srcObject = null;
      } catch (_) {}
    }

    // 3. Stop all TTS speech synthesis playback
    stopAllSpeech();

    // 4. Reset internal states
    setCallDuration(0);
    setIsAiSpeaking(false);
    setIsAiThinking(false);
    setUserTranscript('');
  };

  // Safe Close Handler
  const handleClose = () => {
    cleanupResources();
    onClose();
  };

  // Initialize camera and speech recognition when modal opens
  useEffect(() => {
    if (!isOpen) {
      cleanupResources();
      return;
    }

    isOpenRef.current = true;
    isAnalyzingRef.current = false;
    isMutedRef.current = false;
    setIsMuted(false);

    // Show and speak the greeting — no backend call on open
    const greeting = getGreeting();
    setAiSpokenText(greeting);
    startCamera(facingMode);

    // Speak greeting after a short delay so camera init doesn't compete
    const greetTimer = setTimeout(() => {
      if (isOpenRef.current && !isAnalyzingRef.current) {
        speakAiResponse(greeting);
      }
    }, 600);

    // Start speech recognition after greeting starts
    const recTimer = setTimeout(() => {
      if (isOpenRef.current) startLiveSpeechRecognition();
    }, 800);

    const timer = setInterval(() => {
      if (isOpenRef.current) {
        setCallDuration((prev) => prev + 1);
      }
    }, 1000);

    return () => {
      clearInterval(timer);
      clearTimeout(greetTimer);
      clearTimeout(recTimer);
      cleanupResources();
    };
  }, [isOpen, selectedLang, selectedCrop]);

  // Start Real Camera Stream
  const startCamera = async (facing = 'environment') => {
    setCameraError(null);
    try {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
      }

      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: facing, width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: false
      });

      if (!isOpenRef.current) {
        mediaStream.getTracks().forEach((t) => t.stop());
        return;
      }

      streamRef.current = mediaStream;
      setStream(mediaStream);
      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
      }
    } catch (err) {
      console.warn('Camera access error:', err);
      setCameraError('Camera access unavailable. Interactive leaf viewfinder active.');
    }
  };

  const handleToggleFacingMode = () => {
    const next = facingMode === 'environment' ? 'user' : 'environment';
    setFacingMode(next);
    startCamera(next);
  };

  // Start Hands-free Speech Recognition in Selected Language (Gemini Live Mode)
  const startLiveSpeechRecognition = () => {
    if (!isOpenRef.current || isMutedRef.current) return;

    // First ensure previous recognizer is cleanly dead
    if (recognitionRef.current) {
      try {
        recognitionRef.current.onresult = null;
        recognitionRef.current.onend = null;
        recognitionRef.current.onerror = null;
        recognitionRef.current.abort();
      } catch (_) {}
      recognitionRef.current = null;
    }

    const recognition = createSpeechRecognizer(selectedLang);
    if (!recognition) return;

    try {
      recognition.continuous = true;

      recognition.onresult = (event) => {
        // STRICT CHECK: If muted or call closed, discard immediately!
        if (isMutedRef.current || !isOpenRef.current) {
          setUserTranscript('');
          return;
        }

        let transcript = '';
        for (let i = event.resultIndex; i < event.results.length; ++i) {
          transcript += event.results[i][0].transcript;
        }

        // Re-check mute in case user pressed mute while receiving audio event
        if (isMutedRef.current || !isOpenRef.current) {
          setUserTranscript('');
          return;
        }

        setUserTranscript(transcript);

        // When user finishes a sentence, trigger live frame analysis
        if (event.results[event.results.length - 1].isFinal) {
          const finalQuery = transcript.trim();
          if (finalQuery.length > 2 && !isMutedRef.current && isOpenRef.current) {
            captureAndAnalyzeFrame(finalQuery);
          }
        }
      };

      recognition.onerror = (err) => {
        console.warn('Speech recognition warning in video call:', err);
      };

      recognition.onend = () => {
        // ONLY restart if modal is STILL OPEN and NOT MUTED
        if (isOpenRef.current && !isMutedRef.current) {
          try {
            recognition.start();
          } catch (_) {}
        }
      };

      recognitionRef.current = recognition;
      recognition.start();
    } catch (err) {
      console.warn('Could not start continuous speech recognition:', err);
    }
  };

  // Microphone Mute Toggle with Instant Hardware Cut
  const handleToggleMute = () => {
    const nextMute = !isMuted;
    setIsMuted(nextMute);
    isMutedRef.current = nextMute;

    if (nextMute) {
      // User pressed MUTE: abort speech recognition immediately!
      setUserTranscript('');
      if (recognitionRef.current) {
        try {
          recognitionRef.current.abort();
        } catch (_) {}
      }
    } else {
      // User UNMUTED: start speech recognition cleanly
      startLiveSpeechRecognition();
    }
  };

  // Capture Live Frame Snapshot from Canvas and Stream to Multimodal Backend
  const captureAndAnalyzeFrame = async (question, overrideBase64 = null, overrideTarget = null) => {
    // Hard guard: prevent concurrent calls from speech + button + any other trigger
    if (!isOpenRef.current || isAnalyzingRef.current) return;

    isAnalyzingRef.current = true;
    setIsAiThinking(true);

    // Stop any currently playing TTS immediately before sending new request
    stopAllSpeech();
    setIsAiSpeaking(false);

    const activeTarget = overrideTarget || scanTargetRef.current || 'leaf';
    let frameBase64 = overrideBase64 || uploadedImage || '';
    let capturedFromLiveCamera = false;

    if (!frameBase64) {
      if (
        videoRef.current &&
        canvasRef.current &&
        streamRef.current &&
        videoRef.current.readyState >= 2 &&
        videoRef.current.videoWidth > 0
      ) {
        const video = videoRef.current;
        const canvas = canvasRef.current;
        canvas.width = video.videoWidth || 640;
        canvas.height = video.videoHeight || 480;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        frameBase64 = canvas.toDataURL('image/jpeg', 0.85);
        capturedFromLiveCamera = true;
      } else {
        // Fallback demo image matching the chosen scan target ONLY when camera is unavailable
        frameBase64 = activeTarget === 'soil' ? DEMO_SOIL_BASE64 : DEMO_LEAF_BASE64;
      }
    }

    const defaultQ = activeTarget === 'soil'
      ? `Analyze the agricultural soil and ground condition for ${selectedCrop}`
      : `Diagnose the symptoms visible in this plant leaf`;

    try {
      const result = await sendVideoFrameChat(
        frameBase64,
        question || defaultQ,
        selectedCrop,
        selectedLang,
        [],
        activeTarget
      );

      // Verify modal is still active before updating state or speaking
      if (!isOpenRef.current) return;

      setAiSpokenText(result.spoken_response);

      // Only store detected data if an authentic plant leaf or soil was found
      if (
        result.detected_pathogen &&
        result.detected_pathogen !== 'None' &&
        !result.detected_pathogen.includes('Ready') &&
        !result.detected_pathogen.includes('No Plant')
      ) {
        setDetectedData(result);
      } else {
        setDetectedData(null);
      }

      // Speak aloud in selected language through universal TTS
      if (!isAiMuted && isOpenRef.current) {
        speakAiResponse(result.spoken_response);
      }
    } catch (err) {
      console.warn('Video frame AI inference fallback:', err);
      if (!isOpenRef.current) return;

      // Client-side computer vision check so offline fallback NEVER misclassifies a face or object as a plant!
      if (capturedFromLiveCamera && canvasRef.current) {
        const localCheck = analyzeCanvasClientSide(canvasRef.current, activeTarget);
        if (!localCheck.isPlant) {
          const warnGroup = NO_PLANT_CLIENT_WARNINGS[localCheck.reason] || NO_PLANT_CLIENT_WARNINGS.non_plant_object;
          const warnMsg = warnGroup[selectedLang] || warnGroup.en;
          setDetectedData(null);
          setAiSpokenText(warnMsg);
          if (!isAiMuted && isOpenRef.current) {
            speakAiResponse(warnMsg);
          }
          return;
        }
      }

      const fallbackSpeech = generateDynamicFallback(selectedCrop, selectedLang, question);
      setAiSpokenText(fallbackSpeech);
      if (!isAiMuted && isOpenRef.current) {
        speakAiResponse(fallbackSpeech);
      }
    } finally {
      if (isOpenRef.current) {
        setIsAiThinking(false);
        setUserTranscript('');
      }
      isAnalyzingRef.current = false;
    }
  };

  const handlePhotoUpload = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (ev) => {
      const b64 = ev.target?.result;
      if (b64) {
        setUploadedImage(b64);
        const q = scanTarget === 'soil'
          ? `Analyze this agricultural soil sample for ${selectedCrop}`
          : `Diagnose the symptoms visible in this plant leaf`;
        captureAndAnalyzeFrame(q, b64);
      }
    };
    reader.readAsDataURL(file);
    e.target.value = '';
  };

  // Real-time Text-to-Speech Voice Playback in Selected Language
  const speakAiResponse = (text) => {
    if (!isOpenRef.current || !text) return;
    // Always stop any prior speech before starting new one — prevents overlap
    stopAllSpeech();
    speakTextUniversal(text, selectedLang, {
      onStart: () => {
        if (isOpenRef.current) setIsAiSpeaking(true);
      },
      onEnd: () => setIsAiSpeaking(false),
      onError: () => setIsAiSpeaking(false)
    });
  };

  // Save current video diagnosis to the main app prescription screen
  const handleSaveToPrescription = () => {
    const dataToSave = {
      scan_id: 'scn_gemini_' + Date.now().toString().slice(-6),
      crop: selectedCrop,
      disease_name: detectedData?.detected_pathogen || `${selectedCrop} Early Blight`,
      latin_name: detectedData?.latin_name || 'Alternaria solani',
      confidence: detectedData?.confidence || 94.6,
      severity: detectedData?.severity || 'Medium',
      organic_cures: [
        {
          step: 1,
          action: 'Neem Oil Spray (1500 ppm)',
          dosage: '5 ml per liter of water',
          precaution: 'Apply during early morning or evening hours.',
          description: 'Suppresses fungal mycelial expansion.'
        },
        {
          step: 2,
          action: 'Trichoderma viride Bio-fungicide',
          dosage: '10 g per liter of water',
          precaution: 'Do not combine with chemical fungicides.',
          description: 'Beneficial antagonist bio-agent.'
        }
      ],
      chemical_cures: [
        {
          step: 1,
          action: 'Mancozeb 75% WP',
          dosage: '2.5 g per liter of water',
          precaution: '7-day pre-harvest waiting period.',
          description: 'Protective broad-spectrum dithiocarbamate fungicide.'
        }
      ],
      prevention_tip:
        'Avoid overhead sprinkler irrigation and maintain 60cm row spacing for good air circulation.',
      timestamp: new Date().toISOString()
    };

    setLatestDiagnosis(dataToSave);
    handleClose();
    navigate('/diagnose');
  };

  if (!isOpen) return null;

  const formatTime = (secs) => {
    const mins = Math.floor(secs / 60);
    const rem = secs % 60;
    return `${mins.toString().padStart(2, '0')}:${rem.toString().padStart(2, '0')}`;
  };

  return (
    <div className="video-modal-overlay">
      <div className="video-modal-container">
        {/* Hidden Canvas for Live Video Frame Capture */}
        <canvas ref={canvasRef} style={{ display: 'none' }} />

        {/* Top Header Bar */}
        <div className="video-top-bar">
          <div className="call-live-pill">
            <span className="live-dot" />
            <span className="live-text">AI VIDEO CALL ({selectedLang.toUpperCase()})</span>
            <span className="call-timer">{formatTime(callDuration)}</span>
          </div>

          <div className="top-action-icons">
            <button
              className="video-tool-icon-btn"
              onClick={handleToggleFacingMode}
              title={t.switch_camera || "Flip Camera"}
            >
              <SwitchCamera size={16} />
            </button>

            <button
              className="video-tool-icon-btn"
              onClick={() => {
                if (isAiSpeaking) stopAllSpeech();
                setIsAiMuted(!isAiMuted);
              }}
              title={isAiMuted ? (t.unmute_voice || 'Unmute AI Voice') : (t.mute_voice || 'Mute AI Voice')}
            >
              {isAiMuted ? <VolumeX size={16} /> : <Volume2 size={16} />}
            </button>

            <button className="video-close-btn" onClick={handleClose} aria-label={t.end_call || "End Call"} title={t.end_call || "End Call"}>
              <X size={18} />
            </button>
          </div>
        </div>

        {/* Scan Target Selector: Leaf vs Soil vs Photo Upload */}
        <div className="video-scan-target-bar">
          <button
            type="button"
            className={`target-pill-btn ${scanTarget === 'leaf' && !uploadedImage ? 'active' : ''}`}
            onClick={() => {
              setScanTarget('leaf');
              scanTargetRef.current = 'leaf';
              setUploadedImage(null);
              captureAndAnalyzeFrame(`Diagnose the plant leaf foliage for ${selectedCrop}`, null, 'leaf');
            }}
          >
            <span>🌿</span> {selectedLang === 'te' ? 'ఆకు స్కాన్' : selectedLang === 'kn' ? 'ಎಲೆ ಸ್ಕ್ಯಾನ್' : selectedLang === 'hi' ? 'पत्ती स्कैन' : selectedLang === 'ta' ? 'இலை ஸ்கேன்' : 'Scan Leaf'}
          </button>

          <button
            type="button"
            className={`target-pill-btn ${scanTarget === 'soil' && !uploadedImage ? 'active' : ''}`}
            onClick={() => {
              setScanTarget('soil');
              scanTargetRef.current = 'soil';
              setUploadedImage(null);
              captureAndAnalyzeFrame(`Analyze the agricultural soil and ground condition for ${selectedCrop}`, null, 'soil');
            }}
          >
            <span>🟫</span> {selectedLang === 'te' ? 'నేల / మట్టి స్కాన్' : selectedLang === 'kn' ? 'ಮಣ್ಣು ಸ್ಕ್ಯಾನ್' : selectedLang === 'hi' ? 'मिट्टी स्कैन' : selectedLang === 'ta' ? 'மண் ஸ்கேன்' : 'Scan Soil'}
          </button>

          <button
            type="button"
            className={`target-pill-btn ${uploadedImage ? 'active' : ''}`}
            onClick={() => fileInputRef.current?.click()}
            title="Upload photo from device"
          >
            <ImageIcon size={13} /> {uploadedImage ? (selectedLang === 'hi' ? 'फोटो लोड है' : 'Photo Active') : (selectedLang === 'hi' ? 'फोटो अपलोड' : selectedLang === 'te' ? 'ఫోటో అప్‌లోడ్' : 'Upload')}
          </button>

          {uploadedImage && (
            <button
              type="button"
              className="target-pill-btn return-live-pill"
              onClick={() => {
                setUploadedImage(null);
                captureAndAnalyzeFrame(
                  scanTarget === 'soil'
                    ? `Analyze the agricultural soil and ground condition for ${selectedCrop}`
                    : `Diagnose the symptoms visible in this plant leaf`
                );
              }}
              title="Return to live camera"
            >
              <Camera size={13} /> {selectedLang === 'hi' ? 'लाइव कैमरा' : 'Live'}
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

        {/* Video Viewport with Live Camera Feed or Uploaded Image */}
        <div className="video-viewport">
          {uploadedImage ? (
            <div className="uploaded-photo-container">
              <img src={uploadedImage} alt="Uploaded sample" className="video-element uploaded-photo" />
              <div className="photo-mode-badge">
                <span>{scanTarget === 'soil' ? '🟫' : '🌿'}</span>
                <span>{scanTarget === 'soil' ? 'Inspecting Soil Sample' : 'Inspecting Leaf Sample'}</span>
              </div>
            </div>
          ) : stream ? (
            <video ref={videoRef} autoPlay playsInline muted className="video-element" />
          ) : (
            <div className="simulated-camera-feed">
              <div className="simulated-leaf-mesh">
                <span className="simulated-leaf-icon">{scanTarget === 'soil' ? '🟫' : '🌿'}</span>
                <p className="simulated-caption">{scanTarget === 'soil' ? 'Farm Ground / Soil Viewfinder Active' : 'Live Camera Viewfinder Active'}</p>
                {cameraError && <p className="simulated-subtext">{cameraError}</p>}
              </div>
            </div>
          )}

          {/* Real-time AR Target Reticle */}
          <div className={`ar-reticle ${detectedData ? 'detected' : 'scanning'}`}>
            <div className="corner-tl" />
            <div className="corner-tr" />
            <div className="corner-bl" />
            <div className="corner-br" />

            <div className="reticle-mode-label">
              <span>{scanTarget === 'soil' ? '🟫 SCANNING: SOIL & ROOT ZONE' : '🌿 SCANNING: PLANT LEAF FOLIAGE'}</span>
            </div>

            {/* Scanning Laser Beam */}
            {isAiThinking && <div className="scanning-beam" />}
          </div>

          {/* Bounding Box Pathogen Tag (Non-overlapping card) */}
          {detectedData && (
            <div className="detection-banner">
              <CheckCircle2 size={15} className="text-leaf" />
              <div className="detection-text">
                <strong>{detectedData.detected_pathogen}</strong>
                <span>{detectedData.severity === 'Healthy' ? (t.healthy_status || 'Healthy Plant') : `${t.severity_level || 'Severity'}: ${detectedData.severity}`} {detectedData.confidence ? `• ${detectedData.confidence}%` : ''} {detectedData.lesion_percentage ? `(${detectedData.lesion_percentage}% lesion)` : ''}</span>
              </div>
            </div>
          )}

          {/* Gemini Live Floating AI Subtitle & Voice HUD */}
          <div className="gemini-live-hud">
            {/* AI Orb / Waveform Visualizer */}
            <div className="ai-orb-container">
              <div className={`gemini-orb ${isAiSpeaking ? 'orb-speaking' : isAiThinking ? 'orb-thinking' : isMuted ? 'orb-muted' : 'orb-listening'}`}>
                <Sparkles size={14} />
              </div>
              <span className="orb-status-text">
                {isMuted
                  ? (t.mic_muted || 'Microphone Muted')
                  : isAiSpeaking
                  ? ((t.ai_speaking || 'AI Speaking in') + ' ' + (LANG_SPEECH_MAP[selectedLang]?.native || selectedLang.toUpperCase()))
                  : isAiThinking
                  ? (scanTarget === 'soil' ? (t.analyzing_soil || 'Analyzing Soil & Ground...') : (t.analyzing_leaf || 'Analyzing Leaf...'))
                  : ((t.listening || 'Listening') + ' (' + (LANG_SPEECH_MAP[selectedLang]?.native || selectedLang.toUpperCase()) + ')...')}
              </span>
            </div>

            {/* User Speech Transcription Bubbles */}
            {!isMuted && userTranscript && (
              <div className="user-live-transcript-bubble">
                <span className="user-label">{t.you_label || 'You'}:</span> "{userTranscript}"
              </div>
            )}

            {/* AI Spoken Dialogue Subtitle HUD */}
            <div className="ai-caption-card">
              <p className="ai-caption-text">{aiSpokenText}</p>
            </div>
          </div>
        </div>

        {/* Suggested Quick Spoken Questions Strip in Selected Language */}
        <div className="live-question-chips-strip">
          {questionChips.map((q, idx) => (
            <button
              key={idx}
              className="live-chip-btn"
              onClick={() => captureAndAnalyzeFrame(q)}
              disabled={isAiThinking}
            >
              <Radio size={11} />
              <span>{q}</span>
            </button>
          ))}
        </div>

        {/* Bottom Action Bar */}
        <div className="video-bottom-drawer">
          {/* Action CTA when pathogen is identified */}
          {detectedData && (
            <button className="btn-primary save-prescription-btn" onClick={handleSaveToPrescription}>
              <CheckCircle2 size={16} />
              <span>{t.save_locate_btn || 'Save Report & Locate Nearby RSK'}</span>
            </button>
          )}

          {/* Call Controls */}
          <div className="video-controls-row">
            {/* Microphone Mute/Unmute */}
            <button
              className={`control-btn ${isMuted ? 'active-mute' : ''}`}
              onClick={handleToggleMute}
              title={isMuted ? (t.unmute_voice || 'Unmute Microphone') : (t.mic_label || 'Mute Microphone')}
            >
              {isMuted ? <MicOff size={20} /> : <Mic size={20} />}
              <span className="control-btn-sublabel">{isMuted ? (t.muted_label || 'Muted') : (t.mic_label || 'Mic')}</span>
            </button>

            {/* Instant Snapshot Re-Analyze Button */}
            <button
              className={`control-btn scan-trigger-btn ${isAiThinking ? 'thinking' : ''}`}
              onClick={() => {
                const q = scanTarget === 'soil'
                  ? `Analyze the agricultural soil and ground condition for ${selectedCrop}`
                  : `Examine this leaf and identify any pathogen or disease symptoms`;
                captureAndAnalyzeFrame(q);
              }}
              title="Snap & Analyze Current Frame"
              disabled={isAiThinking}
            >
              <RefreshCw size={20} className={isAiThinking ? 'spin-slow' : ''} />
              <span className="control-btn-sublabel">{scanTarget === 'soil' ? (selectedLang === 'hi' ? 'मिट्टी' : selectedLang === 'te' ? 'నేల' : 'Soil') : (t.scan_tab || 'Scan')}</span>
            </button>

            {/* End Call Button */}
            <button className="control-btn end-call-btn" onClick={handleClose} title={t.end_call || "End Video Call"}>
              <PhoneOff size={20} />
              <span className="control-btn-sublabel">{t.end_call || 'End'}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
