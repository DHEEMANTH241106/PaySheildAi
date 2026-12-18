import React, { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  Activity,
  BellRing,
  Download,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquareWarning,
  Monitor,
  QrCode,
  Server,
  ShieldCheck,
  Smartphone,
  Store,
  Users,
  X,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { ApiSettingsModal } from './ApiSettingsModal';
import { MobileAccessModal } from './MobileAccessModal';

const PAGE_TITLES = {
  '/': { title: 'PayShield Mobile', subtitle: 'UPI fraud posture & 30-day behavioral summary' },
  '/merchant-qr': {
    title: 'Dynamic Merchant QR',
    subtitle: 'Single-use exact-amount shop QR that auto-dismisses on payment',
  },
  '/transactions': {
    title: 'Transaction ML',
    subtitle: 'Random Forest / XGBoost scoring & behavioral anomaly checks',
  },
  '/qr-analyzer': {
    title: 'QR & UPI Shield',
    subtitle: 'Decode payment QRs, catch tampering, and detect dismissed QR replays',
  },
  '/scam-detector': {
    title: 'Scam SMS & URL',
    subtitle: 'NLP phishing classification, urgency cues & malicious link screening',
  },
  '/alerts-history': {
    title: 'Alerts & History',
    subtitle: 'Explainable SHAP reasons, hourly baseline & transaction ledger',
  },
};

export function AppLayout() {
  const { currentUser, logoutUser, alerts, backendStatus, refreshHealth } = useApp();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [apiModalOpen, setApiModalOpen] = useState(false);
  const [mobileModalOpen, setMobileModalOpen] = useState(false);
  const [phonePreview, setPhonePreview] = useState(false);
  const [installPrompt, setInstallPrompt] = useState(null);
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    const onBeforeInstall = (e) => {
      e.preventDefault();
      setInstallPrompt(e);
    };
    window.addEventListener('beforeinstallprompt', onBeforeInstall);
    return () => window.removeEventListener('beforeinstallprompt', onBeforeInstall);
  }, []);

  const handleInstallPwa = async () => {
    if (!installPrompt) return;
    await installPrompt.prompt();
    setInstallPrompt(null);
  };

  const activeAlertsCount = alerts.filter((a) => a.status === 'Active').length;
  const meta = PAGE_TITLES[location.pathname] || PAGE_TITLES['/'];

  const statusColor =
    backendStatus.status === 'connected'
      ? '#10b981'
      : backendStatus.status === 'error'
      ? '#ef4444'
      : '#f59e0b';

  const handleSwitchUser = () => {
    logoutUser();
    navigate('/login');
  };

  const isShieldRoute = location.pathname === '/qr-analyzer' || location.pathname === '/scam-detector';

  return (
    <div className={`app-shell ${phonePreview ? 'phone-preview' : ''}`}>
      {sidebarOpen && <div className="sidebar-overlay" onClick={() => setSidebarOpen(false)} />}

      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`}>
        <div className="sidebar-brand">
          <div className="brand-icon">
            <ShieldCheck size={22} />
          </div>
          <div>
            <div className="brand-title">PayShield AI</div>
            <div className="brand-sub">Mobile PWA · Fraud Defense</div>
          </div>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => setSidebarOpen(false)}
            style={{ marginLeft: 'auto', color: '#94a3b8', display: sidebarOpen ? 'inline-flex' : 'none' }}
            aria-label="Close navigation"
          >
            <X size={18} />
          </button>
        </div>

        <div className="nav-section-label">Workspace</div>
        <nav className="nav-list">
          <NavLink
            to="/"
            end
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <LayoutDashboard size={18} />
            <span>Home Overview</span>
          </NavLink>
          <NavLink
            to="/merchant-qr"
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <Store size={18} />
            <span>Merchant Dynamic QR</span>
          </NavLink>
        </nav>

        <div className="nav-section-label" style={{ marginTop: 10 }}>
          AI Protection Modules
        </div>
        <nav className="nav-list">
          <NavLink
            to="/transactions"
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <Activity size={18} />
            <span>Transaction ML</span>
          </NavLink>
          <NavLink
            to="/qr-analyzer"
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <QrCode size={18} />
            <span>QR & UPI Analyzer</span>
          </NavLink>
          <NavLink
            to="/scam-detector"
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <MessageSquareWarning size={18} />
            <span>Scam SMS & URL</span>
          </NavLink>
          <NavLink
            to="/alerts-history"
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <BellRing size={18} />
            <span>Alerts & History</span>
            {activeAlertsCount > 0 && <span className="nav-badge">{activeAlertsCount}</span>}
          </NavLink>
        </nav>

        <div className="sidebar-footer">
          <div className="user-pill">
            <div className="user-avatar">{currentUser?.avatar || 'U'}</div>
            <div style={{ minWidth: 0 }}>
              <div style={{ fontSize: '0.86rem', fontWeight: 600, color: '#fff', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                {currentUser?.name}
              </div>
              <div className="mono" style={{ fontSize: '0.72rem', color: '#94a3b8', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                {currentUser?.upiId}
              </div>
            </div>
          </div>

          <button
            type="button"
            className="btn btn-secondary btn-sm"
            style={{ background: 'rgba(255,255,255,0.06)', color: '#e2e8f0', borderColor: 'rgba(255,255,255,0.12)', justifyContent: 'flex-start' }}
            onClick={handleSwitchUser}
          >
            <Users size={15} />
            <span>Switch Demo Profile</span>
            <LogOut size={14} style={{ marginLeft: 'auto', opacity: 0.7 }} />
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            {!phonePreview ? (
              <button
                type="button"
                className="mobile-menu-btn"
                onClick={() => setSidebarOpen(true)}
                aria-label="Open menu"
              >
                <Menu size={20} />
              </button>
            ) : (
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={handleSwitchUser}
                title="Switch Demo Profile"
                style={{ padding: 4 }}
              >
                <div className="user-avatar" style={{ width: 30, height: 30, fontSize: '0.75rem' }}>
                  {currentUser?.avatar || 'U'}
                </div>
              </button>
            )}
            <div>
              <h1 style={{ margin: 0, fontSize: '1.02rem', fontWeight: 700 }}>{meta.title}</h1>
              <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>{meta.subtitle}</div>
            </div>
          </div>

          <div className="topbar-right">
            {installPrompt && (
              <button type="button" className="btn btn-primary btn-sm" onClick={handleInstallPwa}>
                <Download size={14} />
                <span>Install App</span>
              </button>
            )}

            <button
              type="button"
              className="btn btn-secondary btn-sm desktop-only-btn"
              onClick={() => setPhonePreview((v) => !v)}
              title="Toggle Mobile App Phone View"
            >
              {phonePreview ? <Monitor size={14} /> : <Smartphone size={14} />}
              <span>{phonePreview ? 'Desktop View' : 'Mobile View'}</span>
            </button>

            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setMobileModalOpen(true)}
              title="Scan QR to open on phone"
            >
              <QrCode size={14} />
              {!phonePreview && <span>Phone QR</span>}
            </button>

            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setApiModalOpen(true)}
              title="Configure FastAPI backend URL & mode"
            >
              <span
                style={{
                  width: 8,
                  height: 8,
                  borderRadius: '50%',
                  background: statusColor,
                }}
              />
              <Server size={14} />
              {!phonePreview && (
                <span style={{ maxWidth: 190, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {backendStatus.status === 'connected' ? 'FastAPI Connected' : 'Demo Engine'}
                </span>
              )}
            </button>
          </div>
        </header>

        <main className="page-content">
          {isShieldRoute && (
            <div className="shield-subtabs">
              <NavLink
                to="/qr-analyzer"
                className={({ isActive }) => `shield-subtab ${isActive ? 'active' : ''}`}
              >
                2. QR &amp; UPI Inspector
              </NavLink>
              <NavLink
                to="/scam-detector"
                className={({ isActive }) => `shield-subtab ${isActive ? 'active' : ''}`}
              >
                3. Scam SMS &amp; URL
              </NavLink>
            </div>
          )}
          <Outlet />
        </main>

        {/* Mobile App Bottom Tab Navigation */}
        <nav className="mobile-bottom-nav" aria-label="Mobile navigation">
          <NavLink to="/" end className={({ isActive }) => `bottom-nav-item ${isActive ? 'active' : ''}`}>
            <LayoutDashboard size={19} />
            <span>Home</span>
          </NavLink>
          <NavLink to="/merchant-qr" className={({ isActive }) => `bottom-nav-item ${isActive ? 'active' : ''}`}>
            <Store size={19} />
            <span>Shop QR</span>
          </NavLink>
          <NavLink to="/transactions" className={({ isActive }) => `bottom-nav-item ${isActive ? 'active' : ''}`}>
            <Activity size={19} />
            <span>Pay ML</span>
          </NavLink>
          <NavLink
            to="/qr-analyzer"
            className={`bottom-nav-item ${isShieldRoute ? 'active' : ''}`}
          >
            <QrCode size={19} />
            <span>Shield</span>
          </NavLink>
          <NavLink to="/alerts-history" className={({ isActive }) => `bottom-nav-item ${isActive ? 'active' : ''}`}>
            <BellRing size={19} />
            <span>Alerts</span>
            {activeAlertsCount > 0 && <span className="bottom-nav-dot" />}
          </NavLink>
        </nav>
      </div>

      <ApiSettingsModal
        open={apiModalOpen}
        onClose={() => setApiModalOpen(false)}
        onSaved={refreshHealth}
      />

      <MobileAccessModal
        open={mobileModalOpen}
        onClose={() => setMobileModalOpen(false)}
      />
    </div>
  );
}
