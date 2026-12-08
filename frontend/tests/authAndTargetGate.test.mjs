import test from 'node:test';
import assert from 'node:assert/strict';
import {
  resolveAuthStatus,
  getProtectedRouteDecision,
  clearAuthStorageKeepGuestQuota
} from '../src/utils/authState.js';
import { isAssessableVideoResult } from '../src/ai_chat_and_video/videoCallSession.js';

function createMemoryStorage(initial = {}) {
  const map = new Map(Object.entries(initial));
  return {
    getItem: (k) => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => map.set(k, String(v)),
    removeItem: (k) => map.delete(k),
    keys: () => Array.from(map.keys())
  };
}

test('Auth state stays public when logged out and never auto-enters Guest Mode', () => {
  const publicStatus = resolveAuthStatus(null, false);
  assert.equal(publicStatus, 'public');
  assert.equal(getProtectedRouteDecision(publicStatus), 'redirect_public');

  const initStatus = resolveAuthStatus(null, true);
  assert.equal(initStatus, 'initializing');
  assert.equal(getProtectedRouteDecision(initStatus), 'wait');
});

test('Auth state distinguishes explicit guest vs authenticated farmer cleanly', () => {
  const guestStatus = resolveAuthStatus({ id: null, isLoggedIn: true, isGuest: true }, false);
  assert.equal(guestStatus, 'guest');
  assert.equal(getProtectedRouteDecision(guestStatus), 'allow');

  const farmerStatus = resolveAuthStatus({ id: 7, isLoggedIn: true, isGuest: false, access_token: 'tok' }, false);
  assert.equal(farmerStatus, 'farmer');
  assert.equal(getProtectedRouteDecision(farmerStatus), 'allow');
});

test('Logout clears farmer/session credentials and pending reports while preserving guest quota ID', () => {
  const sess = createMemoryStorage({
    agriscan_session_active: '1',
    agriscan_session_lang_confirmed: '1',
    agriscan_farmer_session: '{"id":7}',
    agriscan_latest_diagnosis: '{"disease_name":"Early Blight"}',
    agriscan_pending_vc_report: '{"assessment_id":"vc_1"}',
    agriscan_lang_return_url: '/dashboard'
  });
  const loc = createMemoryStorage({
    agriscan_auth_user: '{"id":7,"access_token":"jwt"}',
    agriscan_farmer: '{"id":7}',
    agriscan_guest_session_id: 'gst_keep_me_across_logout'
  });

  clearAuthStorageKeepGuestQuota(sess, loc);

  assert.equal(sess.getItem('agriscan_farmer_session'), null);
  assert.equal(sess.getItem('agriscan_latest_diagnosis'), null);
  assert.equal(sess.getItem('agriscan_pending_vc_report'), null);
  assert.equal(sess.getItem('agriscan_lang_return_url'), null);
  assert.equal(loc.getItem('agriscan_auth_user'), null);
  assert.equal(loc.getItem('agriscan_guest_session_id'), 'gst_keep_me_across_logout');
});

test('VideoCall assessment gate blocks no_target, unclear uncertain, and Unknown Plant non-assessments', () => {
  assert.equal(
    isAssessableVideoResult({
      status: 'no_target',
      detected_pathogen: 'No Plant or Soil Detected',
      visual_severity_score: null,
      visual_severity_grade: 'Not assessable'
    }),
    false
  );

  assert.equal(
    isAssessableVideoResult({
      status: 'uncertain',
      detected_pathogen: 'Target Unclear',
      visual_severity_score: null,
      visual_severity_grade: 'Not assessable',
      scan_target: 'leaf'
    }),
    false
  );

  assert.equal(
    isAssessableVideoResult({
      status: 'unavailable',
      detected_pathogen: 'AI Diagnosis Not Configured'
    }),
    false
  );

  // Genuine soil scan is assessable even without leaf numeric severity score
  assert.equal(
    isAssessableVideoResult({
      status: 'success',
      detected_pathogen: 'Soil Surface Inspection',
      scan_target: 'soil',
      visual_severity_score: null,
      visual_severity_grade: 'Not assessable'
    }),
    true
  );

  // Genuine plant leaf scan (healthy 0/4 or provisional 2/4) is assessable
  assert.equal(
    isAssessableVideoResult({
      status: 'success',
      detected_pathogen: 'Healthy Foliage',
      detected_crop: 'Tomato',
      scan_target: 'leaf',
      visual_severity_score: 0,
      visual_severity_grade: '0/4'
    }),
    true
  );
  assert.equal(
    isAssessableVideoResult({
      status: 'uncertain',
      detected_pathogen: 'Suspected Visible abnormality detected — cause uncertain',
      detected_crop: 'Unknown Plant',
      scan_target: 'leaf',
      visual_severity_score: 2,
      visual_severity_grade: '2/4'
    }),
    true
  );
});
