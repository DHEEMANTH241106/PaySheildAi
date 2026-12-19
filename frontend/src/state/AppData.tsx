import AsyncStorage from '@react-native-async-storage/async-storage';
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type PropsWithChildren } from 'react';
import type { AnalysisRecord, MerchantProfile } from '../types/api';
import { clearAnalysisHistory, loadAnalysisHistory, saveAnalysisHistory } from '../storage/history';
import {
  getAccessibilityMode,
  getAppLanguage,
  getPrivacyConsent,
  setAccessibilityMode,
  setAppLanguage,
  setPrivacyConsent,
  type AppLanguage,
} from '../storage/preferences';

const MERCHANT_KEY = 'payshield.demoMerchant';

export type DemoMerchantProfile = Pick<MerchantProfile, 'merchant_id' | 'shop_name'> &
  Partial<Pick<MerchantProfile, 'merchant_name' | 'registered_upi_id'>>;

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isDemoMerchantProfile(value: unknown): value is DemoMerchantProfile {
  return (
    isObject(value) &&
    typeof value.merchant_id === 'string' &&
    typeof value.shop_name === 'string' &&
    (value.merchant_name === undefined || typeof value.merchant_name === 'string') &&
    (value.registered_upi_id === undefined || typeof value.registered_upi_id === 'string')
  );
}

interface AppDataValue {
  ready: boolean;
  storageError: string | null;
  history: AnalysisRecord[];
  merchant: DemoMerchantProfile | null;
  consentAccepted: boolean;
  language: AppLanguage;
  accessibleMode: boolean;
  addHistoryRecord: (record: AnalysisRecord) => Promise<void>;
  clearHistory: () => Promise<void>;
  resetLocalData: () => Promise<void>;
  setMerchant: (merchant: MerchantProfile | null) => Promise<void>;
  setConsentAccepted: (accepted: boolean) => Promise<void>;
  setLanguage: (language: AppLanguage) => Promise<void>;
  setAccessibleMode: (enabled: boolean) => Promise<void>;
  refreshStorage: () => Promise<void>;
}

const AppDataContext = createContext<AppDataValue | null>(null);

export function AppDataProvider({ children }: PropsWithChildren) {
  const [ready, setReady] = useState(false);
  const [storageError, setStorageError] = useState<string | null>(null);
  const [history, setHistory] = useState<AnalysisRecord[]>([]);
  const [merchant, setMerchantState] = useState<DemoMerchantProfile | null>(null);
  const [consentAccepted, setConsentAcceptedState] = useState(false);
  const [language, setLanguageState] = useState<AppLanguage>('en');
  const [accessibleMode, setAccessibleModeState] = useState(false);
  const historyRef = useRef<AnalysisRecord[]>([]);

  const refreshStorage = useCallback(async () => {
    setStorageError(null);
    try {
      const [savedHistory, savedMerchant, savedConsent, savedLanguage, savedAccessibility] = await Promise.all([
        loadAnalysisHistory(),
        AsyncStorage.getItem(MERCHANT_KEY),
        getPrivacyConsent(),
        getAppLanguage(),
        getAccessibilityMode(),
      ]);
      let parsedMerchant: DemoMerchantProfile | null = null;
      if (savedMerchant) {
        const parsed: unknown = JSON.parse(savedMerchant);
        if (isDemoMerchantProfile(parsed)) {
          parsedMerchant = {
            merchant_id: parsed.merchant_id,
            shop_name: parsed.shop_name,
            ...(typeof parsed.merchant_name === 'string' ? { merchant_name: parsed.merchant_name } : {}),
            ...(typeof parsed.registered_upi_id === 'string' ? { registered_upi_id: parsed.registered_upi_id } : {}),
          };
          const minimized = JSON.stringify(parsedMerchant);
          if (minimized !== savedMerchant) await AsyncStorage.setItem(MERCHANT_KEY, minimized);
        } else {
          throw new Error('Saved demo merchant profile has an unsupported format.');
        }
      }
      historyRef.current = savedHistory;
      setHistory(savedHistory);
      setMerchantState(parsedMerchant);
      setConsentAcceptedState(savedConsent);
      setLanguageState(savedLanguage);
      setAccessibleModeState(savedAccessibility);
    } catch (error) {
      setStorageError(error instanceof Error ? error.message : 'Unable to read local app data.');
    } finally {
      setReady(true);
    }
  }, []);

  useEffect(() => {
    void refreshStorage();
  }, [refreshStorage]);

  const addHistoryRecord = useCallback(async (record: AnalysisRecord) => {
    const previous = historyRef.current;
    const next = [record, ...previous].slice(0, 100);
    historyRef.current = next;
    setHistory(next);
    try {
      await saveAnalysisHistory(next);
    } catch (error) {
      historyRef.current = previous;
      setHistory(previous);
      throw error instanceof Error ? error : new Error('Unable to save analysis history.');
    }
  }, []);

  const clearHistory = useCallback(async () => {
    await clearAnalysisHistory();
    historyRef.current = [];
    setHistory([]);
  }, []);

  const resetLocalData = useCallback(async () => {
    await AsyncStorage.multiRemove([MERCHANT_KEY, 'payshield.analysisHistory', 'payshield.agentMessages']);
    historyRef.current = [];
    setHistory([]);
    setMerchantState(null);
    setStorageError(null);
    setReady(true);
  }, []);

  const setMerchant = useCallback(async (value: MerchantProfile | null) => {
    if (value) {
      const minimalProfile = {
        merchant_id: value.merchant_id,
        shop_name: value.shop_name,
        merchant_name: value.merchant_name,
        registered_upi_id: value.registered_upi_id,
      };
      await AsyncStorage.setItem(MERCHANT_KEY, JSON.stringify(minimalProfile));
      setMerchantState(minimalProfile);
    } else {
      await AsyncStorage.removeItem(MERCHANT_KEY);
      setMerchantState(null);
    }
  }, []);

  const updateConsent = useCallback(async (accepted: boolean) => {
    await setPrivacyConsent(accepted);
    setConsentAcceptedState(accepted);
  }, []);

  const updateLanguage = useCallback(async (value: AppLanguage) => {
    await setAppLanguage(value);
    setLanguageState(value);
  }, []);

  const updateAccessibilityMode = useCallback(async (enabled: boolean) => {
    await setAccessibilityMode(enabled);
    setAccessibleModeState(enabled);
  }, []);

  const contextValue = useMemo(
    () => ({
      ready,
      storageError,
      history,
      merchant,
      consentAccepted,
      language,
      accessibleMode,
      addHistoryRecord,
      clearHistory,
      resetLocalData,
      setMerchant,
      setConsentAccepted: updateConsent,
      setLanguage: updateLanguage,
      setAccessibleMode: updateAccessibilityMode,
      refreshStorage,
    }),
    [
      ready,
      storageError,
      history,
      merchant,
      consentAccepted,
      language,
      accessibleMode,
      addHistoryRecord,
      clearHistory,
      resetLocalData,
      setMerchant,
      updateConsent,
      updateLanguage,
      updateAccessibilityMode,
      refreshStorage,
    ],
  );

  return <AppDataContext.Provider value={contextValue}>{children}</AppDataContext.Provider>;
}

export function useAppData(): AppDataValue {
  const value = useContext(AppDataContext);
  if (!value) throw new Error('useAppData must be rendered inside AppDataProvider.');
  return value;
}
