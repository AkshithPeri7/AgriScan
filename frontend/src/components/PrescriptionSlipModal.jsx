import React, { useRef, useState } from 'react';
import { 
  Printer, 
  Share2, 
  X, 
  AlertTriangle,
  FileCheck,
  Check,
  Copy,
  ZoomIn,
  ZoomOut,
  ExternalLink,
  ShieldCheck,
  Leaf,
  Sprout
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { getCropDisplayName } from '../utils/cropNames';
import { getLocalizedSeverityLabel } from '../utils/localizedData';
import { exportReportPdfUniversal, shareReportUniversal } from '../utils/reportExport';
import { getSpeechPlatform } from '../utils/speech';
import './PrescriptionSlipModal.css';

// Full 13-Language Dictionary for Agricultural Assessment Report
const REPORT_I18N = {
  en: {
    report_title: 'AgriScan — AI-Generated Agricultural Assessment',
    report_sub: 'Computer Vision Crop Pathology & Soil Management Field Advisory',
    ref_id: 'Assessment Ref',
    date_label: 'Date & Time',
    provisional_badge: 'PROVISIONAL AI ASSESSMENT • NOT A STATUTORY CERTIFICATE',
    provisional_notice: 'This report is generated using computerized image-based foliar analysis and agricultural extension principles. Results are provisional and intended for field management planning. Verify with a qualified agricultural officer (RSK / KVK) before making intensive chemical interventions.',
    cultivator_info: 'CULTIVATOR & SPECIMEN METADATA',
    farmer_label: 'Cultivator',
    location_label: 'RSK Region / District',
    specimen_type_label: 'Specimen Type',
    crop_label: 'Crop Under Care',
    foliar_specimen: 'Foliar Leaf Pathology Inspection',
    soil_specimen: 'Farm Soil Structure Analysis',
    diagnostic_summary: 'VISUAL SCAN EVIDENCE & SUSPECTED CONDITION',
    specimen_photo: 'Captured Field Specimen',
    suspected_condition: 'Suspected Condition (Provisional)',
    botanical_name: 'Botanical / Specimen Classification',
    severity_grade: 'Visual Severity Grade',
    confidence_label: 'Foliar Match Confidence',
    provisional_match: 'Provisional Match',
    provisional_assessment: 'Provisional Assessment',
    observations_heading: 'Visible Symptoms Observed in Photograph',
    detailed_findings: 'DETAILED DIAGNOSTIC FINDINGS & PATHOLOGICAL CONTEXT',
    limitations_heading: 'Diagnostic Uncertainty & Field Limitations',
    limitations_text: 'Visual symptoms can superficially resemble other foliar blights or nutritional deficiencies in early phases. Physical leaf testing or laboratory culturing is recommended for high-value seed crops.',
    care_protocol: 'RECOMMENDED PHYTOSANITARY & CULTURAL CARE STEPS',
    healthy_heading: 'HEALTHY CROP MAINTENANCE GUIDANCE',
    healthy_desc: 'No active phytopathogen or necrotic damage detected. Focus on preventative agronomic practices to sustain crop vigour.',
    healthy_step_1: 'Maintain scheduled drip or furrow irrigation avoiding standing water.',
    healthy_step_2: 'Inspect lower leaf canopies twice weekly for early signs of pest or fungal pressure.',
    healthy_step_3: 'Apply well-decomposed organic farmyard manure or neem cake to foster beneficial soil microflora.',
    step_label: 'Step',
    remedy_label: 'Recommended Measure / Active Ingredient',
    dosage_label: 'Indicative Dosage',
    label_warning: 'Always check and strictly adhere to product label instructions.',
    purpose_label: 'Agronomic Purpose',
    precaution_label: 'Safety & Environmental Precaution',
    organic_pill: 'Organic / Bio-control',
    chemical_pill: 'Chemical Treatment',
    guidelines_heading: 'RESPONSIBLE FIELD APPLICATION & SAFETY CHECKLIST',
    guide_1: 'Use clean water (pH 6.5 – 7.0). Avoid muddy water which may neutralize active ingredients.',
    guide_2: 'Calibrate spray equipment and nozzles to achieve uniform foliar coverage without excessive runoff.',
    guide_3: 'Observe Pre-Harvest Intervals (PHI) before final produce harvesting.',
    guide_4: 'Wear protective clothing (gloves, mask, eye protection) when mixing and applying treatments.',
    disclaimer_heading: 'REGULATORY & AGRONOMIC DISCLAIMER',
    disclaimer_text: 'AgriScan is an AI decision-support system designed for agrarian extension education. This document does NOT constitute an official phytosanitary certificate, statutory regulatory quarantine clearance, or licensed prescription. Consult your nearest Raitha Samparka Kendra (RSK) or Krishi Vigyan Kendra (KVK) for authoritative field verification.',
    print_pdf_btn: 'Print / Save as PDF',
    share_btn: 'Share Summary',
    close_btn: 'Close',
    zoom_in: 'Zoom In',
    zoom_out: 'Zoom Out',
    share_dialog_title: 'Share Agricultural Assessment Summary',
    share_dialog_desc: 'Review the advisory text before sharing. No personal passwords or sensitive credentials will be shared.',
    share_whatsapp: 'Share via WhatsApp',
    copy_clipboard: 'Copy to Clipboard',
    copied: 'Copied to Clipboard!',
    cancel: 'Cancel'
  },
  hi: {
    report_title: 'एग्रीस्कैन — एआई-जनित कृषि मूल्यांकन रिपोर्ट',
    report_sub: 'कंप्यूटर विज़न फसल रोग एवं मृदा प्रबंधन क्षेत्रीय परामर्श',
    ref_id: 'मूल्यांकन संदर्भ',
    date_label: 'दिनांक एवं समय',
    provisional_badge: 'अनंतिम एआई मूल्यांकन • यह वैधानिक प्रमाण पत्र नहीं है',
    provisional_notice: 'यह रिपोर्ट छवि-आधारित एआई विश्लेषण एवं कृषि विस्तार सिद्धांतों से तैयार की गई है। परिणाम अनंतिम हैं और केवल क्षेत्रीय प्रबंधन योजना के लिए हैं। किसी भी गहन रासायनिक उपचार से पूर्व स्थानीय कृषि अधिकारी (आरएसके / केवीके) से पुष्टि करें।',
    cultivator_info: 'कृषक एवं नमूना विवरण',
    farmer_label: 'कृषक का नाम',
    location_label: 'क्षेत्र / जिला',
    specimen_type_label: 'नमूने का प्रकार',
    crop_label: 'फसल',
    foliar_specimen: 'पत्ती रोग निरीक्षण',
    soil_specimen: 'खेत की मिट्टी संरचना विश्लेषण',
    diagnostic_summary: 'दृश्य स्कैन साक्ष्य एवं संदिग्ध स्थिति',
    specimen_photo: 'कैप्चर किया गया खेत नमूना',
    suspected_condition: 'संदिग्ध स्थिति (अनंतिम)',
    botanical_name: 'वानस्पतिक / रोगजनक वर्गीकरण',
    severity_grade: 'दृश्य गंभीरता ग्रेड',
    confidence_label: 'एआई मिलान सटीकता',
    provisional_match: 'अनंतिम मिलान',
    provisional_assessment: 'अनंतिम मूल्यांकन',
    observations_heading: 'तस्वीर में देखे गए दृश्य लक्षण',
    detailed_findings: 'विस्तृत नैदानिक निष्कर्ष एवं रोग संदर्भ',
    limitations_heading: 'नैदानिक अनिश्चितता एवं क्षेत्रीय सीमाएं',
    limitations_text: 'प्रारंभिक अवस्था में दृश्य लक्षण अन्य झुलसा रोगों या पोषक तत्वों की कमी जैसे लग सकते हैं। उच्च-मूल्य बीज फसलों के लिए भौतिक प्रयोगशाला परीक्षण की सलाह दी जाती है।',
    care_protocol: 'अनुशंसित पादप-स्वास्थ्य एवं कृषि देखभाल कदम',
    healthy_heading: 'स्वस्थ फसल रखरखाव मार्गदर्शन',
    healthy_desc: 'कोई सक्रिय रोगजनक या क्षति नहीं पाई गई। फसल के निरंतर स्वास्थ्य के लिए निवारक कृषि विधियों पर ध्यान दें।',
    healthy_step_1: 'नियमित सिंचाई बनाए रखें और खेत में जलभराव न होने दें।',
    healthy_step_2: 'कीट या फफूंद के शुरुआती संकेतों के लिए सप्ताह में दो बार पत्तियों का निरीक्षण करें।',
    healthy_step_3: 'मिट्टी के सूक्ष्मजीवों को बढ़ावा देने के लिए अच्छी सड़ी गोबर की खाद या नीम की खली डालें।',
    step_label: 'कदम',
    remedy_label: 'अनुशंसित उपाय / सक्रिय घटक',
    dosage_label: 'संकेतात्मक मात्रा',
    label_warning: 'उत्पाद लेबल पर दिए गए निर्देशों की हमेशा जांच करें और उनका पालन करें।',
    purpose_label: 'कृषि उद्देश्य',
    precaution_label: 'सुरक्षा एवं पर्यावरणीय सावधानी',
    organic_pill: 'जैविक / बायो-कंट्रोल',
    chemical_pill: 'रासायनिक उपचार',
    guidelines_heading: 'जिम्मेदार छिड़काव एवं सुरक्षा चेकलिस्ट',
    guide_1: 'साफ पानी (pH 6.5 – 7.0) का उपयोग करें। गंदले पानी से बचें जो सक्रिय घटकों को निष्क्रिय कर सकता है।',
    guide_2: 'समान पत्तियों के फैलाव के लिए स्प्रे उपकरणों को ठीक से कैलिब्रेट करें।',
    guide_3: 'अंतिम तुड़ाई से पहले प्री-हार्वेस्ट इंटरवल (PHI) का अनिवार्य रूप से पालन करें।',
    guide_4: 'दवा मिलाते और छिड़कते समय दस्ताने, मास्क और आंखों की सुरक्षा पहनें।',
    disclaimer_heading: 'नियामक एवं कृषि अस्वीकरण',
    disclaimer_text: 'एग्रीस्कैन एक एआई निर्णय-समर्थन प्रणाली है। यह दस्तावेज आधिकारिक पादप स्वच्छता प्रमाण पत्र या लाइसेंस प्राप्त डॉक्टर का नुस्खा नहीं है। स्थानीय पुष्टि के लिए अपने नजदीकी कृषि विज्ञान केंद्र (KVK) से संपर्क करें।',
    print_pdf_btn: 'प्रिंट / पीडीएफ सेव करें',
    share_btn: 'सारांश साझा करें',
    close_btn: 'बंद करें',
    zoom_in: 'ज़ूम इन',
    zoom_out: 'ज़ूम आउट',
    share_dialog_title: 'कृषि मूल्यांकन सारांश साझा करें',
    share_dialog_desc: 'साझा करने से पहले परामर्श संदेश की समीक्षा करें। कोई निजी पासवर्ड साझा नहीं किया जाएगा।',
    share_whatsapp: 'व्हाट्सएप पर भेजें',
    copy_clipboard: 'क्लिपबोर्ड पर कॉपी करें',
    copied: 'क्लिपबोर्ड पर कॉपी हो गया!',
    cancel: 'रद्द करें'
  },
  kn: {
    report_title: 'ಅಗ್ರಿಸ್ಕ್ಯಾನ್ — ಎಐ-ರಚಿತ ಕೃಷಿ ಮೌಲ್ಯಮಾಪನ ವರದಿ',
    report_sub: 'ಕಂಪ್ಯೂಟರ್ ದೃಷ್ಟಿ ಬೆಳೆ ರೋಗ ಮತ್ತು ಮಣ್ಣು ನಿರ್ವಹಣೆ ಕ್ಷೇತ್ರ ಸಲಹಾ ವರದಿ',
    ref_id: 'ಮೌಲ್ಯಮಾಪನ ಉಲ್ಲೇಖ',
    date_label: 'ದಿನಾಂಕ ಮತ್ತು ಸಮಯ',
    provisional_badge: 'ತಾತ್ಕಾಲಿಕ ಎಐ ಮೌಲ್ಯಮಾಪನ • ಶಾಸನಬದ್ಧ ಪ್ರಮಾಣಪತ್ರವಲ್ಲ',
    provisional_notice: 'ಈ ವರದಿಯನ್ನು ಚಿತ್ರ ಆಧಾರಿತ ಎಐ ವಿಶ್ಲೇಷಣೆ ಮತ್ತು ಕೃಷಿ ವಿಸ್ತರಣಾ ತತ್ವಗಳಿಂದ ರಚಿಸಲಾಗಿದೆ. ಫಲಿತಾಂಶಗಳು ತಾತ್ಕಾಲಿಕವಾಗಿದ್ದು, ಕ್ಷೇತ್ರ ನಿರ್ವಹಣಾ ಯೋಜನೆಗೆ ಮಾತ್ರ. ತೀವ್ರ ರಾಸಾಯನಿಕ ಕ್ರಮಗಳನ್ನು ಕೈಗೊಳ್ಳುವ ಮೊದಲು ಸ್ಥಳೀಯ ಕೃಷಿ ಅಧಿಕಾರಿಯಿಂದ (ಆರ್‌ಎಸ್‌ಕೆ / ಕೆವಿಕೆ) ದೃಢೀಕರಿಸಿ.',
    cultivator_info: 'ರೈತ ಮತ್ತು ಮಾದರಿ ವಿವರ',
    farmer_label: 'ರೈತರ ಹೆಸರು',
    location_label: 'ಆರ್‌ಎಸ್‌ಕೆ ಪ್ರದೇಶ / ಜಿಲ್ಲೆ',
    specimen_type_label: 'ಮಾದರಿ ಪ್ರಕಾರ',
    crop_label: 'ಬೆಳೆ',
    foliar_specimen: 'ಎಲೆ ರೋಗ ತಪಾಸಣೆ',
    soil_specimen: 'ಕೃಷಿ ಮಣ್ಣಿನ ರಚನೆ ವಿಶ್ಲೇಷಣೆ',
    diagnostic_summary: 'ಸ್ಕ್ಯಾನ್ ಪುರಾವೆ ಮತ್ತು ಶಂಕಿತ ಸ್ಥಿತಿ',
    specimen_photo: 'ಸೆರೆಹಿಡಿದ ಕ್ಷೇತ್ರದ ಮಾದರಿ',
    suspected_condition: 'ಶಂಕಿತ ಸ್ಥಿತಿ (ತಾತ್ಕಾಲಿಕ)',
    botanical_name: 'ಸಸ್ಯಶಾಸ್ತ್ರೀಯ / ರೋಗಕಾರಕ ವರ್ಗೀಕರಣ',
    severity_grade: 'ಗೋಚರ ತೀವ್ರತೆಯ ಶ್ರೇಣಿ',
    confidence_label: 'ಎಐ ಹೊಂದಾಣಿಕೆ ನಿಖರತೆ',
    provisional_match: 'ತಾತ್ಕಾಲಿಕ ಹೊಂದಾಣಿಕೆ',
    provisional_assessment: 'ತಾತ್ಕಾಲಿಕ ಮೌಲ್ಯಮಾಪನ',
    observations_heading: 'ಛಾಯಾಚಿತ್ರದಲ್ಲಿ ಗಮನಿಸಿದ ಗೋಚರ ಲಕ್ಷಣಗಳು',
    detailed_findings: 'ವಿವರವಾದ ರೋಗನಿರ್ಣಯ ಸಂಶೋಧನೆಗಳು ಮತ್ತು ಸಂದರ್ಭ',
    limitations_heading: 'ರೋಗನಿರ್ಣಯದ ಅನಿಶ್ಚಿತತೆ ಮತ್ತು ಕ್ಷೇತ್ರ ಮಿತಿಗಳು',
    limitations_text: 'ಆರಂಭಿಕ ಹಂತಗಳಲ್ಲಿ ಗೋಚರ ಲಕ್ಷಣಗಳು ಇತರ ರೋಗಗಳು ಅಥವಾ ಪೋಷಕಾಂಶಗಳ ಕೊರತೆಯಂತೆ ಕಾಣಿಸಬಹುದು. ವಾಣಿಜ್ಯ ಬೀಜ ಬೆಳೆಗಳಿಗೆ ಪ್ರಯೋಗಾಲಯ ಪರೀಕ್ಷೆಯನ್ನು ಶಿಫಾರಸು ಮಾಡಲಾಗುತ್ತದೆ.',
    care_protocol: 'ಶಿಫಾರಸು ಮಾಡಿದ ಸಸ್ಯ-ಆರೋಗ್ಯ ಮತ್ತು ಕೃಷಿ ಆರೈಕೆ ಕ್ರಮಗಳು',
    healthy_heading: 'ಆರೋಗ್ಯಕರ ಬೆಳೆ ನಿರ್ವಹಣಾ ಮಾರ್ಗದರ್ಶನ',
    healthy_desc: 'ಯಾವುದೇ ಸಕ್ರಿಯ ರೋಗಕಾರಕ ಅಥವಾ ಹಾನಿ ಕಂಡುಬಂದಿಲ್ಲ. ಬೆಳೆಯ ನಿರಂತರ ಶಕ್ತಿಗಾಗಿ ತಡೆಗಟ್ಟುವ ಕೃಷಿ ಪದ್ಧತಿಗಳ ಮೇಲೆ ಗಮನಹರಿಸಿ.',
    healthy_step_1: 'ನಿಯಮಿತ ನೀರಾವರಿ ನಿರ್ವಹಿಸಿ ಮತ್ತು ನಿಂತ ನೀರನ್ನು ತಪ್ಪಿಸಿ.',
    healthy_step_2: 'ಕೀಟ ಅಥವಾ ಶಿಲೀಂಧ್ರದ ಆರಂಭಿಕ ಚಿಹ್ನೆಗಳಿಗಾಗಿ ವಾರಕ್ಕೆ ಎರಡು ಬಾರಿ ಎಲೆಗಳನ್ನು ಪರೀಕ್ಷಿಸಿ.',
    healthy_step_3: 'ಮಣ್ಣಿನ ಸೂಕ್ಷ್ಮಜೀವಿಗಳನ್ನು ಹೆಚ್ಚಿಸಲು ಕೊಳೆತ ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರ ಅಥವಾ ಬೇವಿನ ಹಿಂಡಿ ಬಳಸಿ.',
    step_label: 'ಹಂತ',
    remedy_label: 'ಶಿಫಾರಸು ಮಾಡಿದ ಕ್ರಮ / ಸಕ್ರಿಯ ಅಂಶ',
    dosage_label: 'ಸೂಚಕ ಪ್ರಮಾಣ',
    label_warning: 'ಉತ್ಪನ್ನ ಲೇಬಲ್‌ನಲ್ಲಿರುವ ಸೂಚನೆಗಳನ್ನು ಯಾವಾಗಲೂ ಪರಿಶೀಲಿಸಿ ಮತ್ತು ಪಾಲಿಸಿ.',
    purpose_label: 'ಕೃಷಿ ಉದ್ದೇಶ',
    precaution_label: 'ಸುರಕ್ಷತೆ ಮತ್ತು ಪರಿಸರ ಮುನ್ನೆಚ್ಚರಿಕೆ',
    organic_pill: 'ಸಾವಯವ / ಜೈವಿಕ ನಿಯಂತ್ರಣ',
    chemical_pill: 'ರಾಸಾಯನಿಕ ಚಿಕಿತ್ಸೆ',
    guidelines_heading: 'ಜವಾಬ್ದಾರಿಯುತ ಸಿಂಪಡಣೆ ಮತ್ತು ಸುರಕ್ಷತಾ ಪರಿಶೀಲನಾಪಟ್ಟಿ',
    guide_1: 'ಶುದ್ಧ ನೀರನ್ನು (pH 6.5 – 7.0) ಬಳಸಿ. ಮಣ್ಣಿನ ನೀರನ್ನು ತಪ್ಪಿಸಿ.',
    guide_2: 'ಸಮಾನ ಎಲೆಗಳ ವ್ಯಾಪ್ತಿಗಾಗಿ ಸಿಂಪಡಿಸುವ ಉಪಕರಣಗಳನ್ನು ಮಾಪನಾಂಕ ಮಾಡಿ.',
    guide_3: 'ಕೊಯ್ಲಿಗೆ ಮುನ್ನ ಕಡ್ಡಾಯವಾಗಿ ಪ್ರಿ-ಹಾರ್ವೆಸ್ಟ್ ಇಂಟರ್ವಲ್ (PHI) ಪಾಲಿಸಿ.',
    guide_4: 'ಔಷಧ ಮಿಶ್ರಣ ಮಾಡುವಾಗ ಮತ್ತು ಸಿಂಪಡಿಸುವಾಗ ರಕ್ಷಣಾತ್ಮಕ ಕೈಗವಸು ಮತ್ತು ಮಾಸ್ಕ್ ಧರಿಸಿ.',
    disclaimer_heading: 'ಶಾಸನಬದ್ಧ ಮತ್ತು ಕೃಷಿ ಹಕ್ಕುತ್ಯಾಗ',
    disclaimer_text: 'ಅಗ್ರಿಸ್ಕ್ಯಾನ್ ಎಐ ನಿರ್ಧಾರ-ಬೆಂಬಲ ವ್ಯವಸ್ಥೆಯಾಗಿದೆ. ಈ ದಾಖಲೆಯು ಅಧಿಕೃತ ಸಸ್ಯ ನೈರ್ಮಲ್ಯ ಪ್ರಮಾಣಪತ್ರ ಅಥವಾ ವೈದ್ಯರ ಪ್ರಿಸ್ಕ್ರಿಪ್ಷನ್ ಅಲ್ಲ. ಸ್ಥಳೀಯ ದೃಢೀಕರಣಕ್ಕಾಗಿ ನಿಮ್ಮ ಹತ್ತಿರದ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ (ಆರ್‌ಎಸ್‌ಕೆ) ಅಥವಾ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರವನ್ನು (ಕೆವಿಕೆ) ಸಂಪರ್ಕಿಸಿ.',
    print_pdf_btn: 'ಮುದ್ರಿಸಿ / ಪಿಡಿಎಫ್ ಉಳಿಸಿ',
    share_btn: 'ಸಾರಾಂಶ ಹಂಚಿಕೊಳ್ಳಿ',
    close_btn: 'ಮುಚ್ಚಿ',
    zoom_in: 'ಹಿಗ್ಗಿಸಿ',
    zoom_out: 'ಕುಗ್ಗಿಸಿ',
    share_dialog_title: 'ಕೃಷಿ ಮೌಲ್ಯಮಾಪನ ಸಾರಾಂಶ ಹಂಚಿಕೊಳ್ಳಿ',
    share_dialog_desc: 'ಹಂಚಿಕೊಳ್ಳುವ ಮೊದಲು ಸಂದೇಶವನ್ನು ಪರಿಶೀಲಿಸಿ. ಯಾವುದೇ ಗೌಪ್ಯ ಪಾಸ್‌ವರ್ಡ್ ಹಂಚಿಕೊಳ್ಳಲಾಗುವುದಿಲ್ಲ.',
    share_whatsapp: 'ವಾಟ್ಸಾಪ್‌ನಲ್ಲಿ ಹಂಚಿಕೊಳ್ಳಿ',
    copy_clipboard: 'ಕ್ಲಿಪ್‌ಬೋರ್ಡ್‌ಗೆ ನಕಲಿಸಿ',
    copied: 'ಕ್ಲಿಪ್‌ಬೋರ್ಡ್‌ಗೆ ನಕಲಿಸಲಾಗಿದೆ!',
    cancel: 'ರದ್ದುಮಾಡಿ'
  }  ,
  te: {
    "report_title": "అగ్రిస్కాన్ — AI-జనిత వ్యవసాయ అంచనా నివేదిక",
    "report_sub": "కంప్యూటర్ విజన్ పంట తెగుళ్లు & నేల నిర్వహణ క్షేత్ర స్థాయి సలహా నివేదిక",
    "ref_id": "అంచనా సూచన సంఖ్య",
    "date_label": "తేదీ & సమయం",
    "provisional_badge": "తాత్కాలిక AI అంచనా • చట్టబద్ధమైన ధృవీకరణ పత్రం కాదు",
    "provisional_notice": "ఈ నివేదిక చిత్ర-ఆధారిత AI విశ్లేషణ మరియు వ్యవసాయ విస్తరణ సూత్రాలతో రూపొందించబడింది. ఫలితాలు ప్రాథమికమైనవి మరియు క్షేత్ర నిర్వహణ ప్రణాళికకు మాత్రమే. తీవ్రమైన రసాయన చర్యలు తీసుకునే ముందు స్థానిక వ్యవసాయ అధికారి (RBK / KVK) నుండి నిర్ధారించుకోండి.",
    "cultivator_info": "రైతు మరియు నమూనా వివరాలు",
    "farmer_label": "రైతు పేరు",
    "location_label": "ప్రాంతం / జిల్లా",
    "specimen_type_label": "నమూనా రకం",
    "crop_label": "పంట",
    "foliar_specimen": "ఆకు తెగుళ్ల తనిఖీ",
    "soil_specimen": "నేల నిర్మాణం విశ్లేషణ",
    "diagnostic_summary": "స్కాన్ ఆధారాలు & అనుమానిత పరిస్థితి",
    "specimen_photo": "క్షేత్ర నమూనా చిత్రం",
    "suspected_condition": "అనుమానిత పరిస్థితి (తాత్కాలిక)",
    "botanical_name": "శాస్త్రీయ / వ్యాధికారక వర్గీకరణ",
    "severity_grade": "గోచర తీవ్రత గ్రేడ్",
    "confidence_label": "AI సరిపోలిక ఖచ్చితత్వం",
    "provisional_match": "తాత్కాలిక సరిపోలిక",
    "provisional_assessment": "తాత్కాలిక అంచనా",
    "observations_heading": "ఫోటోలో గమనించిన కనిపించే లక్షణాలు",
    "detailed_findings": "వివరణాత్మక నిర్ధారణ ఫలితాలు & సందర్భం",
    "limitations_heading": "రోగ నిర్ధారణ అనిశ్చితి & క్షేత్ర పరిమితులు",
    "limitations_text": "ప్రారంభ దశల్లో కనిపించే లక్షణాలు ఇతర తెగుళ్లు లేదా పోషకాల లోపంలా ఉండవచ్చు. వాణిజ్య విత్తన పంటలకు ప్రయోగశాల పరీక్షను సిఫార్సు చేయడమైనది.",
    "care_protocol": "సిఫార్సు చేయబడిన సేంద్రీయ & వ్యవసాయ సంరక్షణ చర్యలు",
    "healthy_heading": "ఆరోగ్యకరమైన పంట నిర్వహణ మార్గదర్శకాలు",
    "healthy_desc": "ఎలాంటి తెగులు లేదా నష్టం గుర్తించబడలేదు. పంట స్థిరమైన బలం కోసం నివారణ పద్ధతులపై దృష్టి పెట్టండి.",
    "healthy_step_1": "క్రమబద్ధమైన నీటి యాజమాన్యం పాటించండి మరియు నిల్వ నీటిని నివారించండి.",
    "healthy_step_2": "పురుగులు లేదా బూజు లక్షణాల కోసం వారానికి రెండుసార్లు ఆకులను తనిఖీ చేయండి.",
    "healthy_step_3": "నేల సూక్ష్మజీవులను వృద్ధి చేయడానికి పశువుల ఎరువు లేదా వేపపిండి వాడండి.",
    "step_label": "దశ",
    "remedy_label": "సిఫార్సు చేయబడిన చర్య / క్రియాశీల పదార్థం",
    "dosage_label": "మోతాదు",
    "label_warning": "ఉత్పత్తి లేబుల్‌పై ఉన్న సూచనలను ఎల్లప్పుడూ చదివి పాటించండి.",
    "purpose_label": "వ్యవసాయ ప్రయోజనం",
    "precaution_label": "భద్రత & పర్యావరణ జాగ్రత్త",
    "organic_pill": "సేంద్రీయ / జీవ నియంత్రణ",
    "chemical_pill": "రసాయన చికిత్స",
    "guidelines_heading": "సురక్షిత పిచికారీ & భద్రతా తనిఖీ జాబితా",
    "guide_1": "స్వచ్ఛమైన నీటిని (pH 6.5 – 7.0) మాత్రమే ఉపయోగించండి. బురద నీటిని నివారించండి.",
    "guide_2": "ఆకులపై సమానంగా పడేలా స్ప్రే పరికరాలను సరిచూసుకోండి.",
    "guide_3": "కోతకు ముందు కచ్చితంగా ప్రీ-హార్వెస్ట్ విరామం (PHI) పాటించండి.",
    "guide_4": "మందులను కలుపుతున్నప్పుడు మరియు పిచికారీ చేస్తున్నప్పుడు రక్షణ తొడుగులు, మాస్క్ ధరించండి.",
    "disclaimer_heading": "చట్టపరమైన మరియు వ్యవసాయ నిరాకరణ",
    "disclaimer_text": "అగ్రిస్కాన్ ఒక AI నిర్ణయ-మద్దతు వ్యవస్థ. ఈ పత్రం అధికారిక ధృవీకరణ పత్రం లేదా లైసెన్స్ పొందిన డాక్టర్ ప్రిస్క్రిప్షన్ కాదు. సరైన నిర్ధారణ కోసం రైతు భరోసా కేంద్రం (RBK) లేదా కృషి విజ్ఞాన కేంద్రాన్ని (KVK) సంప్రదించండి.",
    "print_pdf_btn": "ప్రింట్ / PDF సేవ్ చేయండి",
    "share_btn": "సారాంశం పంచుకోండి",
    "close_btn": "మూసివేయి",
    "zoom_in": "జూమ్ ఇన్",
    "zoom_out": "జూమ్ అవుట్",
    "share_dialog_title": "వ్యవసాయ అంచనా సారాంశం పంచుకోండి",
    "share_dialog_desc": "షేర్ చేసే ముందు సందేశాన్ని సమీక్షించండి. ఎలాంటి వ్యక్తిగత పాస్‌వర్డ్‌లు షేర్ చేయబడవు.",
    "share_whatsapp": "వాట్సాప్‌లో పంపండి",
    "copy_clipboard": "క్లిప్‌బోర్డ్‌కు కాపీ చేయండి",
    "copied": "కాపీ చేయబడింది!",
    "cancel": "రద్దు చేయండి"
}  ,
  ta: {
    "report_title": "அக்ரிஸ்கேன் — AI-உருவாக்கிய விவசாய மதிப்பீட்டு அறிக்கை",
    "report_sub": "கணினி பார்வை பயிர் நோய் மற்றும் மண் மேலாண்மை கள ஆலோசனை",
    "ref_id": "மதிப்பீட்டு குறிப்பு",
    "date_label": "தேதி & நேரம்",
    "provisional_badge": "தற்காலிக AI மதிப்பீடு • சட்டப்பூர்வ சான்றிதழ் அல்ல",
    "provisional_notice": "இந்த அறிக்கை கணினி பார்வை பகுப்பாய்வு மூலம் உருவாக்கப்பட்டது. தீவிர ரசாயன சிகிச்சைக்கு முன் வேளாண் அலுவலரிடம் (RSK / KVK) சரிபார்க்கவும்.",
    "cultivator_info": "விவசாயி மற்றும் மாதிரி விவரங்கள்",
    "farmer_label": "விவசாயி பெயர்",
    "location_label": "வட்டாரம் / மாவட்டம்",
    "specimen_type_label": "மாதிரி வகை",
    "crop_label": "பயிர்",
    "foliar_specimen": "இலை நோய் ஆய்வு",
    "soil_specimen": "மண் கட்டமைப்பு பகுப்பாய்வு",
    "diagnostic_summary": "ஸ்கேன் சான்றுகள் மற்றும் சந்தேகிக்கப்படும் நிலை",
    "specimen_photo": "படம்பிடிக்கப்பட்ட கள மாதிரி",
    "suspected_condition": "சந்தேகிக்கப்படும் நிலை (தற்காலிக)",
    "botanical_name": "தாவரவியல் / நோய்க்கிருமி வகைப்பாடு",
    "severity_grade": "காட்சி தீவிரம் தரம்",
    "confidence_label": "AI பொருத்தம் துல்லியம்",
    "provisional_match": "தற்காலிக பொருத்தம்",
    "provisional_assessment": "தற்காலிக மதிப்பீடு",
    "observations_heading": "புகைப்படத்தில் கவனிக்கப்பட்ட அறிகுறிகள்",
    "detailed_findings": "விரிவான நோய் கண்டறிதல் மற்றும் பின்னணி",
    "limitations_heading": "நோய் கண்டறிதல் நிச்சயமற்ற தன்மை & வரம்புகள்",
    "limitations_text": "ஆரம்ப கட்டங்களில் அறிகுறிகள் ஊட்டச்சத்து குறைபாடு போல தோன்றலாம். ஆய்வக பரிசோதனை பரிந்துரைக்கப்படுகிறது.",
    "care_protocol": "பரிந்துரைக்கப்பட்ட தாவர-சுகாதாரம் & பராமரிப்பு படிகள்",
    "healthy_heading": "ஆரோக்கியமான பயிர் பராமரிப்பு வழிகாட்டல்",
    "healthy_desc": "செயலில் உள்ள நோய்க்கிருமி எதுவும் கண்டறியப்படவில்லை. தடுப்பு முறைகளில் கவனம் செலுத்துங்கள்.",
    "healthy_step_1": "வழக்கமான நீர்ப்பாசனத்தை பராமரித்து தேங்கு நீரை தவிர்க்கவும்.",
    "healthy_step_2": "வாரத்திற்கு இருமுறை இலைகளை ஆய்வு செய்யவும்.",
    "healthy_step_3": "மண் நுண்ணுயிரிகளை அதிகரிக்க மக்கிய எரு அல்லது வேப்பம்பிண்ணாக்கு இடவும்.",
    "step_label": "படி",
    "remedy_label": "பரிந்துரைக்கப்பட்ட நடவடிக்கை / மூலப்பொருள்",
    "dosage_label": "அளவு",
    "label_warning": "தயாரிப்பு லேபிள் வழிமுறைகளை எப்போதும் பின்பற்றுங்கள்.",
    "purpose_label": "விவசாய நோக்கம்",
    "precaution_label": "பாதுகாப்பு & சுற்றுச்சூழல் எச்சரிக்கை",
    "organic_pill": "இயற்கை / உயிரியல் கட்டுப்பாடு",
    "chemical_pill": "ரசாயன சிகிச்சை",
    "guidelines_heading": "பாதுகாப்பான தெளிப்பு & சரிபார்ப்பு பட்டியல்",
    "guide_1": "சுத்தமான தண்ணீரை (pH 6.5 – 7.0) பயன்படுத்தவும்.",
    "guide_2": "சீரான தெளிப்பிற்கு தெளிப்பான் கருவிகளை அளவீடு செய்யவும்.",
    "guide_3": "அறுவடைக்கு முன் காத்திருப்பு காலத்தை (PHI) கவனிக்கவும்.",
    "guide_4": "மருந்து கலக்கும்போதும் தெளிக்கும்போதும் கையுறைகள் மற்றும் முகக்கவசம் அணியவும்.",
    "disclaimer_heading": "சட்டப்பூர்வ மற்றும் விவசாய மறுப்பு",
    "disclaimer_text": "அக்ரிஸ்கேன் ஒரு AI முடிவு-ஆதரவு அமைப்பு. இது அதிகாரப்பூர்வ சான்றிதழ் அல்ல. அருகிலுள்ள வேளாண் விரிவாக்க மையத்தை (RSK / KVK) அணுகவும்.",
    "print_pdf_btn": "அச்சிடுக / PDF ஆக சேமி",
    "share_btn": "சுருக்கத்தைப் பகிரவும்",
    "close_btn": "மூடு",
    "zoom_in": "பெரிதாக்கு",
    "zoom_out": "சிறிதாக்கு",
    "share_dialog_title": "விவசாய மதிப்பீட்டு சுருக்கத்தைப் பகிரவும்",
    "share_dialog_desc": "பகிர்வதற்கு முன் செய்தியை சரிபார்க்கவும்.",
    "share_whatsapp": "வாட்ஸ்அப்பில் பகிரவும்",
    "copy_clipboard": "கிளிப்போர்டுக்கு நகலெடு",
    "copied": "நகலெடுக்கப்பட்டது!",
    "cancel": "ரத்துசெய்"
}  ,
  ml: {
    "report_title": "അഗ്രിസ്കാൻ — AI കാർഷിക വിലയിരുത്തൽ റിപ്പോർട്ട്",
    "report_sub": "കമ്പ്യൂട്ടർ വിഷൻ വിളരോഗ & മണ്ണ് പരിപാലന ഫീൽഡ് നിർദ്ദേശം",
    "ref_id": "റഫറൻസ് നമ്പർ",
    "date_label": "തീയതി & സമയം",
    "provisional_badge": "താൽക്കാലിക AI വിലയിരുത്തൽ • ഔദ്യോഗിക സർട്ടിഫിക്കറ്റല്ല",
    "provisional_notice": "ഈ റിപ്പോർട്ട് ഫീൽഡ് മാനേജ്മെന്റ് പ്ലാനിംഗിനായി താൽക്കാലികമായി നൽകുന്നതാണ്. തീവ്രമായ രാസപ്രയോഗത്തിന് മുമ്പ് കൃഷി ഓഫീസറുമായി (കൃഷിഭവൻ) ബന്ധപ്പെടുക.",
    "cultivator_info": "കർഷകന്റെയും സാമ്പിളിന്റെയും വിവരങ്ങൾ",
    "farmer_label": "കർഷകന്റെ പേര്",
    "location_label": "പ്രദേശം / ജില്ല",
    "specimen_type_label": "സാമ്പിൾ തരം",
    "crop_label": "വിള",
    "foliar_specimen": "ഇല രോഗ പരിശോധന",
    "soil_specimen": "മണ്ണ് ഘടനാ വിശകലനം",
    "diagnostic_summary": "സ്കാൻ തെളിവുകളും നിഗമനങ്ങളും",
    "specimen_photo": "എടുത്ത സാമ്പിൾ ചിത്രം",
    "suspected_condition": "സാധ്യതയുള്ള രോഗം (താൽക്കാലികം)",
    "botanical_name": "സസ്യശാസ്ത്ര / രോഗകാരി വർഗ്ഗീകരണം",
    "severity_grade": "തീവ്രത ഗ്രേഡ്",
    "confidence_label": "കൃത്യത",
    "provisional_match": "സാധ്യത അനുയോജ്യത",
    "provisional_assessment": "താൽക്കാലിക വിലയിരുത്തൽ",
    "observations_heading": "ഫോട്ടോയിൽ കണ്ട ലക്ഷണങ്ങൾ",
    "detailed_findings": "വിശദമായ രോഗനിർണയ വിവരങ്ങൾ",
    "limitations_heading": "പരിമിതികൾ",
    "limitations_text": "ആദ്യഘട്ടങ്ങളിൽ ലക്ഷണങ്ങൾ മറ്റ് അസുഖങ്ങളോട് സാമ്യമുള്ളതാകാം. ലാബ് പരിശോധന ശുപാർശ ചെയ്യുന്നു.",
    "care_protocol": "ശുപാർശ ചെയ്യുന്ന സസ്യസംരക്ഷണ മാർഗ്ഗങ്ങൾ",
    "healthy_heading": "ആരോഗ്യമുള്ള വിള പരിപാലന മാർഗ്ഗങ്ങൾ",
    "healthy_desc": "സജീവ രോഗബാധയൊന്നും കണ്ടെത്തിയില്ല. പ്രതിരോധ മാർഗ്ഗങ്ങളിൽ ശ്രദ്ധ കേന്ദ്രീകരിക്കുക.",
    "healthy_step_1": "കൃത്യമായ നന ഉറപ്പാക്കുക, വെള്ളം കെട്ടിനിൽക്കാൻ അനുവദിക്കരുത്.",
    "healthy_step_2": "ആഴ്ചയിൽ രണ്ടുതവണ ഇലകൾ പരിശോധിച്ച് രോഗലക്ഷണങ്ങൾ നിരീക്ഷിക്കുക.",
    "healthy_step_3": "മണ്ണിലെ സൂക്ഷ്മാണുക്കളെ പരിപോഷിപ്പിക്കാൻ ചാണകപ്പൊടിയോ വേപ്പിൻ പിണ്ണാക്കോ നൽകുക.",
    "step_label": "ഘട്ടം",
    "remedy_label": "ശുപാർശ ചെയ്യുന്ന നടപടി / മരുന്ന്",
    "dosage_label": "അളവ്",
    "label_warning": "ലേബൽ നിർദ്ദേശങ്ങൾ കർശനമായി പാലിക്കുക.",
    "purpose_label": "ലക്ഷ്യം",
    "precaution_label": "മുൻകരുതൽ",
    "organic_pill": "ജൈവ നിയന്ത്രണം",
    "chemical_pill": "രാസപ്രയോഗം",
    "guidelines_heading": "സുരക്ഷിത സ്പ്രേയിംഗ് ചെക്ക്ലിസ്റ്റ്",
    "guide_1": "ശുദ്ധജലം മാത്രം ഉപയോഗിക്കുക.",
    "guide_2": "സ്പ്രേ ഉപകരണങ്ങൾ ശരിയായി ക്രമീകരിക്കുക.",
    "guide_3": "വിളവെടുപ്പിന് മുമ്പുള്ള ഇടവേള (PHI) പാലിക്കുക.",
    "guide_4": "കൈയ്യുറകളും മാസ്കും ധരിക്കുക.",
    "disclaimer_heading": "നിയമപരമായ നിരാകരണം",
    "disclaimer_text": "അഗ്രിസ്കാൻ ഒരു AI സഹായ സംവിധാനമാണ്. ഇത് ഔദ്യോഗിക കുറിപ്പടിയല്ല. അടുത്തുള്ള കൃഷിഭവനുമായി ബന്ധപ്പെടുക.",
    "print_pdf_btn": "പ്രിന്റ് / PDF ആയി സേവ് ചെയ്യുക",
    "share_btn": "പങ്കുവെക്കുക",
    "close_btn": "അടയ്ക്കുക",
    "zoom_in": "വലുതാക്കുക",
    "zoom_out": "ചെറുതാക്കുക",
    "share_dialog_title": "വിവരങ്ങൾ പങ്കുവെക്കുക",
    "share_dialog_desc": "സന്ദേശം പരിശോധിച്ച് ഉറപ്പുവരുത്തുക.",
    "share_whatsapp": "വാട്സാപ്പിൽ അയക്കുക",
    "copy_clipboard": "കോപ്പി ചെയ്യുക",
    "copied": "പകർത്തി!",
    "cancel": "റദ്ദാക്കുക"
}  ,
  mr: {
    "report_title": "अॅग्रीस्कॅन — AI-आधारित कृषी मूल्यमापन अहवाल",
    "report_sub": "संगणक दृष्टी पीक रोग व मृदा व्यवस्थापन क्षेत्रीय सल्ला",
    "ref_id": "मूल्यमापन संदर्भ क्र.",
    "date_label": "दिनांक व वेळ",
    "provisional_badge": "तात्पुरते AI मूल्यमापन • हे वैधानिक प्रमाणपत्र नाही",
    "provisional_notice": "हा अहवाल संगणकीय प्रतिमा विश्लेषणावर आधारित आहे. तीव्र रासायनिक उपाययोजना करण्यापूर्वी कृषी अधिकाऱ्यांचा सल्ला घ्या.",
    "cultivator_info": "शेतकरी व नमुना तपशील",
    "farmer_label": "शेतकऱ्याचे नाव",
    "location_label": "तालुका / जिल्हा",
    "specimen_type_label": "नमुन्याचा प्रकार",
    "crop_label": "पीक",
    "foliar_specimen": "पानावरील रोग तपासणी",
    "soil_specimen": "माती रचना विश्लेषण",
    "diagnostic_summary": "स्कॅन पुरावे व संशयित रोग",
    "specimen_photo": "घेतलेला नमुना फोटो",
    "suspected_condition": "संशयित स्थिती (तात्पुरती)",
    "botanical_name": "वानस्पतिक / रोगकारक वर्गीकरण",
    "severity_grade": "दृश्य तीव्रता ग्रेड",
    "confidence_label": "AI अचूकता",
    "provisional_match": "तात्पुरते जुळणे",
    "provisional_assessment": "तात्पुरते मूल्यमापन",
    "observations_heading": "फोटोमध्ये दिसलेली लक्षणे",
    "detailed_findings": "सविस्तर निदान निष्कर्ष",
    "limitations_heading": "निदान अनिश्चितता व मर्यादा",
    "limitations_text": "सुरुवातीच्या काळात लक्षणे पोषक घटकांच्या कमतरतेसारखी दिसू शकतात. प्रयोगशाळा चाचणीचा सल्ला दिला जातो.",
    "care_protocol": "शिफारस केलेल्या पीक संरक्षण व मशागत पायऱ्या",
    "healthy_heading": "निरोगी पीक देखभाल मार्गदर्शन",
    "healthy_desc": "कोणताही सक्रिय रोग आढळला नाही. प्रतिबंधात्मक उपायांवर भर द्या.",
    "healthy_step_1": "नियमित पाणी व्यवस्थापन ठेवा व शेतात पाणी साचू देऊ नका.",
    "healthy_step_2": "आठवड्यातून दोनदा पानांची पाहणी करा.",
    "healthy_step_3": "चांगले कुजलेले शेणखत किंवा निंबोळी पेंड वापरा.",
    "step_label": "पायरी",
    "remedy_label": "शिफारस केलेला उपाय / घटक",
    "dosage_label": "प्रमाण",
    "label_warning": "उत्पादन लेबलवरील सूचनांचे काटेकोरपणे पालन करा.",
    "purpose_label": "कृषी उद्देश",
    "precaution_label": "सुरक्षितता व पर्यावरण दक्षता",
    "organic_pill": "सेंद्रिय / जैविक उपाय",
    "chemical_pill": "रासायनिक उपचार",
    "guidelines_heading": "सुरक्षित फवारणी व सुरक्षा चेकलिस्ट",
    "guide_1": "स्वच्छ पाण्याचा (pH 6.5 – 7.0) वापर करा.",
    "guide_2": "फवारणी यंत्रे व्यवस्थित तपासा.",
    "guide_3": "काढणीपूर्वी प्रतीक्षा कालावधी (PHI) पाळा.",
    "guide_4": "मास्क आणि हातमोजे वापरा.",
    "disclaimer_heading": "वैधानिक व कृषी अस्वीकरण",
    "disclaimer_text": "अॅग्रीस्कॅन ही AI निर्णय-सपोर्ट प्रणाली आहे. अधिकृत सल्ल्यासाठी जवळच्या कृषी विज्ञान केंद्राशी संपर्क साधा.",
    "print_pdf_btn": "प्रिंट / PDF सेव्ह करा",
    "share_btn": "अहवाल शेअर करा",
    "close_btn": "बंद करा",
    "zoom_in": "मोठे करा",
    "zoom_out": "लहान करा",
    "share_dialog_title": "कृषी मूल्यमापन शेअर करा",
    "share_dialog_desc": "माहिती तपासून शेअर करा.",
    "share_whatsapp": "व्हॉट्सअॅपवर पाठवा",
    "copy_clipboard": "कॉपी करा",
    "copied": "कॉपी झाले!",
    "cancel": "रद्द करा"
}  ,
  ur: {
    "report_title": "ایگری اسکین — زرعی تشخیص اور تشخیصی رپورٹ",
    "report_sub": "کمپیوٹر ویژن فصلی امراض و مٹی مینجمنٹ ایڈوائزری",
    "ref_id": "تشخیصی حوالہ",
    "date_label": "تاریخ و وقت",
    "provisional_badge": "عارضی AI تشخیص • قانونی سرٹیفکیٹ نہیں ہے",
    "provisional_notice": "یہ رپورٹ تصویری تجزیے پر مبنی ہے۔ کیمیائی اسپرے سے قبل زرعی ماہر سے تصدیق کرائیں۔",
    "cultivator_info": "کسان اور نمونے کی تفصیلات",
    "farmer_label": "کسان کا نام",
    "location_label": "علاقہ / ضلع",
    "specimen_type_label": "نمونے کی قسم",
    "crop_label": "فصل",
    "foliar_specimen": "پتوں کی بیماری کا معائنہ",
    "soil_specimen": "کھیت کی مٹی کا تجزیہ",
    "diagnostic_summary": "اسکین شواہد اور مشتبہ بیماری",
    "specimen_photo": "کھیت کے نمونے کی تصویر",
    "suspected_condition": "مشتبہ بیماری (عارضی)",
    "botanical_name": "حیاتیاتی درجہ بندی",
    "severity_grade": "شدت کا درجہ",
    "confidence_label": "مطابقت کی درستگی",
    "provisional_match": "عارضی مطابقت",
    "provisional_assessment": "عارضی تشخیص",
    "observations_heading": "تصویر میں دیکھی گئی علامات",
    "detailed_findings": "تفصیلی تشخیصی نتائج",
    "limitations_heading": "تشخیصی حدود",
    "limitations_text": "ابتدائی علامات دوسری بیماریوں جیسی ہو سکتی ہیں۔ لیبارٹری ٹیسٹ کی سفارش کی جاتی ہے۔",
    "care_protocol": "تجویز کردہ نامیاتی اور زرعی دیکھ بھال کے اقدامات",
    "healthy_heading": "صحت مند فصل کی نگہداشت",
    "healthy_desc": "کوئی بیماری نہیں پائی گئی۔ حفاظتی تدابیر جاری رکھیں۔",
    "healthy_step_1": "پانی کا باقاعدہ انتظام رکھیں اور پانی کھڑا نہ ہونے دیں۔",
    "healthy_step_2": "ہفتے میں دو بار پتوں کا معائنہ کریں۔",
    "healthy_step_3": "گوبر کی کھاد یا نیم کی کھلی استعمال کریں۔",
    "step_label": "مرحلہ",
    "remedy_label": "تجویز کردہ تدبیر / دوا",
    "dosage_label": "مقدار",
    "label_warning": "پروڈکٹ کے لیبل پر دی گئی ہدایات پر عمل کریں۔",
    "purpose_label": "زرعی مقصد",
    "precaution_label": "حفاظتی احتیاط",
    "organic_pill": "نامیاتی کنٹرول",
    "chemical_pill": "کیمیائی علاج",
    "guidelines_heading": "اسپرے اور حفاظتی رہنما اصول",
    "guide_1": "صاف پانی استعمال کریں۔",
    "guide_2": "اسپرے مشینوں کی جانچ کریں۔",
    "guide_3": "فصل کاٹنے سے قبل انتظار کا وقت (PHI) پورا کریں۔",
    "guide_4": "دستانے اور ماسک پہنیں۔",
    "disclaimer_heading": "قانونی اور زرعی وضاحت",
    "disclaimer_text": "ایگری اسکین ایک اے آئی فیصلہ ساز نظام ہے۔ مستند رائے کے لیے قریبی زرعی مرکز سے رجوع کریں۔",
    "print_pdf_btn": "پرنٹ / پی ڈی ایف محفوظ کریں",
    "share_btn": "خلاصہ شیئر کریں",
    "close_btn": "بند کریں",
    "zoom_in": "بڑا کریں",
    "zoom_out": "چھوٹا کریں",
    "share_dialog_title": "زرعی تشخیص کا خلاصہ شیئر کریں",
    "share_dialog_desc": "شیئر کرنے سے پہلے پیغام کو دیکھ لیں۔",
    "share_whatsapp": "واٹس ایپ پر بھیجیں",
    "copy_clipboard": "کاپی کریں",
    "copied": "کاپی ہو گیا!",
    "cancel": "منسوخ کریں"
}
};

export default function PrescriptionSlipModal({ isOpen, onClose, diagnosis }) {
  const { farmerUser, displayFarmerName, selectedLang, selectedCrop, t = {}, userLocation } = useApp();
  const printAreaRef = useRef(null);
  const [zoomLevel, setZoomLevel] = useState(100);
  const [isShareModalOpen, setIsShareModalOpen] = useState(false);
  const [copiedNotice, setCopiedNotice] = useState(false);
  const [exportStatus, setExportStatus] = useState('');
  const [isExporting, setIsExporting] = useState(false);

  if (!isOpen || !diagnosis) return null;

  // Active translation dictionary with robust regional fallbacks and context t merge
  const activeDict = REPORT_I18N[selectedLang] || REPORT_I18N.en;
  const strings = {
    ...REPORT_I18N.en,
    ...activeDict,
    ...Object.keys(REPORT_I18N.en).reduce((acc, k) => {
      if (t && t[k]) acc[k] = t[k];
      return acc;
    }, {})
  };

  // Reference ID: stable and clear
  const rxId = diagnosis.scan_id || `AS-2026-${(diagnosis.timestamp ? new Date(diagnosis.timestamp).getTime() : Date.now()).toString().slice(-6)}`;
  
  const dateStr = new Date(diagnosis.timestamp || diagnosis.created_at || Date.now()).toLocaleString(undefined, {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  });

  const isSoil = diagnosis.scan_target === 'soil' || !!diagnosis.soil;
  const farmerName = farmerUser?.name
    ? (displayFarmerName || farmerUser.name)
    : (t.registered_farmer || 'Registered Cultivator');
  const regionName = userLocation?.city 
    ? `${userLocation.city}, ${userLocation.state || 'Karnataka'}`
    : 'Karnataka Agrarian Region';

  const cropName = getCropDisplayName(diagnosis.crop || selectedCrop || 'Tomato', selectedLang);
  const latinName = diagnosis.latin_name || (isSoil ? 'Pedological Soil Texture' : 'Phytopathological Foliar Specimen');
  
  // Real confidence (no fabricated percentages)
  const confidence = diagnosis.confidence;
  const severity = diagnosis.severity || 'Medium';
  const isHealthy = severity === 'Healthy' || diagnosis.disease_name?.toLowerCase().includes('healthy');
  
  // Real severity scores (0-4) without fabricating Grade 2/4 on unassessable scans
  const severityScore =
    diagnosis.visual_severity_score !== null &&
    diagnosis.visual_severity_score !== undefined &&
    diagnosis.visual_severity_score !== '' &&
    !Number.isNaN(Number(diagnosis.visual_severity_score))
      ? Number(diagnosis.visual_severity_score)
      : null;
  const severityGrade =
    diagnosis.visual_severity_grade ||
    (isHealthy ? '0/4' : severityScore !== null ? `${severityScore}/4` : 'Not assessable');
  const rawSeverityLabel =
    diagnosis.visual_severity_label ||
    (isHealthy
      ? (strings.healthy_desc || 'Healthy foliar structure')
      : severityScore === null
      ? (strings.not_assessable || 'Visual damage grading not assessable')
      : `${severity} severity`);
  const severityLabel = getLocalizedSeverityLabel(rawSeverityLabel, selectedLang);

  // Observations
  const observations = diagnosis.image_observations || [];

  // Treatments
  const organicList = diagnosis.organic_cures || [];
  const chemicalList = diagnosis.chemical_cures || [];

  // Specimen photo (blob preview from live camera, uploaded photo, or image url)
  const specimenImage = diagnosis.image_preview || diagnosis.image_url || diagnosis.image || null;

  // Print / Native Android PDF Export Action
  const handlePrint = async () => {
    setIsExporting(true);
    setExportStatus('');
    try {
      const res = await exportReportPdfUniversal(
        diagnosis,
        {
          strings: {
            ...strings,
            brand_footer: t.auth_footer || 'AgriScan • AI-Powered Agriculture • 13 Languages'
          },
          selectedLang,
          farmerName,
          regionName
        },
        'save'
      );
      if (res?.platform === 'android_native' && res?.ok) {
        setExportStatus(
          `${t.report_downloaded || 'Report PDF Saved'}: ${res.fileName || 'Downloads/AgriScan'}`
        );
      }
    } catch (err) {
      setExportStatus(err?.message || 'Unable to export PDF.');
    } finally {
      setIsExporting(false);
    }
  };

  // Native Share on Android (PDF + Summary) or Share Dialog on Web
  const handleShareAction = async () => {
    const shareText = buildShareableText();
    if (getSpeechPlatform() === 'android_native' || window.Capacitor?.isNativePlatform?.()) {
      try {
        await shareReportUniversal(
          diagnosis,
          {
            strings: {
              ...strings,
              brand_footer: t.auth_footer || 'AgriScan • AI-Powered Agriculture • 13 Languages'
            },
            selectedLang,
            farmerName,
            regionName
          },
          shareText
        );
        return;
      } catch (_) {}
    }
    setIsShareModalOpen(true);
  };

  // Build Privacy-Protected Shareable Text
  const buildShareableText = () => {
    const lines = [
      `🌿 *AgriScan — AI-Generated Agricultural Assessment*`,
      `*Ref:* ${rxId}`,
      `*Crop:* ${cropName} ${isSoil ? '(Soil Assessment)' : ''}`,
      `*Condition:* ${diagnosis.disease_name} (${severityGrade})`,
      confidence ? `*AI Match:* ${confidence}% (Provisional)` : null,
      ``,
      `*Key Observed Symptoms:*`,
      ...(observations.length > 0 ? observations.map(o => `• ${o}`) : ['• Visual specimen inspection recorded.']),
      ``,
      `*Recommended Management Guidance:*`,
      ...organicList.map((o, idx) => `${idx + 1}. [Organic] ${o.action} (Dose: ${o.dosage || 'Per label'})`),
      ...chemicalList.map((c, idx) => `${organicList.length + idx + 1}. [Chemical] ${c.action} (Dose: ${c.dosage || 'Per label'})`),
      ``,
      `*Note:* Provisional computer vision assessment. Verify with local Raitha Samparka Kendra (RSK) / KVK agronomists.`
    ].filter(Boolean);

    return lines.join('\n');
  };

  const handleShareWhatsApp = () => {
    const text = buildShareableText();
    const encoded = encodeURIComponent(text);
    window.open(`https://wa.me/?text=${encoded}`, '_blank');
    setIsShareModalOpen(false);
  };

  const handleCopyClipboard = () => {
    const text = buildShareableText();
    if (navigator?.clipboard?.writeText) {
      navigator.clipboard.writeText(text).then(() => {
        setCopiedNotice(true);
        setTimeout(() => setCopiedNotice(false), 2000);
      });
    }
  };

  const isRtl = selectedLang === 'ur';

  return (
    <div className="rx-modal-backdrop" onClick={onClose} role="dialog" aria-modal="true" aria-label="Agricultural Assessment Report">
      <div 
        className={`rx-modal-content ${isRtl ? 'rtl-layout' : ''}`} 
        onClick={(e) => e.stopPropagation()}
        dir={isRtl ? 'rtl' : 'ltr'}
      >
        {/* Top Sticky Toolbar */}
        <div className="rx-top-toolbar no-print">
          <div className="toolbar-left">
            <FileCheck size={20} className="text-lime" />
            <span className="toolbar-title">{strings.report_title}</span>
          </div>

          <div className="toolbar-actions">
            {/* Zoom Controls for On-Screen Comfort */}
            <div className="zoom-controls" title="Adjust on-screen document size">
              <button 
                type="button" 
                className="btn-zoom" 
                onClick={() => setZoomLevel((z) => Math.max(85, z - 10))}
                aria-label={strings.zoom_out}
              >
                <ZoomOut size={14} />
              </button>
              <span className="zoom-display">{zoomLevel}%</span>
              <button 
                type="button" 
                className="btn-zoom" 
                onClick={() => setZoomLevel((z) => Math.min(130, z + 10))}
                aria-label={strings.zoom_in}
              >
                <ZoomIn size={14} />
              </button>
            </div>

            {/* Print / Save as PDF Button */}
            <button 
              type="button" 
              className="btn-toolbar btn-print-pdf" 
              onClick={handlePrint}
              disabled={isExporting}
              title="Save PDF or Print Agricultural Assessment Report"
            >
              <Printer size={16} />
              <span>{isExporting ? (t.saving_label || 'Saving...') : (t.save_pdf_btn || strings.print_pdf_btn)}</span>
            </button>

            {/* Share Summary / PDF Button */}
            <button 
              type="button" 
              className="btn-toolbar btn-share" 
              onClick={handleShareAction}
              title="Share report summary or PDF"
            >
              <Share2 size={16} />
              <span>{t.share_report_btn || strings.share_btn}</span>
            </button>

            {/* Close Modal Button */}
            <button 
              type="button" 
              className="btn-close-modal" 
              onClick={onClose} 
              aria-label={strings.close_btn}
              title={strings.close_btn}
            >
              <X size={20} />
            </button>
          </div>
        </div>

        {/* Native Android Export Confirmation Strip */}
        {exportStatus && (
          <div className="rx-export-toast no-print" role="status">
            <Check size={15} />
            <span>{exportStatus}</span>
          </div>
        )}

        {/* Printable & Scrollable Sheet Wrapper */}
        <div className="rx-printable-sheet-wrapper">
          <div 
            className="rx-prescription-sheet" 
            ref={printAreaRef}
            style={{ transform: `scale(${zoomLevel / 100})`, transformOrigin: 'top center' }}
          >
            {/* 1. REPORT HEADER */}
            <header className="rx-report-header">
              <div className="rx-header-brand">
                <span className="rx-brand-icon" aria-hidden="true">🌿</span>
                <div className="rx-brand-text">
                  <h1 className="rx-main-heading">{strings.report_title}</h1>
                  <p className="rx-sub-heading">{strings.report_sub}</p>
                </div>
              </div>

              <div className="rx-header-meta-card">
                <div className="rx-ref-pill">
                  <strong>{strings.ref_id}:</strong> {rxId}
                </div>
                <div className="rx-date-pill">
                  <strong>{strings.date_label}:</strong> {dateStr}
                </div>
                <div className="rx-lang-pill">
                  <strong>Language:</strong> {selectedLang.toUpperCase()}
                </div>
              </div>
            </header>

            {/* PROVISIONAL ASSESSMENT NOTICE */}
            <div className="rx-provisional-banner" role="alert">
              <AlertTriangle size={18} className="banner-alert-icon" />
              <div className="banner-text">
                <span className="banner-badge">{strings.provisional_badge}</span>
                <p>{strings.provisional_notice}</p>
              </div>
            </div>

            {/* 2. CULTIVATOR & SPECIMEN METADATA */}
            <section className="rx-section-card">
              <h2 className="rx-section-title">{strings.cultivator_info}</h2>
              <div className="rx-meta-grid">
                <div className="rx-meta-item">
                  <span className="meta-label">{strings.farmer_label}</span>
                  <span className="meta-value">{farmerName}</span>
                </div>
                <div className="rx-meta-item">
                  <span className="meta-label">{strings.location_label}</span>
                  <span className="meta-value">{regionName}</span>
                </div>
                <div className="rx-meta-item">
                  <span className="meta-label">{strings.specimen_type_label}</span>
                  <span className="meta-value">{isSoil ? strings.soil_specimen : strings.foliar_specimen}</span>
                </div>
                <div className="rx-meta-item">
                  <span className="meta-label">{strings.crop_label}</span>
                  <span className="meta-value font-highlight">{cropName}</span>
                </div>
              </div>
            </section>

            {/* 3. VISUAL SCAN EVIDENCE & PRIMARY FINDINGS */}
            <section className="rx-section-card rx-diagnostic-evidence-card">
              <h2 className="rx-section-title">{strings.diagnostic_summary}</h2>
              <div className="rx-evidence-layout">
                {/* Captured Specimen Thumbnail */}
                <div className="rx-specimen-photo-box">
                  {specimenImage ? (
                    <img 
                      src={specimenImage} 
                      alt="Field Specimen Analyzed by Computer Vision" 
                      className="rx-specimen-img"
                    />
                  ) : (
                    <div className="rx-specimen-placeholder">
                      {isSoil ? <Sprout size={38} className="text-lime" /> : <Leaf size={38} className="text-lime" />}
                      <span>{strings.specimen_photo}</span>
                    </div>
                  )}
                  <span className="specimen-caption">{strings.specimen_photo}</span>
                </div>

                {/* Primary Diagnostic Details */}
                <div className="rx-evidence-details">
                  <div className="rx-condition-header">
                    <div>
                      <span className="rx-condition-tag">{strings.suspected_condition}</span>
                      <h3 className="rx-disease-heading">{diagnosis.disease_name}</h3>
                      <span className="rx-latin-name">{latinName}</span>
                    </div>

                    <div className="rx-severity-container">
                      <span className={`rx-severity-pill severity-${severity.toLowerCase()}`}>
                        {severityGrade} • {severity}
                      </span>
                      <span className="rx-severity-sub">{severityLabel}</span>
                    </div>
                  </div>

                  {/* Confidence Row */}
                  <div className="rx-confidence-strip">
                    <span className="conf-label">{strings.confidence_label}:</span>
                    <strong className="conf-value">
                      {confidence ? `${confidence}% ${strings.provisional_match}` : strings.provisional_assessment}
                    </strong>
                  </div>

                  {/* Observed Symptoms */}
                  {observations.length > 0 && (
                    <div className="rx-observations-box">
                      <span className="obs-title">{strings.observations_heading}:</span>
                      <ul className="obs-list">
                        {observations.map((obs, i) => (
                          <li key={i}>{obs}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            </section>

            {/* 4. DETAILED FINDINGS & DIAGNOSTIC CONTEXT */}
            <section className="rx-section-card">
              <h2 className="rx-section-title">{strings.detailed_findings}</h2>
              {diagnosis.prevention_tip && (
                <div className="rx-agronomic-note">
                  <strong>Agronomic Observation:</strong> {diagnosis.prevention_tip}
                </div>
              )}
              <div className="rx-limitations-box">
                <strong>{strings.limitations_heading}:</strong> {strings.limitations_text}
              </div>
            </section>

            {/* 5. RECOMMENDED CARE PROTOCOLS */}
            <section className="rx-section-card rx-care-protocol-card">
              <div className="rx-protocol-header">
                <span className="rx-big-symbol" aria-hidden="true">℞</span>
                <div>
                  <h2 className="rx-section-title rx-nomargin">{strings.care_protocol}</h2>
                  <span className="rx-protocol-sub">Integrated Phytosanitary & Soil Cultural Guidance</span>
                </div>
              </div>

              {isHealthy ? (
                /* HEALTHY LEAF GUIDANCE (No curative pesticides!) */
                <div className="rx-healthy-protocol-box">
                  <div className="healthy-badge-row">
                    <Check size={18} className="text-green" />
                    <h4>{strings.healthy_heading}</h4>
                  </div>
                  <p className="healthy-desc">{strings.healthy_desc}</p>
                  <ol className="healthy-steps-list">
                    <li>{strings.healthy_step_1}</li>
                    <li>{strings.healthy_step_2}</li>
                    <li>{strings.healthy_step_3}</li>
                  </ol>
                </div>
              ) : (
                /* DISEASE / SOIL CARE STEPS TABLE / CARDS */
                <div className="rx-care-steps-list">
                  {/* Organic / Bio Remedies */}
                  {organicList.map((item, idx) => (
                    <div key={`org-${idx}`} className="rx-care-step-card card-organic">
                      <div className="step-card-header">
                        <span className="step-number-badge">{strings.step_label} {idx + 1}</span>
                        <span className="step-pill organic-pill">{strings.organic_pill}</span>
                        <h4 className="step-action-title">{item.action || item.title}</h4>
                      </div>

                      <div className="step-card-grid">
                        <div className="step-grid-col">
                          <span className="col-label">{strings.dosage_label}:</span>
                          <span className="col-val font-bold">{item.dosage || 'Follow manufacturer instructions'}</span>
                          <span className="col-subtext">{strings.label_warning}</span>
                        </div>

                        {item.description && (
                          <div className="step-grid-col">
                            <span className="col-label">{strings.purpose_label}:</span>
                            <span className="col-val">{item.description}</span>
                          </div>
                        )}

                        <div className="step-grid-col col-full">
                          <span className="col-label">{strings.precaution_label}:</span>
                          <span className="col-val">{item.precaution || 'Safe for beneficial pollinators. Spray during calm twilight hours.'}</span>
                        </div>
                      </div>
                    </div>
                  ))}

                  {/* Chemical Remedies */}
                  {chemicalList.map((item, idx) => (
                    <div key={`chem-${idx}`} className="rx-care-step-card card-chemical">
                      <div className="step-card-header">
                        <span className="step-number-badge">{strings.step_label} {organicList.length + idx + 1}</span>
                        <span className="step-pill chemical-pill">{strings.chemical_pill}</span>
                        <h4 className="step-action-title">{item.action || item.title}</h4>
                      </div>

                      <div className="step-card-grid">
                        <div className="step-grid-col">
                          <span className="col-label">{strings.dosage_label}:</span>
                          <span className="col-val font-bold">{item.dosage || 'Observe approved regulatory dosage'}</span>
                          <span className="col-subtext">{strings.label_warning}</span>
                        </div>

                        {item.description && (
                          <div className="step-grid-col">
                            <span className="col-label">{strings.purpose_label}:</span>
                            <span className="col-val">{item.description}</span>
                          </div>
                        )}

                        <div className="step-grid-col col-full">
                          <span className="col-label">{strings.precaution_label}:</span>
                          <span className="col-val">{item.precaution || 'Spray early morning or late afternoon during calm weather. Respect pre-harvest interval.'}</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* 6. RESPONSIBLE FIELD APPLICATION & SAFETY CHECKLIST */}
            <section className="rx-section-card rx-safety-checklist-card">
              <h2 className="rx-section-title">{strings.guidelines_heading}</h2>
              <ul className="rx-checklist-grid">
                <li>{strings.guide_1}</li>
                <li>{strings.guide_2}</li>
                <li>{strings.guide_3}</li>
                <li>{strings.guide_4}</li>
              </ul>
            </section>

            {/* 7. REGULATORY & AGRONOMIC DISCLAIMER (Zero false certifications/signatures) */}
            <footer className="rx-report-footer">
              <div className="rx-footer-advisory-box">
                <span className="footer-disclaimer-title">{strings.disclaimer_heading}</span>
                <p className="footer-disclaimer-body">{strings.disclaimer_text}</p>
              </div>

              <div className="rx-footer-audit-strip">
                <span>AgriScan 2.0 • AI-Assisted Agricultural Decision Support</span>
                <span>Ref: {rxId} • Generated via Local Gemma 3 Vision AI</span>
              </div>
            </footer>
          </div>
        </div>

        {/* Share Confirmation Modal Dialog */}
        {isShareModalOpen && (
          <div className="rx-share-dialog-overlay" onClick={() => setIsShareModalOpen(false)}>
            <div className="rx-share-dialog" onClick={(e) => e.stopPropagation()}>
              <div className="share-dialog-header">
                <h3>{strings.share_dialog_title}</h3>
                <button type="button" onClick={() => setIsShareModalOpen(false)} aria-label="Close Share Dialog">
                  <X size={18} />
                </button>
              </div>

              <p className="share-dialog-desc">{strings.share_dialog_desc}</p>

              <div className="share-preview-box">
                <pre>{buildShareableText()}</pre>
              </div>

              <div className="share-dialog-actions">
                <button type="button" className="btn-dialog-copy" onClick={handleCopyClipboard}>
                  <Copy size={15} />
                  <span>{copiedNotice ? strings.copied : strings.copy_clipboard}</span>
                </button>

                <button type="button" className="btn-dialog-whatsapp" onClick={handleShareWhatsApp}>
                  <ExternalLink size={15} />
                  <span>{strings.share_whatsapp}</span>
                </button>

                <button type="button" className="btn-dialog-cancel" onClick={() => setIsShareModalOpen(false)}>
                  <span>{strings.cancel}</span>
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
