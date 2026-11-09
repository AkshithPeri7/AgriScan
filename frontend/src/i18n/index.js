import { FALLBACK_LANGUAGES, FALLBACK_EN, FALLBACK_KN } from './fallback';
import { fetchTranslations } from '../api/client';

export { FALLBACK_LANGUAGES };

export async function getTranslationsForLang(langCode) {
  const code = (langCode || 'en').toLowerCase();
  try {
    const data = await fetchTranslations(code);
    if (data && data.app_title) {
      return data;
    }
  } catch (err) {
    console.warn(`[i18n] Failed to fetch translations from backend for ${code}, using fallback:`, err.message);
  }

  // Fallbacks
  if (code === 'kn') return FALLBACK_KN;
  return FALLBACK_EN;
}
