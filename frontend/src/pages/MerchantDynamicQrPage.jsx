import React, { useEffect, useState } from 'react';
import QRCode from 'qrcode';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  BadgeIndianRupee,
  CheckCircle2,
  Clock,
  Copy,
  Lock,
  Plus,
  QrCode,
  ShieldAlert,
  ShieldCheck,
  Store,
  Trash2,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { useI18n } from '../context/I18nContext';
import { useToast } from '../context/ToastContext';
import { confirmDynamicMerchantQr, createDynamicMerchantQr } from '../services/api';
import { SpeakAlertButton } from '../components/LanguageAndA11yBar';

const QUICK_AMOUNTS = [20, 50, 100, 250, 500];

export function MerchantDynamicQrPage() {
  const { currentUser, dynamicQrs, registerDynamicQr, updateDynamicQr, recordMerchantReceipt } = useApp();
  const { t } = useI18n();
  const { showToast } = useToast();

  const [merchantName, setMerchantName] = useState(
    currentUser?.role?.includes('Store') ? currentUser.name : `${currentUser?.name || 'Merchant'} Store`
  );
  const [merchantUpi, setMerchantUpi] = useState(currentUser?.upiId || 'merchant@ybl');
  const [amount, setAmount] = useState('50');
  const [note, setNote] = useState('Shop Counter Bill');
  const [ttlSeconds, setTtlSeconds] = useState(60);

  const [activeQrId, setActiveQrId] = useState(dynamicQrs[0]?.id || null);
  const [qrImageUrl, setQrImageUrl] = useState('');
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [feedback, setFeedback] = useState(null);
  const [copied, setCopied] = useState(false);
  const [busy, setBusy] = useState(false);

  const activeQr = dynamicQrs.find((q) => q.id === activeQrId) || null;

  useEffect(() => {
    if (currentUser?.upiId) {
      setMerchantUpi(currentUser.upiId);
      setMerchantName(
        currentUser.role?.includes('Store') ? currentUser.name : `${currentUser.name} Store`
      );
    }
  }, [currentUser?.id]);

  // Render QR PNG whenever active QR changes
  useEffect(() => {
    if (!activeQr?.upiUri || activeQr.status !== 'ACTIVE') {
      setQrImageUrl('');
      return;
    }
    QRCode.toDataURL(activeQr.upiUri, { width: 260, margin: 2, color: { dark: '#0f172a', light: '#ffffff' } })
      .then(setQrImageUrl)
      .catch(() => setQrImageUrl(''));
  }, [activeQr?.id, activeQr?.status, activeQr?.upiUri]);

  // Countdown timer & auto-dismiss on expiry
  useEffect(() => {
    if (!activeQr || activeQr.status !== 'ACTIVE') {
      setSecondsLeft(0);
      return;
    }

    const tick = () => {
      const remaining = Math.max(0, Math.ceil((activeQr.expiresAt - Date.now()) / 1000));
      setSecondsLeft(remaining);
      if (remaining === 0) {
        updateDynamicQr(activeQr.id, {
          status: 'EXPIRED',
          dismissReason: 'Timer expired — single-use QR auto-dismissed',
        });
        setFeedback({
          type: 'warning',
          text: `QR ${activeQr.id} timed out and was automatically dismissed.`,
        });
      }
    };

    tick();
    const timer = setInterval(tick, 1000);
    return () => clearInterval(timer);
  }, [activeQr?.id, activeQr?.status, activeQr?.expiresAt]);

  const handleCreateQr = async (e) => {
    e.preventDefault();
    const numeric = Number(amount);
    if (!numeric || numeric <= 0) return;

    setBusy(true);
    setFeedback(null);
    try {
      const created = await createDynamicMerchantQr({
        merchantName,
        merchantUpi,
        amount: numeric,
        note,
        ttlSeconds: Number(ttlSeconds),
      });
      registerDynamicQr(created);
      setActiveQrId(created.id);
      showToast(`Single-use ₹${created.amount.toFixed(2)} QR ready (${created.id})`, 'info');
    } finally {
      setBusy(false);
    }
  };

  const handleSimulatePayment = async (paidValue) => {
    if (!activeQr) return;
    setBusy(true);
    setFeedback(null);
    try {
      const res = await confirmDynamicMerchantQr(activeQr, paidValue);
      if (res.accepted) {
        updateDynamicQr(activeQr.id, {
          status: 'PAID_AND_DISMISSED',
          paidAt: res.paidAt || Date.now(),
          paymentRef: res.paymentRef,
          customerUpi: res.customerUpi,
          dismissReason: res.dismissReason,
        });
        recordMerchantReceipt(activeQr, res);
        const msg = `Received exact ₹${activeQr.amount.toFixed(2)} (Ref: ${res.paymentRef}). QR ${activeQr.id} is now dismissed and invalidated!`;
        setFeedback({ type: 'success', text: msg });
        showToast(`₹${activeQr.amount.toFixed(2)} paid — QR dismissed`, 'success');
      } else {
        if (res.status && res.status !== activeQr.status) {
          updateDynamicQr(activeQr.id, { status: res.status, dismissReason: res.reason });
        }
        setFeedback({ type: 'error', text: res.reason });
        showToast('QR payment rejected by exact-amount / single-use lock', 'error');
      }
    } finally {
      setBusy(false);
    }
  };

  const handleManualDismiss = () => {
    if (!activeQr || activeQr.status !== 'ACTIVE') return;
    updateDynamicQr(activeQr.id, {
      status: 'CANCELLED',
      dismissReason: 'Cancelled manually by shopkeeper',
    });
    setFeedback({
      type: 'warning',
      text: `QR ${activeQr.id} was dismissed by shopkeeper and can no longer accept payments.`,
    });
    showToast(`QR ${activeQr.id} dismissed`, 'warning');
  };

  const handleCopyUri = () => {
    if (!activeQr?.upiUri) return;
    navigator.clipboard?.writeText(activeQr.upiUri);
    setCopied(true);
    showToast('UPI payment URI copied', 'success');
    setTimeout(() => setCopied(false), 1800);
  };

  const formatTimer = (sec) => {
    const mins = Math.floor(sec / 60);
    const rem = sec % 60;
    return `${String(mins).padStart(2, '0')}:${String(rem).padStart(2, '0')}`;
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      {/* Mobile-first Banner */}
      <div
        className="card"
        style={{
          background: 'linear-gradient(135deg, #0b1324 0%, #1e3a8a 100%)',
          color: '#f8fafc',
          border: 'none',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <div
              style={{
                width: 42,
                height: 42,
                borderRadius: 12,
                background: 'rgba(59,130,246,0.28)',
                display: 'grid',
                placeItems: 'center',
              }}
            >
              <Store size={22} color="#93c5fd" />
            </div>
            <div>
              <div style={{ fontWeight: 700, fontSize: '1rem' }}>{t('merchantBannerTitle')}</div>
              <div style={{ fontSize: '0.8rem', color: '#cbd5e1' }}>
                {t('merchantBannerSub')}
              </div>
            </div>
          </div>
          <span className="badge" style={{ background: 'rgba(16,185,129,0.2)', color: '#6ee7b7', borderColor: 'rgba(52,211,153,0.4)' }}>
            <Lock size={12} /> Exact-Amount Mode (mode=02)
          </span>
        </div>
      </div>

      <div className="split-layout">
        {/* Left: Shopkeeper Bill Generator */}
        <form className="card" onSubmit={handleCreateQr} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div className="card-header" style={{ marginBottom: 2 }}>
            <div>
              <h2 className="card-title">{t('createExactQrTitle')}</h2>
              <p className="card-subtitle">{t('createExactQrSub')}</p>
            </div>
            <BadgeIndianRupee size={20} color="#2563eb" aria-hidden="true" />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="merchant-amount">
              {t('exactBillAmount')}
            </label>
            <input
              id="merchant-amount"
              type="number"
              step="0.01"
              min="1"
              className="input tabular"
              style={{ fontSize: '1.35rem', fontWeight: 800, padding: '12px 14px' }}
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              required
            />
            <div className="chip-row" style={{ marginTop: 6 }}>
              {QUICK_AMOUNTS.map((val) => (
                <button
                  key={val}
                  type="button"
                  className="chip-btn tabular"
                  style={
                    Number(amount) === val
                      ? { background: 'var(--brand-soft)', borderColor: 'var(--brand)', color: 'var(--brand)' }
                      : undefined
                  }
                  onClick={() => setAmount(String(val))}
                >
                  ₹{val}
                </button>
              ))}
            </div>
          </div>

          <div className="grid-2" style={{ gap: 12 }}>
            <div className="form-group">
              <label className="form-label" htmlFor="merchant-name">
                Shop / Merchant Name
              </label>
              <input
                id="merchant-name"
                className="input"
                value={merchantName}
                onChange={(e) => setMerchantName(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="merchant-upi">
                Merchant UPI ID
              </label>
              <input
                id="merchant-upi"
                className="input mono"
                value={merchantUpi}
                onChange={(e) => setMerchantUpi(e.target.value)}
                required
              />
            </div>
          </div>

          <div className="grid-2" style={{ gap: 12 }}>
            <div className="form-group">
              <label className="form-label" htmlFor="merchant-note">
                Bill / Order Note
              </label>
              <input
                id="merchant-note"
                className="input"
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="e.g. Groceries Bill #104"
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="merchant-ttl">
                Auto-Dismiss Timer
              </label>
              <select
                id="merchant-ttl"
                className="select"
                value={ttlSeconds}
                onChange={(e) => setTtlSeconds(Number(e.target.value))}
              >
                <option value={60}>1 Minute</option>
                <option value={120}>2 Minutes</option>
                <option value={300}>5 Minutes</option>
              </select>
            </div>
          </div>

          <button type="submit" className="btn btn-primary" style={{ width: '100%', padding: '12px 16px' }} disabled={busy}>
            <Plus size={17} aria-hidden="true" />
            {t('generateSingleUseBtn', { amount: Number(amount || 0).toLocaleString('en-IN') })}
          </button>
        </form>

        {/* Right: Active Customer Scan Display & Dismissal Lifecycle */}
        <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 14 }} aria-live="polite">
          <div className="card-header" style={{ marginBottom: 0 }}>
            <div>
              <h2 className="card-title">{t('customerScanTerminal')}</h2>
              <p className="card-subtitle">
                {activeQr ? `Ref ${activeQr.id} · ${activeQr.merchantName}` : 'Generate a QR to accept payment'}
              </p>
            </div>
            {activeQr && (
              <span
                className={`badge ${
                  activeQr.status === 'ACTIVE'
                    ? 'badge-brand'
                    : activeQr.status === 'PAID_AND_DISMISSED'
                    ? 'badge-low'
                    : 'badge-critical'
                }`}
              >
                {activeQr.status === 'ACTIVE'
                  ? t('awaitingPayment')
                  : activeQr.status === 'PAID_AND_DISMISSED'
                  ? t('paidAndDismissed')
                  : activeQr.status}
              </span>
            )}
          </div>

          {feedback && (
            <div
              role="alert"
              className={`alert-banner ${
                feedback.type === 'success' ? 'low' : feedback.type === 'warning' ? 'medium' : 'critical'
              }`}
              style={{ justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap' }}
            >
              <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10, flex: '1 1 200px' }}>
                {feedback.type === 'success' ? (
                  <CheckCircle2 size={18} aria-hidden="true" />
                ) : feedback.type === 'warning' ? (
                  <AlertTriangle size={18} aria-hidden="true" />
                ) : (
                  <ShieldAlert size={18} aria-hidden="true" />
                )}
                <div style={{ fontSize: '0.84rem', fontWeight: 600 }}>{feedback.text}</div>
              </div>
              <SpeakAlertButton text={feedback.text} />
            </div>
          )}

          {!activeQr ? (
            <div
              style={{
                padding: '44px 18px',
                textAlign: 'center',
                color: 'var(--text-muted)',
                border: '1px dashed var(--border-strong)',
                borderRadius: 14,
              }}
            >
              <QrCode size={36} style={{ marginBottom: 8, opacity: 0.6 }} />
              <div style={{ fontWeight: 600, color: 'var(--text-secondary)' }}>No Active Dynamic QR</div>
              <p style={{ margin: '6px 0 0', fontSize: '0.84rem' }}>
                Enter ₹50 (or any bill amount) on the left and tap <strong>Generate Single-Use QR</strong>.
              </p>
            </div>
          ) : activeQr.status === 'ACTIVE' ? (
            <div
              style={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                gap: 12,
                padding: 18,
                borderRadius: 16,
                background: 'var(--bg-subtle)',
                border: '1px solid var(--brand-border)',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', width: '100%' }}>
                <div>
                  <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 700 }}>
                    {t('fixedExactAmount')}
                  </div>
                  <div className="tabular" style={{ fontSize: '1.85rem', fontWeight: 800, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
                    ₹{activeQr.amount.toFixed(2)}
                  </div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)', fontWeight: 600 }}>{t('expiresIn')}</div>
                  <div
                    className="mono tabular"
                    style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: 5,
                      fontSize: '1.08rem',
                      fontWeight: 700,
                      color: secondsLeft <= 20 ? 'var(--risk-critical)' : 'var(--brand)',
                    }}
                  >
                    <Clock size={15} aria-hidden="true" />
                    {formatTimer(secondsLeft)}
                  </div>
                </div>
              </div>

              <div className="progress-track" aria-hidden="true">
                <div
                  className={`progress-fill ${secondsLeft <= 20 ? 'urgent' : ''}`}
                  style={{
                    width: `${Math.max(0, Math.min(100, Math.round((secondsLeft / Math.max(1, activeQr.ttlSeconds || 60)) * 100)))}%`,
                  }}
                />
              </div>

              {qrImageUrl && (
                <div
                  style={{
                    background: '#fff',
                    padding: 12,
                    borderRadius: 16,
                    border: '1px solid var(--border-color)',
                    boxShadow: 'var(--shadow-md)',
                  }}
                >
                  <img
                    src={qrImageUrl}
                    alt={`Dynamic UPI QR for ₹${activeQr.amount}`}
                    style={{ width: 210, height: 210, display: 'block' }}
                  />
                </div>
              )}

              <div style={{ textAlign: 'center', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                <div className="mono" style={{ fontWeight: 600 }}>{activeQr.merchantUpi}</div>
                <div>{activeQr.note} · Single-use token <span className="mono">{activeQr.id}</span></div>
              </div>

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, width: '100%', justifyContent: 'center' }}>
                <button
                  type="button"
                  className="btn btn-primary"
                  style={{ flex: '1 1 200px', background: '#059669' }}
                  disabled={busy}
                  onClick={() => handleSimulatePayment(activeQr.amount)}
                >
                  <CheckCircle2 size={16} aria-hidden="true" />
                  {t('receiveExactDismissBtn', { amount: activeQr.amount.toFixed(2) })}
                </button>
              </div>

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, width: '100%', justifyContent: 'center' }}>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  disabled={busy}
                  onClick={() => handleSimulatePayment(Math.max(1, Math.round(activeQr.amount * 0.1)))}
                >
                  {t('testMismatchBtn', { amount: Math.max(1, Math.round(activeQr.amount * 0.1)) })}
                </button>
                <button type="button" className="btn btn-secondary btn-sm" onClick={handleCopyUri}>
                  <Copy size={14} aria-hidden="true" />
                  {copied ? t('copiedBtn') : t('copyUriBtn')}
                </button>
                <button type="button" className="btn btn-ghost btn-sm" onClick={handleManualDismiss} style={{ color: '#dc2626' }}>
                  <Trash2 size={14} aria-hidden="true" />
                  {t('dismissBtn')}
                </button>
              </div>
            </div>
          ) : (
            <div
              style={{
                padding: '28px 18px',
                textAlign: 'center',
                borderRadius: 16,
                background: activeQr.status === 'PAID_AND_DISMISSED' ? 'var(--risk-low-bg)' : 'var(--bg-subtle)',
                border: `1px solid ${activeQr.status === 'PAID_AND_DISMISSED' ? 'var(--risk-low-border)' : 'var(--border-strong)'}`,
              }}
            >
              {activeQr.status === 'PAID_AND_DISMISSED' ? (
                <ShieldCheck size={42} color="#059669" style={{ marginBottom: 8 }} />
              ) : (
                <ShieldAlert size={42} color="#dc2626" style={{ marginBottom: 8 }} />
              )}
              <div style={{ fontWeight: 800, fontSize: '1.05rem', color: 'var(--text-primary)' }}>
                {activeQr.status === 'PAID_AND_DISMISSED'
                  ? `₹${activeQr.amount.toFixed(2)} Paid — QR Dismissed`
                  : `QR ${activeQr.status} & Invalidated`}
              </div>
              <p style={{ margin: '6px 0 14px', fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
                {activeQr.dismissReason}
                {activeQr.paymentRef && (
                  <>
                    <br />
                    Payment Ref: <strong className="mono">{activeQr.paymentRef}</strong>
                  </>
                )}
              </p>

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, justifyContent: 'center' }}>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => handleSimulatePayment(activeQr.amount)}
                >
                  Test Replay Scan on Dismissed QR
                </button>
                <Link to="/qr-analyzer" className="btn btn-secondary btn-sm">
                  Verify in QR Shield
                </Link>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Merchant QR Session Ledger */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Dynamic QR Session History</h3>
            <p className="card-subtitle">Single-use payment requests generated at counter</p>
          </div>
        </div>
        {dynamicQrs.length === 0 ? (
          <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            No dynamic QRs generated yet in this session.
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>QR Token</th>
                  <th>Amount</th>
                  <th>Note</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {dynamicQrs.map((q) => (
                  <tr key={q.id}>
                    <td className="mono" style={{ fontWeight: 600 }}>{q.id}</td>
                    <td className="tabular" style={{ fontWeight: 700 }}>₹{q.amount.toFixed(2)}</td>
                    <td>{q.note}</td>
                    <td>
                      <span
                        className={`badge ${
                          q.status === 'ACTIVE'
                            ? 'badge-brand'
                            : q.status === 'PAID_AND_DISMISSED'
                            ? 'badge-low'
                            : 'badge-critical'
                        }`}
                      >
                        {q.status}
                      </span>
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => {
                          setActiveQrId(q.id);
                          setFeedback(null);
                        }}
                      >
                        Open
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
