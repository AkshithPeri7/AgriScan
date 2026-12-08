/**
 * Canonical visual severity formatting shared across Diagnose, ConfidenceRing, and PrescriptionSlipModal.
 * Guarantees unassessable scans never pair with contradictory mild/moderate/high pills.
 */

export function parseVisualSeverityScore(score) {
  if (score === null || score === undefined || score === '') return null;
  const n = Number(score);
  return Number.isNaN(n) ? null : n;
}

export function isSeverityUnassessable(diagnosis = {}, isHealthy = false) {
  if (isHealthy) return false;
  const parsedScore = parseVisualSeverityScore(diagnosis.visual_severity_score);
  const gradeText = String(diagnosis.visual_severity_grade || '').toLowerCase().trim();
  const sevText = String(diagnosis.severity || '').toLowerCase().trim();
  return parsedScore === null || gradeText === 'not assessable' || sevText === 'not assessable';
}

export function formatSeverityPill(diagnosis = {}, t = {}, isHealthy = false) {
  if (isHealthy) {
    return {
      badgeClass: 'badge-green',
      text: t.healthy_status || 'Healthy Plant',
      isUnassessable: false,
      score: 0
    };
  }
  const parsedScore = parseVisualSeverityScore(diagnosis.visual_severity_score);
  const unassessable = isSeverityUnassessable(diagnosis, false);
  if (unassessable) {
    return {
      badgeClass: 'badge-neutral',
      text: t.not_assessable || 'Not Assessable',
      isUnassessable: true,
      score: null
    };
  }
  const sevKey =
    parsedScore === 1
      ? 'low'
      : parsedScore === 2
      ? 'medium'
      : parsedScore >= 3
      ? 'high'
      : String(diagnosis.severity || 'medium').toLowerCase();
  const sevLabel = t[`severity_${sevKey}`] || diagnosis.severity || 'Moderate';
  const gradePrefix = diagnosis.visual_severity_grade || `${parsedScore}/4`;
  const badgeClass =
    parsedScore >= 3 || diagnosis.severity === 'High'
      ? 'badge-rust'
      : parsedScore === 2 || diagnosis.severity === 'Medium'
      ? 'badge-gold'
      : 'badge-green';
  return {
    badgeClass,
    text: `${gradePrefix} • ${sevLabel} (${t.provisional_badge || 'Provisional'})`,
    isUnassessable: false,
    score: parsedScore
  };
}

export function normalizeCanonicalCropFilter(scan = {}, targetFilter = 'ALL') {
  if (!targetFilter || targetFilter === 'ALL') return true;
  const rawCanon = String(
    scan.canonical_crop ||
    scan.detected_crop ||
    scan.crop_name ||
    ''
  )
    .replace(/\s*\([^)]*\)\s*/g, '')
    .trim()
    .toLowerCase();
  return rawCanon === String(targetFilter).trim().toLowerCase();
}

export function mergePreservingToken(prevUser, updatedData) {
  const preservedToken = updatedData?.access_token || prevUser?.access_token || null;
  return {
    ...prevUser,
    ...updatedData,
    access_token: preservedToken
  };
}
