import React, { createContext, useContext, useEffect, useState } from 'react';
import {
  SUPPORTED_LANGUAGES,
  speakMessage,
  stopSpeaking,
  translate,
} from '../i18n/translations';

const I18nContext = createContext(null);

export function I18nProvider({ children }) {
  const [lang, setLang] = useState(() => {
    const saved = localStorage.getItem('payshield_lang');
    return SUPPORTED_LANGUAGES.some((l) => l.code === saved) ? saved : 'en';
  });

  const [elderMode, setElderMode] = useState(() => {
    return localStorage.getItem('payshield_elder_mode') === 'true';
  });

  useEffect(() => {
    localStorage.setItem('payshield_lang', lang);
    document.documentElement.lang = lang;
  }, [lang]);

  useEffect(() => {
    localStorage.setItem('payshield_elder_mode', String(elderMode));
    if (elderMode) {
      document.documentElement.classList.add('elder-mode');
    } else {
      document.documentElement.classList.remove('elder-mode');
    }
  }, [elderMode]);

  const t = (key, vars) => translate(lang, key, vars);
  const speak = (text) => speakMessage(text, lang);

  return (
    <I18nContext.Provider
      value={{
        lang,
        setLang,
        languages: SUPPORTED_LANGUAGES,
        t,
        speak,
        stopSpeaking,
        elderMode,
        setElderMode,
        toggleElderMode: () => setElderMode((v) => !v),
      }}
    >
      {children}
    </I18nContext.Provider>
  );
}

export function useI18n() {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error('useI18n must be used inside I18nProvider');
  return ctx;
}
