export const SUPPORTED_LANGUAGES = [
  { code: 'en', label: 'English', nativeLabel: 'English', speechLang: 'en-IN' },
  { code: 'te', label: 'Telugu', nativeLabel: 'తెలుగు', speechLang: 'te-IN' },
  { code: 'hi', label: 'Hindi', nativeLabel: 'हिन्दी', speechLang: 'hi-IN' },
];

export const TRANSLATIONS = {
  en: {
    brandName: 'PayShield AI',
    brandSub: 'UPI Fraud Defense Suite',
    skipToContent: 'Skip to main content',
    elderMode: 'Elder Mode',
    elderModeDesc: 'Larger text, high contrast & voice alerts',
    voiceReadAloud: 'Listen',
    voiceStop: 'Stop Voice',
    languageLabel: 'Language',

    // Navigation
    navHome: 'Home Overview',
    navBottomHome: 'Home',
    navShopQr: 'Shop QR',
    navMerchantQr: 'Merchant Dynamic QR',
    navPayMl: 'Pay ML',
    navTxMl: 'Transaction ML',
    navShield: 'Shield',
    navQrAnalyzer: 'QR & UPI Analyzer',
    navScamSms: 'Scam SMS & URL',
    navAlerts: 'Alerts',
    navAlertsHistory: 'Alerts & History',
    switchDemoProfile: 'Switch Demo Profile',
    mobileView: 'Mobile View',
    desktopView: 'Desktop View',
    phoneQr: 'Phone QR',
    installApp: 'Install App',
    fastapiConnected: 'FastAPI Connected',
    demoEngine: 'Demo Engine',

    // Page Titles
    pageHomeTitle: 'PayShield Mobile',
    pageHomeSub: 'UPI fraud posture & 30-day behavioral summary',
    pageMerchantTitle: 'Dynamic Merchant QR',
    pageMerchantSub: 'Single-use exact-amount shop QR (1-min auto-dismiss)',
    pageTxTitle: 'Transaction ML',
    pageTxSub: 'Random Forest / XGBoost scoring & behavioral anomaly checks',
    pageQrTitle: 'QR & UPI Shield',
    pageQrSub: 'Decode payment QRs, catch tampering & detect dismissed QR replays',
    pageScamTitle: 'Scam SMS & URL',
    pageScamSub: 'NLP phishing classification, urgency cues & malicious link screening',
    pageAlertsTitle: 'Alerts & History',
    pageAlertsSub: 'Explainable SHAP reasons, hourly baseline & transaction ledger',

    // Login
    loginHeroTag: 'AI-Powered Digital Payment Safety Platform',
    loginHeroDesc:
      'Detect fraudulent UPI transactions, malicious payment QR codes, and phishing SMS/WhatsApp scams before you enter your PIN — with explainable SHAP risk reasoning.',
    loginDemoTab: 'Demo Personas',
    loginCustomTab: 'Custom Sign-In',
    loginSelectTitle: 'Select a Demo User Profile',
    loginSelectSub: 'Each persona carries a 30-day behavioral baseline to test personalized fraud protection.',
    loginLaunchBtn: 'Launch PayShield Dashboard',
    loginCustomTitle: 'Sign In with UPI Profile',
    loginCustomSub: 'Enter your name and UPI VPA to start a monitored session.',
    loginContinueBtn: 'Continue to Dashboard',
    fullName: 'Full Name',
    upiIdLabel: 'UPI ID (VPA)',

    // Dashboard Overview
    kpiScreened: 'Screened Transactions',
    kpiFlagged: 'Flagged / Blocked',
    kpiActiveAlerts: 'Active Alerts',
    kpiAvgSpend: 'Baseline Avg Spend',
    bannerMerchantTitle: 'Merchant Dynamic Single-Use QR',
    bannerMerchantSub:
      'Generate an exact-amount QR (e.g. ₹50) at the shop counter — auto-dismisses as soon as paid.',
    createBillQr: 'Create Bill QR',
    modulesHeading: 'PayShield AI Protection Modules',
    recentTxTitle: 'Recent Screened Transactions',
    viewAll: 'View All',

    // Elderly Safety Tips
    elderSafetyBannerTitle: 'Simple UPI Safety Rules',
    elderSafetyBannerBody:
      'Never enter your UPI PIN or scan a QR code to RECEIVE money. PayShield AI checks every request before you pay.',

    // Risk Tiers
    riskLow: 'Low',
    riskMedium: 'Medium',
    riskHigh: 'High',
    riskCritical: 'Very High',
    riskSuffix: 'RISK',
    compositeRiskScore: 'Composite Risk Score',

    // Merchant Dynamic QR
    merchantBannerTitle: 'Merchant Dynamic Single-Use QR',
    merchantBannerSub:
      'Lock exact bill amount (e.g. ₹50). Once paid, the QR auto-dismisses so it cannot be reused.',
    createExactQrTitle: 'Create Exact-Amount Payment QR',
    createExactQrSub: 'Enter bill total for the customer at the counter',
    exactBillAmount: 'Exact Bill Amount (₹)',
    shopNameLabel: 'Shop / Merchant Name',
    merchantUpiLabel: 'Merchant UPI ID',
    billNoteLabel: 'Bill / Order Note',
    autoDismissTimer: 'Auto-Dismiss Timer',
    generateSingleUseBtn: 'Generate Single-Use ₹{amount} QR',
    customerScanTerminal: 'Customer Scan Terminal',
    awaitingPayment: 'AWAITING PAYMENT',
    paidAndDismissed: 'PAID & DISMISSED',
    fixedExactAmount: 'Fixed Exact Amount',
    expiresIn: 'Expires In',
    receiveExactDismissBtn: 'Receive Exact ₹{amount} & Dismiss QR',
    testMismatchBtn: 'Test Mismatch (₹{amount})',
    copyUriBtn: 'Copy UPI URI',
    copiedBtn: 'Copied URI!',
    dismissBtn: 'Dismiss',
    testReplayBtn: 'Test Replay Scan on Dismissed QR',
    verifyInShieldBtn: 'Verify in QR Shield',
    dynamicQrHistory: 'Dynamic QR Session History',

    // Transaction ML
    txFormTitle: 'Transaction Feature Simulator',
    txFormSub: 'Enter payment parameters to extract ML features & compute risk score',
    analyzeRiskBtn: 'Analyze Risk with ML',
    analyzingBtn: 'Scoring Transaction...',
    resetBtn: 'Reset',
    mlAssessmentTitle: 'ML Fraud Assessment',
    shapWhyTitle: 'Why Was This Flagged? (SHAP Feature Contributions)',

    // QR & Scam
    qrInspectorTitle: 'QR Payload & VPA Inspector',
    analyzeQrBtn: 'Analyze QR & Receiver Risk',
    scamTitle: 'Scam Message & Phishing URL Analyzer',
    scanMsgBtn: 'Scan Message & Links',

    // Alerts
    alertsTitle: 'Personalized Fraud Alerts',
    markReviewed: 'Mark Reviewed',
    blockReceiver: 'Block Receiver',
    txLedgerTitle: 'Transaction History & Risk Ledger',
    inspectBtn: 'Inspect',
  },

  te: {
    brandName: 'PayShield AI',
    brandSub: 'UPI మోసాల రక్షణ యాప్',
    skipToContent: 'ప్రధాన విషయానికి వెళ్లండి',
    elderMode: 'పెద్దల మోడ్',
    elderModeDesc: 'పెద్ద అక్షరాలు, స్పష్టమైన రంగులు & వాయిస్ హెచ్చరికలు',
    voiceReadAloud: 'వినండి',
    voiceStop: 'ఆపండి',
    languageLabel: 'భాష',

    // Navigation
    navHome: 'హోమ్ వివరాలు',
    navBottomHome: 'హోమ్',
    navShopQr: 'షాప్ QR',
    navMerchantQr: 'వ్యాపారి డైనమిక్ QR',
    navPayMl: 'చెల్లింపు ML',
    navTxMl: 'లావాదేవీ ML',
    navShield: 'రక్షణ',
    navQrAnalyzer: 'QR & UPI తనిఖీ',
    navScamSms: 'మోసపు SMS & లింక్',
    navAlerts: 'హెచ్చరికలు',
    navAlertsHistory: 'హెచ్చరికలు & చరిత్ర',
    switchDemoProfile: 'డెమో యూజర్ మార్చండి',
    mobileView: 'మొబైల్ వ్యూ',
    desktopView: 'డెస్క్‌టాప్ వ్యూ',
    phoneQr: 'ఫోన్ QR',
    installApp: 'యాప్ ఇన్‌స్టాల్',
    fastapiConnected: 'FastAPI కనెక్ట్ అయింది',
    demoEngine: 'డెమో ఇంజిన్',

    // Page Titles
    pageHomeTitle: 'PayShield మొబైల్',
    pageHomeSub: 'మీ UPI భద్రత & 30 రోజుల ఖర్చు వివరాలు',
    pageMerchantTitle: 'డైనమిక్ వ్యాపారి QR',
    pageMerchantSub: 'ఒక్కసారి మాత్రమే పనిచేసే ఖచ్చితమైన మొత్తం QR (1 నిమిషం గడువు)',
    pageTxTitle: 'లావాదేవీ ML తనిఖీ',
    pageTxSub: 'AI రిస్క్ స్కోర్ & అనుమానాస్పద చెల్లింపుల గుర్తింపు',
    pageQrTitle: 'QR & UPI రక్షణ',
    pageQrSub: 'QR కోడ్ స్కాన్ తనిఖీ & నకిలీ UPI ID గుర్తింపు',
    pageScamTitle: 'మోసపు SMS & లింక్ తనిఖీ',
    pageScamSub: 'నకిలీ మెసేజ్‌లు, KYC బెదిరింపులు & ప్రమాదకర లింక్‌ల గుర్తింపు',
    pageAlertsTitle: 'హెచ్చరికలు & చరిత్ర',
    pageAlertsSub: 'SHAP కారణాలు, సమయ విశ్లేషణ & పాత లావాదేవీల జాబితా',

    // Login
    loginHeroTag: 'AI ఆధారిత డిజిటల్ చెల్లింపు భద్రత',
    loginHeroDesc:
      'మీరు UPI పిన్ నమోదు చేసే ముందే మోసపూరిత లావాదేవీలు, నకిలీ QR కోడ్‌లు మరియు ఫిషింగ్ SMS/WhatsApp మెసేజ్‌లను గుర్తించి హెచ్చరిస్తుంది.',
    loginDemoTab: 'డెమో యూజర్లు',
    loginCustomTab: 'కస్టమ్ సైన్-ఇన్',
    loginSelectTitle: 'డెమో యూజర్‌ను ఎంచుకోండి',
    loginSelectSub: 'ప్రతి యూజర్‌కు 30 రోజుల సాధారణ చెల్లింపు నమూనా ఉంటుంది.',
    loginLaunchBtn: 'PayShield డాష్‌బోర్డ్ ప్రారంభించండి',
    loginCustomTitle: 'UPI ప్రొఫైల్‌తో సైన్ ఇన్ చేయండి',
    loginCustomSub: 'మీ పేరు మరియు UPI ID నమోదు చేయండి.',
    loginContinueBtn: 'డాష్‌బోర్డ్‌కు వెళ్లండి',
    fullName: 'పూర్తి పేరు',
    upiIdLabel: 'UPI ID (VPA)',

    // Dashboard Overview
    kpiScreened: 'తనిఖీ చేసిన లావాదేవీలు',
    kpiFlagged: 'ఆపిన / హెచ్చరించినవి',
    kpiActiveAlerts: 'ప్రస్తుత హెచ్చరికలు',
    kpiAvgSpend: 'సగటు సాధారణ ఖర్చు',
    bannerMerchantTitle: 'వ్యాపారి డైనమిక్ సింగిల్-యూజ్ QR',
    bannerMerchantSub:
      'షాప్ వద్ద ఖచ్చితమైన బిల్లుకు (ఉదా. ₹50) QR సృష్టించండి — డబ్బు వచ్చిన వెంటనే QR రద్దవుతుంది.',
    createBillQr: 'బిల్ QR సృష్టించండి',
    modulesHeading: 'PayShield AI రక్షణ విభాగాలు',
    recentTxTitle: 'ఇటీవలి తనిఖీ లావాదేవీలు',
    viewAll: 'అన్నీ చూడండి',

    // Elderly Safety Tips
    elderSafetyBannerTitle: 'సులభమైన UPI భద్రత నియమాలు',
    elderSafetyBannerBody:
      'డబ్బు తీసుకోవడానికి ఎప్పుడూ UPI పిన్ కొట్టవద్దు లేదా QR స్కాన్ చేయవద్దు. ప్రతి చెల్లింపు ముందు PayShield AI తనిఖీ చేస్తుంది.',

    // Risk Tiers
    riskLow: 'తక్కువ',
    riskMedium: 'మధ్యస్థం',
    riskHigh: 'ఎక్కువ',
    riskCritical: 'చాలా ఎక్కువ',
    riskSuffix: 'ప్రమాదం',
    compositeRiskScore: 'మొత్తం రిస్క్ స్కోర్',

    // Merchant Dynamic QR
    merchantBannerTitle: 'వ్యాపారి డైనమిక్ సింగిల్-యూజ్ QR',
    merchantBannerSub:
      'ఖచ్చితమైన బిల్లు (ఉదా. ₹50) లాక్ చేయండి. చెల్లింపు పూర్తయిన వెంటనే QR ఆటోమేటిక్‌గా రద్దవుతుంది.',
    createExactQrTitle: 'ఖచ్చితమైన మొత్తం చెల్లింపు QR సృష్టించండి',
    createExactQrSub: 'కౌంటర్ వద్ద కస్టమర్ బిల్లు మొత్తం నమోదు చేయండి',
    exactBillAmount: 'ఖచ్చితమైన బిల్లు మొత్తం (₹)',
    shopNameLabel: 'షాప్ / వ్యాపారి పేరు',
    merchantUpiLabel: 'వ్యాపారి UPI ID',
    billNoteLabel: 'బిల్లు / వస్తువు వివరం',
    autoDismissTimer: 'ఆటో-డిస్మిస్ సమయం',
    generateSingleUseBtn: '₹{amount} సింగిల్-యూజ్ QR సృష్టించండి',
    customerScanTerminal: 'కస్టమర్ స్కాన్ స్క్రీన్',
    awaitingPayment: 'చెల్లింపు కోసం వేచి ఉంది',
    paidAndDismissed: 'చెల్లింపు జరిగింది & QR రద్దయింది',
    fixedExactAmount: 'నిర్ణీత ఖచ్చిత మొత్తం',
    expiresIn: 'మిగిలిన సమయం',
    receiveExactDismissBtn: 'ఖచ్చితంగా ₹{amount} స్వీకరించి QR రద్దు చేయండి',
    testMismatchBtn: 'తక్కువ మొత్తం పరీక్ష (₹{amount})',
    copyUriBtn: 'UPI లింక్ కాపీ',
    copiedBtn: 'కాపీ అయింది!',
    dismissBtn: 'రద్దు చేయండి',
    testReplayBtn: 'రద్దయిన QR మళ్లీ స్కాన్ పరీక్షించండి',
    verifyInShieldBtn: 'QR రక్షణలో తనిఖీ చేయండి',
    dynamicQrHistory: 'డైనమిక్ QR సెషన్ చరిత్ర',

    // Transaction ML
    txFormTitle: 'లావాదేవీ రిస్క్ సిమ్యులేటర్',
    txFormSub: 'చెల్లింపు వివరాలు నమోదు చేసి ML రిస్క్ స్కోర్ తెలుసుకోండి',
    analyzeRiskBtn: 'ML తో రిస్క్ తనిఖీ చేయండి',
    analyzingBtn: 'తనిఖీ జరుగుతోంది...',
    resetBtn: 'రీసెట్',
    mlAssessmentTitle: 'ML మోసం విశ్లేషణ ఫలితం',
    shapWhyTitle: 'ఈ హెచ్చరిక ఎందుకు వచ్చింది? (SHAP కారణాలు)',

    // QR & Scam
    qrInspectorTitle: 'QR కోడ్ & UPI ID తనిఖీ',
    analyzeQrBtn: 'QR & రిసీవర్ రిస్క్ తనిఖీ చేయండి',
    scamTitle: 'మోసపు SMS & ఫిషింగ్ లింక్ తనిఖీ',
    scanMsgBtn: 'మెసేజ్ & లింక్‌లను తనిఖీ చేయండి',

    // Alerts
    alertsTitle: 'వ్యక్తిగత మోసాల హెచ్చరికలు',
    markReviewed: 'చూశాను',
    blockReceiver: 'రిసీవర్‌ను బ్లాక్ చేయండి',
    txLedgerTitle: 'లావాదేవీల చరిత్ర & రిస్క్ పట్టిక',
    inspectBtn: 'వివరాలు',
  },

  hi: {
    brandName: 'PayShield AI',
    brandSub: 'UPI धोखाधड़ी सुरक्षा ऐप',
    skipToContent: 'मुख्य सामग्री पर जाएं',
    elderMode: 'वरिष्ठ मोड',
    elderModeDesc: 'बड़े अक्षर, स्पष्ट रंग और आवाज़ चेतावनी',
    voiceReadAloud: 'सुनें',
    voiceStop: 'रोकें',
    languageLabel: 'भाषा',

    // Navigation
    navHome: 'होम डैशबोर्ड',
    navBottomHome: 'होम',
    navShopQr: 'दुकान QR',
    navMerchantQr: 'व्यापारी डायनेमिक QR',
    navPayMl: 'पेमेंट ML',
    navTxMl: 'लेनदेन ML',
    navShield: 'सुरक्षा',
    navQrAnalyzer: 'QR और UPI जांच',
    navScamSms: 'फर्जी SMS और लिंक',
    navAlerts: 'अलर्ट',
    navAlertsHistory: 'अलर्ट और इतिहास',
    switchDemoProfile: 'डेमो यूज़र बदलें',
    mobileView: 'मोबाइल व्यू',
    desktopView: 'डेस्कटॉप व्यू',
    phoneQr: 'फ़ोन QR',
    installApp: 'ऐप इंस्टॉल करें',
    fastapiConnected: 'FastAPI जुड़ा है',
    demoEngine: 'डेमो इंजन',

    // Page Titles
    pageHomeTitle: 'PayShield मोबाइल',
    pageHomeSub: 'UPI सुरक्षा स्थिति और 30-दिन का व्यवहार सारांश',
    pageMerchantTitle: 'डायनेमिक मर्चेंट QR',
    pageMerchantSub: 'एक बार उपयोग होने वाला सटीक राशि QR (1 मिनट टाइमर)',
    pageTxTitle: 'लेनदेन ML जांच',
    pageTxSub: 'AI जोखिम स्कोर और संदिग्ध भुगतान की पहचान',
    pageQrTitle: 'QR और UPI सुरक्षा',
    pageQrSub: 'पेमेंट QR डिकोड करें, छेड़छाड़ और दोबारा स्कैन पकड़ें',
    pageScamTitle: 'फर्जी SMS और URL जांच',
    pageScamSub: 'नकली KYC धमकी, शॉर्ट लिंक और पिन ट्रैप की पहचान',
    pageAlertsTitle: 'अलर्ट और इतिहास',
    pageAlertsSub: 'SHAP कारण, समय पैटर्न और लेनदेन रिकॉर्ड',

    // Login
    loginHeroTag: 'AI आधारित डिजिटल पेमेंट सुरक्षा प्लेटफ़ॉर्म',
    loginHeroDesc:
      'UPI पिन डालने से पहले ही संदिग्ध लेनदेन, नकली पेमेंट QR कोड और फ़िशिंग SMS/WhatsApp संदेशों को पहचानें — स्पष्ट SHAP कारणों के साथ।',
    loginDemoTab: 'डेमो प्रोफ़ाइल',
    loginCustomTab: 'कस्टम साइन-इन',
    loginSelectTitle: 'डेमो यूज़र प्रोफ़ाइल चुनें',
    loginSelectSub: 'हर प्रोफ़ाइल का 30-दिन का सामान्य खर्च रिकॉर्ड मौजूद है।',
    loginLaunchBtn: 'PayShield डैशबोर्ड खोलें',
    loginCustomTitle: 'UPI प्रोफ़ाइल से साइन इन करें',
    loginCustomSub: 'अपना नाम और UPI ID दर्ज करें।',
    loginContinueBtn: 'डैशबोर्ड पर जाएं',
    fullName: 'पूरा नाम',
    upiIdLabel: 'UPI ID (VPA)',

    // Dashboard Overview
    kpiScreened: 'जांचे गए लेनदेन',
    kpiFlagged: 'रोके / संदिग्ध',
    kpiActiveAlerts: 'सक्रिय अलर्ट',
    kpiAvgSpend: 'औसत सामान्य खर्च',
    bannerMerchantTitle: 'व्यापारी डायनेमिक सिंगल-यूज़ QR',
    bannerMerchantSub:
      'दुकान पर सटीक बिल (जैसे ₹50) का QR बनाएं — भुगतान मिलते ही QR अपने आप बंद हो जाता है।',
    createBillQr: 'बिल QR बनाएं',
    modulesHeading: 'PayShield AI सुरक्षा मॉड्यूल',
    recentTxTitle: 'हाल ही में जांचे गए लेनदेन',
    viewAll: 'सभी देखें',

    // Elderly Safety Tips
    elderSafetyBannerTitle: 'आसान UPI सुरक्षा नियम',
    elderSafetyBannerBody:
      'पैसे प्राप्त करने के लिए कभी भी UPI पिन न डालें और न ही QR स्कैन करें। PayShield AI हर भुगतान की पहले जांच करता है।',

    // Risk Tiers
    riskLow: 'कम',
    riskMedium: 'मध्यम',
    riskHigh: 'अधिक',
    riskCritical: 'बहुत अधिक',
    riskSuffix: 'जोखिम',
    compositeRiskScore: 'कुल जोखिम स्कोर',

    // Merchant Dynamic QR
    merchantBannerTitle: 'व्यापारी डायनेमिक सिंगल-यूज़ QR',
    merchantBannerSub:
      'सटीक बिल राशि (जैसे ₹50) लॉक करें। भुगतान होते ही QR तुरंत समाप्त हो जाता है।',
    createExactQrTitle: 'सटीक राशि पेमेंट QR बनाएं',
    createExactQrSub: 'काउंटर पर ग्राहक के बिल की राशि दर्ज करें',
    exactBillAmount: 'सटीक बिल राशि (₹)',
    shopNameLabel: 'दुकान / व्यापारी का नाम',
    merchantUpiLabel: 'व्यापारी UPI ID',
    billNoteLabel: 'बिल / सामान का विवरण',
    autoDismissTimer: 'ऑटो-बंद टाइमर',
    generateSingleUseBtn: '₹{amount} सिंगल-यूज़ QR बनाएं',
    customerScanTerminal: 'ग्राहक स्कैन स्क्रीन',
    awaitingPayment: 'भुगतान की प्रतीक्षा',
    paidAndDismissed: 'भुगतान सफल और QR बंद',
    fixedExactAmount: 'निश्चित सटीक राशि',
    expiresIn: 'शेष समय',
    receiveExactDismissBtn: 'सटीक ₹{amount} प्राप्त करें और QR बंद करें',
    testMismatchBtn: 'कम राशि परीक्षण (₹{amount})',
    copyUriBtn: 'UPI लिंक कॉपी करें',
    copiedBtn: 'कॉपी हो गया!',
    dismissBtn: 'रद्द करें',
    testReplayBtn: 'बंद QR पर दोबारा स्कैन जांचें',
    verifyInShieldBtn: 'QR सुरक्षा में जांचें',
    dynamicQrHistory: 'डायनेमिक QR सत्र इतिहास',

    // Transaction ML
    txFormTitle: 'लेनदेन जोखिम सिम्युलेटर',
    txFormSub: 'भुगतान विवरण दर्ज करें और ML जोखिम स्कोर जांचें',
    analyzeRiskBtn: 'ML से जोखिम जांचें',
    analyzingBtn: 'जांच हो रही है...',
    resetBtn: 'रीसेट',
    mlAssessmentTitle: 'ML धोखाधड़ी मूल्यांकन',
    shapWhyTitle: 'यह चेतावनी क्यों दिखी? (SHAP कारण)',

    // QR & Scam
    qrInspectorTitle: 'QR कोड और UPI ID जांचकर्ता',
    analyzeQrBtn: 'QR और प्राप्तकर्ता जोखिम जांचें',
    scamTitle: 'फर्जी SMS और फ़िशिंग लिंक जांचकर्ता',
    scanMsgBtn: 'संदेश और लिंक स्कैन करें',

    // Alerts
    alertsTitle: 'व्यक्तिगत धोखाधड़ी अलर्ट',
    markReviewed: 'समीक्षित करें',
    blockReceiver: 'प्राप्तकर्ता ब्लॉक करें',
    txLedgerTitle: 'लेनदेन इतिहास और जोखिम तालिका',
    inspectBtn: 'जांचें',
  },
};

export function translate(lang, key, vars = {}) {
  const dict = TRANSLATIONS[lang] || TRANSLATIONS.en;
  let text = dict[key] ?? TRANSLATIONS.en[key] ?? key;
  Object.entries(vars).forEach(([k, v]) => {
    text = text.replace(new RegExp(`\\{${k}\\}`, 'g'), String(v));
  });
  return text;
}

export function speakMessage(text, lang = 'en') {
  if (typeof window === 'undefined' || !('speechSynthesis' in window) || !text) {
    return false;
  }
  try {
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    const meta = SUPPORTED_LANGUAGES.find((l) => l.code === lang) || SUPPORTED_LANGUAGES[0];
    utterance.lang = meta.speechLang;
    utterance.rate = 0.92; // Slightly slower & clearer for elderly users
    window.speechSynthesis.speak(utterance);
    return true;
  } catch {
    return false;
  }
}

export function stopSpeaking() {
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    window.speechSynthesis.cancel();
  }
}
