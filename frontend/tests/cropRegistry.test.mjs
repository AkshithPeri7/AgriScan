import test from 'node:test';
import assert from 'node:assert/strict';
import {
  CROP_REGISTRY,
  DASHBOARD_CROPS,
  ADDITIONAL_CROPS,
  resolveCanonicalCropName,
  getCropDisplayName
} from '../src/utils/cropRegistry.js';

const ALL_13_LANGS = ['en', 'hi', 'kn', 'te', 'ta', 'ml', 'mr', 'gu', 'pa', 'bn', 'or', 'as', 'ur'];

test('cropRegistry exposes exactly 8 core dashboard crops plus extended AgriScan planner crops', () => {
  assert.equal(DASHBOARD_CROPS.length, 8);
  const expectedCore = ['Tomato', 'Potato', 'Maize', 'Rice', 'Cotton', 'Chilli', 'Wheat', 'Sugarcane'];
  assert.deepEqual(
    DASHBOARD_CROPS.map((c) => c.name),
    expectedCore
  );
  assert.ok(ADDITIONAL_CROPS.length >= 9);
  assert.equal(CROP_REGISTRY.length, DASHBOARD_CROPS.length + ADDITIONAL_CROPS.length);
});

test('resolveCanonicalCropName handles aliases and Indian script names cleanly', () => {
  assert.equal(resolveCanonicalCropName('Corn'), 'Maize');
  assert.equal(resolveCanonicalCropName('Paddy (Rice)'), 'Rice');
  assert.equal(resolveCanonicalCropName('బంగాళాదుంప'), 'Potato');
  assert.equal(resolveCanonicalCropName('ಕಬ್ಬು'), 'Sugarcane');
  assert.equal(resolveCanonicalCropName('Ragi'), 'Finger Millet');
  assert.equal(resolveCanonicalCropName('UnknownWeedXYZ'), '');
});

test('all 8 dashboard crops localize across all 13 scripts cleanly', () => {
  for (const crop of DASHBOARD_CROPS) {
    assert.ok(crop.scientific, `${crop.name} missing scientific field`);
    for (const lang of ALL_13_LANGS) {
      const label = getCropDisplayName(crop.name, lang);
      assert.ok(label && label.length > 0, `Empty localization for ${crop.name} in ${lang}`);
    }
  }
});
