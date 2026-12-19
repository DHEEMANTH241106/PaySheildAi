import AsyncStorage from '@react-native-async-storage/async-storage';
import Constants from 'expo-constants';
import { File as ExpoFile } from 'expo-file-system';
import { Platform } from 'react-native';
import { getDefaultApiBaseUrl, type ApiPlatform } from './apiBaseUrl';
import { getPrivacyConsent } from '../storage/preferences';
import { requiresPrivacyConsent } from './privacyPolicy';
import type {
  CommunicationResponse,
  FraudReportResponse,
  MerchantAlert,
  MerchantDashboard,
  MerchantOrder,
  MerchantProfile,
  PaymentStatus,
  PaymentVerification,
  QrPaymentSession,
  ScreenshotVerificationResponse,
  SimulatedPayment,
  TransactionAssessmentRequest,
  TransactionAssessmentResponse,
} from '../types/api';

const API_BASE_KEY = 'payshield.apiBaseUrl';
const DEFAULT_TIMEOUT_MS = 15_000;

export class ApiError extends Error {
  readonly status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

function defaultBaseUrl(): string {
  const platform: ApiPlatform = Platform.OS === 'android'
    ? 'android'
    : Platform.OS === 'web'
      ? 'web'
      : 'ios';
  return getDefaultApiBaseUrl(
    platform,
    Constants.expoConfig?.hostUri,
    process.env.EXPO_PUBLIC_API_BASE_URL,
  );
}

export async function getApiBaseUrl(): Promise<string> {
  const saved = await AsyncStorage.getItem(API_BASE_KEY);
  const configured = saved?.trim() || defaultBaseUrl();
  return configured.replace(/\/+$/, '');
}

export async function saveApiBaseUrl(value: string): Promise<void> {
  const trimmed = value.trim().replace(/\/+$/, '');
  if (trimmed) {
    let parsed: URL;
    try {
      parsed = new URL(trimmed);
    } catch {
      throw new Error('Enter a valid API URL, including http:// or https://.');
    }
    if (!['http:', 'https:'].includes(parsed.protocol)) {
      throw new Error('The API URL must use HTTP or HTTPS.');
    }
    await AsyncStorage.setItem(API_BASE_KEY, trimmed);
    return;
  }
  await AsyncStorage.removeItem(API_BASE_KEY);
}

function errorMessage(payload: unknown, fallback: string): string {
  if (typeof payload === 'string' && payload.trim()) return payload;
  if (typeof payload === 'object' && payload !== null && 'detail' in payload) {
    const detail = payload.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) {
      return detail
        .map((item) =>
          typeof item === 'object' && item !== null && 'msg' in item && typeof item.msg === 'string'
            ? item.msg
            : '',
        )
        .filter(Boolean)
        .join('; ') || fallback;
    }
  }
  return fallback;
}

async function request<T>(
  path: string,
  init: RequestInit = {},
  timeoutMs = DEFAULT_TIMEOUT_MS,
): Promise<T> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  try {
    if (requiresPrivacyConsent(path, init.method) && !(await getPrivacyConsent())) {
      throw new ApiError('Privacy consent is required before sending demo data. Accept the notice on onboarding.');
    }
    const baseUrl = await getApiBaseUrl();
    const response = await fetch(`${baseUrl}${path}`, { ...init, signal: controller.signal });
    const body = await response.text();
    let payload: unknown = undefined;
    if (body) {
      try {
        payload = JSON.parse(body) as unknown;
      } catch {
        if (response.ok) throw new ApiError('The backend returned an unreadable response.', response.status);
        payload = body;
      }
    }
    if (!response.ok) {
      throw new ApiError(errorMessage(payload, `Backend request failed (${response.status}).`), response.status);
    }
    if (payload === undefined) throw new ApiError('The backend returned an empty response.', response.status);
    return payload as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof Error && error.name === 'AbortError') {
      throw new ApiError('The request timed out. Check the backend and try again.');
    }
    if (error instanceof TypeError) {
      throw new ApiError('Cannot reach the PayShield backend. Check the API URL and network connection.');
    }
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}

function jsonRequest(method: 'POST' | 'PATCH', payload: unknown, merchantId?: string): RequestInit {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (merchantId) headers['X-Merchant-ID'] = merchantId;
  return { method, headers, body: JSON.stringify(payload) };
}

function merchantRequest(method: 'GET' | 'POST' | 'PATCH' = 'GET', merchantId: string, payload?: unknown): RequestInit {
  const headers: Record<string, string> = { 'X-Merchant-ID': merchantId };
  if (payload !== undefined) headers['Content-Type'] = 'application/json';
  return { method, headers, ...(payload === undefined ? {} : { body: JSON.stringify(payload) }) };
}

export const api = {
  health: () => request<{ status: string; project?: string }>('/health'),

  analyzeCommunication: (message: string) =>
    request<CommunicationResponse>(
      '/api/communication/analyze',
      jsonRequest('POST', { message }),
    ),

  assessTransaction: (payload: TransactionAssessmentRequest) =>
    request<TransactionAssessmentResponse>(
      '/api/v1/transactions/assess',
      jsonRequest('POST', payload),
    ),

  registerMerchant: (payload: {
    user_id: string;
    merchant_name: string;
    shop_name: string;
    email: string;
    phone_number: string;
    registered_upi_id: string;
  }) =>
    request<MerchantProfile>(
      '/api/v1/merchant/register',
      jsonRequest('POST', payload),
    ),

  getMerchantProfile: (merchantId: string) =>
    request<MerchantProfile>(
      '/api/v1/merchant/profile',
      merchantRequest('GET', merchantId),
    ),

  createQrSession: (merchantId: string, payload: {
    merchant_upi_id: string;
    merchant_name?: string;
    amount_paise?: number;
    order_id?: string;
    order_reference?: string;
    transaction_reference?: string;
    description?: string;
    validity_minutes: number;
    validity_seconds?: number;
    currency: string;
  }) =>
    request<QrPaymentSession>(
      '/api/v1/merchant/qr-sessions',
      jsonRequest('POST', payload, merchantId),
      30_000,
    ),

  getQrSession: (merchantId: string, sessionId: string) =>
    request<QrPaymentSession>(
      `/api/v1/merchant/qr-sessions/${encodeURIComponent(sessionId)}`,
      merchantRequest('GET', merchantId),
      30_000,
    ),

  demoConfirmQrSession: (merchantId: string, sessionId: string, scenario: 'SUCCESS' | 'PENDING' | 'FAILED') =>
    request<QrPaymentSession>(
      `/api/v1/merchant/qr-sessions/${encodeURIComponent(sessionId)}/demo-confirm?scenario=${encodeURIComponent(scenario)}`,
      merchantRequest('POST', merchantId),
      30_000,
    ),

  verifyQrNotification: (merchantId: string, sessionId: string, notificationText: string) =>
    request<QrPaymentSession>(
      `/api/v1/merchant/qr-sessions/${encodeURIComponent(sessionId)}/verify-notification`,
      jsonRequest('POST', { notification_text: notificationText }, merchantId),
      30_000,
    ),

  createOrder: (merchantId: string, payload: { product_name: string; description?: string; amount_paise: number }) =>
    request<MerchantOrder>(
      '/api/v1/merchant/orders',
      { ...jsonRequest('POST', payload, merchantId) },
    ),

  listOrders: (merchantId: string) =>
    request<{ items: MerchantOrder[]; page: number; page_size: number; total: number }>(
      '/api/v1/merchant/orders',
      merchantRequest('GET', merchantId),
    ),

  simulatePayment: (merchantId: string, payload: {
    order_id: string;
    scenario: string;
    transaction_reference?: string;
    amount_paise?: number;
  }) =>
    request<SimulatedPayment>(
      '/api/v1/demo/payments/simulate',
      jsonRequest('POST', payload, merchantId),
    ),

  verifyPayment: (merchantId: string, orderId: string, transactionReference: string) =>
    request<PaymentVerification>(
      `/api/v1/merchant/orders/${encodeURIComponent(orderId)}/verify`,
      jsonRequest('POST', { transaction_reference: transactionReference }, merchantId),
    ),

  getPaymentStatus: (merchantId: string, orderId: string) =>
    request<PaymentStatus>(
      `/api/v1/merchant/orders/${encodeURIComponent(orderId)}/payment-status`,
      merchantRequest('GET', merchantId),
    ),

  getMerchantAlerts: (merchantId: string) =>
    request<{ items: MerchantAlert[]; page: number; page_size: number; total: number }>(
      '/api/v1/merchant/alerts',
      merchantRequest('GET', merchantId),
    ),

  getMerchantDashboard: (merchantId: string) =>
    request<MerchantDashboard>(
      '/api/v1/merchant/dashboard',
      merchantRequest('GET', merchantId),
    ),

  reportFraud: (merchantId: string, payload: {
    description: string;
    order_id?: string;
    transaction_reference?: string;
    suspicious_upi_id?: string;
  }) =>
    request<FraudReportResponse>(
      '/api/v1/merchant/report-fraud',
      jsonRequest('POST', payload, merchantId),
    ),

  verifyScreenshot: async (
    merchantId: string,
    orderId: string | null,
    file: { uri: string; name: string; type: string },
  ) => {
    const uploadFile = new ExpoFile(file.uri);
    if (!uploadFile.exists) {
      throw new ApiError('The selected screenshot is no longer available. Choose it again.');
    }
    const form = new FormData();
    form.append('file', uploadFile, file.name || uploadFile.name);
    const path = orderId
      ? `/api/v1/merchant/orders/${encodeURIComponent(orderId)}/verify-screenshot`
      : '/api/v1/merchant/verify-screenshot';
    return request<ScreenshotVerificationResponse>(
      path,
      { method: 'POST', headers: { 'X-Merchant-ID': merchantId }, body: form },
      60_000,
    );
  },

  orderQrUrl: async (orderId: string) =>
    `${await getApiBaseUrl()}/api/v1/merchant/orders/${encodeURIComponent(orderId)}/qr`,
};
