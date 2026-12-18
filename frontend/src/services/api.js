import { DEMO_USERS, INITIAL_ALERTS, INITIAL_TRANSACTIONS } from '../data/mockProfiles';
import {
  analyzeMessageFallback,
  analyzeQrFallback,
  evaluateTransactionFallback,
  getRiskTier,
} from './fraudEngine';

const DEFAULT_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

function isLocalHostname() {
  if (typeof window === 'undefined') return true;
  const host = window.location.hostname;
  return host === 'localhost' || host === '127.0.0.1' || host === '::1';
}

export function getApiConfig() {
  const storedUrl = localStorage.getItem('payshield_api_url');
  const savedUrl = storedUrl || DEFAULT_BASE_URL;
  const savedMode = localStorage.getItem('payshield_api_mode') || 'auto'; // 'auto' | 'live' | 'demo'
  const hasCustomUrl = Boolean(storedUrl && storedUrl.trim() && !storedUrl.includes('localhost:8000'));
  return { baseUrl: savedUrl.replace(/\/$/, ''), mode: savedMode, hasCustomUrl };
}

export function saveApiConfig({ baseUrl, mode }) {
  if (baseUrl !== undefined) localStorage.setItem('payshield_api_url', baseUrl.trim().replace(/\/$/, ''));
  if (mode !== undefined) localStorage.setItem('payshield_api_mode', mode);
}

async function callBackend(path, options = {}) {
  const { baseUrl, mode, hasCustomUrl } = getApiConfig();
  if (mode === 'demo') {
    throw new Error('DEMO_MODE_FORCED');
  }
  // When opened on mobile via HTTPS/public URL without a custom public backend URL,
  // avoid waiting 3.5s on unreachable/mixed-content localhost:8000.
  if (mode === 'auto' && !isLocalHostname() && !hasCustomUrl && baseUrl.includes('localhost')) {
    throw new Error('MOBILE_INSTANT_DEMO');
  }

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 3500);

  try {
    const res = await fetch(`${baseUrl}${path}`, {
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
      signal: controller.signal,
      ...options,
    });
    clearTimeout(timeout);

    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    return await res.json();
  } catch (err) {
    clearTimeout(timeout);
    if (mode === 'live') {
      throw err;
    }
    throw new Error('BACKEND_UNREACHABLE');
  }
}

function normalizeRiskLevel(rawLevel, score) {
  const tier = getRiskTier(score);
  if (!rawLevel) return tier.level;
  const upper = String(rawLevel).toUpperCase();
  if (upper === 'CRITICAL' || upper === 'VERY_HIGH' || upper === 'VERY HIGH') return 'Very High';
  if (upper === 'HIGH') return 'High';
  if (upper === 'MEDIUM') return 'Medium';
  if (upper === 'LOW') return 'Low';
  return tier.level;
}

export async function checkBackendHealth() {
  const { baseUrl, mode } = getApiConfig();
  if (mode === 'demo') {
    return { status: 'demo', message: 'Local Demo Engine active' };
  }
  try {
    const data = await callBackend('/health');
    return { status: 'connected', message: data?.status || 'FastAPI Connected', baseUrl };
  } catch {
    return {
      status: mode === 'live' ? 'error' : 'fallback',
      message:
        mode === 'live'
          ? `Cannot reach ${baseUrl}`
          : `FastAPI offline (${baseUrl}) — using Local Demo Engine`,
      baseUrl,
    };
  }
}

export async function fetchDemoUsers() {
  try {
    const data = await callBackend('/api/v1/auth/demo-users');
    if (Array.isArray(data) && data.length > 0) return { users: data, source: 'FastAPI Backend' };
  } catch {
    // Fallback to local demo users
  }
  return { users: DEMO_USERS, source: 'Local Demo Data' };
}

export async function analyzeTransaction(payload, user) {
  try {
    const data = await callBackend('/api/v1/transaction/analyze', {
      method: 'POST',
      body: JSON.stringify({
        sender_id: user?.id || 'USER001',
        sender_upi_id: user?.upiId || 'rahul.sharma@okaxis',
        receiver_upi_id: payload.receiverUpi,
        amount: Number(payload.amount),
        transaction_type: 'UPI',
        timestamp: new Date().toISOString(),
        channel: payload.channel,
        tx_last_5_min: Number(payload.txLast5Min || 1),
        failed_attempts: Number(payload.failedAttempts || 0),
        device_changed: Boolean(payload.deviceChanged),
      }),
    });

    const riskScore = Number(data.risk_score ?? data.riskScore ?? 0);
    const tier = getRiskTier(riskScore);
    const reasons = Array.isArray(data.reasons) ? data.reasons : [];
    const shapFeatures =
      data.shapFeatures ||
      data.shap_features ||
      reasons.map((reason, idx) => ({
        feature: reason,
        impact: Math.max(8, Math.round((riskScore / Math.max(1, reasons.length)) * (1 - idx * 0.12))),
        value: 'Backend Risk Signal',
      }));

    return {
      source: 'FastAPI ML Backend',
      transactionId: data.transaction_id ? `TXN-${data.transaction_id}` : `TXN-${Date.now().toString().slice(-5)}`,
      riskScore,
      riskLevel: normalizeRiskLevel(data.risk_level ?? data.riskLevel, riskScore),
      recommendation: data.recommended_action || data.recommendation || tier.recommendation,
      ruleScore: data.rule_score ?? riskScore,
      mlProbability: Number((riskScore / 100).toFixed(2)),
      modelUsed: data.model_used || 'PayShield FastAPI Random Forest',
      featuresEvaluated: {
        amount: Number(payload.amount),
        amountDeviation: data.amount_deviation || 'Evaluated by backend',
        isNewReceiver: Boolean(payload.isNewReceiver),
        txIn5Min: Number(payload.txLast5Min || 1),
        isUnusualHour: Number(payload.hour ?? 14) < 8 || Number(payload.hour ?? 14) > 22,
        deviceChanged: Boolean(payload.deviceChanged),
        failedAttempts: Number(payload.failedAttempts || 0),
        channel: payload.channel || 'UPI',
      },
      shapFeatures,
    };
  } catch (err) {
    if (getApiConfig().mode === 'live') throw err;
    return evaluateTransactionFallback(payload, user);
  }
}

export async function analyzeQrOrUpi(payload, dynamicQrs = []) {
  try {
    const data = await callBackend('/api/v1/qr/analyze', {
      method: 'POST',
      body: JSON.stringify({ qr_payload: payload }),
    });
    return { ...data, source: 'FastAPI QR Engine' };
  } catch (err) {
    if (getApiConfig().mode === 'live') throw err;
    return analyzeQrFallback(payload, dynamicQrs);
  }
}

export async function createDynamicMerchantQr({ merchantName, merchantUpi, amount, note, ttlSeconds = 60 }) {
  const fixedAmount = Number(amount);
  const qrId = `PSQR-${Math.floor(100000 + Math.random() * 899999)}`;
  const cleanNote = (note || 'Shop Payment').trim();
  const params = new URLSearchParams({
    pa: merchantUpi.trim(),
    pn: merchantName.trim(),
    am: fixedAmount.toFixed(2),
    cu: 'INR',
    tr: qrId,
    tn: cleanNote,
    mode: '02',
  });
  const localRecord = {
    id: qrId,
    merchantName: merchantName.trim(),
    merchantUpi: merchantUpi.trim(),
    amount: fixedAmount,
    note: cleanNote,
    upiUri: `upi://pay?${params.toString()}`,
    status: 'ACTIVE',
    createdAt: Date.now(),
    expiresAt: Date.now() + ttlSeconds * 1000,
    ttlSeconds,
    paidAt: null,
    paymentRef: null,
    dismissReason: null,
    source: 'Local Dynamic QR Engine',
  };

  try {
    const data = await callBackend('/api/v1/merchant/orders', {
      method: 'POST',
      body: JSON.stringify({
        merchant_name: merchantName,
        merchant_upi: merchantUpi,
        amount: fixedAmount,
        note: cleanNote,
        ttl_seconds: ttlSeconds,
      }),
    });
    return {
      ...localRecord,
      id: data.order_id || localRecord.id,
      upiUri: data.upi_uri || localRecord.upiUri,
      source: 'FastAPI Merchant Protection',
    };
  } catch (err) {
    if (getApiConfig().mode === 'live') throw err;
    return localRecord;
  }
}

export async function confirmDynamicMerchantQr(qrRecord, paidAmount, customerUpi = 'customer@okicici') {
  const exactPaid = Number(paidAmount);
  try {
    const data = await callBackend(`/api/v1/merchant/orders/${encodeURIComponent(qrRecord.id)}/verify`, {
      method: 'POST',
      body: JSON.stringify({ paid_amount: exactPaid, customer_upi: customerUpi }),
    });
    return {
      accepted: Boolean(data.accepted ?? data.result === 'VERIFIED'),
      status: data.status || 'PAID_AND_DISMISSED',
      paymentRef: data.transaction_reference || data.paymentRef || `UPI-${Date.now().toString().slice(-8)}`,
      customerUpi,
      paidAmount: exactPaid,
      paidAt: Date.now(),
      dismissReason: data.reason || 'Exact payment verified — single-use QR dismissed',
      source: 'FastAPI Merchant Protection',
    };
  } catch (err) {
    if (getApiConfig().mode === 'live') throw err;
    if (qrRecord.status !== 'ACTIVE') {
      return {
        accepted: false,
        status: qrRecord.status,
        reason: `QR ${qrRecord.id} was already ${qrRecord.status.toLowerCase()} and dismissed. Single-use QR cannot be reused.`,
      };
    }
    if (Date.now() > qrRecord.expiresAt) {
      return {
        accepted: false,
        status: 'EXPIRED',
        reason: `QR ${qrRecord.id} expired before payment arrived and has been dismissed.`,
      };
    }
    if (Math.abs(exactPaid - qrRecord.amount) > 0.001) {
      return {
        accepted: false,
        status: 'ACTIVE',
        amountMismatch: true,
        reason: `Exact-amount lock violation: QR requires ₹${qrRecord.amount.toFixed(2)}, but received ₹${exactPaid.toFixed(2)}.`,
      };
    }
    return {
      accepted: true,
      status: 'PAID_AND_DISMISSED',
      paymentRef: `UPI-${Math.floor(10000000 + Math.random() * 89999999)}`,
      customerUpi,
      paidAmount: exactPaid,
      paidAt: Date.now(),
      dismissReason: 'Exact payment received — single-use QR dismissed',
    };
  }
}

export async function analyzeScamMessage(messageText) {
  try {
    const data = await callBackend('/api/v1/communication/analyze', {
      method: 'POST',
      body: JSON.stringify({ message: messageText }),
    });

    const riskScore = Number(data.risk_score ?? data.riskScore ?? 0);
    const tier = getRiskTier(riskScore);
    const reasons = Array.isArray(data.risk_reasons) ? data.risk_reasons : [];
    const extractedUpi = Array.isArray(data.extracted_upi_ids) ? data.extracted_upi_ids : [];
    const extractedUrls = Array.isArray(data.extracted_urls) ? data.extracted_urls : [];

    return {
      source: 'FastAPI Communication NLP',
      riskScore,
      riskLevel: normalizeRiskLevel(data.risk_level ?? data.riskLevel, riskScore),
      verdict: data.message_status || (riskScore >= 60 ? 'SUSPICIOUS' : 'SAFE'),
      recommendation: data.recommended_action || tier.recommendation,
      extractedUrls,
      matchedPhrases: [...extractedUpi, ...extractedUrls],
      indicators:
        reasons.map((r) => ({
          label: r,
          category: 'Backend NLP Signal',
          points: Math.max(10, Math.round(riskScore / Math.max(1, reasons.length))),
          snippet: extractedUpi[0] || extractedUrls[0] || 'Message pattern',
        })) || [],
    };
  } catch (err) {
    if (getApiConfig().mode === 'live') throw err;
    return analyzeMessageFallback(messageText);
  }
}

export async function fetchUserTransactions(userId) {
  try {
    const data = await callBackend(`/api/v1/merchant/transactions/${encodeURIComponent(userId)}`);
    if (Array.isArray(data)) return { items: data, source: 'FastAPI Backend' };
  } catch {
    // Fallback
  }
  return {
    items: INITIAL_TRANSACTIONS.filter((t) => !userId || t.userId === userId),
    source: 'Local Demo Data',
  };
}

export async function fetchUserAlerts(userId) {
  try {
    const data = await callBackend(`/api/v1/alerts?user_id=${encodeURIComponent(userId)}`);
    if (Array.isArray(data)) return { items: data, source: 'FastAPI Backend' };
  } catch {
    // Fallback
  }
  return {
    items: INITIAL_ALERTS.filter((a) => !userId || a.userId === userId),
    source: 'Local Demo Data',
  };
}
