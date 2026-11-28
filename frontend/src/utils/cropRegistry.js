// ============================================================================
// AgriScan Centralized Frontend Crop Registry
// Synchronized with backend/app/services/crop_registry.py
// ============================================================================
import { CROP_NAMES_I18N, getCropDisplayName } from './cropNames.js';

export const CROP_REGISTRY = [
  // ── 8 Core Dashboard Crops (Dedicated Reference Support) ─────────────────
  {
    id: 'tomato',
    name: 'Tomato',
    scientificName: 'Solanum lycopersicum',
    icon: '🍅',
    isDashboardCrop: true,
    supportTier: 'dedicated_reference',
    sampleKey: 'tomato_blight',
    aliases: ['tomato', 'solanum lycopersicum', 'tamatar']
  },
  {
    id: 'potato',
    name: 'Potato',
    scientificName: 'Solanum tuberosum',
    icon: '🥔',
    isDashboardCrop: true,
    supportTier: 'dedicated_reference',
    sampleKey: 'potato_late_blight',
    aliases: ['potato', 'solanum tuberosum', 'aloo']
  },
  {
    id: 'maize',
    name: 'Maize',
    scientificName: 'Zea mays',
    icon: '🌽',
    isDashboardCrop: true,
    supportTier: 'dedicated_reference',
    sampleKey: 'maize_turcicum',
    aliases: ['maize', 'corn', 'zea mays', 'maize (corn)']
  },
  {
    id: 'rice',
    name: 'Rice',
    scientificName: 'Oryza sativa',
    icon: '🌾',
    isDashboardCrop: true,
    supportTier: 'dedicated_reference',
    sampleKey: 'rice_blast',
    aliases: ['rice', 'paddy', 'paddy (rice)', 'oryza sativa']
  },
  {
    id: 'cotton',
    name: 'Cotton',
    scientificName: 'Gossypium hirsutum',
    icon: '☁️',
    isDashboardCrop: true,
    supportTier: 'dedicated_reference',
    sampleKey: 'cotton_bacterial_blight',
    aliases: ['cotton', 'gossypium hirsutum', 'kapas']
  },
  {
    id: 'chilli',
    name: 'Chilli',
    scientificName: 'Capsicum annuum',
    icon: '🌶️',
    isDashboardCrop: true,
    supportTier: 'dedicated_reference',
    sampleKey: 'chilli_anthracnose',
    aliases: ['chilli', 'chili', 'pepper', 'pepper bell', 'capsicum annuum']
  },
  {
    id: 'wheat',
    name: 'Wheat',
    scientificName: 'Triticum aestivum',
    icon: '🌾',
    isDashboardCrop: true,
    supportTier: 'dedicated_reference',
    sampleKey: 'wheat_yellow_rust',
    aliases: ['wheat', 'triticum aestivum', 'gehun']
  },
  {
    id: 'sugarcane',
    name: 'Sugarcane',
    scientificName: 'Saccharum officinarum',
    icon: '🎋',
    isDashboardCrop: true,
    supportTier: 'dedicated_reference',
    sampleKey: 'sugarcane_red_rot',
    aliases: ['sugarcane', 'sugar cane', 'saccharum officinarum', 'ganna']
  },
  // ── 9 Extended Crop Planner / Seasonal Crops ─────────────────────────────
  {
    id: 'chickpea',
    name: 'Chickpea',
    scientificName: 'Cicer arietinum',
    icon: '🫘',
    isDashboardCrop: false,
    supportTier: 'extended_reference',
    aliases: ['chickpea', 'bengal gram', 'chana', 'chickpea (bengal gram / chana)']
  },
  {
    id: 'finger_millet',
    name: 'Finger Millet',
    scientificName: 'Eleusine coracana',
    icon: '🌾',
    isDashboardCrop: false,
    supportTier: 'extended_reference',
    aliases: ['finger millet', 'ragi', 'finger millet (ragi)']
  },
  {
    id: 'groundnut',
    name: 'Groundnut',
    scientificName: 'Arachis hypogaea',
    icon: '🥜',
    isDashboardCrop: false,
    supportTier: 'extended_reference',
    aliases: ['groundnut', 'peanut', 'groundnut (peanut)']
  },
  {
    id: 'mustard',
    name: 'Mustard',
    scientificName: 'Brassica juncea',
    icon: '🌼',
    isDashboardCrop: false,
    supportTier: 'extended_reference',
    aliases: ['mustard', 'sarson', 'mustard (sarson)']
  },
  {
    id: 'soybean',
    name: 'Soybean',
    scientificName: 'Glycine max',
    icon: '🌱',
    isDashboardCrop: false,
    supportTier: 'extended_reference',
    aliases: ['soybean', 'soya', 'glycine max']
  },
  {
    id: 'pearl_millet',
    name: 'Pearl Millet',
    scientificName: 'Pennisetum glaucum',
    icon: '🌾',
    isDashboardCrop: false,
    supportTier: 'extended_reference',
    aliases: ['pearl millet', 'bajra', 'pearl millet (bajra)']
  },
  {
    id: 'pigeonpea',
    name: 'Pigeonpea',
    scientificName: 'Cajanus cajan',
    icon: '🫛',
    isDashboardCrop: false,
    supportTier: 'extended_reference',
    aliases: ['pigeonpea', 'arhar', 'tur', 'red gram', 'pigeonpea (red gram / arhar / tur)']
  },
  {
    id: 'onion',
    name: 'Onion',
    scientificName: 'Allium cepa',
    icon: '🧅',
    isDashboardCrop: false,
    supportTier: 'extended_reference',
    aliases: ['onion', 'allium cepa', 'pyaz']
  },
  {
    id: 'watermelon',
    name: 'Watermelon',
    scientificName: 'Citrullus lanatus',
    icon: '🍉',
    isDashboardCrop: false,
    supportTier: 'extended_reference',
    aliases: ['watermelon', 'citrullus lanatus', 'tarbooj']
  }
];

export const DASHBOARD_CROPS = CROP_REGISTRY.filter((c) => c.isDashboardCrop).map((c) => ({
  id: c.name,
  key: c.id,
  name: c.name,
  scientific: c.scientificName,
  scientificName: c.scientificName,
  icon: c.name === 'Cotton' ? '🌱' : c.icon,
  isDashboardCrop: true,
  supportTier: c.supportTier
}));

export const ADDITIONAL_CROPS = CROP_REGISTRY.filter((c) => !c.isDashboardCrop);

export const ALL_REGISTERED_CROP_NAMES = CROP_REGISTRY.map((c) => c.name);

export function resolveCanonicalCropName(rawName) {
  if (!rawName || typeof rawName !== 'string') return '';
  const cleaned = rawName.trim();
  const base = cleaned.replace(/\s*\([^)]*\)\s*/g, '').trim();
  const lower = cleaned.toLowerCase();
  const lowerBase = base.toLowerCase();

  for (const crop of CROP_REGISTRY) {
    if (crop.name.toLowerCase() === lower || crop.name.toLowerCase() === lowerBase) {
      return crop.name;
    }
    if (crop.id === lower || (crop.aliases || []).some((a) => a === lower || a === lowerBase)) {
      return crop.name;
    }
    const i18nMap = CROP_NAMES_I18N[crop.name] || {};
    if (Object.values(i18nMap).some((val) => val && (val.toLowerCase() === lower || val.toLowerCase() === lowerBase))) {
      return crop.name;
    }
  }
  return '';
}

export function getCropMetadata(rawName) {
  const canon = resolveCanonicalCropName(rawName);
  if (!canon) return null;
  return CROP_REGISTRY.find((c) => c.name === canon) || null;
}

export { getCropDisplayName, CROP_NAMES_I18N };
