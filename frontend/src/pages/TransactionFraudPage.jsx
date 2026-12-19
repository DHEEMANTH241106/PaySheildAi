import React, { useState } from 'react';
import { Activity, AlertOctagon, CheckCircle2, Cpu, Play, RotateCcw, ShieldAlert } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { useI18n } from '../context/I18nContext';
import { useToast } from '../context/ToastContext';
import { analyzeTransaction } from '../services/api';
import { getRiskTier } from '../services/fraudEngine';
import { RiskGauge, ShapFeatureList } from '../components/RiskVisuals';
import { SpeakAlertButton } from '../components/LanguageAndA11yBar';
import { AiProcessingSkeleton } from '../components/AiProcessingCard';

const PRESETS = [
  {
    label: 'Rahul Normal Shop Pay (₹450)',
    values: {
      amount: 450,
      receiverUpi: 'freshmart.blr@ybl',
      receiverName: 'FreshMart Superstore',
      channel: 'QR Scan',
      hour: 18,
      txLast5Min: 1,
      failedAttempts: 0,
      isNewReceiver: false,
      deviceChanged: false,
      rapidDrainSequence: false,
    },
  },
  {
    label: 'Rahul ₹25,000 @ 2:30 AM Scam',
    values: {
      amount: 25000,
      receiverUpi: 'claim.prize992@ybl',
      receiverName: 'Unverified Reward Desk',
      channel: 'Collect Request',
      hour: 2,
      txLast5Min: 4,
      failedAttempts: 2,
      isNewReceiver: true,
      deviceChanged: true,
      rapidDrainSequence: false,
    },
  },
  {
    label: 'Rapid Drain Sequence (₹39,000)',
    values: {
      amount: 39000,
      receiverUpi: 'quick.transfer88@ibl',
      receiverName: 'Unknown Mule Account',
      channel: 'P2P Transfer',
      hour: 1,
      txLast5Min: 8,
      failedAttempts: 1,
      isNewReceiver: true,
      deviceChanged: false,
      rapidDrainSequence: true,
    },
  },
  {
    label: 'Trusted Contact Higher Pay (₹1,800)',
    values: {
      amount: 1800,
      receiverUpi: 'priya.nair@okicici',
      receiverName: 'Priya Nair',
      channel: 'P2P Transfer',
      hour: 15,
      txLast5Min: 1,
      failedAttempts: 0,
      isNewReceiver: false,
      deviceChanged: false,
      rapidDrainSequence: false,
    },
  },
];

export function TransactionFraudPage() {
  const { currentUser, addAnalyzedTransaction } = useApp();
  const { t } = useI18n();
  const { showToast } = useToast();
  const [form, setForm] = useState(PRESETS[1].values);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  const handleChange = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    const t0 = performance.now();
    try {
      const res = await analyzeTransaction(form, currentUser);
      const latencyMs = Math.max(1, Math.round(performance.now() - t0));
      setResult({ ...res, latencyMs });
      addAnalyzedTransaction(form, res);
      showToast(
        `ML Risk: ${res.riskScore}/100 (${res.riskLevel})`,
        res.riskScore >= 60 ? 'warning' : 'success'
      );
    } catch (err) {
      setError(err.message || 'Failed to evaluate transaction');
      showToast('Transaction scoring failed', 'error');
    } finally {
      setLoading(false);
    }
  };

  const tier = result ? getRiskTier(result.riskScore) : null;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      {/* Scenario Presets */}
      <div className="card" style={{ padding: '14px 18px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 10 }}>
          <span style={{ fontSize: '0.84rem', fontWeight: 700, color: 'var(--text-secondary)' }}>
            Quick Test Scenarios (based on {currentUser?.name}&apos;s ₹{currentUser?.baseline.avgAmount} avg baseline):
          </span>
          <div className="chip-row">
            {PRESETS.map((p) => (
              <button
                key={p.label}
                type="button"
                className="chip-btn"
                onClick={() => {
                  setForm(p.values);
                  setResult(null);
                }}
              >
                {p.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="split-layout">
        {/* Left: Input Feature Form */}
        <form className="card" onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div className="card-header" style={{ marginBottom: 4 }}>
            <div>
              <h2 className="card-title">{t('txFormTitle')}</h2>
              <p className="card-subtitle">
                {t('txFormSub')}
              </p>
            </div>
            <Activity size={20} color="#2563eb" />
          </div>

          <div className="grid-2" style={{ gap: 14 }}>
            <div className="form-group">
              <label className="form-label" htmlFor="tx-amount">
                Transaction Amount (₹)
              </label>
              <input
                id="tx-amount"
                type="number"
                min="1"
                className="input tabular"
                value={form.amount}
                onChange={(e) => handleChange('amount', e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="tx-channel">
                Payment Channel
              </label>
              <select
                id="tx-channel"
                className="select"
                value={form.channel}
                onChange={(e) => handleChange('channel', e.target.value)}
              >
                <option value="P2P Transfer">P2P Transfer</option>
                <option value="QR Scan">QR Scan</option>
                <option value="Collect Request">Collect Request</option>
                <option value="UPI Intent Link">UPI Intent Link</option>
              </select>
            </div>
          </div>

          <div className="grid-2" style={{ gap: 14 }}>
            <div className="form-group">
              <label className="form-label" htmlFor="tx-upi">
                Receiver UPI ID
              </label>
              <input
                id="tx-upi"
                className="input mono"
                value={form.receiverUpi}
                onChange={(e) => handleChange('receiverUpi', e.target.value)}
                placeholder="name@bank"
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="tx-name">
                Receiver Display Name
              </label>
              <input
                id="tx-name"
                className="input"
                value={form.receiverName}
                onChange={(e) => handleChange('receiverName', e.target.value)}
                placeholder="Merchant or Contact"
              />
            </div>
          </div>

          <div className="grid-3" style={{ gap: 12 }}>
            <div className="form-group">
              <label className="form-label" htmlFor="tx-hour">
                Hour of Day (0–23)
              </label>
              <input
                id="tx-hour"
                type="number"
                min="0"
                max="23"
                className="input tabular"
                value={form.hour}
                onChange={(e) => handleChange('hour', e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="tx-velocity">
                Tx in Last 5 Min
              </label>
              <input
                id="tx-velocity"
                type="number"
                min="1"
                max="50"
                className="input tabular"
                value={form.txLast5Min}
                onChange={(e) => handleChange('txLast5Min', e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="tx-failed">
                Failed Attempts
              </label>
              <input
                id="tx-failed"
                type="number"
                min="0"
                max="20"
                className="input tabular"
                value={form.failedAttempts}
                onChange={(e) => handleChange('failedAttempts', e.target.value)}
              />
            </div>
          </div>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))',
              gap: 10,
              padding: 12,
              borderRadius: 12,
              background: 'var(--bg-subtle)',
              border: '1px solid var(--border-color)',
            }}
          >
            <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.84rem', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={form.isNewReceiver}
                onChange={(e) => handleChange('isNewReceiver', e.target.checked)}
              />
              <span>New / Unfamiliar Receiver</span>
            </label>

            <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.84rem', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={form.deviceChanged}
                onChange={(e) => handleChange('deviceChanged', e.target.checked)}
              />
              <span>Device / Session Changed</span>
            </label>

            <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.84rem', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={form.rapidDrainSequence}
                onChange={(e) => handleChange('rapidDrainSequence', e.target.checked)}
              />
              <span>Rapid In-Out Sequence</span>
            </label>
          </div>

          {error && (
            <div className="alert-banner critical">
              <AlertOctagon size={18} />
              <div style={{ fontSize: '0.85rem' }}>{error}</div>
            </div>
          )}

          <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end' }}>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => {
                setForm(PRESETS[0].values);
                setResult(null);
              }}
            >
              <RotateCcw size={15} />
              Reset
            </button>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              <Play size={15} aria-hidden="true" />
              {loading ? t('analyzingBtn') : t('analyzeRiskBtn')}
            </button>
          </div>
        </form>

        {/* Right: Prediction & SHAP Result */}
        <div className="card ai-surface" style={{ display: 'flex', flexDirection: 'column', gap: 16 }} aria-live="polite">
          <div className="card-header" style={{ marginBottom: 0 }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                <span className="ai-pill">ML + SHAP Engine</span>
              </div>
              <h2 className="card-title">{t('mlAssessmentTitle')}</h2>
              <p className="card-subtitle">Real-time prediction &amp; feature attribution</p>
            </div>
            {result && !loading && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                <span className="badge badge-neutral mono">{result.latencyMs} ms</span>
                <span className="badge badge-brand">{result.source}</span>
                <SpeakAlertButton text={`Risk score ${result.riskScore} out of 100. ${result.recommendation}`} />
              </div>
            )}
          </div>

          {loading ? (
            <AiProcessingSkeleton stage="Extracting behavioral features & computing SHAP values..." />
          ) : !result ? (
            <div className="ai-empty-state">
              <Cpu size={32} style={{ marginBottom: 8, opacity: 0.6 }} />
              <div style={{ fontWeight: 600, color: 'var(--text-secondary)' }}>Ready to Screen Payment</div>
              <p style={{ margin: '6px 0 0', fontSize: '0.84rem' }}>
                Choose a scenario above or enter custom transaction features, then click{' '}
                <strong>Analyze Risk with ML</strong>.
              </p>
            </div>
          ) : (
            <>
              <div className="ai-result-hero">
                <RiskGauge score={result.riskScore} />
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                    Model: <strong style={{ color: 'var(--text-primary)' }}>{result.modelUsed}</strong>
                  </div>
                  <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', fontSize: '0.83rem' }}>
                    <span>
                      ML Prob: <strong className="mono">{Math.round((result.mlProbability || 0) * 100)}%</strong>
                    </span>
                    <span>
                      Rule Points: <strong className="mono">{result.ruleScore}/100</strong>
                    </span>
                    <span>
                      Amount Ratio:{' '}
                      <strong className="mono">{result.featuresEvaluated?.amountDeviation || '—'}</strong>
                    </span>
                  </div>
                  <div className={`alert-banner ${tier.bannerClass}`} style={{ padding: '10px 12px' }}>
                    {result.riskScore >= 60 ? <ShieldAlert size={18} /> : <CheckCircle2 size={18} />}
                    <div style={{ fontSize: '0.82rem', fontWeight: 600 }}>{result.recommendation}</div>
                  </div>
                </div>
              </div>

              <div>
                <h3 style={{ margin: '0 0 10px', fontSize: '0.92rem', fontWeight: 700 }}>
                  Why Was This Flagged? (SHAP Feature Contributions)
                </h3>
                <ShapFeatureList features={result.shapFeatures} />
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
