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
  }
};

export function getCropDisplayName(cropName, langCode = 'en') {
  if (!cropName) return '';
  const normalized = cropName.trim().charAt(0).toUpperCase() + cropName.trim().slice(1).toLowerCase();
  const lang = (langCode || 'en').toLowerCase();
  return CROP_NAMES_I18N[normalized]?.[lang] || CROP_NAMES_I18N[cropName]?.[lang] || cropName;
}
