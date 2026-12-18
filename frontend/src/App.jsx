import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AppProvider, useApp } from './context/AppContext';
import { AppLayout } from './components/AppLayout';
import { LoginPage } from './pages/LoginPage';
import { DashboardOverview } from './pages/DashboardOverview';
import { TransactionFraudPage } from './pages/TransactionFraudPage';
import { QrAnalyzerPage } from './pages/QrAnalyzerPage';
import { ScamDetectorPage } from './pages/ScamDetectorPage';
import { AlertsHistoryPage } from './pages/AlertsHistoryPage';
import { MerchantDynamicQrPage } from './pages/MerchantDynamicQrPage';

function ProtectedRoutes() {
  const { currentUser } = useApp();
  if (!currentUser) {
    return <Navigate to="/login" replace />;
  }
  return <AppLayout />;
}

export default function App() {
  return (
    <AppProvider>
      <BrowserRouter>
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
      </BrowserRouter>
    </AppProvider>
  );
}
