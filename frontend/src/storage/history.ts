import AsyncStorage from '@react-native-async-storage/async-storage';
import type { AnalysisRecord, AnalysisResult, AnalysisType } from '../types/api';

const HISTORY_KEY = 'payshield.analysisHistory';
const HISTORY_LIMIT = 100;

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isAnalysisResult(type: AnalysisType, result: unknown): result is AnalysisResult {
  if (!isObject(result)) return false;
  if (type === 'communication') {
    return (
      typeof result.analysis_id === 'string' &&
      typeof result.message_status === 'string' &&
      typeof result.risk_level === 'string' &&
      typeof result.risk_score === 'number' &&
      Array.isArray(result.extracted_upi_ids) &&
      Array.isArray(result.extracted_urls) &&
      Array.isArray(result.risk_reasons) &&
      typeof result.recommended_action === 'string' &&
      typeof result.fraud_intelligence_status === 'string'
    );
  }
  if (type === 'transaction') {
    return (
      typeof result.transaction_id === 'string' &&
      typeof result.risk_level === 'string' &&
      typeof result.risk_score === 'number' &&
      Array.isArray(result.reasons) &&
      typeof result.recommended_action === 'string'
    );
  }
  return typeof result.verification_status === 'string' && typeof result.message === 'string';
}

function isAnalysisRecord(value: unknown): value is AnalysisRecord {
  if (!isObject(value)) return false;
  const type = value.type;
  return (
    (type === 'communication' || type === 'transaction' || type === 'screenshot') &&
    typeof value.id === 'string' &&
    typeof value.title === 'string' &&
    typeof value.createdAt === 'string' &&
    typeof value.riskLevel === 'string' &&
    (typeof value.riskScore === 'number' || value.riskScore === null) &&
    isAnalysisResult(type, value.result)
  );
}

export async function loadAnalysisHistory(): Promise<AnalysisRecord[]> {
  const raw = await AsyncStorage.getItem(HISTORY_KEY);
  if (!raw) return [];
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    throw new Error('Saved analysis history is unreadable. Clear app data or remove the saved history.');
  }
  if (!Array.isArray(parsed) || !parsed.every(isAnalysisRecord)) {
    throw new Error('Saved analysis history has an unsupported format.');
  }
  return parsed;
}

export async function saveAnalysisHistory(records: AnalysisRecord[]): Promise<void> {
  await AsyncStorage.setItem(HISTORY_KEY, JSON.stringify(records.slice(0, HISTORY_LIMIT)));
}

export async function clearAnalysisHistory(): Promise<void> {
  await AsyncStorage.removeItem(HISTORY_KEY);
}
