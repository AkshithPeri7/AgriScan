import test from 'node:test';
import assert from 'node:assert/strict';
import {
  parseVisualSeverityScore,
  isSeverityUnassessable,
  formatSeverityPill,
  normalizeCanonicalCropFilter,
  mergePreservingToken
} from '../src/utils/severityFormat.js';

test('Severity helpers never pair Not assessable with Medium', () => {
  const pill = formatSeverityPill(
    {
      visual_severity_score: null,
      visual_severity_grade: 'Not assessable',
      severity: 'Medium'
    },
    {},
    false
  );
  assert.equal(pill.isUnassessable, true);
  assert.equal(pill.badgeClass, 'badge-neutral');
  assert.equal(pill.text, 'Not Assessable');
  assert.equal(pill.text.includes('Medium'), false);
});

test('Severity helpers format visible 2/4 abnormality cleanly even with provisional diagnosis', () => {
  const pill = formatSeverityPill(
    {
      visual_severity_score: 2,
      visual_severity_grade: '2/4',
      severity: 'Medium'
    },
    { severity_medium: 'Moderate', provisional_badge: 'Provisional' },
    false
  );
  assert.equal(pill.isUnassessable, false);
  assert.equal(pill.badgeClass, 'badge-gold');
  assert.equal(pill.text, '2/4 • Moderate (Provisional)');
});

test('parseVisualSeverityScore rejects empty/null without coercing to 0', () => {
  assert.equal(parseVisualSeverityScore(null), null);
  assert.equal(parseVisualSeverityScore(undefined), null);
  assert.equal(parseVisualSeverityScore(''), null);
  assert.equal(parseVisualSeverityScore(0), 0);
  assert.equal(isSeverityUnassessable({ visual_severity_score: null, severity: 'Medium' }, false), true);
  assert.equal(isSeverityUnassessable({ visual_severity_score: 0, severity: 'Healthy' }, true), false);
});

test('History crop filter matches parenthesized and unverified crop labels canonically', () => {
  assert.equal(normalizeCanonicalCropFilter({ crop_name: 'Tomato (Unverified)' }, 'Tomato'), true);
  assert.equal(normalizeCanonicalCropFilter({ canonical_crop: 'Tomato', crop_name: 'टमाटर' }, 'Tomato'), true);
  assert.equal(normalizeCanonicalCropFilter({ crop_name: 'Potato' }, 'Tomato'), false);
  assert.equal(normalizeCanonicalCropFilter({ crop_name: 'Potato' }, 'ALL'), true);
});

test('mergePreservingToken keeps access_token when profile endpoint returns access_token=null', () => {
  const prev = { id: 7, name: 'Farmer', access_token: 'signed.jwt.token', total_scans_completed: 11 };
  const merged = mergePreservingToken(prev, { id: 7, access_token: null, total_scans_completed: 12 });
  assert.equal(merged.access_token, 'signed.jwt.token');
  assert.equal(merged.total_scans_completed, 12);
});
