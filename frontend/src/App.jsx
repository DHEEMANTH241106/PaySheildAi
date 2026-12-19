import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AppProvider, useApp } from './context/AppContext';
import { I18nProvider } from './context/I18nContext';
import { ToastProvider } from './context/ToastContext';
import { AppLayout } from './components/AppLayout';

// MC-3 / NFR-5 Performance: route-level lazy loading keeps initial JS small
const LoginPage = lazy(() => import('./pages/LoginPage').then((m) => ({ default: m.LoginPage })));
const DashboardOverview = lazy(() =>
  import('./pages/DashboardOverview').then((m) => ({ default: m.DashboardOverview }))
);
const TransactionFraudPage = lazy(() =>
  import('./pages/TransactionFraudPage').then((m) => ({ default: m.TransactionFraudPage }))
);
const QrAnalyzerPage = lazy(() =>
  import('./pages/QrAnalyzerPage').then((m) => ({ default: m.QrAnalyzerPage }))
);
const ScamDetectorPage = lazy(() =>
  import('./pages/ScamDetectorPage').then((m) => ({ default: m.ScamDetectorPage }))
);
const AlertsHistoryPage = lazy(() =>
  import('./pages/AlertsHistoryPage').then((m) => ({ default: m.AlertsHistoryPage }))
);
const MerchantDynamicQrPage = lazy(() =>
  import('./pages/MerchantDynamicQrPage').then((m) => ({ default: m.MerchantDynamicQrPage }))
);

function PageLoader() {
  return (
    <div className="card" role="status" aria-live="polite" style={{ padding: 28, textAlign: 'center', color: 'var(--text-secondary)' }}>
      Loading PayShield AI...
    </div>
  );
}

function ProtectedRoutes() {
  const { currentUser } = useApp();
  if (!currentUser) {
    return <Navigate to="/login" replace />;
  }
  return <AppLayout />;
}

export default function App() {
  return (
    <I18nProvider>
      <ToastProvider>
        <AppProvider>
          <BrowserRouter>
            <Suspense fallback={<PageLoader />}>
              <Routes>
                <Route path="/login" element={<LoginPage />} />
                <Route element={<ProtectedRoutes />}>
                  <Route path="/" element={<DashboardOverview />} />
                  <Route path="/merchant-qr" element={<MerchantDynamicQrPage />} />
                  <Route path="/transactions" element={<TransactionFraudPage />} />
                  <Route path="/qr-analyzer" element={<QrAnalyzerPage />} />
                  <Route path="/scam-detector" element={<ScamDetectorPage />} />
                  <Route path="/alerts-history" element={<AlertsHistoryPage />} />
                </Route>
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </Suspense>
          </BrowserRouter>
        </AppProvider>
      </ToastProvider>
    </I18nProvider>
  );
}
