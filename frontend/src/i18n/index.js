import as from './locales/as.json';
import bn from './locales/bn.json';
import en from './locales/en.json';
import gu from './locales/gu.json';
import hi from './locales/hi.json';
import kn from './locales/kn.json';
import ml from './locales/ml.json';
import mr from './locales/mr.json';
import or_lang from './locales/or.json';
import pa from './locales/pa.json';
import ta from './locales/ta.json';
import te from './locales/te.json';
import ur from './locales/ur.json';
import { FALLBACK_LANGUAGES } from './fallback';
import { fetchTranslations } from '../api/client';

export { FALLBACK_LANGUAGES };

export const BUNDLED_TRANSLATIONS = {
  as,
  bn,
  en,
  gu,
  hi,
  kn,
  ml,
  mr,
  or: or_lang,
  pa,
  ta,
  te,
  ur
};

export function getBundledTranslations(langCode) {
  const code = (langCode || 'en').toLowerCase().trim();
  return BUNDLED_TRANSLATIONS[code] || BUNDLED_TRANSLATIONS['en'];
}

export async function getTranslationsForLang(langCode) {
  const code = (langCode || 'en').toLowerCase().trim();
  const bundled = getBundledTranslations(code);

  try {
    const data = await fetchTranslations(code);
    if (data && data.app_title) {
      return { ...bundled, ...data };
    }
  } catch (err) {
    console.warn(`[i18n] Backend translation fetch for ${code} fallback to bundled catalog:`, err.message);
  }

  return bundled;
}
