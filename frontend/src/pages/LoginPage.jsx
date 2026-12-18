import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, CheckCircle2, Lock, ShieldCheck, Smartphone, UserCheck } from 'lucide-react';
import { useApp } from '../context/AppContext';

export function LoginPage() {
  const { users, loginUser } = useApp();
  const navigate = useNavigate();
  const [selectedId, setSelectedId] = useState(users[0]?.id || 'user_rahul');
  const [customName, setCustomName] = useState('');
  const [customUpi, setCustomUpi] = useState('');
  const [mode, setMode] = useState('demo'); // 'demo' | 'custom'

  const handleDemoLogin = () => {
    const user = users.find((u) => u.id === selectedId) || users[0];
    loginUser(user);
    navigate('/');
  };

  const handleCustomLogin = (e) => {
    e.preventDefault();
    if (!customName.trim() || !customUpi.trim()) return;
    const baseTemplate = users[0];
    loginUser({
      ...baseTemplate,
      id: 'user_rahul', // maps to Rahul's demo ledger while customizing display identity
      name: customName.trim(),
      upiId: customUpi.trim(),
      role: 'Custom Session User',
      avatar: customName
        .trim()
        .split(/\s+/)
        .map((p) => p[0]?.toUpperCase())
        .join('')
        .slice(0, 2),
    });
    navigate('/');
  };

  return (
    <div
      style={{
        minHeight: '100vh',
        background: 'radial-gradient(circle at top right, #dbeafe 0%, #f3f6fb 48%, #eef2ff 100%)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '32px 16px',
      }}
    >
      <div style={{ maxWidth: 1040, width: '100%', display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 24, alignItems: 'stretch' }}>
        {/* Left Hero Panel */}
        <div
          style={{
            background: 'linear-gradient(155deg, #0b1324 0%, #172554 100%)',
            color: '#f8fafc',
            borderRadius: 20,
            padding: 32,
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between',
            boxShadow: 'var(--shadow-lg)',
          }}
        >
          <div>
            <div style={{ display: 'inline-flex', alignItems: 'center', gap: 10, padding: '6px 12px', borderRadius: 999, background: 'rgba(59,130,246,0.18)', border: '1px solid rgba(96,165,250,0.35)', fontSize: '0.8rem', fontWeight: 600, color: '#93c5fd', marginBottom: 20 }}>
              <ShieldCheck size={16} />
              AI-Powered Digital Payment Safety Platform
            </div>
            <h1 style={{ margin: '0 0 12px', fontSize: '2rem', fontWeight: 800, letterSpacing: '-0.02em', lineHeight: 1.15 }}>
              PayShield AI
            </h1>
            <p style={{ margin: '0 0 24px', color: '#cbd5e1', fontSize: '0.96rem', lineHeight: 1.6 }}>
              Detect fraudulent UPI transactions, malicious payment QR codes, and phishing SMS/WhatsApp scams before
              you enter your PIN — with explainable SHAP risk reasoning.
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {[
                'Module 1: ML Transaction Fraud Detection (Random Forest + XGBoost)',
                'Module 2: QR Code & UPI Handle Spoofing Analyzer',
                'Module 3: Phishing SMS, WhatsApp & Link Classifier',
                'Module 4: Personalized Behavioral Alerts & SHAP Explanations',
              ].map((item) => (
                <div key={item} style={{ display: 'flex', alignItems: 'center', gap: 10, fontSize: '0.88rem', color: '#e2e8f0' }}>
                  <CheckCircle2 size={17} color="#34d399" style={{ flexShrink: 0 }} />
                  <span>{item}</span>
                </div>
              ))}
            </div>
          </div>

          <div
            style={{
              marginTop: 28,
              padding: '12px 14px',
              borderRadius: 12,
              background: 'rgba(255,255,255,0.06)',
              border: '1px solid rgba(255,255,255,0.1)',
              fontSize: '0.79rem',
              color: '#94a3b8',
            }}
          >
            <strong style={{ color: '#e2e8f0' }}>Prototype Scope Notice:</strong> Simulated UPI telemetry and ML
            scoring run via FastAPI or local fallback engine for safe demonstration.
          </div>
        </div>

        {/* Right Login / Demo Selector Card */}
        <div className="card" style={{ padding: 28, borderRadius: 20, boxShadow: 'var(--shadow-lg)' }}>
          <div style={{ display: 'flex', gap: 8, marginBottom: 20, background: 'var(--bg-muted)', padding: 4, borderRadius: 12 }}>
            <button
              type="button"
              onClick={() => setMode('demo')}
              className="btn btn-sm"
              style={{
                flex: 1,
                background: mode === 'demo' ? '#fff' : 'transparent',
                color: mode === 'demo' ? 'var(--text-primary)' : 'var(--text-secondary)',
                boxShadow: mode === 'demo' ? 'var(--shadow-sm)' : 'none',
              }}
            >
              <UserCheck size={15} />
              Demo Personas
            </button>
            <button
              type="button"
              onClick={() => setMode('custom')}
              className="btn btn-sm"
              style={{
                flex: 1,
                background: mode === 'custom' ? '#fff' : 'transparent',
                color: mode === 'custom' ? 'var(--text-primary)' : 'var(--text-secondary)',
                boxShadow: mode === 'custom' ? 'var(--shadow-sm)' : 'none',
              }}
            >
              <Lock size={15} />
              Custom Sign-In
            </button>
          </div>

          {mode === 'demo' ? (
            <>
              <h2 style={{ margin: '0 0 4px', fontSize: '1.2rem' }}>Select a Demo User Profile</h2>
              <p style={{ margin: '0 0 16px', fontSize: '0.86rem', color: 'var(--text-secondary)' }}>
                Each persona carries a distinct 30-day behavioral baseline so you can test personalized fraud detection.
              </p>

              <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginBottom: 20 }}>
                {users.map((u) => {
                  const active = selectedId === u.id;
                  return (
                    <button
                      key={u.id}
                      type="button"
                      onClick={() => setSelectedId(u.id)}
                      style={{
                        textAlign: 'left',
                        padding: 14,
                        borderRadius: 14,
                        border: active ? '2px solid var(--brand)' : '1px solid var(--border-color)',
                        background: active ? 'var(--brand-soft)' : 'var(--bg-surface)',
                        cursor: 'pointer',
                        transition: 'all 0.15s ease',
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                          <div className="user-avatar" style={{ background: active ? 'var(--brand)' : '#334155' }}>
                            {u.avatar}
                          </div>
                          <div>
                            <div style={{ fontWeight: 700, fontSize: '0.94rem', color: 'var(--text-primary)' }}>
                              {u.name}
                            </div>
                            <div className="mono" style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                              {u.upiId}
                            </div>
                          </div>
                        </div>
                        <span className="badge badge-neutral">{u.role}</span>
                      </div>

                      <div
                        style={{
                          display: 'grid',
                          gridTemplateColumns: 'repeat(3, 1fr)',
                          gap: 8,
                          marginTop: 10,
                          paddingTop: 10,
                          borderTop: '1px dashed var(--border-color)',
                          fontSize: '0.77rem',
                          color: 'var(--text-secondary)',
                        }}
                      >
                        <div>
                          <div style={{ color: 'var(--text-muted)' }}>Typical Tx</div>
                          <strong className="tabular">{u.baseline.typicalRange}</strong>
                        </div>
                        <div>
                          <div style={{ color: 'var(--text-muted)' }}>Usual Max</div>
                          <strong className="tabular">₹{u.baseline.maxAmount.toLocaleString('en-IN')}</strong>
                        </div>
                        <div>
                          <div style={{ color: 'var(--text-muted)' }}>Active Hours</div>
                          <strong>{u.baseline.usualHours}</strong>
                        </div>
                      </div>
                    </button>
                  );
                })}
              </div>

              <button type="button" className="btn btn-primary" style={{ width: '100%', padding: '11px 16px' }} onClick={handleDemoLogin}>
                <span>Launch PayShield Dashboard</span>
                <ArrowRight size={17} />
              </button>
            </>
          ) : (
            <form onSubmit={handleCustomLogin} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <h2 style={{ margin: '0 0 2px', fontSize: '1.2rem' }}>Sign In with UPI Profile</h2>
              <p style={{ margin: '0 0 6px', fontSize: '0.86rem', color: 'var(--text-secondary)' }}>
                Enter your display name and UPI VPA to initialize a monitored demo session.
              </p>

              <div className="form-group">
                <label className="form-label" htmlFor="login-name">Full Name</label>
                <input
                  id="login-name"
                  className="input"
                  placeholder="e.g. Eswar Kumar"
                  value={customName}
                  onChange={(e) => setCustomName(e.target.value)}
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="login-upi">UPI ID (VPA)</label>
                <input
                  id="login-upi"
                  className="input mono"
                  placeholder="e.g. eswar@okaxis"
                  value={customUpi}
                  onChange={(e) => setCustomUpi(e.target.value)}
                  required
                />
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                <Smartphone size={15} />
                <span>Device fingerprint & behavioral baseline initialized for session</span>
              </div>

              <button type="submit" className="btn btn-primary" style={{ width: '100%', padding: '11px 16px', marginTop: 6 }}>
                <span>Continue to Dashboard</span>
                <ArrowRight size={17} />
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
