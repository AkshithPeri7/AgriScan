// Multi-language crop names and helpers across all 13 Indian languages
export const CROP_NAMES_I18N = {
  Tomato: {
    te: 'టమాటా',
    kn: 'ಟೊಮೆಟೊ',
    hi: 'टमाटर',
    ta: 'தக்காளி',
    ml: 'തക്കാളി',
    mr: 'टोमॅटो',
    gu: 'ટામેટા',
    pa: 'ਟਮਾਟਰ',
    bn: 'টমেটো',
    or: 'ଟମାଟୋ',
    as: 'বিলাহী',
    ur: 'ٹماٹر',
    en: 'Tomato'
  },
  Potato: {
    te: 'బంగాళాదుంప',
    kn: 'ಆಲೂಗಡ್ಡೆ',
    hi: 'आलू',
    ta: 'உருளைக்கிழங்கு',
    ml: 'ഉരുളക്കിഴങ്ങ്',
    mr: 'बटाटा',
    gu: 'બટાકા',
    pa: 'ਆਲੂ',
    bn: 'আলু',
    or: 'ଆଳୁ',
    as: 'আলু',
    ur: 'آلو',
    en: 'Potato'
  },
  Maize: {
    te: 'మొక్కజొన్న',
    kn: 'ಮೆಕ್ಕೆಜೋಳ',
    hi: 'मक्का',
    ta: 'மக்காச்சோளம்',
    ml: 'ചോളം',
    mr: 'मका',
    gu: 'મકાઈ',
    pa: 'ਮੱਕੀ',
    bn: 'ভুট্টা',
    or: 'ମକା',
    as: 'মাকৈ',
    ur: 'مکئی',
    en: 'Maize'
  },
  Rice: {
    te: 'వరి (బియ్యం)',
    kn: 'ಭತ್ತ (ಅಕ್ಕಿ)',
    hi: 'धान (चावल)',
    ta: 'நெல் (அரிசி)',
    ml: 'നെല്ല്',
    mr: 'भात (तांदूळ)',
    gu: 'ડાંગર (ચોખા)',
    pa: 'ਝੋਨਾ (ਚੌਲ)',
    bn: 'ধান',
    or: 'ଧାନ',
    as: 'ধান',
    ur: 'چاول',
    en: 'Rice'
  },
  Cotton: {
    te: 'పత్తి',
    kn: 'ಹತ್ತಿ',
    hi: 'कपास',
    ta: 'பருத்தி',
    ml: 'പരുത്തി',
    mr: 'कापूस',
    gu: 'કપાસ',
    pa: 'ਕਪਾਹ',
    bn: 'তুলা',
    or: 'କପା',
    as: 'কপাহ',
    ur: 'کپاس',
    en: 'Cotton'
  },
  Chilli: {
    te: 'మిరప',
    kn: 'ಮೆಣಸಿನಕಾಯಿ',
    hi: 'मिर्च',
    ta: 'மிளகாய்',
    ml: 'മുളക്',
    mr: 'मिरची',
    gu: 'મરચાં',
    pa: 'ਮਿਰਚ',
    bn: 'লঙ্কা',
    or: 'ଲଙ୍କା',
    as: 'জলকীয়া',
    ur: 'مرچ',
    en: 'Chilli'
  },
  Wheat: {
    te: 'గోధుమ',
    kn: 'ಗೋಧಿ',
    hi: 'गेहूं',
    ta: 'கோதுமை',
    ml: 'ഗോതമ്പ്',
    mr: 'गहू',
    gu: 'ઘઉં',
    pa: 'ਕਣਕ',
    bn: 'গম',
    or: 'ଗହମ',
    as: 'ঘেঁহু',
    ur: 'گندم',
    en: 'Wheat'
  },
  Sugarcane: {
    te: 'చెరకు',
    kn: 'ಕಬ್ಬು',
    hi: 'गन्ना',
    ta: 'கரும்பு',
    ml: 'കരിമ്പ്',
    mr: 'ऊस',
    gu: 'શેરડી',
    pa: 'ਕਮਾਦ',
    bn: 'আখ',
    or: 'ଆଖୁ',
    as: 'কুঁহিয়াৰ',
    ur: 'گنا',
    en: 'Sugarcane'
  },
  Chickpea: {
    te: 'శనగలు (బెంగాల్ గ్రామ్)',
    kn: 'ಕಡಲೆ (ಬೆಂಗಾಲ್ ಗ್ರಾಂ)',
    hi: 'चना (बंगाल ग्राम)',
    ta: 'கொண்டைக்கடலை (சுண்டல்)',
    ml: 'കടല (ബംഗാൾ ഗ്രാം)',
    mr: 'हरभरा (चना)',
    gu: 'ચણા (બંગાળ ગ્રામ)',
    pa: 'ਛੋਲੇ (ਚਨਾ)',
    bn: 'ছোলা (বেঙ্গল গ্রাম)',
    or: 'ବୁଟ (ବେଙ୍ଗଲ ଗ୍ରାମ)',
    as: 'বুট মাহ (বেঙ্গল গ্ৰাম)',
    ur: 'چنا (بنگال گرام)',
    en: 'Chickpea (Bengal Gram)'
  },
  'Finger Millet': {
    te: 'రాగులు (తైదలు)',
    kn: 'ರಾಗಿ',
    hi: 'रागी (मंडुआ)',
    ta: 'கேழ்வரகு (ராகி)',
    ml: 'പഞ്ഞപ്പുല്ല് (റാഗി)',
    mr: 'नाचणी (रागी)',
    gu: 'રાગી (નાગલી)',
    pa: 'ਰਾਗੀ (ਕੋਧਰਾ)',
    bn: 'মারুয়া (রাগি)',
    or: 'ମାଣ୍ଡିଆ (ରାଗି)',
    as: 'মৰুৱা ধান (ৰাগী)',
    ur: 'راگی (منڈوا)',
    en: 'Finger Millet (Ragi)'
  },
  Groundnut: {
    te: 'వేరుశనగ',
    kn: 'ಕಡಲೆಕಾಯಿ',
    hi: 'मूंगफली',
    ta: 'வேர்க்கடலை (நிலக்கடலை)',
    ml: 'നിലക്കടല',
    mr: 'भुईमूग',
    gu: 'મગફળી',
    pa: 'ਮੂੰਗਫਲੀ',
    bn: 'চীনাবাদাম',
    or: 'ଚିନାବାଦାମ',
    as: 'বাদাম',
    ur: 'مونگ پھلی',
    en: 'Groundnut (Peanut)'
  },
  Mustard: {
    te: 'ఆవాలు',
    kn: 'ಸಾಸಿವೆ',
    hi: 'सरसों / तोरिया',
    ta: 'கடுகு',
    ml: 'കടുക്',
    mr: 'मोहरी',
    gu: 'રાઈ (સરસવ)',
    pa: 'ਸਰ੍ਹੋਂ / ਰਾਇਆ',
    bn: 'সরিষা',
    or: 'ସୋରିଷ',
    as: 'সৰিয়হ',
    ur: 'سرسوں / رائی',
    en: 'Mustard (Sarson)'
  },
  Soybean: {
    te: 'సోయాబీన్',
    kn: 'ಸೋಯಾಬೀನ್',
    hi: 'सोयाबीन',
    ta: 'சோயாபீன்',
    ml: 'സോയാബീൻ',
    mr: 'सोयाबीन',
    gu: 'સોયાબીન',
    pa: 'ਸੋਇਆਬੀਨ',
    bn: 'সয়াবিন',
    or: 'ସୋୟାବିନ୍',
    as: 'ছয়াবিন',
    ur: 'سویا بین',
    en: 'Soybean'
  },
  'Pearl Millet': {
    te: 'సజ్జలు',
    kn: 'ಸಜ್ಜೆ',
    hi: 'बाजरा',
    ta: 'கம்பு',
    ml: 'കമ്പം',
    mr: 'बाजरी',
    gu: 'બાજરી',
    pa: 'ਬਾਜਰਾ',
    bn: 'বাজরা',
    or: 'ବାଜରା',
    as: 'বাজৰা',
    ur: 'باجرہ',
    en: 'Pearl Millet (Bajra)'
  },
  Pigeonpea: {
    te: 'కందులు (తొగరి)',
    kn: 'ತೊಗರಿ ಬೇಳೆ',
    hi: 'अरहर (तूर / लाल चना)',
    ta: 'துவரம்பருப்பு',
    ml: 'തുവരപ്പരിപ്പ്',
    mr: 'तूर (अरहर)',
    gu: 'તુવેર',
    pa: 'ਅਰਹਰ (ਤੂਰ)',
    bn: 'অড়হর ডাল',
    or: 'ହରଡ଼ ଡାଲି',
    as: 'অৰহৰ মাহ',
    ur: 'ارہر (تور دال)',
    en: 'Pigeonpea (Arhar / Tur)'
  },
  Onion: {
    te: 'ఉల్లిపాయ',
    kn: 'ಈರುಳ್ಳಿ',
    hi: 'प्याज',
    ta: 'வெங்காயம்',
    ml: 'സവാള (ഉള്ളി)',
    mr: 'कांदा',
    gu: 'ડુંગળી',
    pa: 'ਪਿਆਜ਼',
    bn: 'পেঁয়াজ',
    or: 'ପିଆଜ',
    as: 'পিয়াঁজ',
    ur: 'پیاز',
    en: 'Onion'
  },
  Watermelon: {
    te: 'పుచ్చకాయ',
    kn: 'ಕಲ್ಲಂಗಡಿ',
    hi: 'तरबूज',
    ta: 'தர்பூசணி',
    ml: 'തണ്ണീർമത്തൻ',
    mr: 'कलिंगड',
    gu: 'તરબૂચ',
    pa: 'ਤਰਬੂਜ਼',
    bn: 'তরমুজ',
    or: 'ତରଭୁଜ',
    as: 'তৰমুজ',
    ur: 'تربوز',
    en: 'Watermelon'
  }
};

export function getCropDisplayName(cropName, langCode = 'en') {
  if (!cropName) return '';
  const raw = cropName.trim();
  const baseName = raw.replace(/\s*\([^)]*\)\s*/g, '').trim();
  const normalized = raw.charAt(0).toUpperCase() + raw.slice(1).toLowerCase();
  const normalizedBase = baseName.charAt(0).toUpperCase() + baseName.slice(1).toLowerCase();
  const lang = (langCode || 'en').toLowerCase();
  return (
    CROP_NAMES_I18N[raw]?.[lang] ||
    CROP_NAMES_I18N[normalized]?.[lang] ||
    CROP_NAMES_I18N[baseName]?.[lang] ||
    CROP_NAMES_I18N[normalizedBase]?.[lang] ||
    (baseName.toLowerCase() === 'paddy' ? CROP_NAMES_I18N.Rice?.[lang] : null) ||
    (normalizedBase.startsWith('Maize') ? CROP_NAMES_I18N.Maize?.[lang] : null) ||
    (normalizedBase.startsWith('Finger millet') ? CROP_NAMES_I18N['Finger Millet']?.[lang] : null) ||
    (normalizedBase.startsWith('Pearl millet') ? CROP_NAMES_I18N['Pearl Millet']?.[lang] : null) ||
    cropName
  );
}
