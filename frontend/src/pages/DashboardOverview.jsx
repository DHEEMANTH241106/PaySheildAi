import React from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  BellRing,
  MessageSquareWarning,
  QrCode,
  ShieldAlert,
  ShieldCheck,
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
        backgroundColor: 'rgba(37, 99, 235, 0.78)',
        borderRadius: 6,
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
      title: `1. ${t('navTxMl')}`,
      desc: t('pageTxSub'),
    },
    {
      to: '/qr-analyzer',
      icon: QrCode,
      color: '#7c3aed',
      bg: '#f5f3ff',
      title: `2. ${t('navQrAnalyzer')}`,
      desc: t('pageQrSub'),
    },
    {
      to: '/scam-detector',
      icon: MessageSquareWarning,
      color: '#ea580c',
      bg: '#fff7ed',
      title: `3. ${t('navScamSms')}`,
      desc: t('pageScamSub'),
    },
    {
      to: '/alerts-history',
      icon: BellRing,
      color: '#059669',
      bg: '#ecfdf5',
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
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
            <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
              {t('kpiScreened')}
            </span>
            <ShieldCheck size={18} color="#2563eb" aria-hidden="true" />
          </div>
          <div className="tabular" style={{ fontSize: '1.75rem', fontWeight: 800 }}>
            {transactions.length}
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: 4 }}>
            {currentUser?.name}
          </div>
        </div>

        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
            <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
              {t('kpiFlagged')}
            </span>
            <ShieldAlert size={18} color="#dc2626" aria-hidden="true" />
          </div>
          <div className="tabular" style={{ fontSize: '1.75rem', fontWeight: 800, color: '#dc2626' }}>
            {blockedOrWarned}
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: 4 }}>
            Risk score ≥ 60
          </div>
        </div>

        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
            <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
              {t('kpiActiveAlerts')}
            </span>
            <AlertTriangle size={18} color="#d97706" aria-hidden="true" />
          </div>
          <div className="tabular" style={{ fontSize: '1.75rem', fontWeight: 800, color: '#d97706' }}>
            {activeAlerts}
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: 4 }}>
            {t('navAlerts')}
          </div>
        </div>

        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
            <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
              {t('kpiAvgSpend')}
            </span>
            <Activity size={18} color="#059669" aria-hidden="true" />
          </div>
          <div className="tabular" style={{ fontSize: '1.75rem', fontWeight: 800 }}>
            ₹{currentUser?.baseline.avgAmount.toLocaleString('en-IN')}
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: 4 }}>
            Avg risk: {avgRisk}/100
          </div>
        </div>
      </div>

      {/* Merchant Dynamic QR Highlight */}
      <Link
        to="/merchant-qr"
        className="card"
        style={{
          background: 'linear-gradient(135deg, #0b1324 0%, #1d4ed8 100%)',
          color: '#fff',
          border: 'none',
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
        <span className="btn btn-sm" style={{ background: '#fff', color: '#0f172a' }}>
          {t('createBillQr')} <ArrowUpRight size={15} aria-hidden="true" />
        </span>
      </Link>

      {/* 4 Modules Quick Launch */}
      <div>
        <h2 style={{ margin: '0 0 12px', fontSize: '1rem', fontWeight: 700 }}>{t('modulesHeading')}</h2>
        <div className="grid-4">
          {modules.map((m) => {
            const Icon = m.icon;
            return (
              <Link
                key={m.to}
                to={m.to}
                className="card"
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 10,
                  transition: 'transform 0.15s ease, box-shadow 0.15s ease',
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
                  <ArrowUpRight size={17} color="#64748b" aria-hidden="true" />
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

          <div style={{ height: 220 }}>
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
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {transactions.slice(0, 5).map((tx) => (
                  <tr key={tx.id}>
                    <td>
                      <div style={{ fontWeight: 600 }}>{tx.receiverName}</div>
                      <div className="mono" style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>
                        {tx.receiverUpi}
                      </div>
                    </td>
                    <td className="tabular" style={{ fontWeight: 700 }}>
                      ₹{tx.amount.toLocaleString('en-IN')}
                    </td>
                    <td>
                      <RiskBadge score={tx.riskScore} level={tx.riskLevel} />
                    </td>
                    <td>
                      <span className="badge badge-neutral">{tx.status}</span>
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
