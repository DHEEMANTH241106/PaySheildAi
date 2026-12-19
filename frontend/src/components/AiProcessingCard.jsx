import React from 'react';
import { Sparkles } from 'lucide-react';

export function AiProcessingSkeleton({ stage = 'Running PayShield AI pipeline...' }) {
  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        gap: 14,
        padding: 18,
        borderRadius: 14,
        border: '1px solid var(--ai-border)',
        background: 'linear-gradient(180deg, rgba(238,242,255,0.6), #ffffff)',
      }}
      role="status"
      aria-live="polite"
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
        <span className="ai-pill">
          <span className="ai-pulse-dot" />
          <Sparkles size={13} aria-hidden="true" />
          AI Engine Processing
        </span>
        <span style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-secondary)' }}>{stage}</span>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '140px 1fr', gap: 16, alignItems: 'center' }}>
        <div className="skeleton-shimmer" style={{ height: 88, borderRadius: 14 }} />
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <div className="skeleton-shimmer" style={{ height: 14, width: '68%' }} />
          <div className="skeleton-shimmer" style={{ height: 12, width: '90%' }} />
          <div className="skeleton-shimmer" style={{ height: 34, width: '100%' }} />
        </div>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
        <div className="skeleton-shimmer" style={{ height: 10, width: '42%' }} />
        <div className="skeleton-shimmer" style={{ height: 16, width: '100%' }} />
        <div className="skeleton-shimmer" style={{ height: 16, width: '86%' }} />
      </div>
    </div>
  );
}
