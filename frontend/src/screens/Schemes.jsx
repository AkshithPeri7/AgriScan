import React, { useState, useEffect } from 'react';
import { 
  Landmark, 
  Search, 
  Sparkles, 
  CheckCircle2, 
  ExternalLink, 
  PhoneCall, 
  FileText, 
  HelpCircle, 
  ChevronDown, 
  ChevronUp, 
  Volume2, 
  VolumeX, 
  Calculator,
  ShieldCheck,
  Check,
  Building2,
  Layers
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { fetchGovernmentSchemes, fetchSchemeCategories } from '../api/client';
import { speakTextUniversal, stopAllSpeech } from '../utils/speech';
import './Schemes.css';

const SUBSIDY_STRINGS_I18N = {
  subsidy90: {
    en: '90% Subsidy', kn: '90% ಸಬ್ಸಿಡಿ', te: '90% రాయితీ', hi: '90% सब्सिडी', ta: '90% மானியம்', ml: '90% സബ്‌സിഡി',
    mr: '९०% अनुदान', gu: '90% સબસિડી', pa: '90% ਸਬਸਿਡੀ', bn: '৯০% ভর্তুকি', or: '90% ସବସିଡି', as: '৯০% ৰাজসাহায্য', ur: '90% سبسڈی'
  },
  subsidy75_90: {
    en: '75% to 90% Subsidy', kn: '75% ರಿಂದ 90% ಸಬ್ಸಿಡಿ', te: '75% నుండి 90% రాయితీ', hi: '75% से 90% सब्सिडी', ta: '75% - 90% மானியம்', ml: '75% - 90% സബ്‌സിഡി',
    mr: '७५% ते ९०% अनुदान', gu: '75% થી 90% સબસિડી', pa: '75% ਤੋਂ 90% ਸਬਸਿਡੀ', bn: '৭৫% থেকে ৯০% ভর্তুকি', or: '75% ରୁ 90% ସବସିଡି', as: '৭৫% - ৯০% ৰাজসাহায্য', ur: '75% سے 90% سبسڈی'
  },
  subsidy75: {
    en: '75% Subsidy', kn: '75% ಸಬ್ಸಿಡಿ', te: '75% రాయితీ', hi: '75% सब्सिडी', ta: '75% மானியம்', ml: '75% സബ്‌സിഡി',
    mr: '७५% अनुदान', gu: '75% સબસિડી', pa: '75% ਸਬਸਿਡੀ', bn: '৭৫% ভর্তুকি', or: '75% ସବସିଡି', as: '৭৫% ৰাজসাহায্য', ur: '75% سبسڈی'
  },
  subsidy55: {
    en: '55% Subsidy', kn: '55% ಸಬ್ಸಿಡಿ', te: '55% రాయితీ', hi: '55% सब्सिडी', ta: '55% மானியம்', ml: '55% സബ്‌സിഡി',
    mr: '५५% अनुदान', gu: '55% સબસિડી', pa: '55% ਸਬਸਿਡੀ', bn: '৫৫% ভর্তুকি', or: '55% ସବସିଡି', as: '৫৫% ৰাজসাহায্য', ur: '55% سبسڈی'
  },
  subsidy50_60: {
    en: '50% to 60% Subsidy', kn: '50% ರಿಂದ 60% ಸಬ್ಸಿಡಿ', te: '50% నుండి 60% రాయితీ', hi: '50% से 60% सब्सिडी', ta: '50% - 60% மானியம்', ml: '50% - 60% സബ്‌സിഡി',
    mr: '५०% ते ६०% अनुदान', gu: '50% થી 60% સબસિડી', pa: '50% ਤੋਂ 60% ਸਬਸਿਡੀ', bn: '৫০% থেকে ৬০% ভর্তুকি', or: '50% ରୁ 60% ସବସିଡି', as: '৫০% - ৬০% ৰাজসাহায্য', ur: '50% سے 60% سبسڈی'
  },
  subsidy50: {
    en: '50% Subsidy', kn: '50% ಸಬ್ಸಿಡಿ', te: '50% రాయితీ', hi: '50% सब्सिडी', ta: '50% மானியம்', ml: '50% സബ്‌സിഡി',
    mr: '५०% अनुदान', gu: '50% સબસિડી', pa: '50% ਸਬਸਿਡੀ', bn: '৫০% ভর্তুকি', or: '50% ସବସିଡି', as: '৫০% ৰাজসাহায্য', ur: '50% سبسڈی'
  },
  subsidy40: {
    en: '40% Subsidy', kn: '40% ಸಬ್ಸಿಡಿ', te: '40% రాయితీ', hi: '40% सब्सिडी', ta: '40% மானியம்', ml: '40% സബ്‌സിഡി',
    mr: '४०% अनुदान', gu: '40% સબસિડી', pa: '40% ਸਬਸਿਡੀ', bn: '৪০% ভর্তুকি', or: '40% ସବସିଡି', as: '৪০% ৰাজসাহায্য', ur: '40% سبسڈی'
  },
  subsidy40_50: {
    en: '40% to 50% Subsidy', kn: '40% ರಿಂದ 50% ಸಬ್ಸಿಡಿ', te: '40% నుండి 50% రాయితీ', hi: '40% से 50% सब्सिडी', ta: '40% - 50% மானியம்', ml: '40% - 50% സബ്‌സിഡി',
    mr: '४०% ते ५०% अनुदान', gu: '40% થી 50% સબસિડી', pa: '40% ਤੋਂ 50% ਸਬਸਿਡੀ', bn: '৪০% থেকে ৫০% ভর্তুকি', or: '40% ରୁ 50% ସବସିଡି', as: '৪০% - ৫০% ৰাজসাহায্য', ur: '40% سے 50% سبسڈی'
  },
  support1l: {
    en: 'Up to ₹1,00,000 Support', kn: '₹1,00,000 ವರೆಗೆ ನೆರವು', te: '₹1,00,000 వరకు సహాయం', hi: '₹1,00,000 तक सहायता', ta: '₹1,00,000 வரை உதவி', ml: '₹1,00,000 വരെ സഹായം',
    mr: '₹1,00,000 पर्यंत मदत', gu: '₹1,00,000 સુધી સહાય', pa: '₹1,00,000 ਤੱਕ ਸਹਾਇਤਾ', bn: '₹১,০০,০০০ পর্যন্ত সহায়তা', or: '₹1,00,000 ପର୍ଯ୍ୟନ୍ତ ସହାୟତା', as: '₹১,০০,০০০ লৈ সহায়', ur: '₹1,00,000 تک امداد'
  },
  support75k: {
    en: 'Up to ₹75,000 Support', kn: '₹75,000 ವರೆಗೆ ನೆರವು', te: '₹75,000 వరకు సహాయం', hi: '₹75,000 तक सहायता', ta: '₹75,000 வரை உதவி', ml: '₹75,000 വരെ സഹായം',
    mr: '₹75,000 पर्यंत मदत', gu: '₹75,000 સુધી સહાય', pa: '₹75,000 ਤੱਕ ਸਹਾਇਤਾ', bn: '₹৭৫,০০০ পর্যন্ত সহায়তা', or: '₹75,000 ପର୍ଯ୍ୟନ୍ତ ସହାୟତା', as: '₹৭৫,০০০ লৈ সহায়', ur: '₹75,000 تک امداد'
  },
  note_special_small: {
    en: 'You qualify for Priority Tier 1 Maximum Government Assistance as a Small/Marginal SC/ST or Woman Cultivator.',
    kn: 'ಸಣ್ಣ/ಅತಿಸಣ್ಣ SC/ST ಅಥವಾ ಮಹಿಳಾ ರೈತರಾಗಿ ನೀವು ಆದ್ಯತಾ ಹಂತ 1 ರ ಗರಿಷ್ಠ ಸರ್ಕಾರಿ ಸಬ್ಸಿಡಿಗೆ ಅರ್ಹರಾಗಿದ್ದೀರಿ.',
    te: 'చిన్న/సన్నకారు SC/ST లేదా మహిళా రైతుగా మీరు ప్రాధాన్యత స్థాయి 1 గరిష్ట ప్రభుత్వ రాయితీకి అర్హులు.',
    hi: 'छोटे/सीमांत SC/ST या महिला किसान के रूप में आप प्राथमिकता श्रेणी-1 की अधिकतम सरकारी सहायता के पात्र हैं।',
    ta: 'சிறு/குறு SC/ST அல்லது பெண் விவசாயியாக அதிகபட்ச அரசு மானியத்திற்கு தகுதியானவர்.',
    ml: 'ചെറുകിട SC/ST അല്ലെങ്കിൽ വനിതാ കർഷക എന്ന നിലയിൽ പരമാവധി സർക്കാർ സഹായത്തിന് നിങ്ങൾ അർഹനാണ്.',
    mr: 'लहान/अल्पभूधारक SC/ST किंवा महिला शेतकरी म्हणून तुम्ही सर्वोच्च शासकीय मदतीस पात्र आहात.',
    gu: 'નાના/સીમાંત SC/ST અથવા મહિલા ખેડૂત તરીકે તમે મહત્તમ સરકારી સહાય માટે પાત્ર છો.',
    pa: 'ਛੋਟੇ/ਸੀਮਾਂਤ SC/ST ਜਾਂ ਮਹਿਲਾ ਕਿਸਾਨ ਵਜੋਂ ਤੁਸੀਂ ਸਭ ਤੋਂ ਵੱਧ ਸਰਕਾਰੀ ਸਹਾਇਤਾ ਦੇ ਯੋਗ ਹੋ।',
    bn: 'ক্ষুদ্র/প্রান্তিক SC/ST বা মহিলা কৃষক হিসেবে আপনি সর্বোচ্চ সরকারি সহায়তার যোগ্য।',
    or: 'କ୍ଷୁଦ୍ର SC/ST କିମ୍ବା ମହିଳା ଚାଷୀ ଭାବେ ଆପଣ ସର୍ବୋଚ୍ଚ ସରକାରୀ ସହାୟତା ପାଇଁ ଯୋଗ୍ୟ।',
    as: 'ক্ষুদ্ৰ/প্ৰান্তীয় SC/ST বা মহিলা কৃষক হিচাপে আপুনি সৰ্বোচ্চ চৰকাৰী সাহায্যৰ যোগ্য।',
    ur: 'چھوٹے/معمولی SC/ST یا خاتون کاشتکار کے طور پر آپ زیادہ سے زیادہ سرکاری امداد کے اہل ہیں۔'
  },
  note_small: {
    en: 'You qualify for Small/Marginal Farmer subsidies on micro-irrigation and knapsack equipment.',
    kn: 'ಸಣ್ಣ/ಅತಿಸಣ್ಣ ರೈತರಿಗಾಗಿ ಹನಿ ನೀರಾವರಿ ಮತ್ತು ಸ್ಪ್ರೇಯರ್ ಉಪಕರಣಗಳ ಸಬ್ಸಿಡಿಗೆ ನೀವು ಅರ್ಹರಾಗಿದ್ದೀರಿ.',
    te: 'సూక్ష్మ సేద్యం మరియు స్ప్రేయర్ పరికరాలపై చిన్న/సన్నకారు రైతు రాయితీలకు మీరు అర్హులు.',
    hi: 'आप सूक्ष्म सिंचाई और स्प्रेयर उपकरणों पर छोटे/सीमांत किसान सब्सिडी के पात्र हैं।',
    ta: 'நுண்ணீர் பாசனம் மற்றும் தெளிப்பான் கருவிகளுக்கு சிறு விவசாயி மானியத்திற்கு தகுதியானவர்.',
    ml: 'സൂക്ഷ്മ ജലസേചനത്തിനും സ്പ്രെയർ ഉപകരണങ്ങൾക്കും ചെറുകിട കർഷക സബ്‌സിഡിക്ക് നിങ്ങൾ അർഹനാണ്.',
    mr: 'ठिबक सिंचन व फवारणी यंत्रांवरील लहान शेतकरी अनुदानास तुम्ही पात्र आहात.',
    gu: 'સૂક્ષ્મ સિંચાઈ અને સ્પ્રેયર સાધનો પર નાના ખેડૂત સબસિડી માટે તમે પાત્ર છો.',
    pa: 'ਤੁਸੀਂ ਤੁਪਕਾ ਸਿੰਚਾਈ ਅਤੇ ਸਪ੍ਰੇਅਰ ' + 'ਤੇ ਛੋਟੇ ਕਿਸਾਨ ਸਬਸਿਡੀ ਦੇ ਯੋਗ ਹੋ।',
    bn: 'মাইক্রো-ইরিগেশন ও স্প্রেয়ারের ওপর ক্ষুদ্র কৃষক ভর্তুকির জন্য আপনি যোগ্য।',
    or: 'ସୂକ୍ଷ୍ମ ଜଳସେଚନ ଓ ସ୍ପ୍ରେୟର ଉପକରଣରେ କ୍ଷୁଦ୍ର ଚାଷୀ ସବସିଡି ପାଇଁ ଆପଣ ଯୋଗ୍ୟ।',
    as: 'টোপাল জলসিঞ্চন আৰু স্প্ৰেয়াৰত ক্ষুদ্ৰ কৃষক ৰাজসাহায্যৰ বাবে আপুনি যোগ্য।',
    ur: 'آپ مائیکرو اریگیشن اور اسپریئر آلات پر چھوٹے کسانوں کی سبسڈی کے اہل ہیں۔'
  },
  note_special: {
    en: 'You receive preferential SC/ST and Women Farmer equipment quotas across Central & State departments.',
    kn: 'ಕೇಂದ್ರ ಮತ್ತು ರಾಜ್ಯ ಇಲಾಖೆಗಳಲ್ಲಿ SC/ST ಮತ್ತು ಮಹಿಳಾ ರೈತರ ಆದ್ಯತಾ ಉಪಕರಣ ಕೋಟಾವನ್ನು ನೀವು ಪಡೆಯುತ್ತೀರಿ.',
    te: 'కేంద్ర & రాష్ట్ర శాఖలలో SC/ST మరియు మహిళా రైతుల ప్రాధాన్యత పరికరాల కోటాను మీరు పొందుతారు.',
    hi: 'केंद्र व राज्य विभागों में आपको SC/ST व महिला किसान प्राथमिकता उपकरण कोटा मिलता है।',
    ta: 'மத்திய மற்றும் மாநில துறைகளில் SC/ST மற்றும் பெண் விவசாயி முன்னுரிமை ஒதுக்கீடு கிடைக்கும்.',
    ml: 'കേന്ദ്ര-സംസ്ഥാന വകുപ്പുകളിൽ SC/ST, വനിതാ കർഷക മുൻഗണനാ ക്വാട്ട ലഭിക്കും.',
    mr: 'केंद्र व राज्य विभागांत तुम्हाला SC/ST व महिला शेतकरी प्राधान्य कोटा मिळतो.',
    gu: 'કેન્દ્ર અને રાજ્ય વિભાગોમાં તમને SC/ST અને મહિલા ખેડૂત અગ્રતા ક્વોટા મળે છે.',
    pa: 'ਤੁਹਾਨੂੰ ਕੇਂਦਰੀ ਤੇ ਰਾਜ ਵਿਭਾਗਾਂ ਵਿੱਚ SC/ST ਅਤੇ ਮਹਿਲਾ ਕਿਸਾਨ ਤਰਜੀਹੀ ਕੋਟਾ ਮਿਲਦਾ ਹੈ।',
    bn: 'কেন্দ্রীয় ও রাজ্য দপ্তরগুলোতে আপনি SC/ST ও মহিলা কৃষকের অগ্রাধিকার কোটা পাবেন।',
    or: 'କେନ୍ଦ୍ର ଓ ରାଜ୍ୟ ବିଭାଗରେ ଆପଣ SC/ST ଓ ମହିଳା ଚାଷୀ ଅଗ୍ରାଧିକାର କୋଟା ପାଇବେ।',
    as: 'কেন্দ্ৰীয় আৰু ৰাজ্যিক বিভাগত আপুনি SC/ST আৰু মহিলা কৃষকৰ অগ্ৰাধিকাৰ কোটা পাব।',
    ur: 'آپ کو مرکزی اور ریاستی محکموں میں SC/ST اور خواتین کسانوں کا ترجیحی کوٹہ ملتا ہے۔'
  },
  note_general: {
    en: 'You qualify for Standard General Farmer subsidies across all mechanization and irrigation programs.',
    kn: 'ಎಲ್ಲಾ ಕೃಷಿ ಯಾಂತ್ರೀಕರಣ ಮತ್ತು ನೀರಾವರಿ ಯೋಜನೆಗಳಡಿ ಸಾಮಾನ್ಯ ರೈತ ಸಬ್ಸಿಡಿಗೆ ನೀವು ಅರ್ಹರಾಗಿದ್ದೀರಿ.',
    te: 'అన్ని వ్యవసాయ యాంత్రీకరణ మరియు నీటిపారుదల కార్యక్రమాలలో సాధారణ రైతు రాయితీలకు మీరు అర్హులు.',
    hi: 'सभी यांत्रिकीकरण और सिंचाई कार्यक्रमों में आप मानक सामान्य किसान सब्सिडी के पात्र हैं।',
    ta: 'அனைத்து இயந்திரமயமாக்கல் மற்றும் பாசன திட்டங்களிலும் பொது விவசாயி மானியத்திற்கு தகுதியானவர்.',
    ml: 'എല്ലാ യന്ത്രവൽക്കരണ, ജലസേചന പദ്ധതികളിലും സാധാരണ കർഷക സബ്‌സിഡിക്ക് നിങ്ങൾ അർഹനാണ്.',
    mr: 'सर्व यांत्रिकीकरण व सिंचन योजनांमध्ये सर्वसाधारण शेतकरी अनुदानास तुम्ही पात्र आहात.',
    gu: 'તમામ યાંત્રિકીકરણ અને સિંચાઈ યોજનાઓમાં સામાન્ય ખેડૂત સબસિડી માટે તમે પાત્ર છો.',
    pa: 'ਸਾਰੀਆਂ ਮਸ਼ੀਨੀਕਰਨ ਅਤੇ ਸਿੰਚਾਈ ਸਕੀਮਾਂ ਵਿੱਚ ਤੁਸੀਂ ਆਮ ਕਿਸਾਨ ਸਬਸਿਡੀ ਦੇ ਯੋਗ ਹੋ।',
    bn: 'সব যান্ত্রিকীকরণ ও সেচ প্রকল্পে আপনি সাধারণ কৃষক ভর্তুকির যোগ্য।',
    or: 'ସମସ୍ତ ଯାନ୍ତ୍ରିକୀକରଣ ଓ ଜଳସେଚନ ଯୋଜନାରେ ସାଧାରଣ ଚାଷୀ ସବସିଡି ପାଇଁ ଆପଣ ଯୋଗ୍ୟ।',
    as: 'সকলো যান্ত্ৰিকীকৰণ আৰু জলসিঞ্চন আঁচনিত আপুনি সাধাৰণ কৃষক ৰাজসাহায্যৰ যোগ্য।',
    ur: 'آپ تمام مشینری اور آبپاشی پروگراموں میں معیاری عام کسان سبسڈی کے اہل ہیں۔'
  }
};

// Fallback scheme categories
const DEFAULT_CATEGORIES = [
  { id: 'all', label: 'All Schemes & Subsidies', icon: '🏛️' },
  { id: 'sprayer', label: 'Crop Protection & Sprayers', icon: '🧪' },
  { id: 'irrigation', label: 'Drip Irrigation & Water', icon: '💧' },
  { id: 'relief', label: 'Direct Benefit Transfer (DBT)', icon: '🌾' },
  { id: 'machinery', label: 'Farm Mechanization & Tractors', icon: '🚜' },
  { id: 'organic', label: 'Organic & Soil Health', icon: '🌱' },
  { id: 'credit', label: 'Low-Interest Agri Loans (KCC)', icon: '💳' }
];

export default function Schemes() {
  const { t, selectedLang } = useApp();
  
  const [categories, setCategories] = useState(DEFAULT_CATEGORIES);
  const [activeCategory, setActiveCategory] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [schemes, setSchemes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [expandedSchemeId, setExpandedSchemeId] = useState(null);

  // Audio Speech state
  const [activeAudioSchemeId, setActiveAudioSchemeId] = useState(null);

  useEffect(() => {
    return () => {
      stopAllSpeech();
    };
  }, []);

  // Subsidy Estimator Quick Tool state
  const [estimatorOpen, setEstimatorOpen] = useState(false);
  const [landCategory, setLandCategory] = useState('small'); // 'small' (< 2 ha) or 'large' (> 2 ha)
  const [farmerSocialCategory, setFarmerSocialCategory] = useState('general'); // 'general' or 'sc_st_women'

  // Load Categories & Schemes
  useEffect(() => {
    fetchSchemeCategories(selectedLang)
      .then(cats => {
        if (cats && cats.length) setCategories(cats);
      })
      .catch(() => {});
  }, [selectedLang]);

  useEffect(() => {
    let isSubscribed = true;
    setLoading(true);

    fetchGovernmentSchemes(activeCategory, searchQuery, 'all', selectedLang)
      .then(data => {
        if (isSubscribed) {
          const list = Array.isArray(data) ? data : (data?.schemes || []);
          setSchemes(list);
          setLoading(false);
        }
      })
      .catch(err => {
        if (isSubscribed) {
          console.warn('Failed to load schemes from server:', err);
          setLoading(false);
        }
      });

    return () => {
      isSubscribed = false;
    };
  }, [activeCategory, searchQuery, selectedLang]);

  const handleToggleExpand = (id) => {
    setExpandedSchemeId(prev => (prev === id ? null : id));
  };

  // Audio Readout Handler
  const handleToggleAudio = (e, scheme) => {
    e.stopPropagation();

    if (activeAudioSchemeId === scheme.id) {
      stopAllSpeech();
      setActiveAudioSchemeId(null);
      return;
    }

    stopAllSpeech();

    const displayTitle = selectedLang !== 'en' && scheme.hindi_name ? scheme.hindi_name : scheme.name;
    const narrationText = `${displayTitle}. ${scheme.description}. ${t.subsidy_amount_label || 'Benefit'}: ${scheme.subsidy_amount}. ${t.subsidy_percentage_label || 'Subsidy'}: ${scheme.subsidy_percentage}. ${t.eligibility_label || 'Eligibility'}: ${scheme.eligibility}`;

    setActiveAudioSchemeId(scheme.id);
    speakTextUniversal(narrationText, selectedLang || 'en', {
      onEnd: () => setActiveAudioSchemeId(null),
      onError: () => setActiveAudioSchemeId(null)
    });
  };

  // Calculation for Estimator
  const locStr = (key) => SUBSIDY_STRINGS_I18N[key]?.[selectedLang] || SUBSIDY_STRINGS_I18N[key]?.en || '';

  const getEstimatedEntitlement = () => {
    const isSmall = landCategory === 'small';
    const isSpecial = farmerSocialCategory === 'sc_st_women';

    if (isSpecial && isSmall) {
      return {
        drip: locStr('subsidy90'),
        sprayers: locStr('subsidy50_60'),
        tractors: locStr('support1l'),
        note: locStr('note_special_small')
      };
    } else if (isSmall) {
      return {
        drip: locStr('subsidy75_90'),
        sprayers: locStr('subsidy50'),
        tractors: locStr('support75k'),
        note: locStr('note_small')
      };
    } else if (isSpecial) {
      return {
        drip: locStr('subsidy75'),
        sprayers: locStr('subsidy50'),
        tractors: locStr('subsidy40_50'),
        note: locStr('note_special')
      };
    } else {
      return {
        drip: locStr('subsidy55'),
        sprayers: locStr('subsidy40'),
        tractors: locStr('support75k'),
        note: locStr('note_general')
      };
    }
  };

  const estimated = getEstimatedEntitlement();

  return (
    <div className="schemes-screen container">
      {/* Hero Header */}
      <div className="schemes-hero-card card">
        <div className="schemes-hero-header">
          <div className="schemes-badge-icon">
            <Landmark size={28} />
          </div>
          <div className="schemes-hero-text">
            <div className="schemes-eyebrow">
              <Sparkles size={14} />
              <span>{t.schemes_eyebrow || 'National & State Agricultural Welfare'}</span>
            </div>
            <h1 className="schemes-main-title">{t.schemes_title || 'Government Schemes & Subsidies Navigator'}</h1>
            <p className="schemes-main-subtitle">
              {t.schemes_subtitle || 'Verify your eligibility, subsidy percentages, required documents, and direct application links for central and state farm benefits.'}
            </p>
          </div>
        </div>

        {/* National Toll-Free Helpline Banner */}
        <div className="helpline-callout">
          <div className="helpline-left">
            <div className="helpline-icon-pill">
              <PhoneCall size={18} />
            </div>
            <div>
              <span className="helpline-label">{t.kisan_call_centre || 'Kisan Call Centre (Toll-Free, 22 Languages):'}</span>
              <a href="tel:18001801551" className="helpline-number">
                1800-180-1551
              </a>
              <span className="helpline-timing"> {t.helpline_timing || '(6:00 AM – 10:00 PM Daily)'}</span>
            </div>
          </div>
          <button 
            className="estimator-toggle-btn"
            onClick={() => setEstimatorOpen(!estimatorOpen)}
          >
            <Calculator size={16} />
            <span>{estimatorOpen ? (t.hide_subsidy_btn || 'Hide Subsidy Calculator') : (t.check_subsidy_btn || 'Check My Subsidy Entitlement')}</span>
            {estimatorOpen ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          </button>
        </div>

        {/* Subsidy Estimator Drawer */}
        {estimatorOpen && (
          <div className="estimator-drawer">
            <h4 className="estimator-title">
              <Calculator size={18} />
              <span>{t.estimator_title || 'Quick Subsidy Entitlement Estimator'}</span>
            </h4>
            <div className="estimator-form-row">
              <div className="estimator-field">
                <label className="estimator-label">{t.landholding_label || '1. Total Landholding:'}</label>
                <div className="estimator-radio-group">
                  <button
                    type="button"
                    className={`estimator-pill ${landCategory === 'small' ? 'selected' : ''}`}
                    onClick={() => setLandCategory('small')}
                  >
                    {t.est_small_marginal || 'Small / Marginal (< 2 Hectares / 5 Acres)'}
                  </button>
                  <button
                    type="button"
                    className={`estimator-pill ${landCategory === 'large' ? 'selected' : ''}`}
                    onClick={() => setLandCategory('large')}
                  >
                    {t.est_medium_large || 'Medium / Large (> 2 Hectares)'}
                  </button>
                </div>
              </div>

              <div className="estimator-field">
                <label className="estimator-label">{t.social_category_label || '2. Farmer Social Category:'}</label>
                <div className="estimator-radio-group">
                  <button
                    type="button"
                    className={`estimator-pill ${farmerSocialCategory === 'general' ? 'selected' : ''}`}
                    onClick={() => setFarmerSocialCategory('general')}
                  >
                    {t.est_general || 'General Farmer'}
                  </button>
                  <button
                    type="button"
                    className={`estimator-pill ${farmerSocialCategory === 'sc_st_women' ? 'selected' : ''}`}
                    onClick={() => setFarmerSocialCategory('sc_st_women')}
                  >
                    {t.est_sc_st_women || 'SC / ST / Women Farmer'}
                  </button>
                </div>
              </div>
            </div>

            {/* Estimated Results */}
            <div className="estimator-results-box">
              <div className="est-stat">
                <span className="est-stat-label">{t.est_drip_label || '💧 Drip / Micro-Irrigation'}</span>
                <span className="est-stat-val text-green">{estimated.drip}</span>
              </div>
              <div className="est-stat">
                <span className="est-stat-label">{t.est_sprayer_label || '🧪 Battery & Power Sprayers'}</span>
                <span className="est-stat-val text-green">{estimated.sprayers}</span>
              </div>
              <div className="est-stat">
                <span className="est-stat-label">{t.est_tractor_label || '🚜 Mini-Tractors & Mechanization'}</span>
                <span className="est-stat-val text-green">{estimated.tractors}</span>
              </div>
              <div className="est-stat">
                <span className="est-stat-label">{t.est_dbt_label || '🌾 Direct DBT Income'}</span>
                <span className="est-stat-val text-green">{t.est_dbt_value || '₹6,000 / year (PM-KISAN)'}</span>
              </div>
            </div>
            <p className="est-note">{estimated.note}</p>
          </div>
        )}
      </div>

      {/* Search & Category Filter Controls */}
      <div className="schemes-controls-section">
        {/* Search Input */}
        <div className="schemes-search-bar">
          <Search size={18} className="search-icon" />
          <input
            type="text"
            className="schemes-search-input"
            placeholder={t.search_schemes_placeholder || "Search schemes by name, subsidy keyword, equipment (e.g. 'sprayer', 'drip', 'tractor', 'insurance')..."}
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
          {searchQuery && (
            <button className="clear-search-btn" onClick={() => setSearchQuery('')}>
              ✕
            </button>
          )}
        </div>

        {/* Category Pills Slider */}
        <div className="schemes-category-slider">
          {categories.map((cat) => (
            <button
              key={cat.id}
              className={`category-pill ${activeCategory === cat.id ? 'active' : ''}`}
              onClick={() => setActiveCategory(cat.id)}
            >
              <span className="cat-icon">{cat.icon}</span>
              <span className="cat-label">{t['cat_' + cat.id] || cat.label}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Schemes List Grid */}
      <div className="schemes-list-container">
        {loading ? (
          <div className="schemes-loading-state">
            <div className="loading-spinner" />
            <p>{t.loading_schemes || 'Loading verified government schemes database...'}</p>
          </div>
        ) : schemes.length === 0 ? (
          <div className="schemes-empty-state card">
            <HelpCircle size={40} className="empty-icon" />
            <h3>{t.no_schemes_found || 'No matching government schemes found'}</h3>
            <p>{t.try_broader_schemes || 'Try searching for broader keywords like "subsidy", "sprayer", "water", or "loan".'}</p>
            <button
              className="btn-secondary"
              onClick={() => {
                setActiveCategory('all');
                setSearchQuery('');
              }}
            >
              {t.reset_filters || 'Reset Filters'}
            </button>
          </div>
        ) : (
          <div className="schemes-grid">
            {schemes.map((scheme) => {
              const isExpanded = expandedSchemeId === scheme.id;
              const isPlaying = activeAudioSchemeId === scheme.id;

              return (
                <div
                  key={scheme.id}
                  className={`scheme-card card ${isExpanded ? 'expanded' : ''}`}
                  onClick={() => handleToggleExpand(scheme.id)}
                >
                  {/* Card Header */}
                  <div className="scheme-card-header">
                    <div className="scheme-top-tags">
                      <span className="category-tag">{scheme.category_label}</span>
                      <span className="scope-tag">📍 {scheme.state_scope}</span>
                    </div>

                    <div className="scheme-title-row">
                      <div>
                        <h3 className="scheme-name">
                          {selectedLang !== 'en' && scheme.hindi_name ? scheme.hindi_name : scheme.name}
                        </h3>
                        <p className="scheme-hindi-title">
                          {selectedLang !== 'en' ? scheme.name : scheme.hindi_name}
                        </p>
                      </div>

                      {/* TTS Listen Button */}
                      <button
                        className={`scheme-listen-btn ${isPlaying ? 'playing' : ''}`}
                        onClick={(e) => handleToggleAudio(e, scheme)}
                        title={t.listen_btn || "Listen to scheme details in regional voice"}
                      >
                        {isPlaying ? <VolumeX size={16} /> : <Volume2 size={16} />}
                        <span>{isPlaying ? (t.stop_voice || 'Stop') : (t.listen_btn || 'Listen')}</span>
                      </button>
                    </div>
                  </div>

                  {/* Highlight Metrics */}
                  <div className="scheme-metrics-banner">
                    <div className="metric-item">
                      <span className="m-label">{t.subsidy_amount_label || 'Subsidy / Financial Benefit:'}</span>
                      <strong className="m-val text-green">{scheme.subsidy_amount}</strong>
                    </div>
                    <div className="metric-item">
                      <span className="m-label">{t.subsidy_percentage_label || 'Subsidy Percentage:'}</span>
                      <strong className="m-val text-gold">{scheme.subsidy_percentage}</strong>
                    </div>
                  </div>

                  {/* Short Description */}
                  <p className="scheme-description-text">{scheme.description}</p>

                  {/* Eligibility Teaser */}
                  <div className="eligibility-teaser">
                    <strong>{t.eligibility_label || 'Eligibility:'}</strong> {scheme.eligibility}
                  </div>

                  {/* Beneficiary Tags */}
                  <div className="beneficiary-chips">
                    {scheme.beneficiaries.map((ben, idx) => (
                      <span key={idx} className="ben-chip">
                        <Check size={12} /> {ben}
                      </span>
                    ))}
                  </div>

                  {/* Expand / Collapse Action */}
                  <div className="card-expand-toggle">
                    <span>{isExpanded ? (t.hide_application_details || 'Hide Application Details') : (t.view_application_details || 'View Application Process & Documents Checklist')}</span>
                    {isExpanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                  </div>

                  {/* Expanded Detailed Accordion */}
                  {isExpanded && (
                    <div className="scheme-expanded-content" onClick={(e) => e.stopPropagation()}>
                      {/* Key Benefits */}
                      <div className="expanded-section">
                        <h4 className="expanded-sec-title">
                          <CheckCircle2 size={16} className="text-green" />
                          <span>{t.key_advantages_title || 'Key Advantages for Farmers:'}</span>
                        </h4>
                        <ul className="benefits-checklist">
                          {scheme.key_benefits.map((b, idx) => (
                            <li key={idx}>{b}</li>
                          ))}
                        </ul>
                      </div>

                      {/* Documents Checklist */}
                      <div className="expanded-section">
                        <h4 className="expanded-sec-title">
                          <FileText size={16} className="text-gold" />
                          <span>{t.required_docs_title || 'Required Documents Checklist:'}</span>
                        </h4>
                        <ul className="docs-checklist">
                          {scheme.required_documents.map((doc, idx) => (
                            <li key={idx} className="doc-item">
                              <span className="doc-check">✓</span>
                              <span>{doc}</span>
                            </li>
                          ))}
                        </ul>
                      </div>

                      {/* How to Apply (Online & Offline) */}
                      <div className="expanded-section">
                        <h4 className="expanded-sec-title">
                          <Building2 size={16} className="text-leaf" />
                          <span>{t.how_to_apply_title || 'How to Apply:'}</span>
                        </h4>
                        <div className="apply-dual-box">
                          <div className="apply-col">
                            <strong>💻 {t.apply_online_label || 'Online Application:'}</strong>
                            <p>{scheme.how_to_apply_online}</p>
                          </div>
                          <div className="apply-col">
                            <strong>🏢 {t.apply_offline_label || 'Offline Submission:'}</strong>
                            <p>{scheme.how_to_apply_offline}</p>
                          </div>
                        </div>
                      </div>

                      {/* Action Bar: Direct Portal & Helpline */}
                      <div className="scheme-action-bar">
                        <a
                          href={scheme.official_portal_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="btn-primary apply-portal-btn"
                        >
                          <span>{t.open_portal_btn || 'Open Official Government Portal'}</span>
                          <ExternalLink size={16} />
                        </a>

                        <a
                          href={`tel:${scheme.helpline_number.split('/')[0].replace(/[^0-9]/g, '')}`}
                          className="btn-secondary helpline-link-btn"
                        >
                          <PhoneCall size={16} />
                          <span>{t.helpline_label || 'Helpline:'} {scheme.helpline_number}</span>
                        </a>
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Official Verification Disclaimer */}
      <div className="schemes-verify-footer" style={{ marginTop: '20px', padding: '12px 16px', borderRadius: '10px', background: 'var(--bg-subtle)', border: '1px solid var(--border-subtle)', fontSize: '0.8rem', color: 'var(--ink-secondary)', lineHeight: 1.5 }}>
        {t.schemes_verify_notice || 'Disclaimer: Subsidy percentages, benefit limits, and deadlines are indicative based on central/state guidelines. Verify final rules on the official portal or nearest Raitha Samparka Kendra (RSK).'}
      </div>
    </div>
  );
}
