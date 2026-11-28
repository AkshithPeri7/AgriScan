import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { sendChatMessage } from '../api/client';
import { speakTextUniversal, stopAllSpeech, createUnifiedSpeechRecognizer, LANG_SPEECH_MAP } from '../utils/speech';
import {
  Send,
  Video,
  Mic,
  MicOff,
  Square,
  Play,
  Pause,
  Volume2,
  VolumeX,
  Bot,
  User,
  Lightbulb,
  Radio,
  Sparkles,
  Paperclip,
  CheckCheck,
  Headphones,
  MessageSquare
} from 'lucide-react';
import './Chat.css';

const LOCALIZED_GREETINGS = {
  te: {
    text: 'నమస్కారం! నేను మీ అగ్రిస్కాన్ డిజిటల్ వ్యవసాయ సహాయకుడిని. {crop} పంటలో తెగుళ్లు, సేంద్రీయ మందుల మోతాదు, ఎరువులు లేదా రైతు భరోసా కేంద్రాల గురించి అడగండి. మాట్లాడండి లేదా కింద ఉన్న చాట్ బాక్స్‌లో టైప్ చేయండి!',
    suggestions: [
      '{crop} తెగులుకు సరైన మోతాదు ఎంత?',
      'ఆకులు పసుపు రంగులోకి మారుతున్నాయి ఎందుకు?',
      'సేంద్రీయ పద్ధతిలో వేప నూనె ఎలా వాడాలి?',
      'సమీప రైతు భరోసా కేంద్రం ఎక్కడ ఉంది?'
    ],
    quickPills: [
      { label: '🍂 ఆకులు పసుపు రంగు', query: '{crop} లో ఆకులు పసుపు రంగులోకి మారుతున్నాయి ఎందుకు?' },
      { label: '🐛 పురుగుల నివారణ', query: '{crop} లో పురుగుల నివారణకు ఏ మందు కొట్టాలి?' },
      { label: '🧪 ఎరువుల మోతాదు', query: '{crop} పంటకు ఎరువుల మోతాదు ఎంత?' },
      { label: '🌿 వేప నూనె స్ప్రే', query: '{crop} కు వేప నూనె స్ప్రే ఎలా తయారు చేయాలి?' },
      { label: '🍃 ఆకు ముడుత తెగులు', query: '{crop} లో ఆకు ముడుత తెగులు నివారణ ఏమిటి?' }
    ],
    voiceChatLabel: 'వాయిస్ చాట్',
    placeholder: 'మీ వ్యవసాయ ప్రశ్నను ఇక్కడ టైప్ చేయండి లేదా వాయిస్ చాట్ ఉపయోగించండి...'
  },
  kn: {
    text: 'ನಮಸ್ಕಾರ! ನಾನು ನಿಮ್ಮ ಅಗ್ರಿಸ್ಕ್ಯಾನ್ ಕೃಷಿ ವೈದ್ಯ. {crop} ಬೆಳೆಗೆ ರೋಗ ಲಕ್ಷಣ, ಔಷಧಿ ಪ್ರಮಾಣ, ರಸಗೊಬ್ಬರ ಮತ್ತು ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರಗಳ ಬಗ್ಗೆ ಪ್ರಶ್ನೆ ಕೇಳಿ. ಮಾತನಾಡಿ ಅಥವಾ ಕೆಳಗಿನ ಚಾಟ್ ಬಾಕ್ಸ್‌ನಲ್ಲಿ ಟೈಪ್ ಮಾಡಿ!',
    suggestions: [
      '{crop} ಔಷಧಿಯ ಪ್ರಮಾಣ ಎಷ್ಟು?',
      'ಎಲೆ ಹಳದಿಯಾಗುತ್ತಿರುವುದಕ್ಕೆ ಕಾರಣವೇನು?',
      'ಸಾವಯವ ಬೇವಿನ ಎಣ್ಣೆ ಸಿಂಪಡಣೆ ಹೇಗೆ?',
      'ಹತ್ತಿರದ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ ಎಲ್ಲಿದೆ?'
    ],
    quickPills: [
      { label: '🍂 ಎಲೆ ಹಳದಿಯಾಗುವುದು', query: '{crop} ಬೆಳೆಯಲ್ಲಿ ಎಲೆ ಹಳದಿಯಾಗಲು ಕಾರಣವೇನು?' },
      { label: '🐛 ಕೀಟ ಬಾಧೆ ನಿಯಂತ್ರಣ', query: '{crop} ಕೀಟ ಬಾಧೆ ನಿಯಂತ್ರಣ ಕ್ರಮಗಳು ತಿಳಿಸಿ' },
      { label: '🧪 ಗೊಬ್ಬರದ ಪ್ರಮಾಣ', query: '{crop} ಬೆಳೆಗೆ ರಸಗೊಬ್ಬರ ಪ್ರಮಾಣ ಎಷ್ಟು?' },
      { label: '🌿 ಬೇವಿನ ಎಣ್ಣೆ ಸಿಂಪಡಣೆ', query: '{crop} ಗೆ ಬೇವಿನ ಎಣ್ಣೆ ಸಿಂಪಡಿಸುವ ವಿಧಾನ' },
      { label: '🍃 ಎಲೆ ಮುರುಟು ರೋಗ', query: '{crop} ಮುರುಟು ರೋಗಕ್ಕೆ ಔಷಧಿ ಯಾವುದು?' }
    ],
    voiceChatLabel: 'ಧ್ವನಿ ಚಾಟ್',
    placeholder: 'ಇಲ್ಲಿ ಕೃಷಿ ಪ್ರಶ್ನೆ ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಧ್ವನಿ ಚಾಟ್ ಬಳಸಿ...'
  },
  hi: {
    text: 'नमस्ते! मैं आपका एग्रीस्कैन कृषि विशेषज्ञ हूँ। {crop} फसल में रोग निदान, कीटनाशक की मात्रा, खाद और नजदीकी कृषि विज्ञान केंद्र के बारे में पूछें। बोलें या नीचे चैट बॉक्स में लिखें!',
    suggestions: [
      '{crop} के लिए दवा की सही मात्रा क्या है?',
      'पत्तियां पीली क्यों पड़ रही हैं?',
      'जैविक नीम तेल कैसे तैयार करें?',
      'नजदीकी कृषि विज्ञान केंद्र कहाँ है?'
    ],
    quickPills: [
      { label: '🍂 पत्तियां पीली पड़ना', query: '{crop} में पत्तियां पीली पड़ने के कारण एवं उपाय' },
      { label: '🐛 कीट नियंत्रण', query: '{crop} में कीट नियंत्रण के लिए कौन सी दवा डालें?' },
      { label: '🧪 खाद की मात्रा', query: '{crop} में संतुलित खाद और NPK का शेड्यूल' },
      { label: '🌿 नीम तेल स्प्रे', query: '{crop} के लिए नीम का तेल कैसे तैयार करें?' },
      { label: '🍃 पत्ती मरोड़िया रोग', query: '{crop} में पत्ती मरोड़िया रोग का उपचार क्या है?' }
    ],
    voiceChatLabel: 'वॉयस चैट',
    placeholder: 'अपना कृषि प्रश्न यहाँ लिखें या वॉयस चैट से बोलें...'
  },
  ta: {
    text: 'வணக்கம்! நான் உங்கள் அக்ரிஸ்கேன் விவசாய மருத்துவர். {crop} பயிர் பாதுகாப்பு, மருந்து அளவு, உரம் பற்றி கேளுங்கள். பேசுங்கள் அல்லது கீழே உள்ள அரட்டைப் பெட்டியில் தட்டச்சு செய்க!',
    suggestions: [
      '{crop} மருந்து தெளிக்கும் அளவு என்ன?',
      'இலைகள் மஞ்சளாவது ஏன்?',
      'இயற்கை பூச்சிக்கொல்லி எது?',
      'அருகிலுள்ள வேளாண் மையம் எங்குள்ளது?'
    ],
    quickPills: [
      { label: '🍂 இலை மஞ்சள் நிறம்', query: '{crop} பயிரில் இலைகள் மஞ்சள் நிறமாக மாறுவதற்கு தீர்வு' },
      { label: '🐛 பூச்சி கட்டுப்பாடு', query: '{crop} பூச்சி கட்டுப்பாடு வழிகாட்டுதல்' },
      { label: '🧪 உர அளவு', query: '{crop} பயிருக்கான உர மேலாண்மை என்ன?' },
      { label: '🌿 வேப்பெண்ணெய் கரைசல்', query: '{crop} வேப்பெண்ணெய் தயாரிப்பது எப்படி?' }
    ],
    voiceChatLabel: 'குரல் அரட்டை',
    placeholder: 'உங்கள் விவசாயக் கேள்வியை இங்கே தட்டச்சு செய்க அல்லது குரல் அரட்டை...'
  },
  ml: {
    text: 'നമസ്കാരം! ഞാൻ നിങ്ങളുടെ അഗ്രിസ്കാൻ കർഷക സഹായിയാണ്. {crop} വിളയിലെ രോഗലക്ഷണങ്ങൾ, കീടനാശിനി അളവ്, ജൈവ കീടനാശിനി എന്നിവയെക്കുറിച്ച് ചോദിക്കുക. താഴെയുള്ള ചാറ്റ് ബോക്സിൽ ടൈപ്പ് ചെയ്യുക അല്ലെങ്കിൽ സംസാരിക്കുക!',
    suggestions: [
      '{crop} രോഗത്തിന് കൃത്യമായ മരുന്ന് അളവ് എത്രയാണ്?',
      'ഇലകൾ മഞ്ഞനിറമാകുന്നത് എന്തുകൊണ്ട്?',
      'ജൈവ വേപ്പെണ്ണ സ്പ്രേ എങ്ങനെ തയ്യാറാക്കാം?',
      'അടുത്തുള്ള കൃഷിഭവൻ എവിടെയാണ്?'
    ],
    quickPills: [
      { label: '🍂 ഇല മഞ്ഞനിറം', query: '{crop} വിളയിൽ ഇലകൾ മഞ്ഞനിറമാകാൻ കാരണം എന്താണ്?' },
      { label: '🐛 കീട നിയന്ത്രണം', query: '{crop} വിളയിലെ കീടങ്ങളെ എങ്ങനെ നിയന്ത്രിക്കാം?' },
      { label: '🧪 വളപ്രയോഗം', query: '{crop} വിളയ്ക്ക് നൽകേണ്ട വളത്തിന്റെ അളവ് എത്രയാണ്?' },
      { label: '🌿 വേപ്പെണ്ണ മിശ്രിതം', query: '{crop} ന് വേപ്പെണ്ണ സ്പ്രേ തയ്യാറാക്കുന്ന വിധം' },
      { label: '🍃 ഇലച്ചുരുൾ രോഗം', query: '{crop} ഇലച്ചുരുൾ രോഗത്തിനുള്ള പ്രതിവിധി എന്താണ്?' }
    ],
    voiceChatLabel: 'വോയ്സ് ചാറ്റ്',
    placeholder: 'നിങ്ങളുടെ കാർഷിക ചോദ്യം ഇവിടെ ടൈപ്പ് ചെയ്യുക അല്ലെങ്കിൽ വോയ്സ് ചാറ്റ് ഉപയോഗിക്കുക...'
  },
  mr: {
    text: 'नमस्कार! मी आपला अ‍ॅग्रिस्कॅन डिजिटल कृषी मित्र आहे. {crop} पिकातील कीड-रोग, सेंद्रिय उपाय, खतांचे प्रमाण आणि जवळील कृषी विज्ञान केंद्राबद्दल विचारा. खाली दिलेल्या चॅट बॉक्समध्ये टाईप करा किंवा बोला!',
    suggestions: [
      '{crop} साठी औषधाचे योग्य प्रमाण काय आहे?',
      'पाने पिवळी का पडत आहेत?',
      'सेंद्रिय निंबोळी अर्क कसा तयार करावा?',
      'जवळचे कृषी विज्ञान केंद्र कुठे आहे?'
    ],
    quickPills: [
      { label: '🍂 पाने पिवळी पडणे', query: '{crop} मध्ये पाने पिवळी पडण्याची कारणे व उपाय सांगा' },
      { label: '🐛 कीड नियंत्रण', query: '{crop} मध्ये किडींच्या नियंत्रणासाठी काय फवारावे?' },
      { label: '🧪 खतांचे प्रमाण', query: '{crop} पिकासाठी खत व NPK चे योग्य प्रमाण किती?' },
      { label: '🌿 निंबोळी तेल फवारणी', query: '{crop} साठी निंबोळी तेल कसे तयार करावे?' },
      { label: '🍃 चुरडा-मुरडा रोग', query: '{crop} मध्ये चुरडा-मुरडा रोगावर काय उपाय करावा?' }
    ],
    voiceChatLabel: 'व्हॉइस चॅट',
    placeholder: 'आपला शेतीविषयक प्रश्न येथे टाईप करा किंवा व्हॉइस चॅट वापरा...'
  },
  gu: {
    text: 'નમસ્તે! હું તમારો એગ્રીસ્કેન ડિજિટલ કૃષિ મિત્ર છું. {crop} પાકમાં રોગ-જીવાત, સેન્દ્રીય ઉપચાર, ખાતર અને દવાના પ્રમાણ વિશે પૂછો. નીચે બોક્સમાં ટાઇપ કરો અથવા વોઇસ ચેટથી બોલો!',
    suggestions: [
      '{crop} માટે દવાનું યોગ્ય પ્રમાણ શું છે?',
      'પાંદડા પીળા કેમ પડી રહ્યા છે?',
      'લીમડાનું તેલ કેવી રીતે તૈયાર કરવું?',
      'નજીકનું કૃષિ વિજ્ઞાન કેન્દ્ર ક્યાં છે?'
    ],
    quickPills: [
      { label: '🍂 પાંદડા પીળા પડવા', query: '{crop} પાકમાં પાંદડા પીળા પડવાના કારણ અને ઉપાય' },
      { label: '🐛 જીવાત નિયંત્રણ', query: '{crop} માં જીવાત નિયંત્રણ માટે કઈ દવા છાંટવી?' },
      { label: '🧪 ખાતરનું પ્રમાણ', query: '{crop} માટે ખાતર અને NPK નું યોગ્ય પ્રમાણ કેટલું?' },
      { label: '🌿 લીમડાનું તેલ', query: '{crop} માટે લીમડાના તેલનો છંટકાવ કેવી રીતે કરવો?' },
      { label: '🍃 કોકડવા રોગ', query: '{crop} માં કોકડવા રોગનું નિયંત્રણ કેવી રીતે કરવું?' }
    ],
    voiceChatLabel: 'વોઇસ ચેટ',
    placeholder: 'તમારો ખેતી પ્રશ્ન અહીં લખો અથવા બોલો...'
  },
  pa: {
    text: 'ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ ਤੁਹਾਡਾ ਐਗਰੀਸਕੈਨ ਖੇਤੀ ਮਾਹਿਰ ਹਾਂ। {crop} ਫ਼ਸਲ ਵਿੱਚ ਬਿਮਾਰੀਆਂ, ਕੀਟਨਾਸ਼ਕ ਦੀ ਸਹੀ ਮਾਤਰਾ, ਖਾਦ ਅਤੇ ਨੇੜਲੇ ਕ੍ਰਿਸ਼ੀ ਵਿਗਿਆਨ ਕੇਂਦਰ ਬਾਰੇ ਪੁੱਛੋ। ਬੋਲੋ ਜਾਂ ਹੇਠਾਂ ਚੈਟ ਬਾਕਸ ਵਿੱਚ ਲਿਖੋ!',
    suggestions: [
      '{crop} ਲਈ ਦਵਾਈ ਦੀ ਸਹੀ ਮਾਤਰਾ ਕਿੰਨੀ ਹੈ?',
      'ਪੱਤੇ ਪੀਲੇ ਕਿਉਂ ਪੈ ਰਹੇ ਹਨ?',
      'ਜੈਵਿਕ ਨਿੰਮ ਦਾ ਤੇਲ ਕਿਵੇਂ ਤਿਆਰ ਕਰੀਏ?',
      'ਨੇੜਲਾ ਕ੍ਰਿਸ਼ੀ ਵਿਗਿਆਨ ਕੇਂਦਰ ਕਿੱਥੇ ਹੈ?'
    ],
    quickPills: [
      { label: '🍂 ਪੱਤੇ ਪੀਲੇ ਪੈਣਾ', query: '{crop} ਵਿੱਚ ਪੱਤੇ ਪੀਲੇ ਪੈਣ ਦੇ ਕਾਰਨ ਅਤੇ ਰੋਕਥਾਮ' },
      { label: '🐛 ਕੀੜੇ-ਮਕੌੜੇ ਰੋਕਥਾਮ', query: '{crop} ਵਿੱਚ ਕੀੜਿਆਂ ਦੀ ਰੋਕਥਾਮ ਲਈ ਕਿਹੜੀ ਸਪਰੇਅ ਕਰੀਏ?' },
      { label: '🧪 ਖਾਦ ਦੀ ਮਾਤਰਾ', query: '{crop} ਫ਼ਸਲ ਲਈ ਖਾਦ ਅਤੇ NPK ਦੀ ਸਹੀ ਮਾਤਰਾ ਕਿੰਨੀ ਹੈ?' },
      { label: '🌿 ਨਿੰਮ ਦਾ ਤੇਲ', query: '{crop} ਲਈ ਨਿੰਮ ਦੇ ਤੇਲ ਦਾ ਸਪਰੇਅ ਕਿਵੇਂ ਕਰੀਏ?' },
      { label: '🍃 ਪੱਤਾ ਮਰੋੜ ਰੋਗ', query: '{crop} ਵਿੱਚ ਪੱਤਾ ਮਰੋੜ ਰੋਗ ਦਾ ਇਲਾਜ ਕੀ ਹੈ?' }
    ],
    voiceChatLabel: 'ਵੌਇਸ ਚੈਟ',
    placeholder: 'ਆਪਣਾ ਖੇਤੀ ਸਵਾਲ ਇੱਥੇ ਲਿਖੋ ਜਾਂ ਵੌਇਸ ਚੈਟ ਵਰਤੋਂ...'
  },
  bn: {
    text: 'নমস্কার! আমি আপনার এগ্রিস্ক্যান ডিজিটাল কৃষি বন্ধু। {crop} ফসলের রোগবালাই, জৈব সমাধান, সারের মাত্রা ও নিকটস্থ কৃষি সেবা কেন্দ্র সম্পর্কে জানুন। বলুন বা নিচে চ্যাট বক্সে লিখুন!',
    suggestions: [
      '{crop} ফসলে ওষুধের সঠিক মাত্রা কত?',
      'পাতা হলুদ হয়ে যাচ্ছে কেন?',
      'জৈব নিম তেল স্প্রে কীভাবে তৈরি করব?',
      'নিকটবর্তী কৃষি বিজ্ঞান কেন্দ্র কোথায়?'
    ],
    quickPills: [
      { label: '🍂 পাতা হলুদ হওয়া', query: '{crop} ফসলে পাতা হলুদ হয়ে যাওয়ার কারণ ও প্রতিকার' },
      { label: '🐛 পোকা দমন', query: '{crop} ফসলে পোকা দমনে কী ওষুধ স্প্রে করব?' },
      { label: '🧪 সারের মাত্রা', query: '{crop} ফসলে সার ও NPK-র সঠিক মাত্রা কত?' },
      { label: '🌿 নিম তেল স্প্রে', query: '{crop} ফসলে নিম তেল কীভাবে ব্যবহার করবেন?' },
      { label: '🍃 পাতা কুঁকড়ে যাওয়া', query: '{crop} ফসলে পাতা কুঁকড়ানো রোগ প্রতিকার' }
    ],
    voiceChatLabel: 'ভয়েস চ্যাট',
    placeholder: 'আপনার কৃষিকাজের প্রশ্ন এখানে লিখুন বা কথা বলুন...'
  },
  or: {
    text: 'ନମସ୍କାର! ମୁଁ ଆପଣଙ୍କ ଏଗ୍ରିସ୍କାନ ଡିଜିଟାଲ କୃଷି ମିତ୍ର। {crop} ଫସଲରେ ରୋଗ, ଜୈବିକ ଔଷଧର ମାତ୍ରା, ଖତ ଓ କୃଷି ବିଜ୍ଞାନ କେନ୍ଦ୍ର ବିଷୟରେ ପଚାରନ୍ତୁ। କୁହନ୍ତୁ କିମ୍ବା ତଳେ ଟାଇପ୍ କରନ୍ତୁ!',
    suggestions: [
      '{crop} ଫସଲରେ ଔଷଧର ଉପଯୁକ୍ତ ମାତ୍ରା କେତେ?',
      'ପତ୍ର ହଳଦିଆ ପଡ଼ିବାର କାରଣ କଣ?',
      'ଜୈବିକ ନିମ୍ବ ତେଲ କିପରି ପ୍ରସ୍ତୁତ କରିବେ?',
      'ନିକଟସ୍ଥ କୃଷି ବିଜ୍ଞାନ କେନ୍ଦ୍ର କେଉଁଠାରେ ଅଛି?'
    ],
    quickPills: [
      { label: '🍂 ପତ୍ର ହଳଦିଆ ପଡ଼ିବା', query: '{crop} ଫସଲରେ ପତ୍ର ହଳଦିଆ ପଡ଼ିବାର କାରଣ ଓ ପ୍ରତିକାର' },
      { label: '🐛 ପୋକ ନିୟନ୍ତ୍ରଣ', query: '{crop} ରେ ପୋକ ନିୟନ୍ତ୍ରଣ ପାଇଁ କେଉଁ ଔଷଧ ସିଞ୍ଚନ କରିବେ?' },
      { label: '🧪 ଖତ ଓ ସାର ମାତ୍ରା', query: '{crop} ଫସଲ ପାଇଁ ସାର ଓ NPK ର ସଠିକ୍ ପରିମାଣ' },
      { label: '🌿 ନିମ୍ବ ତେଲ ସ୍ପ୍ରେ', query: '{crop} ପାଇଁ ନିମ୍ବ ତେଲ ସିଞ୍ଚନ ପ୍ରଣାଳୀ' }
    ],
    voiceChatLabel: 'ଭଏସ୍ ଚାଟ୍',
    placeholder: 'ଆପଣଙ୍କ କୃଷି ପ୍ରଶ୍ନ ଏଠାରେ ଲେଖନ୍ତୁ କିମ୍ବା କୁହନ୍ତୁ...'
  },
  as: {
    text: 'নমস্কাৰ! মই আপোনাৰ এগ্ৰিস্কেন ডিজিটেল কৃষি সহায়ক। {crop} খেতিৰ ৰোগ, জৈৱিক ঔষধৰ মাত্ৰা, সাৰ প্ৰয়োগ আৰু কৃষি বিজ্ঞান কেন্দ্ৰৰ বিষয়ে সোধক। কওক বা তলত টাইপ কৰক!',
    suggestions: [
      '{crop} খেতিত ঔষধৰ সঠিক মাত্ৰা কিমান?',
      'পাতবোৰ হালধীয়া পৰাৰ কাৰণ কি?',
      'জৈৱিক নিম তেলৰ স্প্ৰে’ কেনেকৈ প্ৰস্তুত কৰিব?',
      'ওচৰৰ কৃষি বিজ্ঞান কেন্দ্ৰ ক’ত আছে?'
    ],
    quickPills: [
      { label: '🍂 পাত হালধীয়া হোৱা', query: '{crop} খেতিত পাত হালধীয়া পৰাৰ কাৰণ আৰু প্ৰতিকাৰ' },
      { label: '🐛 পোক নিয়ন্ত্ৰণ', query: '{crop} খেতিত পোক নিয়ন্ত্ৰণৰ বাবে কি স্প্ৰে’ কৰিব?' },
      { label: '🧪 সাৰৰ মাত্ৰা', query: '{crop} খেতিৰ বাবে সাৰ আৰু NPK ৰ সঠিক পৰিমাণ' },
      { label: '🌿 নিম তেলৰ স্প্ৰে’', query: '{crop} খেতিত নিম তেল কেনেকৈ ব্যৱহাৰ কৰিব?' }
    ],
    voiceChatLabel: 'ভয়েচ চ্যাট',
    placeholder: 'আপোনাৰ কৃষি প্ৰশ্ন ইয়াত লিখক বা কওক...'
  },
  ur: {
    text: 'السلام علیکم! میں آپ کا ایگری اسکین زرعی مشیر ہوں۔ {crop} کی فصل میں بیماری، کیڑے مار ادویات کی مقدار اور کھاد کے بارے میں پوچھیں۔ بولیں یا نیچے چیٹ باکس میں ٹائپ کریں!',
    suggestions: [
      '{crop} کے لیے دوا کی درست خوراک کیا ہے؟',
      'پتے پیلے کیوں پڑ رہے ہیں؟',
      'نیم کا تیل کیسے تیار کریں؟',
      'قریبی زرعی مرکز کہاں ہے؟'
    ],
    quickPills: [
      { label: '🍂 پتے پیلے ہونا', query: '{crop} میں پتے پیلے ہونے کی وجوہات اور علاج' },
      { label: '🐛 کیڑوں کا تدارک', query: '{crop} میں کیڑوں سے بچاؤ کے لیے کون سا سپرے کریں؟' },
      { label: '🧪 کھاد کی مقدار', query: '{crop} کی فصل کے لیے NPK کھاد کا شیڈول' },
      { label: '🌿 نیم کے تیل کا سپرے', query: '{crop} کے لیے نیم کا تیل کیسے بنائیں؟' }
    ],
    voiceChatLabel: 'وائس چیٹ',
    placeholder: 'اپنا زرعی سوال یہاں لکھیں یا وائس چیٹ استعمال کریں...'
  },
  en: {
    text: 'Hello! I am your AgriScan Virtual Crop Doctor. Ask me any question regarding {crop} disease symptoms, organic bio-pesticide preparation, chemical spray dosages, fertilizer schedules, or nearby dealer centers. Type below or tap Voice Chat!',
    suggestions: [
      'What is the recommended dosage for {crop}?',
      'Why are leaves turning yellow on my {crop}?',
      'How to prepare Neem Oil spray organically?',
      'Where is the nearest Raitha Samparka Kendra / KVK?'
    ],
    quickPills: [
      { label: '🍂 Yellow Leaves Remedy', query: 'Why are leaves turning yellow on my {crop}?' },
      { label: '🐛 Pest & Insect Attack', query: 'What is the best pest control spray for {crop}?' },
      { label: '🧪 Fertilizer & NPK Dosage', query: 'What is the fertilizer and NPK schedule for {crop}?' },
      { label: '🌿 Neem Oil Preparation', query: 'How to prepare and spray Neem Oil on {crop}?' },
      { label: '🍃 Leaf Curl Control', query: 'How to control leaf curl virus and thrips in {crop}?' }
    ],
    voiceChatLabel: 'Voice Chat',
    placeholder: 'Type your farming query here or tap Voice Chat to speak...'
  }
};

function getLocalizedChatFallback(crop, lang, query) {
  const q = (query || '').toLowerCase();
  const isDosage = q.includes('dosage') || q.includes('quantity') || q.includes('how much') || q.includes('మోతాదు') || q.includes('ప్రమాణం') || q.includes('मात्रा') || q.includes('அளவு') || q.includes('അളവ്') || q.includes('प्रमाण') || q.includes('ਮਾਤਰਾ') || q.includes('মাত্রা') || q.includes('ପରିମାଣ');
  const isOrganic = q.includes('organic') || q.includes('neem') || q.includes('సేంద్రీయ') || q.includes('ಸಾವಯವ') || q.includes('जैविक') || q.includes('இயற்கை') || q.includes('ജൈവ') || q.includes('सेंद्रिय') || q.includes('સેન્દ્રીય') || q.includes('ਜੈਵਿਕ') || q.includes('জৈব');
  const isYellow = q.includes('yellow') || q.includes('పసుపు') || q.includes('ಹಳದಿ') || q.includes('पीला') || q.includes('மஞ்சள்') || q.includes('മഞ്ഞ') || q.includes('पिवळी') || q.includes('પીળા') || q.includes('ਪੀਲੇ') || q.includes('হলুদ') || q.includes('ହଳଦିଆ');
  const isPest = q.includes('pest') || q.includes('worm') || q.includes('insect') || q.includes('పురుగు') || q.includes('ಕೀಟ') || q.includes('कीट') || q.includes('பூச்சி') || q.includes('കീട') || q.includes('कीड') || q.includes('જીવાત') || q.includes('ਕੀੜੇ') || q.includes('পোকা') || q.includes('ପୋକ');
  const isPrevent = q.includes('prevent') || q.includes('control') || q.includes('నివారణ') || q.includes('ತಡೆಗಟ್ಟು') || q.includes('रोकथाम') || q.includes('தடுப்பு') || q.includes('പ്രതിരോധം') || q.includes('नियंत्रण') || q.includes('ਨਿਯੰਤਰਣ') || q.includes('দমন');

  if (lang === 'te') {
    if (isDosage) return `🧪 **${crop} పంటకు సిఫార్సు చేసిన మోతాదు:**\n• వేప నూనె (1500 ppm) లీటరు నీటికి 5 మి.లీ.\n• శిలీంధ్ర తెగుళ్లకు మాంకోజెబ్ 2.5 గ్రా/లీ లేదా రసం పీల్చే పురుగులకు ఇమిడాక్లోప్రిడ్ 0.5 మి.లీ/లీ. ఉదయం వేళల్లో పిచికారీ చేయండి.`;
    if (isOrganic) return `🌿 **${crop} కోసం సేంద్రీయ నివారణ:**\n• 5 మి.లీ వేప నూనెను 1 లీటరు నీటిలో కొద్దిగా సబ్బు కలిపి పిచికారీ చేయండి.\n• వేర్ల వద్ద 10 గ్రాముల ట్రైకోడెర్మా విరిడే పోయండి.`;
    if (isYellow) return `🍂 **${crop} లో ఆకులు పసుపుబారడానికి నివారణ:**\n• నీటిలో కరిగే NPK 19:19:19 ఎరువును లీటరుకు 5 గ్రాములు పిచికారీ చేయండి.\n• పొలంలో నిలిచిన నీటిని వెంటనే బయటకు పంపండి.`;
    if (isPest) return `🐛 **${crop} లో పురుగుల నివారణ:**\n• లీటరుకు 5 మి.లీ వేప నూనె పిచికారీ చేయండి.\n• ఎకరానికి 15 పసుపు, నీలి జిగురు అట్టలను అమర్చండి.`;
    if (isPrevent) return `🛡️ **${crop} పంటలో తెగుళ్ల నివారణ చర్యలు:**\n• పంట మార్పిడి పాటించండి మరియు తెగులు సోకిన ఆకులను ఏరి కాల్చివేయండి.\n• విత్తే ముందు ట్రైకోడెర్మాతో విత్తన శుద్ధి చేయండి.`;
    return `🌾 **${crop} పంట సంరక్షణ సలహా:**\n• పొలంలో మురుగునీరు నిల్వ లేకుండా చూడండి.\n• తెగుళ్ల నివారణకు వేప నూనె 5 మి.లీ/లీ లేదా మాంకోజెబ్ 2.5 గ్రా/లీ పిచికారీ చేయండి. సమీప రైతు భరోసా కేంద్రంలో రాయితీ మందులు లభిస్తాయి.`;
  }
  if (lang === 'kn') {
    if (isDosage) return `🧪 **${crop} ಬೆಳೆಗೆ ಶಿಫಾರಸು ಮಾಡಿದ ಪ್ರಮಾಣ:**\n• ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 5 ಮಿ.ಲೀ ಬೇವಿನ ಎಣ್ಣೆ ಅಥವಾ 2.5 ಗ್ರಾಂ ಮ್ಯಾಂಕೋಜೆಬ್ ಬೆರೆಸಿ ಬೆಳಿಗ್ಗೆ ಸಿಂಪಡಿಸಿ.`;
    if (isOrganic) return `🌿 **${crop} ಬೆಳೆಗೆ ಸಾವಯವ ಪರಿಹಾರ:**\n• 5 ಮಿ.ಲೀ ಬೇವಿನ ಎಣ್ಣೆ ಮತ್ತು 1 ಮಿ.ಲೀ ಸಾಬೂನಿನ ದ್ರಾವಕವನ್ನು 1 ಲೀಟರ್ ನೀರಿಗೆ ಬೆರೆಸಿ ಸಿಂಪಡಿಸಿ. ಜೀವಾಮೃತವನ್ನು ಬುಡಕ್ಕೆ ಹಾಯಿಸಿ.`;
    if (isYellow) return `🍂 **${crop} ಎಲೆ ಹಳದಿಯಾಗಲು ಪರಿಹಾರ:**\n• 19:19:19 ನೀರಿನಲ್ಲಿ ಕರಗುವ ಗೊಬ್ಬರವನ್ನು 5 ಗ್ರಾಂ/ಲೀಟರ್ ಸಿಂಪಡಿಸಿ.\n• ಜಮೀನಿನಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ಬಸಿಗಾಲುವೆ ಮಾಡಿ.`;
    if (isPest) return `🐛 **${crop} ಕೀಟ ಬಾಧೆ ನಿಯಂತ್ರಣ:**\n• ಎಕರೆಗೆ 15 ಹಳದಿ ಅಂಟಿನ ಬಲೆಗಳನ್ನು ಅಳವಡಿಸಿ ಮತ್ತು ಬೇವಿನ ಎಣ್ಣೆ 5 ಮಿ.ಲೀ/ಲೀಟರ್ ಸಿಂಪಡಿಸಿ.`;
    if (isPrevent) return `🛡️ **${crop} ಬೆಳೆಯಲ್ಲಿ ರೋಗ ತಡೆಗಟ್ಟುವ ಕ್ರಮಗಳು:**\n• ಬೆಳೆ ಪರಿವರ್ತನೆ ಅನುಸರಿಸಿ, ರೋಗಪೀಡಿತ ಎಲೆಗಳನ್ನು ಕಿತ್ತು ನಾಶಪಡಿಸಿ.\n• ಬಿತ್ತನೆಗೆ ಮುನ್ನ ಟ್ರೈಕೋಡರ್ಮಾ ಬೀಜೋಪಚಾರ ಮಾಡಿ.`;
    return `🌾 **${crop} ಬೆಳೆ ಸಂರಕ್ಷಣಾ ಮಾಹಿತಿ:**\n• ಬೇವಿನ ಎಣ್ಣೆ 1500 ppm ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 5 ಮಿ.ಲೀ ಸಿಂಪಡಿಸಿ.\n• ರೋಗಪೀಡಿತ ಎಲೆಗಳನ್ನು ತೆಗೆದು ನಾಶಮಾಡಿ. ಹೆಚ್ಚಿನ ಮಾಹಿತಿಗೆ ಸಮೀಪದ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರಕ್ಕೆ ಭೇಟಿ ನೀಡಿ.`;
  }
  if (lang === 'hi') {
    if (isDosage) return `🧪 **${crop} फसल के लिए दवा की सही मात्रा:**\n• नीम का तेल 5 मिली/लीटर या मैंकोजेब 2.5 ग्राम प्रति लीटर पानी में मिलाकर सुबह छिड़कें।`;
    if (isOrganic) return `🌿 **${crop} के लिए जैविक उपचार:**\n• 5 मिली नीम तेल और 1 मिली हल्का साबुन प्रति लीटर पानी में घोलकर स्प्रे करें। ट्राइकोडर्मा 10 ग्राम जड़ में दें।`;
    if (isYellow) return `🍂 **${crop} में पत्तियां पीली पड़ने का समाधान:**\n• घुलनशील NPK 19:19:19 (5 ग्राम/लीटर) का पत्तियों पर छिड़काव करें और खेत से पानी निकालें।`;
    if (isPest) return `🐛 **${crop} में कीट नियंत्रण:**\n• प्रति एकड़ 15 पीले चिपचिपे ट्रैप लगाएं और नीम तेल 5 मिली/लीटर स्प्रे करें।`;
    if (isPrevent) return `🛡️ **${crop} फसल में रोग रोकथाम:**\n• फसल चक्र अपनाएं और संक्रमित पत्तियों को नष्ट करें।\n• खेत में जलभराव बिल्कुल न होने दें।`;
    return `🌾 **${crop} फसल सुरक्षा सलाह:**\n• जलभराव न होने दें और रोग नियंत्रण के लिए नीम तेल 5 मिली/लीटर का छिड़काव करें। नजदीकी KVK से संपर्क करें।`;
  }
  if (lang === 'ta') {
    if (isDosage) return `🧪 **${crop} மருந்து தெளிக்கும் அளவு:**\n• ஒரு லிட்டர் தண்ணீருக்கு 5 மி.லி வேப்பெண்ணெய் அல்லது மேன்கோசெப் 2.5 கிராம் கலந்து காலையில் தெளிக்கவும்.`;
    if (isOrganic) return `🌿 **${crop} இயற்கை முறை:**\n• வேப்பெண்ணெய் 5 மி.லி/லிட்டர் மற்றும் பஞ்சகவ்யா தெளிக்கவும்.`;
    if (isYellow) return `🍂 **${crop} இலை மஞ்சள் நிறத்திற்கு தீர்வு:**\n• NPK 19:19:19 (5 கிராம்/லிட்டர்) தெளிக்கவும் மற்றும் தண்ணீர் தேங்குவதைத் தவிர்க்கவும்.`;
    if (isPest) return `🐛 **${crop} பூச்சி கட்டுப்பாடு:**\n• ஏக்கருக்கு 15 ஒட்டும் பொறிகள் வைத்து வேப்பெண்ணெய் 5 மி.லி/லிட்டர் தெளிக்கவும்.`;
    return `🌾 **${crop} பயிர் பாதுகாப்பு வழிகாட்டுதல்:**\n• வேப்பெண்ணெய் 1500 ppm தெளிக்கவும் மற்றும் வடிகால் வசதி செய்யவும்.`;
  }
  if (lang === 'ml') {
    if (isDosage) return `🧪 **${crop} വിളയ്ക്ക് മരുന്നിന്റെ കൃത്യമായ അളവ്:**\n• 1 ലിറ്റർ വെള്ളത്തിൽ 5 മില്ലി വേപ്പെണ്ണ (1500 ppm) അല്ലെങ്കിൽ 2.5 ഗ്രാം മാങ്കോസെബ് ചേർത്ത് അതിരാവിലെ തളിക്കുക.`;
    if (isOrganic) return `🌿 **${crop} വിളയ്ക്ക് ജൈവ പരിഹാരം:**\n• 5 മില്ലി വേപ്പെണ്ണയും സോപ്പ് ലായനിയും 1 ലിറ്റർ വെള്ളത്തിൽ കലക്കി തളിക്കുക. തടത്തിൽ ട്രൈക്കോഡെർമ പ്രയോഗിക്കുക.`;
    if (isYellow) return `🍂 **${crop} ഇല മഞ്ഞളിപ്പിനുള്ള പ്രതിവിധി:**\n• NPK 19:19:19 (5 ഗ്രാം/ലിറ്റർ) ഇലകളിൽ തളിക്കുക. വെള്ളക്കെട്ട് ഒഴിവാക്കുക.`;
    return `🌾 **${crop} വിള സംരക്ഷണ നിർദ്ദേശം:**\n• വേപ്പെണ്ണ 1500 ppm തളിക്കുക. കൂടുതൽ വിവരങ്ങൾക്ക് അടുത്തുള്ള കൃഷിഭവനുമായി ബന്ധപ്പെടുക.`;
  }
  if (lang === 'mr') {
    if (isDosage) return `🧪 **${crop} पिकासाठी औषधाचे योग्य प्रमाण:**\n• प्रति लिटर पाण्यात ५ मिली निंबोळी तेल किंवा २.५ ग्रॅम मॅन्कोझेब मिसळून सकाळी फवारणी करावी.`;
    if (isOrganic) return `🌿 **${crop} साठी सेंद्रिय उपाय:**\n• ५ मिली निंबोळी अर्क आणि साबणाचे द्रावण १ लिटर पाण्यात मिसळून फवारावे. मुळांशी ट्रायकोडर्मा द्यावे.`;
    if (isYellow) return `🍂 **${crop} पाने पिवळी पडण्यावर उपाय:**\n• १९:१९:१९ विद्राव्य खत ५ ग्रॅम/लिटर फवारावे आणि शेतातून अतिरिक्त पाणी बाहेर काढावे.`;
    return `🌾 **${crop} पीक संरक्षण सल्ला:**\n• निंबोळी अर्क ५ मिली/लिटर फवारावा. अधिक माहितीसाठी जवळच्या कृषी विज्ञान केंद्राशी संपर्क साधावा.`;
  }
  if (lang === 'gu') {
    if (isDosage) return `🧪 **${crop} પાક માટે દવાનું પ્રમાણ:**\n• પ્રતિ લીટર પાણીમાં ૫ મિલી લીમડાનું તેલ અથવા ૨.૫ ગ્રામ મેન્કોઝેબ ભેળવીને સવારે છંટકાવ કરવો.`;
    if (isOrganic) return `🌿 **${crop} માટે સેન્દ્રીય ઉપાય:**\n• ૫ મિલી લીમડાનું તેલ ૧ લીટર પાણીમાં સાબુના ફીણ સાથે મેળવી છાંટવું.`;
    return `🌾 **${crop} પાક સંરક્ષણ સલાહ:**\n• લીમડાનું તેલ ૫ મિલી/લીટર છાંટવું. વધુ માહિતી માટે નજીકના કેવીકે કેન્દ્રનો સંપર્ક કરવો.`;
  }
  if (lang === 'pa') {
    if (isDosage) return `🧪 **${crop} ਫ਼ਸਲ ਲਈ ਦਵਾਈ ਦੀ ਸਹੀ ਮਾਤਰਾ:**\n• ਪ੍ਰਤੀ ਲੀਟਰ ਪਾਣੀ ਵਿੱਚ 5 ਮਿ.ਲੀ ਨਿੰਮ ਦਾ ਤੇਲ ਜਾਂ 2.5 ਗ੍ਰਾਮ ਮੈਨਕੋਜ਼ੇਬ ਮਿਲਾ ਕੇ ਸਵੇਰੇ ਛਿੜਕਾਅ ਕਰੋ।`;
    if (isOrganic) return `🌿 **${crop} ਲਈ ਜੈਵਿਕ ਇਲਾਜ:**\n• 5 ਮਿ.ਲੀ ਨਿੰਮ ਦਾ ਤੇਲ ਸਾਬਣ ਦੇ ਘੋਲ ਨਾਲ ਮਿਲਾ ਕੇ ਪ੍ਰਤੀ ਲੀਟਰ ਪਾਣੀ ਵਿੱਚ ਸਪਰੇਅ ਕਰੋ।`;
    return `🌾 **${crop} ਫ਼ਸਲ ਸੁਰੱਖਿਆ ਸਲਾਹ:**\n• ਨਿੰਮ ਦਾ ਤੇਲ 5 ਮਿ.ਲੀ/ਲੀਟਰ ਸਪਰੇਅ ਕਰੋ ਅਤੇ ਨੇੜਲੇ ਕ੍ਰਿਸ਼ੀ ਵਿਗਿਆਨ ਕੇਂਦਰ ਨਾਲ ਰਾਬਤਾ ਕਰੋ।`;
  }
  if (lang === 'bn') {
    if (isDosage) return `🧪 **${crop} ফসলে ওষুধের সঠিক মাত্রা:**\n• প্রতি লিটার জলে ৫ মিলি নিম তেল বা ২.৫ গ্রাম ম্যানকোজেব গুলে সকালে স্প্রে করুন।`;
    if (isOrganic) return `🌿 **${crop} ফসলে জৈব প্রতিকার:**\n• ৫ মিলি নিম তেল ও সাবান জল প্রতি লিটার জলে মিশিয়ে স্প্রে করুন।`;
    return `🌾 **${crop} ফসল সুরক্ষা পরামর্শ:**\n• নিম তেল ৫ মিলি/লিটার স্প্রে করুন। বিস্তারিত তথ্যের জন্য নিকটস্থ কেভিকে-তে যোগাযোগ করুন।`;
  }
  if (lang === 'or') {
    if (isDosage) return `🧪 **${crop} ଫସଲ ପାଇଁ ଔଷଧର ମାତ୍ରା:**\n• ପ୍ରତି ଲିଟର ପାଣିରେ ୫ ମିଲି ନିମ୍ବ ତେଲ କିମ୍ବା ୨.୫ ଗ୍ରାମ ମାଙ୍କୋଜେବ ମିଶାଇ ସକାଳେ ସିଞ୍ଚନ କରନ୍ତୁ।`;
    return `🌾 **${crop} ଫସଲ ସୁରକ୍ଷା ପରାମର୍ଶ:**\n• ନିମ୍ବ ତେଲ ୫ ମିଲି/ଲିଟର ସିଞ୍ଚନ କରନ୍ତୁ।`;
  }
  if (lang === 'as') {
    if (isDosage) return `🧪 **${crop} খেতিৰ বাবে ঔষধৰ মাত্ৰা:**\n• প্ৰতি লিটাৰ পানীত ৫ মিলিলিটাৰ নিম তেল বা ২.৫ গ্ৰাম মেনকোজোব মিহলাই পুৱা স্প্ৰে’ কৰক।`;
    return `🌾 **${crop} শস্য সুৰক্ষা পৰামৰ্শ:**\n• নিম তেল ৫ মিলিলিটাৰ/লিটাৰ স্প্ৰে’ কৰক।`;
  }
  if (lang === 'ur') {
    if (isDosage) return `🧪 **${crop} کے لیے دوا کی مقدار:**\n• فی لیٹر پانی میں ۵ ملی لیٹر نیم کا تیل یا ۲.۵ گرام مینکوزیب ملا کر صبح اسپرے کریں۔`;
    return `🌾 **${crop} کی فصل کے لیے زرعی مشورہ:**\n• نیم کا تیل ۵ ملی لیٹر فی لیٹر اسپرے کریں۔`;
  }
  // English
  if (isDosage) return `🧪 **Recommended Dosage for ${crop}:**\n• Spray 5 ml Neem Oil (1500 ppm) or 2.5 g Mancozeb 75% WP per liter of clean water during early morning.`;
  if (isOrganic) return `🌿 **Certified Organic Treatment for ${crop}:**\n• Mix 5 ml Neem Oil (1500 ppm) + 1 ml mild soap per liter of water. Apply Trichoderma viride @ 10 g/L around root zone.`;
  if (isYellow) return `🍂 **Remedy for Yellow Leaves on ${crop}:**\n• Spray foliar NPK 19:19:19 @ 5 g/L + Zinc Sulphate @ 2 g/L. Drain excess standing water immediately.`;
  if (isPest) return `🐛 **Pest Control for ${crop}:**\n• Install 15 yellow/blue sticky traps per acre and spray Neem Oil 5 ml/L or Imidacloprid 0.5 ml/L.`;
  if (isPrevent) return `🛡️ **Disease Prevention Protocol for ${crop}:**\n• Follow 3-year crop rotation and rogue out infected foliage.\n• Ensure proper field drainage and treat seeds with Trichoderma before sowing.`;
  return `🌾 **Crop Health Advisory for ${crop}:**\n• Maintain clean furrow drainage and spray 5 ml/L Neem Oil (1500 ppm) or Mancozeb 2.5 g/L. Certified inputs available at your local RSK/KVK.`;
}

export default function Chat() {
  const {
    t,
    selectedCrop,
    selectedLang,
    chooseLanguage,
    latestDiagnosis,
    isGuest,
    isGuestLimitReached,
    openGuestLimitModal,
    refreshGuestQuota
  } = useApp();
  const navigate = useNavigate();

  const getWelcomeData = () => {
    const tmpl = LOCALIZED_GREETINGS[selectedLang] || LOCALIZED_GREETINGS['en'];
    return {
      text: tmpl.text.replace(/{crop}/g, selectedCrop),
      suggestions: tmpl.suggestions.map((s) => s.replace(/{crop}/g, selectedCrop)),
      quickPills: tmpl.quickPills.map((p) => ({
        label: p.label.replace(/{crop}/g, selectedCrop),
        query: p.query.replace(/{crop}/g, selectedCrop)
      })),
      voiceChatLabel: tmpl.voiceChatLabel,
      placeholder: tmpl.placeholder
    };
  };

  const [welcomeInfo, setWelcomeInfo] = useState(getWelcomeData);

  const [messages, setMessages] = useState(() => {
    const welcome = getWelcomeData();
    return [
      {
        id: 'msg_welcome',
        sender: 'bot',
        text: welcome.text,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        suggestions: welcome.suggestions
      }
    ];
  });

  // Re-generate welcome data if user changes language or crop
  useEffect(() => {
    const welcome = getWelcomeData();
    setWelcomeInfo(welcome);
    setMessages((prev) => {
      if (prev.length === 1 && prev[0].id === 'msg_welcome') {
        return [
          {
            id: 'msg_welcome',
            sender: 'bot',
            text: welcome.text,
            timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
            suggestions: welcome.suggestions
          }
        ];
      }
      return prev;
    });
  }, [selectedLang, selectedCrop]);

  const [inputText, setInputText] = useState('');
  const [isSending, setIsSending] = useState(false);

  // Diagnosis Context & Multimodal Attachment State
  const [diagnosisContext, setDiagnosisContext] = useState(() => {
    if (latestDiagnosis) {
      return {
        crop: latestDiagnosis.crop,
        disease_name: latestDiagnosis.disease_name,
        visual_severity_grade: latestDiagnosis.visual_severity_grade,
        severity: latestDiagnosis.severity,
        organic_cures: latestDiagnosis.organic_cures
      };
    }
    return null;
  });
  const [chatAttachedImage, setChatAttachedImage] = useState(null); // { file, previewUrl, base64 }
  const [chatScanTarget, setChatScanTarget] = useState('leaf'); // 'leaf' | 'soil'
  const chatFileInputRef = useRef(null);

  const handlePickChatImage = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const previewUrl = URL.createObjectURL(file);
    const reader = new FileReader();
    reader.onload = () => {
      setChatAttachedImage({
        file,
        previewUrl,
        base64: reader.result
      });
    };
    reader.readAsDataURL(file);
    e.target.value = '';
  };

  // Audio Voice Recording & Speech-to-Text State
  const [isVoiceChatActive, setIsVoiceChatActive] = useState(false);
  const [voiceTranscript, setVoiceTranscript] = useState('');
  const [isRecordingAudio, setIsRecordingAudio] = useState(false);
  const [recordingDuration, setRecordingDuration] = useState(0);
  const [speakingMsgId, setSpeakingMsgId] = useState(null);
  const [playingAudioId, setPlayingAudioId] = useState(null);
  const [autoSpeak, setAutoSpeak] = useState(true); // Default true so Voice Chat answers are read aloud!

  const messagesEndRef = useRef(null);
  const recognitionRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const audioStreamRef = useRef(null);
  const audioChunksRef = useRef([]);
  const recordingTimerRef = useRef(null);
  const activeAudioElementRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isSending, isVoiceChatActive]);

  // Cleanup speech and audio on unmount
  useEffect(() => {
    return () => {
      stopAllSpeech();
      if (recognitionRef.current) {
        try {
          recognitionRef.current.stop();
        } catch (_) {}
      }
      if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
        try {
          mediaRecorderRef.current.stop();
        } catch (_) {}
      }
      if (audioStreamRef.current) {
        try {
          audioStreamRef.current.getTracks().forEach((t) => t.stop());
        } catch (_) {}
        audioStreamRef.current = null;
      }
      if (recordingTimerRef.current) {
        clearInterval(recordingTimerRef.current);
      }
    };
  }, []);

  // Safe Open & Close Handlers for AI Video Call
  const handleOpenVideoCall = () => {
    stopAllSpeech();
    setSpeakingMsgId(null);
    if (recognitionRef.current) {
      try {
        if (typeof recognitionRef.current.abort === 'function') {
          recognitionRef.current.abort();
        } else {
          recognitionRef.current.stop?.();
        }
      } catch (_) {}
      recognitionRef.current = null;
    }
    setIsVoiceChatActive(false);

    if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
      mediaRecorderRef.current.ondataavailable = null;
      mediaRecorderRef.current.onstop = null;
      try {
        mediaRecorderRef.current.stop();
      } catch (_) {}
      clearInterval(recordingTimerRef.current);
      setIsRecordingAudio(false);
      setRecordingDuration(0);
    }

    if (activeAudioElementRef.current) {
      try {
        activeAudioElementRef.current.pause();
      } catch (_) {}
      setPlayingAudioId(null);
    }

    navigate('/video-call');
  };

  // 1. Dedicated Live Voice Chat Mode in Selected Language (Speech-to-Text + AI Auto Speech Readout)
  const handleToggleVoiceChat = async () => {
    if (isVoiceChatActive) {
      if (recognitionRef.current) {
        try { await recognitionRef.current.stop(); } catch (_) {}
        recognitionRef.current = null;
      }
      setIsVoiceChatActive(false);
      return;
    }

    let started = false;
    const recognition = createUnifiedSpeechRecognizer(selectedLang, {
      continuous: true,
      onPartial: (transcript) => {
        setVoiceTranscript(transcript);
        setInputText(transcript);
      },
      onFinal: (transcript) => {
        setVoiceTranscript(transcript);
        setInputText(transcript);
      },
      onError: (errCode) => {
        setIsVoiceChatActive(false);
        if (errCode === 'unavailable') {
          alert(t.mic_unavailable_hint || 'Speech-to-text is unavailable on this device. You can type in the chat box or record a voice note.');
        } else if (errCode === 'permission_denied') {
          alert(t.mic_permission_denied || 'Microphone permission was denied. Enable microphone access in Android Settings to use voice input.');
        }
      },
      onEnd: () => {
        setIsVoiceChatActive(false);
      }
    });

    recognitionRef.current = recognition;
    setVoiceTranscript('');
    setIsVoiceChatActive(true);
    started = await recognition.start();
    if (!started) {
      setIsVoiceChatActive(false);
      recognitionRef.current = null;
    }
  };

  const handleSendVoiceQuery = () => {
    if (recognitionRef.current) {
      recognitionRef.current.stop();
    }
    setIsVoiceChatActive(false);
    const query = (inputText || voiceTranscript).trim();
    if (query) {
      handleSendMessage(query, true); // true = auto speak response
    }
  };

  // 2. Audio Voice Note Recording via MediaRecorder
  const handleStartVoiceRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      audioStreamRef.current = stream;
      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;
      audioChunksRef.current = [];

      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) {
          audioChunksRef.current.push(e.data);
        }
      };

      mediaRecorder.onstop = () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
        const audioUrl = URL.createObjectURL(audioBlob);

        const reader = new FileReader();
        reader.readAsDataURL(audioBlob);
        reader.onloadend = () => {
          const base64Audio = reader.result;
          handleSendVoiceMessage(audioUrl, base64Audio, recordingDuration);
        };

        try {
          stream.getTracks().forEach((track) => track.stop());
        } catch (_) {}
        audioStreamRef.current = null;
        clearInterval(recordingTimerRef.current);
        setIsRecordingAudio(false);
        setRecordingDuration(0);
      };

      mediaRecorder.start();
      setIsRecordingAudio(true);
      setRecordingDuration(0);

      recordingTimerRef.current = setInterval(() => {
        setRecordingDuration((prev) => prev + 1);
      }, 1000);
    } catch (err) {
      console.warn('Microphone access denied for voice note:', err);
      alert('Microphone access was denied. Please allow microphone permissions.');
    }
  };

  const handleStopVoiceRecording = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
      mediaRecorderRef.current.stop();
    }
  };

  const handleCancelVoiceRecording = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
      mediaRecorderRef.current.ondataavailable = null;
      mediaRecorderRef.current.onstop = null;
      try {
        mediaRecorderRef.current.stop();
      } catch (_) {}
    }
    if (audioStreamRef.current) {
      try {
        audioStreamRef.current.getTracks().forEach((t) => t.stop());
      } catch (_) {}
      audioStreamRef.current = null;
    }
    clearInterval(recordingTimerRef.current);
    setIsRecordingAudio(false);
    setRecordingDuration(0);
  };

  const handleSendVoiceMessage = async (audioUrl, base64Audio, duration) => {
    const formattedDuration = formatSeconds(duration);
    const userVoiceMsg = {
      id: 'usr_voice_' + Date.now(),
      sender: 'user',
      text: `🎤 Voice Note (${formattedDuration})`,
      audioUrl: audioUrl,
      duration: formattedDuration,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setMessages((prev) => [...prev, userVoiceMsg]);
    setIsSending(true);

    try {
      const historyContext = messages.slice(-5).map((m) => ({ sender: m.sender, text: m.text }));
      const voiceQueryText = voiceTranscript.trim() || 'Hello, please help with my farming question';
      const response = await sendChatMessage(
        voiceQueryText,
        selectedCrop,
        selectedLang,
        historyContext,
        base64Audio
      );

      let activeLang = selectedLang;
      if (response.switch_language && response.switch_language !== selectedLang) {
        activeLang = response.switch_language;
        chooseLanguage(response.switch_language);
      }

      const botMsg = {
        id: 'bot_' + Date.now(),
        sender: 'bot',
        text: response.reply,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        suggestions: response.suggestions || []
      };

      setMessages((prev) => [...prev, botMsg]);
      if (autoSpeak) {
        speakText(botMsg.id, botMsg.text, activeLang);
      }
    } catch (err) {
      console.warn('Voice message response error:', err);
    } finally {
      setIsSending(false);
    }
  };

  // 3. Send Text / Question Message / Image Analysis
  const handleSendMessage = async (textToSend, shouldAutoSpeak = false) => {
    const query = (textToSend || inputText).trim();
    if ((!query && !chatAttachedImage) || isSending) return;

    const attachedImg = chatAttachedImage;
    const currentTarget = chatScanTarget;

    if (attachedImg && isGuest && isGuestLimitReached) {
      openGuestLimitModal();
      return;
    }

    const userMsg = {
      id: 'usr_' + Date.now(),
      sender: 'user',
      text: query || (currentTarget === 'soil' ? '🌱 Attached soil photograph for assessment' : '🌿 Attached plant leaf photograph for diagnosis'),
      imageUrl: attachedImg ? attachedImg.previewUrl : null,
      scanTarget: attachedImg ? currentTarget : null,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setMessages((prev) => [...prev, userMsg]);
    setInputText('');
    setVoiceTranscript('');
    setChatAttachedImage(null);
    setIsSending(true);

    try {
      const historyContext = messages.slice(-5).map((m) => ({ sender: m.sender, text: m.text }));
      const response = await sendChatMessage(
        query || (currentTarget === 'soil' ? 'Analyze this farm soil surface.' : 'Diagnose this plant leaf condition.'),
        selectedCrop,
        selectedLang,
        historyContext,
        null, // audioBase64
        attachedImg ? attachedImg.base64 : null,
        currentTarget,
        diagnosisContext
      );

      if (attachedImg) {
        refreshGuestQuota();
      }

      // Auto switch language if requested by user or detected by AI
      let activeLang = selectedLang;
      if (response.switch_language && response.switch_language !== selectedLang) {
        activeLang = response.switch_language;
        chooseLanguage(response.switch_language);
      }

      if (response.diagnosis_result) {
        setDiagnosisContext({
          crop: response.crop,
          disease_name: response.diagnosis_result.diagnosis?.label,
          visual_severity_grade: response.diagnosis_result.visual_severity_grade,
          severity: response.diagnosis_result.diagnosis?.severity,
          organic_cures: response.diagnosis_result.care?.steps
        });
      }

      const botMsg = {
        id: 'bot_' + Date.now(),
        sender: 'bot',
        text: response.reply,
        diagnosis_result: response.diagnosis_result,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        suggestions: response.suggestions || []
      };

      setMessages((prev) => [...prev, botMsg]);

      // Speak aloud if voice chat was used or autoSpeak is on
      if (shouldAutoSpeak || autoSpeak) {
        speakText(botMsg.id, botMsg.text, activeLang);
      }
    } catch (err) {
      if (err.code === 'GUEST_SCAN_LIMIT_REACHED') {
        refreshGuestQuota();
        openGuestLimitModal();
        return;
      }
      console.warn('Chat request failed, generating fallback:', err);
      const fallbackText = getLocalizedChatFallback(selectedCrop, selectedLang, query);
      const fallbackMsg = {
        id: 'bot_fb_' + Date.now(),
        sender: 'bot',
        text: fallbackText,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        suggestions: ['Find nearby RSK outlets', 'Check chemical alternative']
      };
      setMessages((prev) => [...prev, fallbackMsg]);
      if (shouldAutoSpeak || autoSpeak) {
        speakText(fallbackMsg.id, fallbackMsg.text);
      }
    } finally {
      setIsSending(false);
    }
  };

  // 4. Text-to-Speech Voice Playback for AI Answers (in selected language)
  const speakText = (msgId, text, langOverride = null) => {
    if (speakingMsgId === msgId) {
      stopAllSpeech();
      setSpeakingMsgId(null);
      return;
    }

    // Clean markdown symbols for natural speech readout
    const cleanSpeech = text
      .replace(/\*\*/g, '')
      .replace(/•/g, '')
      .replace(/[🔍🌿🧪⚠️🍂🌱💧🏛️🥀🍃🌸🎯]/g, '');

    const targetLang = langOverride || selectedLang;

    speakTextUniversal(cleanSpeech, targetLang, {
      onStart: () => setSpeakingMsgId(msgId),
      onEnd: () => setSpeakingMsgId(null),
      onError: () => setSpeakingMsgId(null)
    });
  };

  // Play/pause user recorded audio note
  const handleTogglePlayAudio = (msgId, audioUrl) => {
    if (playingAudioId === msgId && activeAudioElementRef.current) {
      activeAudioElementRef.current.pause();
      setPlayingAudioId(null);
      return;
    }

    if (activeAudioElementRef.current) {
      activeAudioElementRef.current.pause();
    }

    const audio = new Audio(audioUrl);
    activeAudioElementRef.current = audio;
    audio.play();
    setPlayingAudioId(msgId);

    audio.onended = () => {
      setPlayingAudioId(null);
    };
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const formatSeconds = (sec) => {
    const mins = Math.floor(sec / 60);
    const secs = sec % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="chat-screen">
      {/* Top Advisory Bar */}
      <div className="chat-header-card card">
        <div className="doctor-status-group">
          <div className="doctor-avatar">🌿</div>
          <div className="doctor-details">
            <div className="doctor-name-row">
              <h3 className="doctor-name">{t.chat_title || 'AgriScan Virtual Crop Doctor'}</h3>
              <span className="online-pill">
                <span className="online-dot" /> Online
              </span>
            </div>
            <span className="doctor-sub">
              Crop: <strong>{selectedCrop}</strong> • Trained AI in {selectedLang.toUpperCase()}
            </span>
          </div>
        </div>

        <div className="header-button-group">
          {/* Audio Auto-Read Toggle */}
          <button
            className={`auto-speak-btn ${autoSpeak ? 'active' : ''}`}
            onClick={() => {
              if (autoSpeak) stopAllSpeech();
              setAutoSpeak(!autoSpeak);
            }}
            title={autoSpeak ? 'Voice Readout Enabled' : 'Voice Readout Muted'}
          >
            {autoSpeak ? <Volume2 size={16} /> : <VolumeX size={16} />}
            <span className="auto-speak-label">{autoSpeak ? 'Voice ON' : 'Muted'}</span>
          </button>

          {/* Gemini Live Video Call Button */}
          <button
            className="btn-primary live-video-call-btn"
            onClick={handleOpenVideoCall}
            title="Start Gemini-style Live Video Call"
          >
            <Video size={16} />
            <span>AI Video Call</span>
          </button>
        </div>
      </div>

      {/* Messages Feed */}
      <div className="chat-messages-container">
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`message-row ${msg.sender === 'user' ? 'user-row' : 'bot-row'}`}
          >
            {msg.sender === 'bot' && (
              <div className="bot-avatar-circle">
                <Bot size={16} />
              </div>
            )}

            <div
              className={`message-bubble ${
                msg.sender === 'user' ? 'user-bubble' : 'bot-bubble card'
              }`}
            >
              {/* Voice Message Audio Player Widget */}
              {msg.audioUrl ? (
                <div className="voice-message-player">
                  <button
                    className="voice-play-btn"
                    onClick={() => handleTogglePlayAudio(msg.id, msg.audioUrl)}
                  >
                    {playingAudioId === msg.id ? <Pause size={16} /> : <Play size={16} />}
                  </button>
                  <div className="voice-waveform-preview">
                    <span className="wave-bar bar-1" />
                    <span className="wave-bar bar-2" />
                    <span className="wave-bar bar-3" />
                    <span className="wave-bar bar-4" />
                    <span className="wave-bar bar-5" />
                    <span className="wave-bar bar-6" />
                  </div>
                  <span className="voice-duration">{msg.duration || '0:03'}</span>
                </div>
              ) : (
                <>
                  {msg.imageUrl && (
                    <div style={{ marginBottom: '8px' }}>
                      <img
                        src={msg.imageUrl}
                        alt="Attached subject"
                        style={{ maxWidth: '240px', maxHeight: '180px', borderRadius: '8px', display: 'block', objectFit: 'cover' }}
                      />
                      {msg.scanTarget && (
                        <span style={{ fontSize: '0.72rem', color: 'var(--ink-muted)', marginTop: '2px', display: 'inline-block' }}>
                          Target: {msg.scanTarget === 'soil' ? '🌱 Farm Soil' : '🌿 Crop Foliage'}
                        </span>
                      )}
                    </div>
                  )}
                  <p className="bubble-text">{msg.text}</p>
                  {msg.diagnosis_result && (
                    <div style={{ marginTop: '8px', padding: '6px 10px', background: 'var(--bg-subtle)', borderRadius: '6px', fontSize: '0.76rem', borderLeft: '3px solid var(--color-primary)' }}>
                      <strong>Pathology Finding:</strong> {msg.diagnosis_result.diagnosis?.label}
                      {msg.diagnosis_result.visual_severity_grade ? ` • ${msg.diagnosis_result.visual_severity_grade}` : ''}
                    </div>
                  )}
                </>
              )}

              <div className="bubble-meta-row">
                <span className="bubble-timestamp">{msg.timestamp}</span>

                {/* Speaker Button for AI Doctor Messages */}
                {msg.sender === 'bot' && (
                  <button
                    className={`speak-msg-btn ${speakingMsgId === msg.id ? 'active' : ''}`}
                    onClick={() => speakText(msg.id, msg.text)}
                    title="Listen to this response aloud"
                  >
                    <Volume2 size={15} />
                    <span className="speak-btn-text">
                      {speakingMsgId === msg.id ? 'Speaking...' : 'Listen'}
                    </span>
                  </button>
                )}

                {msg.sender === 'user' && <CheckCheck size={14} className="check-icon" />}
              </div>

              {/* Suggestions chips */}
              {msg.suggestions?.length > 0 && (
                <div className="bubble-suggestions">
                  <span className="suggestions-label">
                    <Lightbulb size={12} /> Suggested Questions:
                  </span>
                  <div className="suggestions-chips-row">
                    {msg.suggestions.map((sug, idx) => (
                      <button
                        key={idx}
                        className="suggestion-chip"
                        onClick={() => handleSendMessage(sug)}
                      >
                        {sug}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {msg.sender === 'user' && (
              <div className="user-avatar-circle">
                <User size={16} />
              </div>
            )}
          </div>
        ))}

        {isSending && (
          <div className="message-row bot-row">
            <div className="bot-avatar-circle">
              <Bot size={16} />
            </div>
            <div className="message-bubble bot-bubble card typing-bubble">
              <div className="typing-dot" />
              <div className="typing-dot" />
              <div className="typing-dot" />
              <span className="typing-text">AgriScan AI analyzing crop diagnostics...</span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* DEDICATED PROMINENT CHAT BOX CONTAINER */}
      <div className="chat-box-wrapper">
        {/* Quick Suggestion Pills Bar */}
        <div className="quick-pills-bar">
          {welcomeInfo.quickPills.map((pill, idx) => (
            <button
              key={idx}
              className="quick-pill-btn"
              onClick={() => handleSendMessage(pill.query)}
            >
              {pill.label}
            </button>
          ))}
        </div>

        {/* Live Voice Chat Mode Active Banner */}
        {isVoiceChatActive && (
          <div className="voice-chat-active-card card">
            <div className="voice-chat-live-header">
              <div className="voice-pulse-ring">
                <Mic size={18} className="voice-pulse-icon" />
              </div>
              <div className="voice-chat-status-text">
                <strong>🎙️ Voice Chat Active</strong>
                <span>Listening in {selectedLang.toUpperCase()}... Speak your farming question</span>
              </div>
            </div>
            {voiceTranscript && (
              <div className="voice-live-transcript">
                "{voiceTranscript}"
              </div>
            )}
            <div className="voice-chat-actions">
              <button className="btn-secondary voice-cancel-btn" onClick={() => setIsVoiceChatActive(false)}>
                Cancel
              </button>
              <button
                className="btn-primary voice-send-now-btn"
                onClick={handleSendVoiceQuery}
                disabled={!(inputText.trim() || voiceTranscript.trim())}
              >
                <Send size={15} />
                <span>Send Spoken Query</span>
              </button>
            </div>
          </div>
        )}

        {/* Audio Recording Drawer (when recording voice clip) */}
        {isRecordingAudio ? (
          <div className="audio-recording-drawer card">
            <div className="recording-status-box">
              <span className="recording-red-dot" />
              <span className="recording-timer">Recording: {formatSeconds(recordingDuration)}</span>
              <div className="recording-waveform">
                <span className="rec-bar" />
                <span className="rec-bar" />
                <span className="rec-bar" />
                <span className="rec-bar" />
                <span className="rec-bar" />
              </div>
            </div>

            <div className="recording-controls">
              <button className="rec-cancel-btn" onClick={handleCancelVoiceRecording}>
                Cancel
              </button>
              <button className="btn-primary rec-send-btn" onClick={handleStopVoiceRecording}>
                <Send size={16} />
                <span>Send Voice Note</span>
              </button>
            </div>
          </div>
        ) : (
          <>
            {/* Attached Photo Preview Drawer */}
            {chatAttachedImage && (
              <div className="chat-image-preview-drawer card" style={{ padding: '8px 12px', marginBottom: '8px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '10px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <img
                    src={chatAttachedImage.previewUrl}
                    alt="Preview"
                    style={{ width: '44px', height: '44px', borderRadius: '6px', objectFit: 'cover' }}
                  />
                  <div>
                    <span style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--ink-primary)', display: 'block' }}>
                      Photo ready for diagnosis
                    </span>
                    <div style={{ display: 'flex', gap: '6px', marginTop: '4px' }}>
                      <button
                        type="button"
                        className={`mode-btn ${chatScanTarget === 'leaf' ? 'active' : ''}`}
                        style={{ padding: '2px 8px', fontSize: '0.72rem', borderRadius: '12px' }}
                        onClick={() => setChatScanTarget('leaf')}
                      >
                        🌿 Foliage
                      </button>
                      <button
                        type="button"
                        className={`mode-btn ${chatScanTarget === 'soil' ? 'active' : ''}`}
                        style={{ padding: '2px 8px', fontSize: '0.72rem', borderRadius: '12px' }}
                        onClick={() => setChatScanTarget('soil')}
                      >
                        🌱 Soil
                      </button>
                    </div>
                  </div>
                </div>
                <button
                  type="button"
                  className="tool-icon-btn"
                  style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: '1.2rem', color: 'var(--ink-muted)' }}
                  onClick={() => setChatAttachedImage(null)}
                  title="Remove attached photo"
                >
                  ✕
                </button>
              </div>
            )}

            {/* Prominent Chat Box (Typing + Voice Chat + Send) */}
            <div className="chat-box-main card">
              {/* Hidden file input for chat photo attachment */}
              <input
                ref={chatFileInputRef}
                type="file"
                accept="image/*"
                style={{ display: 'none' }}
                onChange={handlePickChatImage}
              />

              {/* Dedicated Voice Chat Button */}
              <button
                className={`voice-chat-toggle-btn ${isVoiceChatActive ? 'active-voice' : ''}`}
                onClick={handleToggleVoiceChat}
                title="Start Voice Chat (Speak to AI & Listen)"
              >
                {isVoiceChatActive ? <MicOff size={18} /> : <Mic size={18} />}
                <span className="voice-btn-text">{welcomeInfo.voiceChatLabel}</span>
              </button>

              {/* Attach Plant or Soil Photo Button */}
              <button
                type="button"
                className="tool-icon-btn attach-photo-btn"
                onClick={() => chatFileInputRef.current?.click()}
                title="Attach Plant Leaf or Soil Photo"
              >
                <Paperclip size={16} />
              </button>

              {/* Voice Note Audio Recording Button */}
              <button
                className="tool-icon-btn voice-note-btn"
                onClick={handleStartVoiceRecording}
                title="Record Voice Note Clip"
              >
                <Radio size={16} />
              </button>

              {/* Clear Typing Input Area */}
              <textarea
                rows={1}
                className="chat-box-input"
                placeholder={
                  isVoiceChatActive
                    ? 'Listening to your speech...'
                    : welcomeInfo.placeholder
                }
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                onKeyDown={handleKeyDown}
              />

              {/* Send Button */}
              <button
                className="btn-primary chat-box-send-btn"
                onClick={() => handleSendMessage()}
                disabled={!(inputText.trim() || chatAttachedImage) || isSending}
                aria-label="Send Query"
                title="Send Query"
              >
                <Send size={18} />
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
