import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  BellRing,
  MessageSquareWarning,
  QrCode,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Store,
} from 'lucide-react';
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from 'chart.js';
import { Bar } from 'react-chartjs-2';
import { useApp } from '../context/AppContext';
import { useI18n } from '../context/I18nContext';
import { RiskBadge } from '../components/RiskVisuals';
import { SpeakAlertButton } from '../components/LanguageAndA11yBar';

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend);

export function DashboardOverview() {
  const { currentUser, transactions, alerts } = useApp();
  const { t } = useI18n();
  const navigate = useNavigate();

  const blockedOrWarned = transactions.filter((tItem) => tItem.riskScore >= 60).length;
  const activeAlerts = alerts.filter((a) => a.status === 'Active').length;
  const avgRisk = transactions.length
    ? Math.round(transactions.reduce((acc, tItem) => acc + tItem.riskScore, 0) / transactions.length)
    : 0;

  const weeklyChartData = {
    labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
    datasets: [
      {
        label: '30-Day Normal Daily Spend (₹)',
        data: currentUser?.weeklyPattern || [400, 600, 350, 750, 500, 1200, 450],
        backgroundColor: 'rgba(37, 99, 235, 0.82)',
        hoverBackgroundColor: '#1d4ed8',
        borderRadius: 8,
        borderSkipped: false,
      },
    ],
  };

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { display: false },
    },
    scales: {
      y: {
        beginAtZero: true,
        grid: { color: '#f1f5f9' },
      },
      x: {
        grid: { display: false },
      },
    },
  };

  const modules = [
    {
      to: '/transactions',
      icon: Activity,
      color: '#2563eb',
      bg: '#eff6ff',
      tag: 'ML + SHAP',
      title: `1. ${t('navTxMl')}`,
      desc: t('pageTxSub'),
    },
    {
      to: '/qr-analyzer',
      icon: QrCode,
      color: '#7c3aed',
      bg: '#f5f3ff',
      tag: 'QR + VPA',
      title: `2. ${t('navQrAnalyzer')}`,
      desc: t('pageQrSub'),
    },
    {
      to: '/scam-detector',
      icon: MessageSquareWarning,
      color: '#ea580c',
      bg: '#fff7ed',
      tag: 'NLP Guard',
      title: `3. ${t('navScamSms')}`,
      desc: t('pageScamSub'),
    },
    {
      to: '/alerts-history',
      icon: BellRing,
      color: '#059669',
      bg: '#ecfdf5',
      tag: 'Ledger',
      title: `4. ${t('navAlertsHistory')}`,
      desc: t('pageAlertsSub'),
    },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      {/* Elder-Friendly Simple Safety Guidance Banner */}
      <div
        className="alert-banner low"
        role="region"
        aria-label={t('elderSafetyBannerTitle')}
        style={{ alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap' }}
      >
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10, flex: '1 1 260px' }}>
          <ShieldCheck size={20} style={{ flexShrink: 0, marginTop: 2 }} aria-hidden="true" />
          <div style={{ fontSize: '0.88rem' }}>
            <strong>{t('elderSafetyBannerTitle')}:</strong> {t('elderSafetyBannerBody')}
          </div>
        </div>
        <SpeakAlertButton text={`${t('elderSafetyBannerTitle')}. ${t('elderSafetyBannerBody')}`} />
      </div>

      {/* KPI Row */}
      <div className="grid-4">
        <Link to="/alerts-history" className="card interactive-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
              {t('kpiScreened')}
            </span>
            <div className="kpi-icon-box" style={{ background: '#eff6ff', color: '#2563eb' }}>
              <ShieldCheck size={17} aria-hidden="true" />
            </div>
          </div>
          <div className="tabular" style={{ fontSize: '1.85rem', fontWeight: 800, letterSpacing: '-0.02em' }}>
            {transactions.length}
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: 4 }}>
            {currentUser?.name}
          </div>
        </Link>

        <Link to="/alerts-history" className="card interactive-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
              {t('kpiFlagged')}
            </span>
            <div className="kpi-icon-box" style={{ background: '#fef2f2', color: '#dc2626' }}>
              <ShieldAlert size={17} aria-hidden="true" />
            </div>
          </div>
          <div className="tabular" style={{ fontSize: '1.85rem', fontWeight: 800, color: '#dc2626', letterSpacing: '-0.02em' }}>
            {blockedOrWarned}
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: 4 }}>
            Risk score ≥ 60
          </div>
        </Link>

        <Link to="/alerts-history" className="card interactive-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
              {t('kpiActiveAlerts')}
            </span>
            <div className="kpi-icon-box" style={{ background: '#fffbeb', color: '#d97706' }}>
              <AlertTriangle size={17} aria-hidden="true" />
            </div>
          </div>
          <div className="tabular" style={{ fontSize: '1.85rem', fontWeight: 800, color: '#d97706', letterSpacing: '-0.02em' }}>
            {activeAlerts}
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: 4 }}>
            {t('navAlerts')}
          </div>
        </Link>

        <Link to="/transactions" className="card interactive-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
              {t('kpiAvgSpend')}
            </span>
            <div className="kpi-icon-box" style={{ background: '#ecfdf5', color: '#059669' }}>
              <Activity size={17} aria-hidden="true" />
            </div>
          </div>
          <div className="tabular" style={{ fontSize: '1.85rem', fontWeight: 800, letterSpacing: '-0.02em' }}>
            ₹{currentUser?.baseline.avgAmount.toLocaleString('en-IN')}
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: 4 }}>
            Avg risk: {avgRisk}/100
          </div>
        </Link>
      </div>

      {/* Merchant Dynamic QR Highlight */}
      <Link
        to="/merchant-qr"
        className="card interactive-card"
        style={{
          background: 'radial-gradient(circle at right top, rgba(99,102,241,0.35), transparent 50%), linear-gradient(135deg, #090e1a 0%, #1d4ed8 100%)',
          color: '#fff',
          border: '1px solid rgba(255,255,255,0.1)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 14,
          flexWrap: 'wrap',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <div
            style={{
              width: 46,
              height: 46,
              borderRadius: 12,
              background: 'rgba(255,255,255,0.14)',
              border: '1px solid rgba(255,255,255,0.2)',
              display: 'grid',
              placeItems: 'center',
              flexShrink: 0,
            }}
          >
            <Store size={22} color="#93c5fd" aria-hidden="true" />
          </div>
          <div>
            <div style={{ fontWeight: 700, fontSize: '1rem' }}>{t('bannerMerchantTitle')}</div>
            <div style={{ fontSize: '0.82rem', color: '#dbeafe' }}>
              {t('bannerMerchantSub')}
            </div>
          </div>
        </div>
        <span className="btn btn-sm" style={{ background: '#fff', color: '#0f172a', fontWeight: 700 }}>
          {t('createBillQr')} <ArrowUpRight size={15} aria-hidden="true" />
        </span>
      </Link>

      {/* 4 Modules Quick Launch */}
      <div>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
          <h2 style={{ margin: 0, fontSize: '1rem', fontWeight: 700 }}>{t('modulesHeading')}</h2>
          <span className="ai-pill">
            <Sparkles size={12} aria-hidden="true" />
            4 Integrated AI Modules
          </span>
        </div>
        <div className="grid-4">
          {modules.map((m) => {
            const Icon = m.icon;
            return (
              <Link
                key={m.to}
                to={m.to}
                className="card interactive-card"
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 10,
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <div
                    style={{
                      width: 38,
                      height: 38,
                      borderRadius: 10,
                      background: m.bg,
                      color: m.color,
                      display: 'grid',
                      placeItems: 'center',
                    }}
                  >
                    <Icon size={20} aria-hidden="true" />
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                    <span className="badge badge-neutral" style={{ fontSize: '0.68rem', padding: '2px 8px' }}>
                      {m.tag}
                    </span>
                    <ArrowUpRight size={16} color="#64748b" aria-hidden="true" />
                  </div>
                </div>
                <div style={{ fontWeight: 700, fontSize: '0.94rem' }}>{m.title}</div>
                <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', lineHeight: 1.45 }}>{m.desc}</div>
              </Link>
            );
          })}
        </div>
      </div>

      {/* Behavioral Baseline + Recent Transactions */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">{currentUser?.name}&apos;s 30-Day Behavioral Baseline</h3>
              <p className="card-subtitle">
                {currentUser?.baseline.typicalRange} · {currentUser?.baseline.usualHours}
              </p>
            </div>
            <span className="badge badge-brand">{currentUser?.baseline.paymentFrequency} Freq</span>
          </div>

          <div style={{ position: 'relative', height: 220, width: '100%', minWidth: 0 }}>
            <Bar data={weeklyChartData} options={chartOptions} />
          </div>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(3, 1fr)',
              gap: 10,
              marginTop: 14,
              paddingTop: 14,
              borderTop: '1px solid var(--border-color)',
              fontSize: '0.8rem',
            }}
          >
            <div>
              <div style={{ color: 'var(--text-muted)' }}>Normal Ceiling</div>
              <strong className="tabular">₹{currentUser?.baseline.maxAmount.toLocaleString('en-IN')}</strong>
            </div>
            <div>
              <div style={{ color: 'var(--text-muted)' }}>Tx / Day</div>
              <strong>{currentUser?.baseline.txPerDay}</strong>
            </div>
            <div>
              <div style={{ color: 'var(--text-muted)' }}>Trusted Device</div>
              <strong style={{ fontSize: '0.76rem' }}>{currentUser?.device}</strong>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">{t('recentTxTitle')}</h3>
              <p className="card-subtitle">Latest risk verdicts across channels</p>
            </div>
            <Link to="/alerts-history" className="btn btn-secondary btn-sm">
              {t('viewAll')}
            </Link>
          </div>

          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Receiver</th>
                  <th>Amount</th>
                  <th>Risk</th>
                </tr>
              </thead>
              <tbody>
                {transactions.slice(0, 5).map((tx) => (
                  <tr
                    key={tx.id}
                    onClick={() => navigate('/alerts-history')}
                    style={{ cursor: 'pointer' }}
                  >
                    <td>
                      <div style={{ fontWeight: 600 }}>{tx.receiverName}</div>
                      <div className="mono" style={{ fontSize: '0.73rem', color: 'var(--text-muted)' }}>
                        {tx.receiverUpi}
                      </div>
                    </td>
                    <td className="tabular" style={{ fontWeight: 700, whiteSpace: 'nowrap' }}>
                      ₹{tx.amount.toLocaleString('en-IN')}
                    </td>
                    <td>
                      <RiskBadge score={tx.riskScore} level={tx.riskLevel} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
