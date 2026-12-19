import React, { useEffect, useState } from 'react';
import QRCode from 'qrcode';
import { Check, Copy, Smartphone, X } from 'lucide-react';
import { useToast } from '../context/ToastContext';

export function MobileAccessModal({ open, onClose }) {
  const [qrDataUrl, setQrDataUrl] = useState('');
  const [copied, setCopied] = useState(false);
  const { showToast } = useToast();

  const currentUrl = typeof window !== 'undefined' ? window.location.origin : '';
  const isLocalOnly =
    currentUrl.includes('localhost') || currentUrl.includes('127.0.0.1');

  useEffect(() => {
    if (!open || !currentUrl) return;
    QRCode.toDataURL(currentUrl, { width: 220, margin: 2 })
      .then(setQrDataUrl)
      .catch(() => setQrDataUrl(''));
  }, [open, currentUrl]);

  if (!open) return null;

  const handleCopy = () => {
    navigator.clipboard?.writeText(currentUrl);
    setCopied(true);
    showToast('App URL copied to clipboard', 'success');
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="mobile-share-title">
      <div className="modal-card" style={{ maxWidth: 420, textAlign: 'center' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Smartphone size={20} color="#2563eb" />
            <h3 id="mobile-share-title" style={{ margin: 0, fontSize: '1.02rem' }}>
              Open PayShield AI on Mobile
            </h3>
          </div>
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClose} aria-label="Close">
            <X size={18} />
          </button>
        </div>

        <p style={{ margin: '0 0 14px', fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
          {isLocalOnly
            ? 'You are currently on localhost. Open the public HTTPS URL (Vercel / Netlify / Tunnel) and scan this QR from any mobile network.'
            : 'Scan this QR code with your phone camera (works on 4G/5G or any Wi-Fi) and tap Add to Home Screen.'}
        </p>

        {qrDataUrl && (
          <div style={{ display: 'inline-block', padding: 12, borderRadius: 16, border: '1px solid var(--border-color)', background: '#fff', marginBottom: 12 }}>
            <img src={qrDataUrl} alt="App URL QR Code" style={{ width: 196, height: 196, display: 'block' }} />
          </div>
        )}

        <div className="mono" style={{ fontSize: '0.78rem', padding: '8px 10px', borderRadius: 10, background: 'var(--bg-subtle)', border: '1px solid var(--border-color)', wordBreak: 'break-all', marginBottom: 14 }}>
          {currentUrl}
        </div>

        <div style={{ display: 'flex', gap: 8, justifyContent: 'center' }}>
          <button type="button" className="btn btn-secondary" onClick={handleCopy}>
            {copied ? <Check size={15} /> : <Copy size={15} />}
            {copied ? 'Copied URL!' : 'Copy App URL'}
          </button>
          <button type="button" className="btn btn-primary" onClick={onClose}>
            Done
          </button>
        </div>
      </div>
    </div>
  );
}
