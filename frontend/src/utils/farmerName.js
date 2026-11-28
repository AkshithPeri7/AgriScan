// ============================================================================
// AgriScan Centralized 13-Script Farmer Name Phonetic Transliteration Engine
//
// Design Guarantees:
// 1. NEVER alters the underlying DB User.name, auth credentials, user ID,
//    email, phone number, history ownership, or guest scan quota.
// 2. Supports all 13 AgriScan languages: en, hi, kn, te, ta, ml, mr, gu, pa,
//    bn, or, as, ur.
// 3. Zero external network calls; bounded in-memory Map cache for fast re-renders.
// 4. Supports Indic-to-Indic, Indic-to-Latin, Latin-to-Indic, and Urdu scripts.
// 5. Optional user-editable per-language spelling overrides stored locally.
// ============================================================================

const BASE_INDIC_LANGS = ['hi', 'mr', 'kn', 'te', 'ta', 'ml', 'gu', 'pa', 'bn', 'as', 'or'];
const ALL_LANGS = ['en', ...BASE_INDIC_LANGS, 'ur'];

// Curated phonetic name lexicon for common Indian & international farmer names
const KNOWN_NAME_LEXICON = {
  joel: {
    en: 'Joel', hi: 'जोएल', mr: 'जोएल', kn: 'ಜೋಯೆಲ್', te: 'జోయెల్', ta: 'ஜோயல்',
    ml: 'ജോയൽ', gu: 'જોએલ', pa: 'ਜੋਏਲ', bn: 'জোয়েল', as: 'জোয়েল', or: 'ଜୋଏଲ୍', ur: 'جوئل'
  },
  ramesh: {
    en: 'Ramesh', hi: 'रमेश', mr: 'रमेश', kn: 'ರಮೇಶ್', te: 'రమేష్', ta: 'ரமேஷ்',
    ml: 'രമേശ്', gu: 'રમેશ', pa: 'ਰਮੇਸ਼', bn: 'রমেশ', as: 'ৰমেশ', or: 'ରମେଶ', ur: 'رمیش'
  },
  suresh: {
    en: 'Suresh', hi: 'सुरेश', mr: 'सुरेश', kn: 'ಸುರೇಶ್', te: 'సురేష్', ta: 'சுரேஷ்',
    ml: 'സുരേഷ്', gu: 'સુરેશ', pa: 'ਸੁਰੇਸ਼', bn: 'সুরেশ', as: 'সুৰেশ', or: 'ସୁରେଶ', ur: 'سریش'
  },
  mahesh: {
    en: 'Mahesh', hi: 'महेश', mr: 'महेश', kn: 'ಮಹೇಶ್', te: 'మహేష్', ta: 'மகேஷ்',
    ml: 'മഹേഷ്', gu: 'મહેશ', pa: 'ਮਹੇਸ਼', bn: 'মহেশ', as: 'মহেশ', or: 'ମହେଶ', ur: 'مہیش'
  },
  rajesh: {
    en: 'Rajesh', hi: 'राजेश', mr: 'राजेश', kn: 'ರಾಜೇಶ್', te: 'రాజేష్', ta: 'ராஜேஷ்',
    ml: 'രാജേഷ്', gu: 'રાજેશ', pa: 'ਰਾਜੇਸ਼', bn: 'রাজেশ', as: 'ৰাজেশ', or: 'ରାଜେଶ', ur: 'راجیش'
  },
  kumar: {
    en: 'Kumar', hi: 'कुमार', mr: 'कुमार', kn: 'ಕುಮಾರ್', te: 'కుమార్', ta: 'குமார்',
    ml: 'കുമാർ', gu: 'કુમાર', pa: 'ਕੁਮਾਰ', bn: 'কুমার', as: 'কুমাৰ', or: 'କୁମାର', ur: 'کمار'
  },
  gowda: {
    en: 'Gowda', hi: 'गौड़ा', mr: 'गौडा', kn: 'ಗೌಡ', te: 'గౌడ', ta: 'கவுடா',
    ml: 'ഗൗഡ', gu: 'ગૌડા', pa: 'ਗੌੜਾ', bn: 'গৌড়া', as: 'গৌড়া', or: 'ଗୌଡ଼ା', ur: 'گوڑا'
  },
  lakshmi: {
    en: 'Lakshmi', hi: 'लक्ष्मी', mr: 'लक्ष्मी', kn: 'ಲಕ್ಷ್ಮಿ', te: 'లక్ష్మి', ta: 'லட்சுமி',
    ml: 'ലക്ഷ്മി', gu: 'લક્ષ્મી', pa: 'ਲਕਸ਼ਮੀ', bn: 'লক্ষ্মী', as: 'লক্ষ্মী', or: 'ଲକ୍ଷ୍ମୀ', ur: 'لکشمی'
  },
  ravi: {
    en: 'Ravi', hi: 'रवि', mr: 'रवी', kn: 'ರವಿ', te: 'రవి', ta: 'ரவி',
    ml: 'രവി', gu: 'રવિ', pa: 'ਰਵੀ', bn: 'রবি', as: 'ৰবি', or: 'ରବି', ur: 'روی'
  },
  anita: {
    en: 'Anita', hi: 'अनीता', mr: 'अनिता', kn: 'ಅನಿತಾ', te: 'అనిత', ta: 'அனிதா',
    ml: 'അനിത', gu: 'અનિતા', pa: 'ਅਨੀਤਾ', bn: 'অনিতা', as: 'অনিতা', or: 'ଅନିତା', ur: 'انیتا'
  },
  priya: {
    en: 'Priya', hi: 'प्रिया', mr: 'प्रिया', kn: 'ಪ್ರಿಯಾ', te: 'ప్రియా', ta: 'பிரியா',
    ml: 'പ്രിയ', gu: 'પ્રિયા', pa: 'ਪ੍ਰਿਆ', bn: 'প্রিয়া', as: 'প্ৰিয়া', or: 'ପ୍ରିୟା', ur: 'پریا'
  },
  reddy: {
    en: 'Reddy', hi: 'रेड्डी', mr: 'रेड्डी', kn: 'ರೆಡ್ಡಿ', te: 'రెడ్డి', ta: 'ரெட்டி',
    ml: 'റെഡ്ഡി', gu: 'રેડ્ડી', pa: 'ਰੈੱਡੀ', bn: 'রেড্ডি', as: 'ৰেড্ডি', or: 'ରେଡ୍ଡୀ', ur: 'ریڈی'
  },
  sharma: {
    en: 'Sharma', hi: 'शर्मा', mr: 'शर्मा', kn: 'ಶರ್ಮಾ', te: 'శర్మ', ta: 'சர்மா',
    ml: 'ശർമ്മ', gu: 'શર્મા', pa: 'ਸ਼ਰਮਾ', bn: 'শর্মা', as: 'শৰ্মা', or: 'ଶର୍ମା', ur: 'شرما'
  },
  patel: {
    en: 'Patel', hi: 'पटेल', mr: 'पटेल', kn: 'ಪಟೇಲ್', te: 'పటేల్', ta: 'படேல்',
    ml: 'പട്ടേൽ', gu: 'પટેલ', pa: 'ਪਟੇਲ', bn: 'প্যাটেল', as: 'পেটেল', or: 'ପଟେଲ', ur: 'پٹیل'
  },
  singh: {
    en: 'Singh', hi: 'सिंह', mr: 'सिंग', kn: 'ಸಿಂಗ್', te: 'సింగ్', ta: 'சிங்',
    ml: 'സിംഗ്', gu: 'સિંહ', pa: 'ਸਿੰਘ', bn: 'সিং', as: 'সিং', or: 'ସିଂହ', ur: 'سنگھ'
  },
  kaur: {
    en: 'Kaur', hi: 'कौर', mr: 'कौर', kn: 'ಕೌರ್', te: 'కౌర్', ta: 'கவுர்',
    ml: 'കൗർ', gu: 'કૌર', pa: 'ਕੌਰ', bn: 'কৌর', as: 'কৌৰ', or: 'କୌର', ur: 'کور'
  },
  khan: {
    en: 'Khan', hi: 'खान', mr: 'खान', kn: 'ಖಾನ್', te: 'ఖాన్', ta: 'கான்',
    ml: 'ഖാൻ', gu: 'ખાન', pa: 'ਖਾਨ', bn: 'খান', as: 'খান', or: 'ଖାନ', ur: 'خان'
  },
  ahmed: {
    en: 'Ahmed', hi: 'अहमद', mr: 'अहमद', kn: 'ಅಹ್ಮದ್', te: 'అహ్మద్', ta: 'அஹ்மத்',
    ml: 'അഹമ്മദ്', gu: 'અહમદ', pa: 'ਅਹਿਮਦ', bn: 'আহমেদ', as: 'আহমেদ', or: 'ଅହମଦ', ur: 'احمد'
  },
  ali: {
    en: 'Ali', hi: 'अली', mr: 'अली', kn: 'ಅಲಿ', te: 'అలీ', ta: 'அலி',
    ml: 'അലി', gu: 'અલી', pa: 'ਅਲੀ', bn: 'আলী', as: 'আলী', or: 'ଅଲି', ur: 'علی'
  },
  akshith: {
    en: 'Akshith', hi: 'अक्षित', mr: 'अक्षित', kn: 'ಅಕ್ಷಿತ್', te: 'అక్షిత్', ta: 'அக்ஷித்',
    ml: 'അക്ഷിത്', gu: 'અક્ષિત', pa: 'ਅਕਸ਼ਿਤ', bn: 'অক্ষিত', as: 'অক্ষিত', or: 'ଅକ୍ଷିତ', ur: 'اکشت'
  },
  john: {
    en: 'John', hi: 'जॉन', mr: 'जॉन', kn: 'ಜಾನ್', te: 'జాన్', ta: 'ஜான்',
    ml: 'ജോൺ', gu: 'જોન', pa: 'ਜੌਨ', bn: 'জন', as: 'জন', or: 'ଜନ୍', ur: 'جان'
  },
  david: {
    en: 'David', hi: 'डेविड', mr: 'डेव्हिड', kn: 'ಡೇವಿಡ್', te: 'డేవిಡ್', ta: 'டேவிட்',
    ml: 'ഡേവിഡ്', gu: 'ડેવિડ', pa: 'ਡੇਵਿਡ', bn: 'ডেভিড', as: 'ডেভিড', or: 'ডেଭିଡ୍', ur: 'ڈیوڈ'
  },
  mary: {
    en: 'Mary', hi: 'मैरी', mr: 'मेरी', kn: 'ಮೇರಿ', te: 'మేరీ', ta: 'மேரி',
    ml: 'മേരി', gu: 'મેરી', pa: 'ਮੈਰੀ', bn: 'মেরি', as: 'মেৰী', or: 'ମେରୀ', ur: 'میری'
  },
  joseph: {
    en: 'Joseph', hi: 'जोसेफ', mr: 'जोसेफ', kn: 'ಜೋಸೆಫ್', te: 'జోసెఫ్', ta: 'ஜோசப்',
    ml: 'ജോസഫ്', gu: 'જોસેફ', pa: 'ਜੋਸਫ਼', bn: 'জোসেফ', as: 'জোচেফ', or: 'ଜୋସେଫ୍', ur: 'جوزف'
  },
  farmer: {
    en: 'Farmer', hi: 'किसान', mr: 'शेतकरी', kn: 'ರೈತ', te: 'రైతు', ta: 'விவசாயி',
    ml: 'കർഷകൻ', gu: 'ખેડૂત', pa: 'ਕਿਸਾਨ', bn: 'কৃষক', as: 'কৃষক', or: 'ଚାଷୀ', ur: 'کسان'
  },
  guest: {
    en: 'Guest', hi: 'अतिथि', mr: 'पाहुणे', kn: 'ಅತಿಥಿ', te: 'అతిథి', ta: 'விருந்தினர்',
    ml: 'അതിഥി', gu: 'મહેમાન', pa: 'ਮਹਿਮਾਨ', bn: 'অতিথি', as: 'অতিথি', or: 'ଅତିଥି', ur: 'مہمان'
  }
};

// Brahmic script Unicode block offsets (from Devanagari U+0900)
const INDIC_BLOCK_START = {
  hi: 0x0900,
  mr: 0x0900,
  bn: 0x0980,
  as: 0x0980,
  pa: 0x0a00,
  gu: 0x0a80,
  or: 0x0b00,
  ta: 0x0b80,
  te: 0x0c00,
  kn: 0x0c80,
  ml: 0x0d00
};

// Phoneme -> Devanagari consonant/standalone-vowel/matra tables
// Using Devanagari as canonical Brahmic pivot lets us map cleanly into all 11 Indic scripts + Tamil collapse rules.
const LATIN_CONSONANT_CLUSTERS = [
  ['ksh', 'क्ष'],
  ['gny', 'ज्ञ'],
  ['dny', 'ज्ञ'],
  ['chh', 'छ'],
  ['sh', 'श'],
  ['ch', 'च'],
  ['th', 'थ'],
  ['dh', 'ध'],
  ['kh', 'ख'],
  ['gh', 'घ'],
  ['bh', 'भ'],
  ['ph', 'फ'],
  ['jh', 'झ'],
  ['ng', 'ंग'],
  ['ny', 'न्य'],
  ['gn', 'ग्न'],
  ['qu', 'क्व'],
  ['ck', 'क'],
  ['k', 'क'],
  ['g', 'ग'],
  ['c', 'क'],
  ['j', 'ज'],
  ['t', 'त'],
  ['d', 'द'],
  ['n', 'न'],
  ['p', 'प'],
  ['f', 'फ'],
  ['b', 'ब'],
  ['m', 'म'],
  ['y', 'य'],
  ['r', 'र'],
  ['l', 'ल'],
  ['v', 'व'],
  ['w', 'व'],
  ['s', 'स'],
  ['z', 'ज़'],
  ['h', 'ह'],
  ['q', 'क'],
  ['x', 'क्स']
];

const VOWEL_STANDALONES = [
  ['aa', 'आ'],
  ['ee', 'ई'],
  ['ii', 'ई'],
  ['oo', 'ऊ'],
  ['uu', 'ऊ'],
  ['ai', 'ऐ'],
  ['ay', 'ऐ'],
  ['au', 'औ'],
  ['ow', 'औ'],
  ['ou', 'औ'],
  ['ae', 'ए'],
  ['ei', 'ए'],
  ['o', 'ओ'],
  ['e', 'ए'],
  ['i', 'इ'],
  ['u', 'उ'],
  ['a', 'अ']
];

const VOWEL_MATRAS = [
  ['aa', 'ा'],
  ['ee', 'ी'],
  ['ii', 'ी'],
  ['oo', 'ू'],
  ['uu', 'ू'],
  ['ai', 'ै'],
  ['ay', 'ै'],
  ['au', 'ौ'],
  ['ow', 'ौ'],
  ['ou', 'ौ'],
  ['ae', 'े'],
  ['ei', 'े'],
  ['o', 'ो'],
  ['e', 'े'],
  ['i', 'ि'],
  ['u', 'ु'],
  ['a', ''] // inherent schwa in Indic abugidas
];

const URDU_VOWEL_MAP = {
  'आ': 'آ', 'अ': 'ا', 'इ': 'اِ', 'ई': 'ای', 'उ': 'اُ', 'ऊ': 'او',
  'ए': 'اے', 'ऐ': 'اے', 'ओ': 'او', 'औ': 'او',
  'ा': 'ا', 'ि': 'ی', 'ी': 'ی', 'ु': 'و', 'ू': 'و', 'े': 'ے', 'ै': 'ے', 'ो': 'و', 'ौ': 'و', 'ं': 'ں', '्': ''
};

const URDU_CONSONANT_MAP = {
  'क': 'ک', 'ख': 'کھ', 'ग': 'گ', 'घ': 'گھ', 'ङ': 'نگ',
  'च': 'چ', 'छ': 'چھ', 'ज': 'ج', 'झ': 'جھ', 'ञ': 'نج',
  'ट': 'ٹ', 'ठ': 'ٹھ', 'ड': 'ڈ', 'ढ': 'ڈھ', 'ण': 'ن',
  'त': 'ت', 'थ': 'تھ', 'द': 'د', 'ध': 'دھ', 'न': 'ن',
  'प': 'پ', 'फ': 'ف', 'ब': 'ب', 'भ': 'بھ', 'म': 'م',
  'य': 'ی', 'र': 'ر', 'ल': 'ل', 'व': 'و', 'श': 'ش', 'ष': 'ش', 'स': 'س', 'ह': 'ہ', 'ळ': 'ل', 'ज़': 'ز'
};

const DEVA_TO_LATIN = {
  'अ': 'a', 'आ': 'aa', 'इ': 'i', 'ई': 'ee', 'उ': 'u', 'ऊ': 'oo', 'ऋ': 'ri', 'ए': 'e', 'ऐ': 'ai', 'ओ': 'o', 'औ': 'au',
  'क': 'k', 'ख': 'kh', 'ग': 'g', 'घ': 'gh', 'ङ': 'ng',
  'च': 'ch', 'छ': 'chh', 'ज': 'j', 'झ': 'jh', 'ञ': 'ny',
  'ट': 't', 'ठ': 'th', 'ड': 'd', 'ढ': 'dh', 'ण': 'n',
  'त': 't', 'थ': 'th', 'द': 'd', 'ध': 'dh', 'न': 'n',
  'प': 'p', 'फ': 'ph', 'ब': 'b', 'भ': 'bh', 'म': 'm',
  'य': 'y', 'र': 'r', 'ल': 'l', 'व': 'v', 'श': 'sh', 'ष': 'sh', 'स': 's', 'ह': 'h', 'ळ': 'l',
  'ा': 'a', 'ि': 'i', 'ी': 'ee', 'ु': 'u', 'ू': 'oo', 'ृ': 'ri', 'े': 'e', 'ै': 'ai', 'ो': 'o', 'ौ': 'au', 'ं': 'n', 'ः': 'h', '्': ''
};

// Characters missing in Tamil (no aspirated or voiced stops) -> map cleanly to nearest Tamil consonant
const TAMIL_UNMAPPED_OFFSETS = {
  0x16: 0x15, // ख -> क
  0x17: 0x15, // ग -> क
  0x18: 0x15, // घ -> क
  0x1b: 0x1a, // छ -> च
  0x1d: 0x1a, // झ -> च
  0x20: 0x1f, // ठ -> ट
  0x21: 0x1f, // ड -> ट
  0x22: 0x1f, // ढ -> ट
  0x25: 0x24, // थ -> त
  0x26: 0x24, // द -> त
  0x27: 0x24, // ध -> त
  0x2b: 0x2a, // फ -> प
  0x2c: 0x2a, // ब -> प
  0x2d: 0x2a  // भ -> प
};

const TRANSLIT_CACHE = new Map();
const MAX_CACHE_ENTRIES = 500;

function latinWordToDevanagari(word) {
  const lower = word.toLowerCase();
  // Common diphthong handling at start/middle (e.g., jo-el -> जोएल, no-el -> नोएल)
  let out = '';
  let i = 0;
  let lastWasConsonant = false;

  while (i < lower.length) {
    const slice = lower.slice(i);

    // Special 'oe' following 'j'/'n'/'r' (Joel -> Jo-el instead of Jo-e-l)
    if (i > 0 && lastWasConsonant && slice.startsWith('oe')) {
      out += 'ोए';
      i += 2;
      lastWasConsonant = false;
      continue;
    }

    // Consonant cluster check
    let matchedCons = null;
    for (const [pat, deva] of LATIN_CONSONANT_CLUSTERS) {
      if (slice.startsWith(pat)) {
        // Double consonants (e.g. 'tt', 'dd', 'll', 'rr', 'ss', 'nn')
        if (pat.length === 1 && lower[i + 1] === pat && i > 0) {
          matchedCons = [pat + pat, deva + '्' + deva];
        } else {
          matchedCons = [pat, deva];
        }
        break;
      }
    }

    if (matchedCons) {
      const [pat, deva] = matchedCons;
      // Add halant if previous consonant had no explicit vowel and current isn't word start
      if (lastWasConsonant) {
        out += '्';
      }
      out += deva.replace('ज़', 'ज');
      i += pat.length;
      // Handle 'y' as vowel 'ई' at end of word after consonant (e.g. Mary, Tony)
      lastWasConsonant = true;
      // If word ends cleanly on a consonant (except h/y after vowel), keep clean Indian reading without trailing halant clutter on spoken names like Ramesh -> रमेश vs Joel -> जोएल
      continue;
    }

    // Vowel cluster check
    const table = lastWasConsonant ? VOWEL_MATRAS : VOWEL_STANDALONES;
    let matchedVowel = null;
    for (const [pat, glyph] of table) {
      if (slice.startsWith(pat)) {
        matchedVowel = [pat, glyph];
        break;
      }
    }

    if (matchedVowel) {
      const [pat, glyph] = matchedVowel;
      // Word-final 'a' after consonant is usually 'आ' (ा) in names like Anita, Priya, Gowda, Sharma
      if (lastWasConsonant && pat === 'a' && i + pat.length === lower.length && word.length > 2) {
        out += 'ा';
      } else {
        out += glyph;
      }
      i += pat.length;
      lastWasConsonant = false;
      continue;
    }

    // Unrecognized character passed through
    out += word[i];
    i += 1;
    lastWasConsonant = false;
  }

  return out;
}

function detectIndicBlockLang(str) {
  for (const ch of str) {
    const code = ch.charCodeAt(0);
    if (code >= 0x0900 && code <= 0x097f) return 'hi';
    if (code >= 0x0980 && code <= 0x09ff) return 'bn';
    if (code >= 0x0a00 && code <= 0x0a7f) return 'pa';
    if (code >= 0x0a80 && code <= 0x0aff) return 'gu';
    if (code >= 0x0b00 && code <= 0x0b7f) return 'or';
    if (code >= 0x0b80 && code <= 0x0bff) return 'ta';
    if (code >= 0x0c00 && code <= 0x0c7f) return 'te';
    if (code >= 0x0c80 && code <= 0x0cff) return 'kn';
    if (code >= 0x0d00 && code <= 0x0d7f) return 'ml';
    if (code >= 0x0600 && code <= 0x06ff) return 'ur';
  }
  return 'en';
}

function normalizeIndicToDevanagari(str, sourceLang) {
  const srcBase = INDIC_BLOCK_START[sourceLang] || 0x0900;
  let res = '';
  for (const ch of str) {
    const cp = ch.charCodeAt(0);
    if (ch === 'ৰ' || ch === 'ৱ') {
      res += ch === 'ৰ' ? 'र' : 'व';
      continue;
    }
    if (cp >= srcBase && cp < srcBase + 0x80) {
      const offset = cp - srcBase;
      res += String.fromCharCode(0x0900 + offset);
    } else {
      res += ch;
    }
  }
  return res;
}

function devanagariToTargetIndic(devaStr, targetLang) {
  if (targetLang === 'hi' || targetLang === 'mr') return devaStr;
  const dstBase = INDIC_BLOCK_START[targetLang];
  if (!dstBase) return devaStr;

  let out = '';
  for (let i = 0; i < devaStr.length; i += 1) {
    const ch = devaStr[i];
    const cp = ch.charCodeAt(0);
    if (cp >= 0x0900 && cp <= 0x097f) {
      let offset = cp - 0x0900;
      if (targetLang === 'ta' && TAMIL_UNMAPPED_OFFSETS[offset]) {
        offset = TAMIL_UNMAPPED_OFFSETS[offset];
      }
      if (targetLang === 'as' && offset === 0x30) {
        out += 'ৰ';
        continue;
      }
      if (targetLang === 'pa' && offset === 0x02) {
        out += 'ੰ';
        continue;
      }
      // Map Devanagari short e/o if absent in target (e.g. hi 0x0f -> e, kn/te 0x0e/0x0f)
      if ((targetLang === 'kn' || targetLang === 'te' || targetLang === 'ml' || targetLang === 'ta') && (offset === 0x0f || offset === 0x13 || offset === 0x47 || offset === 0x4b)) {
        offset -= 1; // long E / O vowel aligns more naturally for names
      }
      out += String.fromCharCode(dstBase + offset);
    } else {
      out += ch;
    }
  }
  return out;
}

function devanagariToUrdu(devaStr) {
  let out = '';
  const consSet = new Set(Object.keys(URDU_CONSONANT_MAP));
  for (let i = 0; i < devaStr.length; i += 1) {
    const ch = devaStr[i];
    if (URDU_CONSONANT_MAP[ch]) {
      out += URDU_CONSONANT_MAP[ch];
      continue;
    }
    if (URDU_VOWEL_MAP[ch] !== undefined) {
      out += URDU_VOWEL_MAP[ch];
      continue;
    }
    if (consSet.has(ch)) {
      out += URDU_CONSONANT_MAP[ch];
    } else {
      out += ch;
    }
  }
  return out || devaStr;
}

function devanagariToLatin(devaStr) {
  let raw = '';
  const vowelsOrVirama = new Set(['ा', 'ि', 'ी', 'ु', 'ू', 'ृ', 'े', 'ै', 'ो', 'ौ', '्']);
  for (let i = 0; i < devaStr.length; i += 1) {
    const ch = devaStr[i];
    if (DEVA_TO_LATIN[ch] !== undefined) {
      raw += DEVA_TO_LATIN[ch];
      const next = devaStr[i + 1];
      const isConsonant = ch >= 'क' && ch <= 'ह';
      if (isConsonant && (!next || (!vowelsOrVirama.has(next) && i + 1 < devaStr.length - 1))) {
        raw += 'a';
      }
    } else {
      raw += ch;
    }
  }
  return raw ? raw.charAt(0).toUpperCase() + raw.slice(1) : devaStr;
}

function urduToLatin(urduStr) {
  const URDU_TO_LAT = {
    'ا': 'a', 'آ': 'aa', 'ب': 'b', 'پ': 'p', 'ت': 't', 'ٹ': 't', 'ث': 's', 'ج': 'j', 'چ': 'ch',
    'ح': 'h', 'خ': 'kh', 'د': 'd', 'ڈ': 'd', 'ذ': 'z', 'ر': 'r', 'ڑ': 'r', 'ز': 'z', 'س': 's',
    'ش': 'sh', 'ص': 's', 'ض': 'z', 'ط': 't', 'ظ': 'z', 'ع': 'a', 'غ': 'gh', 'ف': 'f', 'ق': 'q',
    'ک': 'k', 'گ': 'g', 'ل': 'l', 'م': 'm', 'ن': 'n', 'ں': 'n', 'و': 'o', 'ہ': 'h', 'ھ': 'h',
    'ئ': 'e', 'ی': 'i', 'ے': 'e'
  };
  let out = '';
  for (const ch of urduStr) {
    out += URDU_TO_LAT[ch] ?? ch;
  }
  return out ? out.charAt(0).toUpperCase() + out.slice(1) : urduStr;
}

function transliterateWord(token, targetLang) {
  if (!token) return token;

  // Preserve initials like "R." or single letters gracefully
  if (/^[A-Za-z]\.$/.test(token)) {
    const baseLetter = token[0];
    const deva = latinWordToDevanagari(baseLetter);
    if (targetLang === 'en') return token;
    if (targetLang === 'ur') return `${devanagariToUrdu(deva)}.`;
    return `${devanagariToTargetIndic(deva, targetLang)}.`;
  }

  // Pure numbers, whitespace, symbols, or punctuation stay intact (allow Unicode letters through)
  if (/^[\d\s\p{P}\p{S}_]+$/u.test(token)) return token;

  const cleanLower = token.toLowerCase();
  if (KNOWN_NAME_LEXICON[cleanLower]?.[targetLang]) {
    return KNOWN_NAME_LEXICON[cleanLower][targetLang];
  }

  // Check if source token matches any non-English entry in KNOWN_NAME_LEXICON (e.g., user typed रमेश or ಜೋಯೆಲ್)
  for (const entry of Object.values(KNOWN_NAME_LEXICON)) {
    if (Object.values(entry).some((val) => val === token)) {
      return entry[targetLang] || token;
    }
  }

  const srcLang = detectIndicBlockLang(token);
  if (srcLang === targetLang) return token;

  // Source is Urdu -> bridge via Latin
  if (srcLang === 'ur') {
    const lat = urduToLatin(token);
    if (targetLang === 'en') return lat;
    const deva = latinWordToDevanagari(lat);
    return devanagariToTargetIndic(deva, targetLang);
  }

  // Source is Indic Brahmic
  if (srcLang !== 'en') {
    const deva = normalizeIndicToDevanagari(token, srcLang);
    if (targetLang === 'en') return devanagariToLatin(deva);
    if (targetLang === 'ur') return devanagariToUrdu(deva);
    return devanagariToTargetIndic(deva, targetLang);
  }

  // Source is Latin
  if (targetLang === 'en') return token;
  const deva = latinWordToDevanagari(token);
  if (targetLang === 'ur') return devanagariToUrdu(deva);
  return devanagariToTargetIndic(deva, targetLang);
}

/**
 * Pure deterministic display transliteration of farmer name into the selected UI language.
 * Never alters original stored DB User.name or account credentials.
 */
export function getLocalizedFarmerName(originalName, langCode = 'en', customOverrides = null) {
  if (!originalName || typeof originalName !== 'string') return '';
  const trimmed = originalName.trim();
  if (!trimmed) return '';

  const lang = ALL_LANGS.includes((langCode || 'en').toLowerCase()) ? langCode.toLowerCase() : 'en';
  const overrideName = customOverrides && typeof customOverrides === 'object' ? (customOverrides[lang] || '').trim() : '';
  if (overrideName) return overrideName;

  const cacheKey = `${trimmed}::${lang}`;
  if (TRANSLIT_CACHE.has(cacheKey)) {
    return TRANSLIT_CACHE.get(cacheKey);
  }

  // Split preserving whitespace & hyphens safely
  const parts = trimmed.split(/(\s+|-)/);
  const translated = parts
    .map((part) => {
      if (!part || /^\s+$/.test(part) || part === '-') return part;
      return transliterateWord(part, lang);
    })
    .join('');

  if (TRANSLIT_CACHE.size >= MAX_CACHE_ENTRIES) {
    const oldestKey = TRANSLIT_CACHE.keys().next().value;
    TRANSLIT_CACHE.delete(oldestKey);
  }
  TRANSLIT_CACHE.set(cacheKey, translated || trimmed);
  return translated || trimmed;
}

export function getFarmerNameOverrides(userId) {
  if (!userId || typeof window === 'undefined' || !window.localStorage) return {};
  try {
    const raw = window.localStorage.getItem(`agriscan_name_overrides_${userId}`);
    return raw ? JSON.parse(raw) : {};
  } catch (_) {
    return {};
  }
}

export function saveFarmerNameOverride(userId, langCode, customSpelling) {
  if (!userId || !langCode || typeof window === 'undefined' || !window.localStorage) return {};
  const existing = getFarmerNameOverrides(userId);
  const cleaned = (customSpelling || '').trim();
  if (cleaned) {
    existing[langCode] = cleaned;
  } else {
    delete existing[langCode];
  }
  try {
    window.localStorage.setItem(`agriscan_name_overrides_${userId}`, JSON.stringify(existing));
  } catch (_) {}
  return { ...existing };
}
