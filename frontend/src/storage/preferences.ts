import AsyncStorage from '@react-native-async-storage/async-storage';

const WELCOME_KEY = 'payshield.welcomeSeen';
const CONSENT_KEY = 'payshield.privacyConsent';
const LANGUAGE_KEY = 'payshield.language';
const ACCESSIBILITY_KEY = 'payshield.accessibilityMode';

export type AppLanguage = 'en' | 'te' | 'hi';

export async function getWelcomeSeen(): Promise<boolean> {
  return (await AsyncStorage.getItem(WELCOME_KEY)) === 'true';
}

export async function setWelcomeSeen(): Promise<void> {
  await AsyncStorage.setItem(WELCOME_KEY, 'true');
}

export async function getPrivacyConsent(): Promise<boolean> {
  return (await AsyncStorage.getItem(CONSENT_KEY)) === 'accepted';
}

export async function setPrivacyConsent(accepted: boolean): Promise<void> {
  if (accepted) await AsyncStorage.setItem(CONSENT_KEY, 'accepted');
  else await AsyncStorage.removeItem(CONSENT_KEY);
}

export async function getAppLanguage(): Promise<AppLanguage> {
  const saved = await AsyncStorage.getItem(LANGUAGE_KEY);
  return saved === 'te' || saved === 'hi' ? saved : 'en';
}

export async function setAppLanguage(language: AppLanguage): Promise<void> {
  await AsyncStorage.setItem(LANGUAGE_KEY, language);
}

export async function getAccessibilityMode(): Promise<boolean> {
  return (await AsyncStorage.getItem(ACCESSIBILITY_KEY)) === 'enabled';
}

export async function setAccessibilityMode(enabled: boolean): Promise<void> {
  if (enabled) await AsyncStorage.setItem(ACCESSIBILITY_KEY, 'enabled');
  else await AsyncStorage.removeItem(ACCESSIBILITY_KEY);
}
