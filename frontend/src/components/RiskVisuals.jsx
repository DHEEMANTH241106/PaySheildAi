import React from 'react';
import { getRiskTier } from '../services/fraudEngine';
import { useI18n } from '../context/I18nContext';

function translateRiskLabel(t, rawLevel) {
  if (rawLevel === 'Very High') return t('riskCritical');
  if (rawLevel === 'High') return t('riskHigh');
  if (rawLevel === 'Medium') return t('riskMedium');
  return t('riskLow');
}

export function RiskBadge({ score, level }) {
  const { t } = useI18n();
  const tier = getRiskTier(score ?? 0);
  const label = translateRiskLabel(t, level || tier.level);
  return (
    <span className={`badge ${tier.badgeClass} tabular`}>
      <span
        aria-hidden="true"
        style={{
          width: 7,
          height: 7,
          borderRadius: '50%',
          background: tier.color,
        }}
      />
      {label} ({score}/100)
    </span>
  );
}

export function RiskGauge({ score = 0, subtitle }) {
  const { t } = useI18n();
  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
  const tier = getRiskTier(clamped);
  const radius = 56;
  const circumference = Math.PI * radius; // semi-circle arc
  const dashOffset = circumference * (1 - clamped / 100);
  const localizedLevel = translateRiskLabel(t, tier.level);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', padding: '8px 0' }}>
      <svg
        width="160"
        height="96"
        viewBox="0 0 160 96"
        role="img"
        aria-label={`${localizedLevel} ${clamped} / 100`}
      >
        <path
          d="M 24 82 A 56 56 0 0 1 136 82"
          fill="none"
          stroke="#e2e8f0"
          strokeWidth="12"
          strokeLinecap="round"
        />
        <path
          d="M 24 82 A 56 56 0 0 1 136 82"
          fill="none"
          stroke={tier.color}
          strokeWidth="12"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
          style={{ transition: 'stroke-dashoffset 0.5s ease, stroke 0.3s ease' }}
        />
        <text
          x="80"
          y="68"
          textAnchor="middle"
          fontSize="26"
          fontWeight="800"
          fill="#0f172a"
          className="tabular"
        >
          {clamped}
        </text>
        <text x="80" y="86" textAnchor="middle" fontSize="11" fontWeight="600" fill={tier.color}>
          {`${localizedLevel} ${t('riskSuffix')}`.toUpperCase()}
        </text>
      </svg>
      <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: 2 }}>
        {subtitle || t('compositeRiskScore')}
      </div>
    </div>
  );
}

export function ShapFeatureList({ features = [] }) {
  if (!features.length) {
    return (
      <div style={{ color: 'var(--text-muted)', fontSize: '0.86rem' }}>
        Run an analysis to inspect feature contributions (SHAP explanation).
      </div>
    );
  }

  const maxImpact = Math.max(...features.map((f) => Math.abs(f.impact || 0)), 10);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      {features.map((item, idx) => {
        const isPositiveRisk = item.impact >= 0;
        const pct = Math.min(100, Math.round((Math.abs(item.impact) / maxImpact) * 100));
        return (
          <div key={idx} style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.83rem', gap: 8 }}>
              <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{item.feature}</span>
              <span
                className="mono tabular"
                style={{
                  fontWeight: 700,
                  color: isPositiveRisk ? 'var(--risk-critical)' : 'var(--risk-low)',
                  flexShrink: 0,
                }}
              >
                {isPositiveRisk ? `+${item.impact}` : item.impact} pts
              </span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <div
                style={{
                  flex: 1,
                  height: 7,
                  borderRadius: 999,
                  background: '#eef2f7',
                  overflow: 'hidden',
                }}
              >
                <div
                  style={{
                    width: `${pct}%`,
                    height: '100%',
                    borderRadius: 999,
                    background: isPositiveRisk
                      ? 'linear-gradient(90deg, #f97316, #dc2626)'
                      : 'linear-gradient(90deg, #10b981, #059669)',
                    transition: 'width 0.35s ease',
                  }}
                />
              </div>
              {item.value && (
                <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', minWidth: 110, textAlign: 'right' }}>
                  {item.value}
                </span>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
