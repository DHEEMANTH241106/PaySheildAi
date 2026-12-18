import React from 'react';
import { Accessibility, Globe, Volume2 } from 'lucide-react';
import { useI18n } from '../context/I18nContext';

export function LanguageAndA11yBar({ compact = false }) {
  const { lang, setLang, languages, elderMode, toggleElderMode, t } = useI18n();

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
      <div
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: 4,
          padding: '3px 6px',
          borderRadius: 10,
          border: '1px solid var(--border-strong)',
          background: 'var(--bg-surface)',
        }}
      >
        <Globe size={14} color="#2563eb" aria-hidden="true" />
        <label htmlFor="lang-select" className="skip-link">
          {t('languageLabel')}
        </label>
        <select
          id="lang-select"
          value={lang}
          onChange={(e) => setLang(e.target.value)}
          style={{
            border: 'none',
            background: 'transparent',
            color: 'var(--text-primary)',
            fontSize: '0.8rem',
            fontWeight: 600,
            cursor: 'pointer',
            padding: '3px 2px',
          }}
        >
          {languages.map((item) => (
            <option key={item.code} value={item.code}>
              {item.nativeLabel}
            </option>
          ))}
        </select>
      </div>

      <button
        type="button"
        className={`btn btn-sm ${elderMode ? 'btn-primary' : 'btn-secondary'}`}
        onClick={toggleElderMode}
        aria-pressed={elderMode}
        title={t('elderModeDesc')}
      >
        <Accessibility size={15} aria-hidden="true" />
        {!compact && <span>{t('elderMode')}</span>}
      </button>
    </div>
  );
}

export function SpeakAlertButton({ text }) {
  const { speak, t } = useI18n();
  if (!text) return null;

  return (
    <button
      type="button"
      className="btn btn-secondary btn-sm"
      onClick={() => speak(text)}
      aria-label={t('voiceReadAloud')}
      title={t('voiceReadAloud')}
    >
      <Volume2 size={14} aria-hidden="true" />
      <span>{t('voiceReadAloud')}</span>
    </button>
  );
}
