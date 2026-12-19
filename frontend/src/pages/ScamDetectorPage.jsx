import React, { useState } from 'react';
import { CheckCircle2, Link2, MessageSquareWarning, ScanSearch, ShieldAlert } from 'lucide-react';
import { analyzeScamMessage } from '../services/api';
import { getRiskTier } from '../services/fraudEngine';
import { RiskGauge } from '../components/RiskVisuals';
import { useI18n } from '../context/I18nContext';
import { useToast } from '../context/ToastContext';
import { SpeakAlertButton } from '../components/LanguageAndA11yBar';
import { AiProcessingSkeleton } from '../components/AiProcessingCard';

const SAMPLE_MESSAGES = [
  {
    label: 'Electricity Cut Threat SMS',
    text: 'Dear Customer, your electricity power will be disconnected tonight at 9:30 PM because previous month bill was not updated. Immediately call 98xxx and pay ₹12 via bit.ly/bescom-pay9 or scan QR to avoid disconnection.',
  },
  {
    label: 'Fake Bank KYC + AnyDesk Trap',
    text: 'URGENT: Your SBI YONO account KYC is expired and will be blocked within 2 hours. Download AnyDesk QuickSupport app and update PAN at https://sbi-kyc-verify-now.vercel.app/pay',
  },
  {
    label: 'WhatsApp Cashback / Lottery Lure',
    text: 'Congratulations! You won ₹15,000 GPay scratch card reward! Enter your UPI PIN and approve the collect request to claim ₹15,000 into your bank account today only.',
  },
  {
    label: 'Legitimate Bank Alert',
    text: 'Dear Customer, Rs.349.00 is debited from A/c **4821 on 14-12-26 to Swiggy (UPI Ref 63481920411). Available balance: Rs.18,420.50.',
  },
];

export function ScamDetectorPage() {
  const { t } = useI18n();
  const { showToast } = useToast();
  const [message, setMessage] = useState(SAMPLE_MESSAGES[0].text);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!message.trim()) return;
    setLoading(true);
    try {
      const res = await analyzeScamMessage(message.trim());
      setResult(res);
      showToast(
        `NLP Scan: ${res.riskScore}/100 (${res.riskLevel})`,
        res.riskScore >= 60 ? 'warning' : 'success'
      );
    } finally {
      setLoading(false);
    }
  };

  const tier = result ? getRiskTier(result.riskScore) : null;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      <div className="card" style={{ padding: '14px 18px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 10 }}>
          <span style={{ fontSize: '0.84rem', fontWeight: 700, color: 'var(--text-secondary)' }}>
            Sample SMS / WhatsApp Messages:
          </span>
          <div className="chip-row">
            {SAMPLE_MESSAGES.map((m) => (
              <button
                key={m.label}
                type="button"
                className="chip-btn"
                onClick={() => {
                  setMessage(m.text);
                  setResult(null);
                }}
              >
                {m.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="split-layout">
        <form className="card" onSubmit={handleAnalyze} style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div className="card-header" style={{ marginBottom: 0 }}>
            <div>
              <h2 className="card-title">{t('scamTitle')}</h2>
              <p className="card-subtitle">Paste suspicious SMS, WhatsApp forwards, or payment links</p>
            </div>
            <MessageSquareWarning size={20} color="#ea580c" />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="scam-message-input">
              Message Text / URL
            </label>
            <textarea
              id="scam-message-input"
              rows={7}
              className="textarea"
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              placeholder="Paste SMS, WhatsApp message, or URL here..."
              required
            />
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
            <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
              Detects urgency pressure, URL shorteners, remote-access apps & PIN traps.
            </span>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              <ScanSearch size={15} aria-hidden="true" />
              {loading ? 'Scanning Message...' : t('scanMsgBtn')}
            </button>
          </div>
        </form>

        <div className="card ai-surface" style={{ display: 'flex', flexDirection: 'column', gap: 16 }} aria-live="polite">
          <div className="card-header" style={{ marginBottom: 0 }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                <span className="ai-pill">NLP Scam Classifier</span>
              </div>
              <h2 className="card-title">NLP Threat Assessment</h2>
              <p className="card-subtitle">Phishing intent classification &amp; extracted indicators</p>
            </div>
            {result && !loading && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                <span className="badge badge-brand">{result.source}</span>
                <SpeakAlertButton text={`${result.verdict}. Risk score ${result.riskScore}. ${result.recommendation}`} />
              </div>
            )}
          </div>

          {loading ? (
            <AiProcessingSkeleton stage="Scanning message intent, urgency cues & URL reputation..." />
          ) : !result ? (
            <div className="ai-empty-state">
              <ScanSearch size={32} style={{ marginBottom: 8, opacity: 0.6 }} />
              <div style={{ fontWeight: 600, color: 'var(--text-secondary)' }}>Ready to Classify Message</div>
              <p style={{ margin: '6px 0 0', fontSize: '0.84rem' }}>
                Select a scam template or paste a message to inspect phishing cues and malicious URLs.
              </p>
            </div>
          ) : (
            <>
              <div className="ai-result-hero">
                <RiskGauge score={result.riskScore} subtitle="Scam Probability" />
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  <div style={{ fontWeight: 700, fontSize: '1rem' }}>{result.verdict}</div>
                  <div className={`alert-banner ${tier.bannerClass}`} style={{ padding: '10px 12px' }}>
                    {result.riskScore >= 60 ? <ShieldAlert size={18} /> : <CheckCircle2 size={18} />}
                    <div style={{ fontSize: '0.82rem', fontWeight: 600 }}>{result.recommendation}</div>
                  </div>
                </div>
              </div>

              {result.extractedUrls?.length > 0 && (
                <div>
                  <h3 style={{ margin: '0 0 8px', fontSize: '0.9rem' }}>Extracted Links</h3>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                    {result.extractedUrls.map((u, idx) => (
                      <span key={idx} className="badge badge-critical mono">
                        <Link2 size={13} />
                        {u}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <div>
                <h3 style={{ margin: '0 0 8px', fontSize: '0.9rem' }}>
                  NLP Signals Detected ({result.indicators?.length || 0})
                </h3>
                {result.indicators?.length ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    {result.indicators.map((ind, idx) => (
                      <div
                        key={idx}
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          gap: 10,
                          padding: '10px 12px',
                          borderRadius: 10,
                          background: 'var(--bg-subtle)',
                          border: '1px solid var(--border-color)',
                          fontSize: '0.84rem',
                        }}
                      >
                        <div>
                          <div style={{ fontWeight: 600 }}>{ind.label}</div>
                          <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>
                            Category: {ind.category} · Matched: <span className="mono">&ldquo;{ind.snippet}&rdquo;</span>
                          </div>
                        </div>
                        <span className="mono" style={{ fontWeight: 700, color: 'var(--risk-critical)' }}>
                          +{ind.points}
                        </span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="alert-banner low">
                    <CheckCircle2 size={18} />
                    <div style={{ fontSize: '0.84rem' }}>
                      No phishing keywords, urgency threats, or suspicious shorteners were detected.
                    </div>
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
