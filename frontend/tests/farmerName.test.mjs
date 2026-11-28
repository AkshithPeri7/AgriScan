import test from 'node:test';
import assert from 'node:assert/strict';
import { getLocalizedFarmerName } from '../src/utils/farmerName.js';

const ALL_13_LANGS = ['en', 'hi', 'kn', 'te', 'ta', 'ml', 'mr', 'gu', 'pa', 'bn', 'or', 'as', 'ur'];

test('transliterates Joel accurately across all 13 AgriScan languages without mutating original', () => {
  const original = 'Joel';
  const expected = {
    en: 'Joel',
    hi: 'जोएल',
    mr: 'जोएल',
    kn: 'ಜೋಯೆಲ್',
    te: 'జోయెల్',
    ta: 'ஜோயல்',
    ml: 'ജോയൽ',
    gu: 'જોએલ',
    pa: 'ਜੋਏਲ',
    bn: 'জোয়েল',
    as: 'জোয়েল',
    or: 'ଜୋଏଲ୍',
    ur: 'جوئل'
  };
  for (const lang of ALL_13_LANGS) {
    assert.equal(getLocalizedFarmerName(original, lang), expected[lang], `Failed for ${lang}`);
  }
  assert.equal(original, 'Joel');
});

test('transliterates pan-Indian names, initials, and unseen Latin names deterministically', () => {
  assert.equal(getLocalizedFarmerName('Ramesh Kumar', 'kn'), 'ರಮೇಶ್ ಕುಮಾರ್');
  assert.equal(getLocalizedFarmerName('Ramesh Kumar', 'hi'), 'रमेश कुमार');
  assert.equal(getLocalizedFarmerName('Ramesh Kumar', 'te'), 'రమేష్ కుమార్');
  assert.equal(getLocalizedFarmerName('R. Kumar', 'hi'), 'र. कुमार');
  const unseenHi = getLocalizedFarmerName('Basavaraj', 'hi');
  const unseenKn = getLocalizedFarmerName('Basavaraj', 'kn');
  assert.ok(/[\u0900-\u097F]/.test(unseenHi), `Expected Devanagari, got ${unseenHi}`);
  assert.ok(/[\u0C80-\u0CFF]/.test(unseenKn), `Expected Kannada, got ${unseenKn}`);
});

test('supports Indic-to-Indic, Indic-to-English, custom spelling overrides, and safe null handling', () => {
  assert.equal(getLocalizedFarmerName('रमेश', 'kn'), 'ರಮೇಶ್');
  assert.equal(getLocalizedFarmerName('ರಮೇಶ್', 'en'), 'Ramesh');
  assert.equal(getLocalizedFarmerName('Joel', 'kn', { kn: 'ಜೋಯಲ್Custom' }), 'ಜೋಯಲ್Custom');
  assert.equal(getLocalizedFarmerName('Guest Farmer', 'hi'), 'अतिथि किसान');
  assert.equal(getLocalizedFarmerName('', 'te'), '');
  assert.equal(getLocalizedFarmerName(null, 'kn'), '');
});
