import React, { useEffect, useMemo, useState } from 'react';
import { BellRing, Check, Eye, Filter, Search, ShieldBan, Sparkles } from 'lucide-react';
import {
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Tooltip,
} from 'chart.js';
import { Line } from 'react-chartjs-2';
import { useApp } from '../context/AppContext';
import { useI18n } from '../context/I18nContext';
import { useToast } from '../context/ToastContext';
import { RiskBadge, ShapFeatureList } from '../components/RiskVisuals';
import { SpeakAlertButton } from '../components/LanguageAndA11yBar';
import { getRiskTier } from '../services/fraudEngine';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Filler, Tooltip, Legend);

export function AlertsHistoryPage() {
  const { currentUser, transactions, alerts, updateAlertStatus } = useApp();
  const { t } = useI18n();
  const { showToast } = useToast();
  const [searchQuery, setSearchQuery] = useState('');
  const [riskFilter, setRiskFilter] = useState('all');
  const [selectedTx, setSelectedTx] = useState(transactions[0] || null);

  useEffect(() => {
    if (!selectedTx || !transactions.some((t) => t.id === selectedTx.id)) {
      setSelectedTx(transactions[0] || null);
    }
  }, [transactions, selectedTx]);

  const filteredTransactions = useMemo(() => {
    return transactions.filter((tx) => {
      const matchesQuery =
        !searchQuery.trim() ||
        tx.receiverUpi.toLowerCase().includes(searchQuery.toLowerCase()) ||
        tx.receiverName.toLowerCase().includes(searchQuery.toLowerCase()) ||
        tx.id.toLowerCase().includes(searchQuery.toLowerCase());

      const matchesTier =
        riskFilter === 'all' ||
        (riskFilter === 'high' && tx.riskScore >= 60) ||
        (riskFilter === 'medium' && tx.riskScore >= 30 && tx.riskScore < 60) ||
        (riskFilter === 'low' && tx.riskScore < 30);

      return matchesQuery && matchesTier;
    });
  }, [transactions, searchQuery, riskFilter]);

  const hourlyData = {
    labels: Array.from({ length: 24 }, (_, i) => `${String(i).padStart(2, '0')}:00`),
    datasets: [
      {
        label: 'Normal Hourly Activity',
        data: currentUser?.hourlyDistribution || [],
        borderColor: '#2563eb',
        backgroundColor: 'rgba(37, 99, 235, 0.14)',
        fill: true,
        tension: 0.35,
      },
    ],
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      {/* Personalized Alerts + Behavioral Activity */}
      <div className="split-layout">
        <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div className="card-header" style={{ marginBottom: 0 }}>
            <div>
              <h2 className="card-title">{t('alertsTitle')}</h2>
              <p className="card-subtitle">
                Explainable warnings tailored to {currentUser?.name}&apos;s historical behavior
              </p>
            </div>
            <BellRing size={20} color="#dc2626" />
          </div>

          {alerts.length === 0 ? (
            <div style={{ color: 'var(--text-muted)', fontSize: '0.88rem', padding: '20px 0' }}>
              No alerts recorded for this profile.
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {alerts.map((alert) => {
                const tier = getRiskTier(alert.score);
                return (
                  <div
                    key={alert.id}
                    style={{
                      border: '1px solid var(--border-color)',
                      borderLeft: `4px solid ${tier.color}`,
                      borderRadius: 12,
                      padding: 14,
                      background: alert.status === 'Active' ? '#fff' : 'var(--bg-subtle)',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                      <RiskBadge score={alert.score} level={alert.severity} />
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.76rem', color: 'var(--text-muted)' }}>
                        <span>{alert.module}</span>
                        <span>•</span>
                        <span>{alert.timestamp}</span>
                      </div>
                    </div>

                    <div style={{ fontWeight: 700, fontSize: '0.94rem', marginTop: 8 }}>{alert.title}</div>
                    <p style={{ margin: '4px 0 10px', fontSize: '0.83rem', color: 'var(--text-secondary)' }}>
                      {alert.summary}
                    </p>

                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 10 }}>
                      {alert.factors?.map((f, idx) => (
                        <span key={idx} className="badge badge-neutral">
                          {f.name} (+{f.weight})
                        </span>
                      ))}
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}>
                      <span className="badge badge-brand">Status: {alert.status}</span>
                      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                        <SpeakAlertButton text={`${alert.title}. ${alert.summary}`} />
                        {alert.status === 'Active' && (
                          <>
                            <button
                              type="button"
                              className="btn btn-secondary btn-sm"
                              onClick={() => {
                                updateAlertStatus(alert.id, 'Acknowledged');
                                showToast(`Alert ${alert.id} marked reviewed`, 'success');
                              }}
                            >
                              <Check size={14} aria-hidden="true" />
                              {t('markReviewed')}
                            </button>
                            <button
                              type="button"
                              className="btn btn-danger btn-sm"
                              onClick={() => {
                                updateAlertStatus(alert.id, 'Blocked Receiver');
                                showToast(`Receiver blocked for ${alert.id}`, 'warning');
                              }}
                            >
                              <ShieldBan size={14} aria-hidden="true" />
                              {t('blockReceiver')}
                            </button>
                          </>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Right: Hourly Activity Window + Selected Transaction SHAP Drawer */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          <div className="card">
            <div className="card-header">
              <div>
                <h3 className="card-title">Usual Payment Time Profile</h3>
                <p className="card-subtitle">
                  Active hours: {currentUser?.baseline.usualHours} (off-hours transactions elevate risk)
                </p>
              </div>
            </div>
            <div style={{ position: 'relative', height: 190, width: '100%', minWidth: 0 }}>
              <Line
                data={hourlyData}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: { legend: { display: false } },
                  scales: {
                    x: { ticks: { maxTicksLimit: 8 }, grid: { display: false } },
                    y: { beginAtZero: true, grid: { color: '#f1f5f9' } },
                  },
                }}
              />
            </div>
          </div>

          <div className="card ai-surface">
            <div className="card-header">
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                  <span className="ai-pill">SHAP Attribution</span>
                </div>
                <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <Sparkles size={17} color="#4f46e5" aria-hidden="true" />
                  Transaction SHAP Explanation
                </h3>
                <p className="card-subtitle">
                  {selectedTx
                    ? `${selectedTx.id} · ₹${selectedTx.amount.toLocaleString('en-IN')} to ${selectedTx.receiverUpi}`
                    : 'Click any transaction below to inspect its explanation'}
                </p>
              </div>
              {selectedTx && <RiskBadge score={selectedTx.riskScore} level={selectedTx.riskLevel} />}
            </div>

            <ShapFeatureList features={selectedTx?.shapFeatures || []} />
          </div>
        </div>
      </div>

      {/* Full Transaction History Ledger */}
      <div className="card">
        <div className="card-header" style={{ flexWrap: 'wrap' }}>
          <div>
            <h2 className="card-title">Transaction History & Risk Ledger</h2>
            <p className="card-subtitle">Click &ldquo;Inspect&rdquo; on any row to view its SHAP feature attribution</p>
          </div>

          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
            <div style={{ position: 'relative' }}>
              <Search
                size={15}
                style={{ position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)', color: '#64748b' }}
              />
              <input
                className="input"
                style={{ paddingLeft: 32, width: 220 }}
                placeholder="Search UPI ID or Txn ID..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <Filter size={15} color="#64748b" />
              <select
                className="select"
                style={{ width: 155 }}
                value={riskFilter}
                onChange={(e) => setRiskFilter(e.target.value)}
              >
                <option value="all">All Risk Tiers</option>
                <option value="high">High / Very High (≥60)</option>
                <option value="medium">Medium (30–59)</option>
                <option value="low">Low (&lt;30)</option>
              </select>
            </div>
          </div>
        </div>

        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Txn ID</th>
                <th>Timestamp</th>
                <th>Receiver</th>
                <th>Channel</th>
                <th>Amount</th>
                <th>Risk Score</th>
                <th>Status</th>
                <th>Explanation</th>
              </tr>
            </thead>
            <tbody>
              {filteredTransactions.map((tx) => (
                <tr
                  key={tx.id}
                  className={selectedTx?.id === tx.id ? 'row-selected' : undefined}
                  onClick={() => setSelectedTx(tx)}
                  style={{ cursor: 'pointer' }}
                >
                  <td className="mono" style={{ fontWeight: 600 }}>
                    {tx.id}
                  </td>
                  <td className="tabular" style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                    {tx.timestamp}
                  </td>
                  <td>
                    <div style={{ fontWeight: 600 }}>{tx.receiverName}</div>
                    <div className="mono" style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                      {tx.receiverUpi}
                    </div>
                  </td>
                  <td>
                    <span className="badge badge-neutral">{tx.channel}</span>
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
                  <td>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => setSelectedTx(tx)}
                    >
                      <Eye size={14} />
                      Inspect
                    </button>
                  </td>
                </tr>
              ))}
              {filteredTransactions.length === 0 && (
                <tr>
                  <td colSpan={8} style={{ textAlign: 'center', padding: 24, color: 'var(--text-muted)' }}>
                    No transactions match the current filter.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
