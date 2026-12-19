import React, { useEffect, useState } from 'react';
import jsQR from 'jsqr';
import QRCode from 'qrcode';
import { AlertTriangle, CheckCircle2, QrCode, Search, ShieldAlert, Upload } from 'lucide-react';
import { analyzeQrOrUpi } from '../services/api';
import { getRiskTier } from '../services/fraudEngine';
import { RiskGauge } from '../components/RiskVisuals';
import { useApp } from '../context/AppContext';
import { useI18n } from '../context/I18nContext';
import { useToast } from '../context/ToastContext';
import { SpeakAlertButton } from '../components/LanguageAndA11yBar';
import { AiProcessingSkeleton } from '../components/AiProcessingCard';

const SAMPLE_QRS = [
  {
    label: 'Safe Merchant QR (FreshMart)',
    payload: 'upi://pay?pa=freshmart.blr@ybl&pn=FreshMart%20Superstore&am=640&cu=INR&tn=Groceries',
  },
  {
    label: 'Cashback Scam QR (₹4,999 Trap)',
    payload: 'upi://pay?pa=cashback.win99@ybl&pn=GPay%20Reward%20Claim&am=4999&cu=INR&tn=Claim%20Cashback',
  },
  {
    label: 'Fake HDFC KYC QR',
    payload: 'upi://pay?pa=kyc.update.hdfc@ibl&pn=HDFC%20Bank%20KYC&am=9999&cu=INR&tn=Verify%20KYC',
  },
];

export function QrAnalyzerPage() {
  const { dynamicQrs } = useApp();
  const { t } = useI18n();
  const { showToast } = useToast();
  const [qrInput, setQrInput] = useState(SAMPLE_QRS[1].payload);
  const [previewDataUrl, setPreviewDataUrl] = useState('');
  const [decodeStatus, setDecodeStatus] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  useEffect(() => {
    if (!qrInput.trim()) {
      setPreviewDataUrl('');
      return;
    }
    QRCode.toDataURL(qrInput.trim(), { width: 168, margin: 1 })
      .then((url) => setPreviewDataUrl(url))
      .catch(() => setPreviewDataUrl(''));
  }, [qrInput]);

  const handleAnalyze = async (e) => {
    e?.preventDefault();
    if (!qrInput.trim()) return;
    setLoading(true);
    try {
      const res = await analyzeQrOrUpi(qrInput.trim(), dynamicQrs);
      setResult(res);
      showToast(
        `QR Risk: ${res.riskScore}/100 (${res.riskLevel})`,
        res.riskScore >= 60 ? 'warning' : 'success'
      );
    } finally {
      setLoading(false);
    }
  };

  const handleImageUpload = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setDecodeStatus('Decoding QR image...');

    const reader = new FileReader();
    reader.onload = () => {
      const img = new Image();
      img.onload = () => {
        const canvas = document.createElement('canvas');
        canvas.width = img.width;
        canvas.height = img.height;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(img, 0, 0);
        const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
        const decoded = jsQR(imageData.data, imageData.width, imageData.height);
        if (decoded?.data) {
          setQrInput(decoded.data);
          setDecodeStatus(`Decoded QR payload from ${file.name}`);
          analyzeQrOrUpi(decoded.data, dynamicQrs).then(setResult);
        } else {
          setDecodeStatus('Could not detect a readable QR code in this image. Try a clearer crop.');
        }
      };
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  };

  const tier = result ? getRiskTier(result.riskScore) : null;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      <div className="card" style={{ padding: '14px 18px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 10 }}>
          <span style={{ fontSize: '0.84rem', fontWeight: 700, color: 'var(--text-secondary)' }}>
            Sample UPI QR Payloads:
          </span>
          <div className="chip-row">
            {SAMPLE_QRS.map((sample) => (
              <button
                key={sample.label}
                type="button"
                className="chip-btn"
                onClick={() => {
                  setQrInput(sample.payload);
                  setDecodeStatus('');
                  setResult(null);
                }}
              >
                {sample.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="split-layout">
        {/* Left Input & QR Preview */}
        <form className="card" onSubmit={handleAnalyze} style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div className="card-header" style={{ marginBottom: 0 }}>
            <div>
              <h2 className="card-title">{t('qrInspectorTitle')}</h2>
              <p className="card-subtitle">Upload a QR image or paste a upi://pay string or UPI ID</p>
            </div>
            <QrCode size={20} color="#7c3aed" />
          </div>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: '1fr auto',
              gap: 16,
              alignItems: 'center',
              padding: 14,
              borderRadius: 12,
              background: 'var(--bg-subtle)',
              border: '1px dashed var(--border-strong)',
            }}
          >
            <div>
              <div style={{ fontWeight: 600, fontSize: '0.88rem', marginBottom: 4 }}>
                Upload QR Code Image (PNG / JPG)
              </div>
              <div style={{ fontSize: '0.79rem', color: 'var(--text-muted)', marginBottom: 10 }}>
                Decoded locally in your browser using <span className="mono">jsQR</span> before risk screening.
              </div>
              <label className="btn btn-secondary btn-sm" style={{ display: 'inline-flex', cursor: 'pointer' }}>
                <Upload size={14} />
                <span>Choose QR Image</span>
                <input type="file" accept="image/*" onChange={handleImageUpload} style={{ display: 'none' }} />
              </label>
              {decodeStatus && (
                <div style={{ fontSize: '0.78rem', color: 'var(--brand)', marginTop: 8 }}>{decodeStatus}</div>
              )}
            </div>

            {previewDataUrl && (
              <div style={{ textAlign: 'center' }}>
                <img
                  src={previewDataUrl}
                  alt="Generated UPI QR preview"
                  style={{ width: 104, height: 104, borderRadius: 10, border: '1px solid var(--border-color)', background: '#fff', padding: 4 }}
                />
                <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: 3 }}>Live QR Preview</div>
              </div>
            )}
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="qr-payload-input">
              UPI QR String or Receiver UPI ID
            </label>
            <textarea
              id="qr-payload-input"
              rows={3}
              className="textarea mono"
              value={qrInput}
              onChange={(e) => setQrInput(e.target.value)}
              placeholder="upi://pay?pa=merchant@bank&pn=Merchant&am=500"
              required
            />
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              <Search size={15} aria-hidden="true" />
              {loading ? 'Inspecting QR...' : t('analyzeQrBtn')}
            </button>
          </div>
        </form>

        {/* Right Output */}
        <div className="card ai-surface" style={{ display: 'flex', flexDirection: 'column', gap: 16 }} aria-live="polite">
          <div className="card-header" style={{ marginBottom: 0 }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                <span className="ai-pill">QR &amp; VPA Spoof Shield</span>
              </div>
              <h2 className="card-title">QR Security Verdict</h2>
              <p className="card-subtitle">Extracted payee metadata &amp; spoofing diagnostics</p>
            </div>
            {result && !loading && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                <span className="badge badge-brand">{result.source}</span>
                <SpeakAlertButton text={`QR Risk score ${result.riskScore}. ${result.recommendation}`} />
              </div>
            )}
          </div>

          {loading ? (
            <AiProcessingSkeleton stage="Decoding VPA handle & checking brand spoofing / replay state..." />
          ) : !result ? (
            <div className="ai-empty-state">
              <QrCode size={32} style={{ marginBottom: 8, opacity: 0.6 }} />
              <div style={{ fontWeight: 600, color: 'var(--text-secondary)' }}>No QR Analyzed Yet</div>
              <p style={{ margin: '6px 0 0', fontSize: '0.84rem' }}>
                Click <strong>Analyze QR & Receiver Risk</strong> to inspect payee address, embedded amount, and scam
                patterns.
              </p>
            </div>
          ) : (
            <>
              <div className="ai-result-hero">
                <RiskGauge score={result.riskScore} subtitle={result.mode} />
                <div style={{ display: 'flex', flexDirection: 'column', gap: 6, fontSize: '0.85rem' }}>
                  <div>
                    <span style={{ color: 'var(--text-muted)' }}>Payee Name:</span>{' '}
                    <strong>{result.payeeName || '—'}</strong>
                  </div>
                  <div>
                    <span style={{ color: 'var(--text-muted)' }}>UPI VPA:</span>{' '}
                    <span className="mono" style={{ fontWeight: 600 }}>{result.payeeUpi || 'Invalid'}</span>
                  </div>
                  <div>
                    <span style={{ color: 'var(--text-muted)' }}>Pre-filled Amount:</span>{' '}
                    <strong className="tabular">
                      {result.amount ? `₹${Number(result.amount).toLocaleString('en-IN')}` : 'Open (User enters)'}
                    </strong>
                  </div>
                  {result.note && (
                    <div>
                      <span style={{ color: 'var(--text-muted)' }}>QR Note:</span> <em>{result.note}</em>
                    </div>
                  )}
                </div>
              </div>

              <div className={`alert-banner ${tier.bannerClass}`}>
                {result.riskScore >= 60 ? <ShieldAlert size={18} /> : <CheckCircle2 size={18} />}
                <div style={{ fontSize: '0.84rem', fontWeight: 600 }}>{result.recommendation}</div>
              </div>

              {result.flags?.length > 0 && (
                <div>
                  <h3 style={{ margin: '0 0 8px', fontSize: '0.9rem' }}>Detected Red Flags</h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    {result.flags.map((flag, i) => (
                      <div
                        key={i}
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          gap: 10,
                          padding: '9px 12px',
                          borderRadius: 10,
                          background: 'var(--risk-critical-bg)',
                          border: '1px solid var(--risk-critical-border)',
                          fontSize: '0.83rem',
                        }}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#991b1b' }}>
                          <AlertTriangle size={15} />
                          <span>{flag.label}</span>
                        </div>
                        <span className="mono" style={{ fontWeight: 700, color: '#dc2626' }}>
                          +{flag.points}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {result.checks?.length > 0 && (
                <div>
                  <h3 style={{ margin: '0 0 8px', fontSize: '0.9rem' }}>Passed Verification Checks</h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                    {result.checks.map((chk, i) => (
                      <div
                        key={i}
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          gap: 8,
                          fontSize: '0.83rem',
                          color: '#065f46',
                          background: 'var(--risk-low-bg)',
                          padding: '8px 12px',
                          borderRadius: 10,
                          border: '1px solid var(--risk-low-border)',
                        }}
                      >
                        <CheckCircle2 size={15} />
                        <span>{chk.label}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
