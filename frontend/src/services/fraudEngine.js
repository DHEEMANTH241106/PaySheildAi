/**
 * Client-side fallback & demonstration engine mirroring the FastAPI + ML pipeline.
 * Used automatically when the FastAPI backend is offline or when Demo Mode is selected.
 */

export function getRiskTier(score) {
  if (score >= 80) {
    return {
      level: 'Very High',
      badgeClass: 'badge-critical',
      bannerClass: 'critical',
      color: '#dc2626',
      recommendation: 'BLOCK & VERIFY: Strong multi-signal fraud indicators detected. Do not approve PIN.',
    };
  }
  if (score >= 60) {
    return {
      level: 'High',
      badgeClass: 'badge-high',
      bannerClass: 'high',
      color: '#ea580c',
      recommendation: 'HOLD & CONFIRM: Unusual pattern detected. Call receiver independently before paying.',
    };
  }
  if (score >= 30) {
    return {
      level: 'Medium',
      badgeClass: 'badge-medium',
      bannerClass: 'medium',
      color: '#d97706',
      recommendation: 'PROCEED WITH CAUTION: Verify receiver name and UPI ID carefully.',
    };
  }
  return {
    level: 'Low',
    badgeClass: 'badge-low',
    bannerClass: 'low',
    color: '#059669',
    recommendation: 'SAFE TO PROCEED: Transaction aligns with user’s historical baseline.',
  };
}

const KNOWN_BAD_HANDLES = [
  'claim.prize',
  'lottery',
  'kyc.update',
  'refund.help',
  'quickloan',
  'cashback.win',
  'support.desk',
  'electricity.bill',
  'customs.clear',
];

export function evaluateTransactionFallback(payload, user) {
  const baseline = user?.baseline || {
    avgAmount: 520,
    maxAmount: 2000,
    usualHourStart: 8,
    usualHourEnd: 22,
    trustedReceivers: [],
  };

  const amount = Number(payload.amount) || 0;
  const txIn5Min = Number(payload.txLast5Min) || 1;
  const failedAttempts = Number(payload.failedAttempts) || 0;
  const hour = Number(payload.hour ?? 14);
  const receiverUpi = (payload.receiverUpi || '').trim().toLowerCase();

  const isTrusted = baseline.trustedReceivers.includes(receiverUpi);
  const isNewReceiver = payload.isNewReceiver ?? !isTrusted;
  const isUnusualHour = hour < baseline.usualHourStart || hour > baseline.usualHourEnd;
  const deviceChanged = Boolean(payload.deviceChanged);
  const rapidDrainSequence = Boolean(payload.rapidDrainSequence);

  const amountRatio = baseline.avgAmount > 0 ? amount / baseline.avgAmount : 1;
  const hasSuspiciousHandle = KNOWN_BAD_HANDLES.some((kw) => receiverUpi.includes(kw));

  let rulePoints = 0;
  const shapFeatures = [];

  // 1. Amount deviation
  if (amountRatio >= 10 || amount > baseline.maxAmount * 3) {
    rulePoints += 26;
    shapFeatures.push({
      feature: `Extreme Amount Deviation (${amountRatio.toFixed(1)}x avg)`,
      impact: 26,
      value: `₹${amount.toLocaleString('en-IN')} vs ₹${baseline.avgAmount} avg`,
    });
  } else if (amount > baseline.maxAmount) {
    rulePoints += 17;
    shapFeatures.push({
      feature: 'Above Historical Max Limit',
      impact: 17,
      value: `₹${amount.toLocaleString('en-IN')} > ₹${baseline.maxAmount} max`,
    });
  } else {
    shapFeatures.push({
      feature: 'Amount Within Normal Range',
      impact: -10,
      value: `₹${amount.toLocaleString('en-IN')}`,
    });
  }

  // 2. New receiver + reputation
  if (hasSuspiciousHandle) {
    rulePoints += 24;
    shapFeatures.push({
      feature: 'Suspicious UPI Handle Reputation',
      impact: 24,
      value: `${receiverUpi} matches scam lexicon`,
    });
  } else if (isNewReceiver) {
    rulePoints += 14;
    shapFeatures.push({
      feature: 'New / Unfamiliar Receiver',
      impact: 14,
      value: 'No prior transaction history',
    });
  } else {
    shapFeatures.push({
      feature: 'Known Trusted Receiver',
      impact: -16,
      value: receiverUpi || 'Repeat contact',
    });
  }

  // 3. Velocity
  if (txIn5Min >= 5) {
    rulePoints += 22;
    shapFeatures.push({
      feature: 'Burst Transaction Velocity',
      impact: 22,
      value: `${txIn5Min} attempts in last 5 min`,
    });
  } else if (txIn5Min >= 3) {
    rulePoints += 13;
    shapFeatures.push({
      feature: 'Elevated Transaction Velocity',
      impact: 13,
      value: `${txIn5Min} attempts in last 5 min`,
    });
  }

  // 4. Time of day
  if (isUnusualHour) {
    rulePoints += 12;
    shapFeatures.push({
      feature: 'Unusual Transaction Hour',
      impact: 12,
      value: `${String(hour).padStart(2, '0')}:00 outside ${baseline.usualHourStart}:00–${baseline.usualHourEnd}:00`,
    });
  }

  // 5. Device / session
  if (deviceChanged) {
    rulePoints += 14;
    shapFeatures.push({
      feature: 'New Device / Session Change',
      impact: 14,
      value: 'Device fingerprint mismatch',
    });
  }

  // 6. Failed attempts
  if (failedAttempts >= 2) {
    rulePoints += 10;
    shapFeatures.push({
      feature: 'Preceding Failed Attempts',
      impact: 10,
      value: `${failedAttempts} failed tries`,
    });
  }

  // 7. Rapid drain sequence
  if (rapidDrainSequence) {
    rulePoints += 18;
    shapFeatures.push({
      feature: 'Rapid In-Out Fund Sequence',
      impact: 18,
      value: 'Immediate forward transfer pattern',
    });
  }

  // Interaction dampening: familiar receiver during normal hours lowers false positives
  if (!isNewReceiver && !isUnusualHour && !deviceChanged && !hasSuspiciousHandle) {
    rulePoints = Math.max(4, rulePoints - 10);
  }

  const mlScore = Math.min(99, Math.max(3, Math.round(rulePoints * 0.94 + (payload.channel === 'Collect Request' ? 6 : 0))));
  const tier = getRiskTier(mlScore);

  return {
    source: 'Local ML Simulation',
    transactionId: `TXN-${Math.floor(10000 + Math.random() * 89999)}`,
    riskScore: mlScore,
    riskLevel: tier.level,
    recommendation: tier.recommendation,
    ruleScore: Math.min(100, Math.max(0, rulePoints)),
    mlProbability: Number((mlScore / 100).toFixed(2)),
    modelUsed: 'XGBoost + Isolation Forest (Fallback Demo)',
    featuresEvaluated: {
      amount,
      amountDeviation: `${amountRatio.toFixed(1)}x`,
      isNewReceiver,
      txIn5Min,
      isUnusualHour,
      deviceChanged,
      failedAttempts,
      channel: payload.channel || 'P2P Transfer',
    },
    shapFeatures: shapFeatures.sort((a, b) => Math.abs(b.impact) - Math.abs(a.impact)),
  };
}

export function analyzeQrFallback(rawInput, dynamicQrs = []) {
  const text = (rawInput || '').trim();
  const result = {
    source: 'Local QR Analyzer',
    rawPayload: text,
    isUpiUri: text.toLowerCase().startsWith('upi://pay'),
    payeeUpi: '',
    payeeName: '',
    amount: null,
    note: '',
    txRef: '',
    mode: 'Static QR',
    riskScore: 15,
    riskLevel: 'Low',
    flags: [],
    checks: [],
  };

  if (result.isUpiUri) {
    try {
      const normalized = text.replace(/^upi:\/\/pay\??/i, '');
      const params = new URLSearchParams(normalized);
      result.payeeUpi = params.get('pa') || '';
      result.payeeName = params.get('pn') || 'Unspecified Payee';
      result.amount = params.get('am') ? Number(params.get('am')) : null;
      result.note = params.get('tn') || '';
      result.txRef = params.get('tr') || '';
      result.mode = params.get('mode') === '02' || result.txRef.startsWith('PSQR-')
        ? 'Single-Use Dynamic QR'
        : params.get('am')
        ? 'Pre-filled Amount QR'
        : 'Open Amount QR';
    } catch {
      result.flags.push({ label: 'Malformed UPI URI query string', severity: 'high', points: 25 });
    }
  } else {
    result.payeeUpi = text;
    result.payeeName = 'Direct UPI ID Lookup';
    result.mode = 'Direct VPA Check';
  }

  let score = 8;
  const vpa = result.payeeUpi.toLowerCase();
  const pn = result.payeeName.toLowerCase();

  if (result.txRef) {
    const matchedDynamic = dynamicQrs.find((q) => q.id === result.txRef);
    if (matchedDynamic && matchedDynamic.status !== 'ACTIVE') {
      score += 78;
      result.flags.push({
        label: `Single-use QR (${result.txRef}) is already ${matchedDynamic.status} and dismissed — replay blocked`,
        severity: 'critical',
        points: 78,
      });
    } else if (matchedDynamic && matchedDynamic.status === 'ACTIVE') {
      result.checks.push({
        label: `Active single-use merchant QR locked to ₹${Number(matchedDynamic.amount).toFixed(2)}`,
        passed: true,
      });
    }
  }

  if (!vpa.includes('@')) {
    score += 35;
    result.flags.push({ label: 'Invalid UPI ID format (missing @handle)', severity: 'critical', points: 35 });
  } else {
    result.checks.push({ label: 'Valid VPA syntax (@handle present)', passed: true });
  }

  const matchedKeyword = KNOWN_BAD_HANDLES.find((kw) => vpa.includes(kw) || pn.includes(kw));
  if (matchedKeyword) {
    score += 48;
    result.flags.push({
      label: `Matches scam keyword pattern ("${matchedKeyword}")`,
      severity: 'critical',
      points: 48,
    });
  } else {
    result.checks.push({ label: 'No blacklisted scam tokens in VPA or Payee Name', passed: true });
  }

  if (/cashback|prize|lottery|reward|kyc|refund|urgent/i.test(result.note + ' ' + pn)) {
    score += 24;
    result.flags.push({
      label: 'Deceptive QR bait note ("cashback / prize / refund" lure)',
      severity: 'high',
      points: 24,
    });
  }

  if (result.amount && result.amount >= 5000 && result.isUpiUri) {
    score += 18;
    result.flags.push({
      label: `Pre-filled high amount (₹${result.amount.toLocaleString('en-IN')}) embedded in QR`,
      severity: 'medium',
      points: 18,
    });
  }

  // Check brand mismatch: e.g. Payee Name says "Amazon" or "HDFC" but handle looks personal
  const majorBrands = ['hdfc', 'sbi', 'icici', 'amazon', 'flipkart', 'phonepe', 'gpay', 'paytm', 'bescom'];
  const mentionedBrand = majorBrands.find((b) => pn.includes(b));
  if (mentionedBrand && !vpa.startsWith(mentionedBrand) && !vpa.includes('merchant') && !vpa.includes('biz')) {
    score += 28;
    result.flags.push({
      label: `Brand-to-VPA mismatch: claims "${result.payeeName}" but routes to "${result.payeeUpi}"`,
      severity: 'high',
      points: 28,
    });
  }

  // Known safe demo merchants
  if (['freshmart.blr@ybl', 'swiggy@axisbank', 'metro.blr@sbi', 'itc.dist@sbi'].includes(vpa)) {
    score = 6;
    result.flags = [];
    result.checks.push({ label: 'Verified merchant reputation in registry', passed: true });
  }

  result.riskScore = Math.min(98, score);
  const tier = getRiskTier(result.riskScore);
  result.riskLevel = tier.level;
  result.recommendation =
    result.riskScore >= 60
      ? 'Remember: You NEVER scan a QR code or enter a UPI PIN to RECEIVE money. Reject this QR immediately.'
      : tier.recommendation;

  return result;
}

export function analyzeMessageFallback(messageText) {
  const text = (messageText || '').trim();
  const lower = text.toLowerCase();

  let score = 5;
  const indicators = [];

  const rules = [
    {
      regex: /(kyc|pan|aadhaar|account).*(suspend|block|expir|deactivat|frozen)/i,
      label: 'Account suspension / KYC expiry scare tactic',
      points: 28,
      category: 'Urgency & Fear',
    },
    {
      regex: /(electricity|power|gas|water).*(disconnect|cut|tonight|9:30|unpaid)/i,
      label: 'Utility disconnection scam pattern',
      points: 30,
      category: 'Impersonation',
    },
    {
      regex: /(congratulations|won|winner|lottery|cashback|reward|scratch card|claim ₹)/i,
      label: 'Fake lottery / cashback reward lure',
      points: 26,
      category: 'Social Engineering',
    },
    {
      regex: /(bit\.ly|tinyurl\.com|rb\.gy|t\.co|cutt\.ly|shorturl|ngrok|vercel\.app\/pay)/i,
      label: 'Obfuscated or shortened phishing URL',
      points: 27,
      category: 'Malicious Link',
    },
    {
      regex: /(anydesk|teamviewer|quicksupport|rustdesk|apk|download app)/i,
      label: 'Remote screen-share / malicious APK instruction',
      points: 35,
      category: 'Device Takeover',
    },
    {
      regex: /(enter pin|upi pin|scan qr to receive|accept collect|approve request to get)/i,
      label: 'PIN / QR reversal trap ("enter PIN to receive money")',
      points: 36,
      category: 'UPI Trap',
    },
    {
      regex: /(urgent|immediately|within 2 hours|today only|last warning|verify now)/i,
      label: 'High-pressure urgency cue',
      points: 14,
      category: 'Urgency & Fear',
    },
  ];

  const matchedPhrases = [];

  rules.forEach((rule) => {
    const match = text.match(rule.regex);
    if (match) {
      score += rule.points;
      indicators.push({
        label: rule.label,
        category: rule.category,
        points: rule.points,
        snippet: match[0],
      });
      matchedPhrases.push(match[0]);
    }
  });

  // Extract URLs
  const urlMatches = text.match(/https?:\/\/[^\s]+|www\.[^\s]+|bit\.ly\/[^\s]+/gi) || [];
  const suspiciousUrls = urlMatches.filter(
    (u) => !/(sbi\.co\.in|hdfcbank\.com|icicibank\.com|npci\.org\.in)/i.test(u)
  );

  if (suspiciousUrls.length > 0 && indicators.every((i) => i.category !== 'Malicious Link')) {
    score += 20;
    indicators.push({
      label: `Unverified external link (${suspiciousUrls[0]})`,
      category: 'Malicious Link',
      points: 20,
      snippet: suspiciousUrls[0],
    });
  }

  // Benign message dampening
  if (indicators.length === 0 && /(debited|credited|upi ref|available balance|thank you for ordering)/i.test(lower)) {
    score = 6;
  }

  const finalScore = Math.min(99, score);
  const tier = getRiskTier(finalScore);

  return {
    source: 'Local NLP Classifier',
    riskScore: finalScore,
    riskLevel: tier.level,
    verdict:
      finalScore >= 60
        ? 'Likely Phishing / UPI Scam Message'
        : finalScore >= 30
        ? 'Suspicious Message — Verify Sender'
        : 'Appears Benign',
    recommendation:
      finalScore >= 60
        ? 'Do NOT click links, call numbers inside the SMS, or share OTP/UPI PIN. Report via Chakshu (sancharsaathi.gov.in) or 1930.'
        : tier.recommendation,
    extractedUrls: urlMatches,
    matchedPhrases,
    indicators,
  };
}
