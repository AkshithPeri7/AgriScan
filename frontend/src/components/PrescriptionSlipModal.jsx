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
  }
};

export default function PrescriptionSlipModal({ isOpen, onClose, diagnosis }) {
  const { farmerUser, selectedLang, selectedCrop, t = {}, userLocation } = useApp();
  const printAreaRef = useRef(null);
  const [zoomLevel, setZoomLevel] = useState(100);
  const [isShareModalOpen, setIsShareModalOpen] = useState(false);
  const [copiedNotice, setCopiedNotice] = useState(false);

  if (!isOpen || !diagnosis) return null;

  // Active translation dictionary with robust regional fallbacks
  const strings = REPORT_I18N[selectedLang] || REPORT_I18N.en;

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
  const farmerName = farmerUser?.name || 'Registered Cultivator';
  const regionName = userLocation?.city 
    ? `${userLocation.city}, ${userLocation.state || 'Karnataka'}`
    : 'Karnataka Agrarian Region';

  const cropName = getCropDisplayName(diagnosis.crop || selectedCrop || 'Tomato', selectedLang);
  const latinName = diagnosis.latin_name || (isSoil ? 'Pedological Soil Texture' : 'Phytopathological Foliar Specimen');
  
  // Real confidence (no fabricated percentages)
  const confidence = diagnosis.confidence;
  const severity = diagnosis.severity || 'Medium';
  const isHealthy = severity === 'Healthy' || diagnosis.disease_name?.toLowerCase().includes('healthy');
  
  // Real severity scores (0-4)
  const severityScore = diagnosis.visual_severity_score;
  const severityGrade = diagnosis.visual_severity_grade || (isHealthy ? 'Grade 0/4' : 'Grade 2/4');
  const severityLabel = diagnosis.visual_severity_label || (isHealthy ? 'Healthy foliar structure' : `${severity} severity`);

  // Observations
  const observations = diagnosis.image_observations || [];

  // Treatments
  const organicList = diagnosis.organic_cures || [];
  const chemicalList = diagnosis.chemical_cures || [];

  // Specimen photo (blob preview from live camera, uploaded photo, or image url)
  const specimenImage = diagnosis.image_preview || diagnosis.image_url || diagnosis.image || null;

  // Print Action
  const handlePrint = () => {
    window.print();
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
              title="Print to printer or Save as PDF via native browser dialog"
            >
              <Printer size={16} />
              <span>{strings.print_pdf_btn}</span>
            </button>

            {/* Share Summary Button */}
            <button 
              type="button" 
              className="btn-toolbar btn-share" 
              onClick={() => setIsShareModalOpen(true)}
              title="Share summary with fertilizer dealer or agronomist"
            >
              <Share2 size={16} />
              <span>{strings.share_btn}</span>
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
