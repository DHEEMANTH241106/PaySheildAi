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
import { useI18n } from '../context/I18nContext';
import { ApiSettingsModal } from './ApiSettingsModal';
import { MobileAccessModal } from './MobileAccessModal';
import { LanguageAndA11yBar } from './LanguageAndA11yBar';

const PAGE_META_KEYS = {
  '/': { titleKey: 'pageHomeTitle', subKey: 'pageHomeSub' },
  '/merchant-qr': { titleKey: 'pageMerchantTitle', subKey: 'pageMerchantSub' },
  '/transactions': { titleKey: 'pageTxTitle', subKey: 'pageTxSub' },
  '/qr-analyzer': { titleKey: 'pageQrTitle', subKey: 'pageQrSub' },
  '/scam-detector': { titleKey: 'pageScamTitle', subKey: 'pageScamSub' },
  '/alerts-history': { titleKey: 'pageAlertsTitle', subKey: 'pageAlertsSub' },
};

export function AppLayout() {
  const { currentUser, logoutUser, alerts, backendStatus, refreshHealth } = useApp();
  const { t } = useI18n();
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
  const metaKeys = PAGE_META_KEYS[location.pathname] || PAGE_META_KEYS['/'];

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
      <a href="#main-content" className="skip-link">
        {t('skipToContent')}
      </a>

      {sidebarOpen && <div className="sidebar-overlay" onClick={() => setSidebarOpen(false)} />}

      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`} aria-label="Sidebar navigation">
        <div className="sidebar-brand">
          <div className="brand-icon">
            <ShieldCheck size={22} aria-hidden="true" />
          </div>
          <div>
            <div className="brand-title">{t('brandName')}</div>
            <div className="brand-sub">{t('brandSub')}</div>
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
            <LayoutDashboard size={18} aria-hidden="true" />
            <span>{t('navHome')}</span>
          </NavLink>
          <NavLink
            to="/merchant-qr"
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <Store size={18} aria-hidden="true" />
            <span>{t('navMerchantQr')}</span>
          </NavLink>
        </nav>

        <div className="nav-section-label" style={{ marginTop: 10 }}>
          AI Modules
        </div>
        <nav className="nav-list">
          <NavLink
            to="/transactions"
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <Activity size={18} aria-hidden="true" />
            <span>{t('navTxMl')}</span>
          </NavLink>
          <NavLink
            to="/qr-analyzer"
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <QrCode size={18} aria-hidden="true" />
            <span>{t('navQrAnalyzer')}</span>
          </NavLink>
          <NavLink
            to="/scam-detector"
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <MessageSquareWarning size={18} aria-hidden="true" />
            <span>{t('navScamSms')}</span>
          </NavLink>
          <NavLink
            to="/alerts-history"
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <BellRing size={18} aria-hidden="true" />
            <span>{t('navAlertsHistory')}</span>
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
            <Users size={15} aria-hidden="true" />
            <span>{t('switchDemoProfile')}</span>
            <LogOut size={14} style={{ marginLeft: 'auto', opacity: 0.7 }} aria-hidden="true" />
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
                title={t('switchDemoProfile')}
                style={{ padding: 4 }}
              >
                <div className="user-avatar" style={{ width: 30, height: 30, fontSize: '0.75rem' }}>
                  {currentUser?.avatar || 'U'}
                </div>
              </button>
            )}
            <div>
              <h1 style={{ margin: 0, fontSize: '1.02rem', fontWeight: 700 }}>{t(metaKeys.titleKey)}</h1>
              <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>{t(metaKeys.subKey)}</div>
            </div>
          </div>

          <div className="topbar-right">
            <LanguageAndA11yBar compact={phonePreview} />

            {installPrompt && (
              <button type="button" className="btn btn-primary btn-sm" onClick={handleInstallPwa}>
                <Download size={14} aria-hidden="true" />
                <span>{t('installApp')}</span>
              </button>
            )}

            <button
              type="button"
              className="btn btn-secondary btn-sm desktop-only-btn"
              onClick={() => setPhonePreview((v) => !v)}
              title={t('mobileView')}
            >
              {phonePreview ? <Monitor size={14} aria-hidden="true" /> : <Smartphone size={14} aria-hidden="true" />}
              <span>{phonePreview ? t('desktopView') : t('mobileView')}</span>
            </button>

            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setMobileModalOpen(true)}
              title={t('phoneQr')}
            >
              <QrCode size={14} aria-hidden="true" />
              {!phonePreview && <span>{t('phoneQr')}</span>}
            </button>

            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setApiModalOpen(true)}
              title="Configure FastAPI backend URL & mode"
            >
              <span
                aria-hidden="true"
                style={{
                  width: 8,
                  height: 8,
                  borderRadius: '50%',
                  background: statusColor,
                }}
              />
              <Server size={14} aria-hidden="true" />
              {!phonePreview && (
                <span style={{ maxWidth: 160, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {backendStatus.status === 'connected' ? t('fastapiConnected') : t('demoEngine')}
                </span>
              )}
            </button>
          </div>
        </header>

        <main id="main-content" className="page-content">
          {isShieldRoute && (
            <div className="shield-subtabs">
              <NavLink
                to="/qr-analyzer"
                className={({ isActive }) => `shield-subtab ${isActive ? 'active' : ''}`}
              >
                {t('navQrAnalyzer')}
              </NavLink>
              <NavLink
                to="/scam-detector"
                className={({ isActive }) => `shield-subtab ${isActive ? 'active' : ''}`}
              >
                {t('navScamSms')}
              </NavLink>
            </div>
          )}
          <Outlet />
        </main>

        {/* Mobile App Bottom Tab Navigation */}
        <nav className="mobile-bottom-nav" aria-label="Mobile navigation">
          <NavLink to="/" end className={({ isActive }) => `bottom-nav-item ${isActive ? 'active' : ''}`}>
            <LayoutDashboard size={19} aria-hidden="true" />
            <span>{t('navBottomHome')}</span>
          </NavLink>
          <NavLink to="/merchant-qr" className={({ isActive }) => `bottom-nav-item ${isActive ? 'active' : ''}`}>
            <Store size={19} aria-hidden="true" />
            <span>{t('navShopQr')}</span>
          </NavLink>
          <NavLink to="/transactions" className={({ isActive }) => `bottom-nav-item ${isActive ? 'active' : ''}`}>
            <Activity size={19} aria-hidden="true" />
            <span>{t('navPayMl')}</span>
          </NavLink>
          <NavLink
            to="/qr-analyzer"
            className={`bottom-nav-item ${isShieldRoute ? 'active' : ''}`}
          >
            <QrCode size={19} aria-hidden="true" />
            <span>{t('navShield')}</span>
          </NavLink>
          <NavLink to="/alerts-history" className={({ isActive }) => `bottom-nav-item ${isActive ? 'active' : ''}`}>
            <BellRing size={19} aria-hidden="true" />
            <span>{t('navAlerts')}</span>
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
