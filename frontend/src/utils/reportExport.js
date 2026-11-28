/**
 * AgriScan Cross-Platform Report PDF Export & Native Android Share Helper
 * - Web browsers: preserves browser Print / Save as PDF + Web Share API / Share modal.
 * - Capacitor Android: uses native AgriScanReport plugin (Unicode WebView -> A4 PdfDocument,
 *   MediaStore Downloads + private FileProvider URI sharing without broad storage permissions).
 */

import { getCropDisplayName } from './cropNames.js';
import { getLocalizedSeverityLabel } from './localizedData.js';
import { getSpeechPlatform } from './speech.js';

let _reportPluginCache = null;

async function getNativeReportPlugin() {
  if (_reportPluginCache) return _reportPluginCache;
  try {
    if (typeof window !== 'undefined' && window.Capacitor?.isNativePlatform?.()) {
      const { registerPlugin } = await import('@capacitor/core');
      _reportPluginCache = registerPlugin('AgriScanReport');
      return _reportPluginCache;
    }
  } catch (_) {}
  return null;
}

export function escapeHtml(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

/**
 * Normalizes a VideoCall assessment payload or Scan record into the unified shape
 * accepted by PrescriptionSlipModal, History detail modal, and Save Report API.
 */
export function buildUnifiedDiagnosisReport(rawData, opts = {}) {
  if (!rawData) return null;

  const shared = rawData.shared_diagnosis || {};
  const isSoil = rawData.scan_target === 'soil' || shared.scan_target === 'soil' || !!rawData.soil;
  const detectedCrop =
    rawData.detected_crop ||
    shared?.crop_identification?.name ||
    rawData.crop ||
    opts.selectedCrop ||
    (isSoil ? 'Farm Soil' : 'Unknown');

  const steps =
    (Array.isArray(rawData.treatment_steps) && rawData.treatment_steps.length > 0 && rawData.treatment_steps) ||
    (Array.isArray(rawData.organic_cures) && rawData.organic_cures.length > 0 && rawData.organic_cures) ||
    (Array.isArray(shared?.care?.steps) && shared.care.steps.length > 0 && shared.care.steps) ||
    (rawData.cure_recommendation
      ? [
          {
            step: 1,
            title: 'Agronomic Care Guidance',
            action: rawData.cure_recommendation,
            dosage: null,
            precaution: 'Consult your nearest Raitha Samparka Kendra (RSK) / KVK before chemical sprays.',
            description: 'Guidance recorded during AI Video Call assessment.',
            how_to_perform: 'Apply cleanly following standard label safety.',
            category: 'immediate',
            action_type: 'supportive'
          }
        ]
      : []);

  const chemicalSteps = Array.isArray(rawData.chemical_cures) ? rawData.chemical_cures : [];
  const observations =
    (Array.isArray(rawData.image_observations) && rawData.image_observations.length > 0 && rawData.image_observations) ||
    (Array.isArray(shared?.image_observations) && shared.image_observations) ||
    [];

  const differentials =
    (Array.isArray(rawData.differential_possibilities) && rawData.differential_possibilities) ||
    (Array.isArray(shared?.diagnosis?.alternatives) && shared.diagnosis.alternatives) ||
    [];

  const preventionArr = Array.isArray(shared?.care?.prevention) ? shared.care.prevention : [];
  const preventionTip =
    rawData.prevention_tip ||
    (preventionArr.length > 0 ? preventionArr.join(' ') : '') ||
    (isSoil
      ? 'Confirm exact soil pH, NPK, and EC via laboratory soil testing before heavy fertilizer dosing.'
      : 'Maintain proper field spacing, avoid overhead irrigation, and inspect canopies twice weekly.');

  const rawCondition =
    rawData.disease_name ||
    rawData.detected_pathogen ||
    shared?.diagnosis?.label ||
    (isSoil ? 'Visual Soil Condition Assessment' : `${detectedCrop} Visual Assessment`);

  const severity = rawData.severity || shared?.diagnosis?.severity || 'Provisional';
  const isHealthy = severity === 'Healthy' || String(rawCondition).toLowerCase().includes('healthy');

  const visScore =
    rawData.visual_severity_score ??
    shared?.visual_severity_score ??
    shared?.diagnosis?.severity_score ??
    (isSoil ? 0 : isHealthy ? 0 : 2);

  const visGrade =
    rawData.visual_severity_grade ||
    shared?.visual_severity_grade ||
    shared?.diagnosis?.severity_grade ||
    (isSoil ? 'Soil Check' : isHealthy ? '0/4' : '2/4');

  const visLabel =
    rawData.visual_severity_label ||
    shared?.visual_severity_label ||
    shared?.diagnosis?.severity_label ||
    (isSoil
      ? 'Visual Surface Observation'
      : isHealthy
      ? 'No obvious visible damage'
      : 'Moderate visible damage');

  const severityEvidence = rawData.severity_evidence || shared?.diagnosis?.severity_evidence || null;
  const timestamp = rawData.timestamp || rawData.created_at || new Date().toISOString();
  const scanId = rawData.scan_id || rawData.assessment_id || opts.assessmentId || `vc_${Date.now()}`;
  const previewImage = rawData.image_preview || rawData.image_url || opts.capturedImage || null;

  return {
    ...rawData,
    scan_id: scanId,
    assessment_id: rawData.assessment_id || opts.assessmentId || scanId,
    source_type: rawData.source_type || opts.sourceType || 'video_call',
    scan_target: isSoil ? 'soil' : 'leaf',
    crop: detectedCrop,
    detected_crop: detectedCrop,
    selected_crop: rawData.selected_crop || opts.selectedCrop || detectedCrop,
    disease_name: rawCondition,
    latin_name:
      rawData.latin_name ||
      (isSoil ? 'Pedological Visual Surface Inspection' : 'Provisional Foliar AI Screening'),
    confidence: typeof rawData.confidence === 'number' ? rawData.confidence : null,
    is_provisional: rawData.is_provisional ?? true,
    severity,
    visual_severity_score: visScore,
    visual_severity_grade: visGrade,
    visual_severity_label: visLabel,
    severity_evidence: severityEvidence,
    image_observations: observations,
    differential_possibilities: differentials,
    organic_cures: steps,
    chemical_cures: chemicalSteps,
    prevention_tip: preventionTip,
    provisional_notes:
      rawData.provisional_notes ||
      'Provisional AI screening from visual observation only; not a statutory or laboratory certification.',
    image_preview: previewImage,
    image_url: rawData.image_url || previewImage,
    spoken_response: rawData.spoken_response || '',
    soil: rawData.soil || shared?.soil || null,
    timestamp
  };
}

/**
 * Generates an offline-ready Unicode UTF-8 HTML document styled for A4 PDF generation on Android.
 */
export function buildReportHtmlDocument(diagnosis, { strings = {}, selectedLang = 'en', farmerName = 'Farmer', regionName = 'India' } = {}) {
  const isRtl = selectedLang === 'ur';
  const dirAttr = isRtl ? 'rtl' : 'ltr';
  const rxId = diagnosis?.scan_id || `AS-${Date.now().toString().slice(-6)}`;
  const dateStr = new Date(diagnosis?.timestamp || diagnosis?.created_at || Date.now()).toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  });

  const isSoil = diagnosis?.scan_target === 'soil' || !!diagnosis?.soil;
  const cropDisplay = getCropDisplayName(diagnosis?.crop || diagnosis?.detected_crop || 'Tomato', selectedLang);
  const sevLabel = getLocalizedSeverityLabel(diagnosis?.visual_severity_label || diagnosis?.severity || '', selectedLang);
  const specimenImage = diagnosis?.image_preview || diagnosis?.image_url || null;
  const observations = Array.isArray(diagnosis?.image_observations) ? diagnosis.image_observations : [];
  const differentials = Array.isArray(diagnosis?.differential_possibilities) ? diagnosis.differential_possibilities : [];
  const organicList = Array.isArray(diagnosis?.organic_cures) ? diagnosis.organic_cures : [];
  const chemicalList = Array.isArray(diagnosis?.chemical_cures) ? diagnosis.chemical_cures : [];

  const titleText = strings.report_title || 'AgriScan — AI-Generated Agricultural Assessment';
  const subText = strings.report_sub || 'Computer Vision Crop Pathology & Soil Management Field Advisory';
  const provBadge = strings.provisional_badge || 'PROVISIONAL AI ASSESSMENT • NOT A STATUTORY CERTIFICATE';
  const provNotice =
    strings.provisional_notice ||
    'This report is generated using computer vision analysis and agricultural extension guidelines. Confirm chemical interventions with your local RSK / KVK officer.';

  const stepsHtml = [...organicList, ...chemicalList]
    .map((item, idx) => {
      const isChem = idx >= organicList.length;
      const badge = isChem ? (strings.chemical_pill || 'Chemical') : (strings.organic_pill || 'Organic');
      return `
        <div class="step-card">
          <div class="step-head">
            <span class="badge">${escapeHtml(strings.step_label || 'Step')} ${idx + 1} • ${escapeHtml(badge)}</span>
            <strong>${escapeHtml(item.action || item.title || '')}</strong>
          </div>
          ${item.dosage ? `<p class="meta-line"><strong>${escapeHtml(strings.dosage_label || 'Dosage')}:</strong> ${escapeHtml(item.dosage)}</p>` : ''}
          ${item.description ? `<p class="meta-line">${escapeHtml(item.description)}</p>` : ''}
          ${item.precaution ? `<p class="meta-line warn"><strong>${escapeHtml(strings.precaution_label || 'Precaution')}:</strong> ${escapeHtml(item.precaution)}</p>` : ''}
        </div>
      `;
    })
    .join('');

  return `<!DOCTYPE html>
<html lang="${escapeHtml(selectedLang)}" dir="${dirAttr}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>${escapeHtml(titleText)}</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding: 24px 28px;
      background: #ffffff;
      color: #102418;
      font-family: system-ui, -apple-system, "Noto Sans", "Noto Sans Telugu", "Noto Sans Kannada", "Noto Sans Devanagari", "Noto Sans Tamil", "Noto Sans Malayalam", "Noto Sans Gujarati", "Noto Sans Gurmukhi", "Noto Sans Bengali", "Noto Sans Oriya", "Noto Naskh Arabic", sans-serif;
      font-size: 12.5px;
      line-height: 1.5;
    }
    .header {
      border-bottom: 2.5px solid #155e30;
      padding-bottom: 12px;
      margin-bottom: 14px;
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 12px;
    }
    .header h1 { margin: 0 0 4px; font-size: 18px; color: #0e3d1f; }
    .header p { margin: 0; font-size: 11px; color: #476051; }
    .meta-pill { font-size: 11px; text-align: ${isRtl ? 'left' : 'right'}; color: #1d3626; }
    .prov-box {
      background: #fff8e6;
      border: 1px solid #e6b84d;
      border-radius: 8px;
      padding: 10px 12px;
      margin-bottom: 14px;
    }
    .prov-badge { font-weight: 800; font-size: 10.5px; color: #8a5600; display: block; margin-bottom: 3px; }
    .section {
      border: 1px solid #dce6df;
      border-radius: 8px;
      padding: 12px 14px;
      margin-bottom: 12px;
      page-break-inside: avoid;
    }
    .section h2 {
      margin: 0 0 8px;
      font-size: 12px;
      color: #155e30;
      letter-spacing: 0.03em;
      text-transform: uppercase;
      border-bottom: 1px solid #ecf2ee;
      padding-bottom: 5px;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 8px 16px;
    }
    .kv-label { font-size: 10.5px; color: #5b7263; display: block; }
    .kv-val { font-size: 12.5px; font-weight: 700; color: #0f2618; }
    .diag-flex { display: flex; gap: 14px; align-items: flex-start; }
    .specimen-img {
      width: 140px;
      max-height: 140px;
      object-fit: cover;
      border-radius: 8px;
      border: 1px solid #c9d8cd;
      flex-shrink: 0;
    }
    .cond-title { font-size: 16px; font-weight: 800; color: #0b2d17; margin: 0 0 4px; }
    .cond-latin { font-style: italic; font-size: 11.5px; color: #526a5b; margin: 0 0 8px; }
    .sev-pill {
      display: inline-block;
      background: #eaf7ee;
      color: #135d2e;
      border: 1px solid #a9dcba;
      border-radius: 999px;
      padding: 3px 10px;
      font-weight: 700;
      font-size: 11px;
    }
    ul { margin: 6px 0 0; padding-${isRtl ? 'right' : 'left'}: 18px; }
    li { margin-bottom: 4px; }
    .step-card {
      border: 1px solid #e1ece4;
      background: #f8fbf9;
      border-radius: 6px;
      padding: 8px 10px;
      margin-bottom: 8px;
    }
    .step-head { margin-bottom: 4px; }
    .badge {
      display: inline-block;
      background: #dff4c5;
      color: #144d21;
      border-radius: 4px;
      padding: 1px 6px;
      font-size: 10px;
      font-weight: 700;
      margin-${isRtl ? 'left' : 'right'}: 6px;
    }
    .meta-line { margin: 2px 0; font-size: 11.5px; }
    .meta-line.warn { color: #7b4c00; }
    .footer {
      border-top: 1px solid #d5e2d8;
      padding-top: 10px;
      font-size: 10.5px;
      color: #4f6658;
      margin-top: 10px;
    }
  </style>
</head>
<body>
  <header class="header">
    <div>
      <h1>🌿 ${escapeHtml(titleText)}</h1>
      <p>${escapeHtml(subText)}</p>
    </div>
    <div class="meta-pill">
      <div><strong>${escapeHtml(strings.ref_id || 'Ref')}:</strong> ${escapeHtml(rxId)}</div>
      <div><strong>${escapeHtml(strings.date_label || 'Date')}:</strong> ${escapeHtml(dateStr)}</div>
    </div>
  </header>

  <div class="prov-box">
    <span class="prov-badge">${escapeHtml(provBadge)}</span>
    <div>${escapeHtml(provNotice)}</div>
  </div>

  <section class="section">
    <h2>${escapeHtml(strings.cultivator_info || 'Cultivator & Specimen Metadata')}</h2>
    <div class="grid">
      <div><span class="kv-label">${escapeHtml(strings.farmer_label || 'Cultivator')}</span><span class="kv-val">${escapeHtml(farmerName)}</span></div>
      <div><span class="kv-label">${escapeHtml(strings.location_label || 'Region')}</span><span class="kv-val">${escapeHtml(regionName)}</span></div>
      <div><span class="kv-label">${escapeHtml(strings.specimen_type_label || 'Specimen Type')}</span><span class="kv-val">${escapeHtml(isSoil ? (strings.soil_specimen || 'Farm Soil') : (strings.foliar_specimen || 'Plant Leaf / Foliage'))}</span></div>
      <div><span class="kv-label">${escapeHtml(strings.crop_label || 'Crop')}</span><span class="kv-val">${escapeHtml(cropDisplay)}</span></div>
    </div>
  </section>

  <section class="section">
    <h2>${escapeHtml(strings.diagnostic_summary || 'Visual Evidence & Provisional Condition')}</h2>
    <div class="diag-flex">
      ${specimenImage ? `<img class="specimen-img" src="${escapeHtml(specimenImage)}" alt="Specimen" />` : ''}
      <div>
        <div class="cond-title">${escapeHtml(diagnosis?.disease_name || 'Visual Assessment')}</div>
        <div class="cond-latin">${escapeHtml(diagnosis?.latin_name || '')}</div>
        <span class="sev-pill">${escapeHtml(strings.severity_grade || 'Severity')}: ${escapeHtml(diagnosis?.visual_severity_grade || '0/4')} ${sevLabel ? `— ${escapeHtml(sevLabel)}` : ''}</span>
        ${observations.length > 0 ? `<ul>${observations.map((o) => `<li>${escapeHtml(o)}</li>`).join('')}</ul>` : ''}
        ${differentials.length > 0 ? `<p class="meta-line" style="margin-top:6px;"><strong>${escapeHtml(strings.differential_label || 'Differential Possibilities')}:</strong> ${escapeHtml(differentials.join(', '))}</p>` : ''}
      </div>
    </div>
  </section>

  ${stepsHtml ? `<section class="section"><h2>${escapeHtml(strings.care_protocol || 'Recommended Care Steps')}</h2>${stepsHtml}</section>` : ''}

  <section class="section">
    <h2>${escapeHtml(strings.limitations_heading || 'Prevention & Scientific Limitations')}</h2>
    ${diagnosis?.prevention_tip ? `<p class="meta-line"><strong>${escapeHtml(strings.prevention_label || 'Prevention')}:</strong> ${escapeHtml(diagnosis.prevention_tip)}</p>` : ''}
    <p class="meta-line">${escapeHtml(strings.limitations_text || diagnosis?.provisional_notes || '')}</p>
  </section>

  <footer class="footer">
    <strong>${escapeHtml(strings.disclaimer_heading || 'Provisional Advisory Disclaimer')}:</strong>
    ${escapeHtml(strings.disclaimer_text || 'AgriScan provides AI agricultural decision support and does NOT issue statutory certification.')}
    <div style="margin-top:6px;">${escapeHtml(strings.brand_footer || 'AgriScan • AI-Powered Agriculture • 13 Languages')} • ${escapeHtml(rxId)}</div>
  </footer>
</body>
</html>`;
}

export async function exportReportPdfUniversal(diagnosis, contextMeta = {}, mode = 'save') {
  const platform = getSpeechPlatform();
  const isNative = platform === 'android_native' || (typeof window !== 'undefined' && window.Capacitor?.isNativePlatform?.());

  if (!isNative) {
    if (typeof window !== 'undefined' && typeof window.print === 'function') {
      window.print();
      return { ok: true, platform: 'web', mode: 'print' };
    }
    return { ok: false, platform: 'web', error: 'Print not supported' };
  }

  const plugin = await getNativeReportPlugin();
  if (!plugin || typeof plugin.exportPdf !== 'function') {
    return { ok: false, platform: 'android_native', error: 'AgriScanReport native plugin unavailable' };
  }

  const html = buildReportHtmlDocument(diagnosis, contextMeta);
  const rxId = (diagnosis?.scan_id || `AS_${Date.now()}`).replace(/[^a-zA-Z0-9_-]/g, '_');
  const fileName = `AgriScan_Report_${rxId}.pdf`;
  const title = contextMeta?.strings?.report_title || 'AgriScan Assessment Report';
  const shareText = contextMeta?.shareText || '';

  const res = await plugin.exportPdf({ html, fileName, title, mode, shareText });
  return { ok: true, platform: 'android_native', mode, ...res };
}

export async function shareReportUniversal(diagnosis, contextMeta = {}, shareText = '') {
  const isNative = getSpeechPlatform() === 'android_native' || (typeof window !== 'undefined' && window.Capacitor?.isNativePlatform?.());
  if (isNative) {
    try {
      return await exportReportPdfUniversal(diagnosis, { ...contextMeta, shareText }, 'share');
    } catch (_) {
      const plugin = await getNativeReportPlugin();
      if (plugin?.shareText) {
        await plugin.shareText({
          title: contextMeta?.strings?.report_title || 'AgriScan Assessment Summary',
          text: shareText
        });
        return { ok: true, platform: 'android_native', mode: 'text' };
      }
    }
  }

  if (typeof navigator !== 'undefined' && typeof navigator.share === 'function') {
    try {
      await navigator.share({
        title: contextMeta?.strings?.report_title || 'AgriScan Assessment Summary',
        text: shareText
      });
      return { ok: true, platform: 'web', mode: 'navigator_share' };
    } catch (err) {
      if (err?.name === 'AbortError') return { ok: false, cancelled: true };
    }
  }

  return { ok: false, platform: 'web', fallbackDialog: true };
}
