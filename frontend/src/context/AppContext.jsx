import React, { createContext, useContext, useEffect, useState } from 'react';
import { DEMO_USERS, INITIAL_ALERTS, INITIAL_TRANSACTIONS } from '../data/mockProfiles';
import { checkBackendHealth, fetchDemoUsers, fetchUserAlerts, fetchUserTransactions } from '../services/api';

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [users, setUsers] = useState(DEMO_USERS);
  const [currentUser, setCurrentUser] = useState(() => {
    const savedId = localStorage.getItem('payshield_user_id');
    return DEMO_USERS.find((u) => u.id === savedId) || null;
  });
  const [transactions, setTransactions] = useState(INITIAL_TRANSACTIONS);
  const [alerts, setAlerts] = useState(INITIAL_ALERTS);
  const [dynamicQrs, setDynamicQrs] = useState([]);
  const [backendStatus, setBackendStatus] = useState({ status: 'checking', message: 'Checking API...' });

  const refreshHealth = async () => {
    const res = await checkBackendHealth();
    setBackendStatus(res);
  };

  useEffect(() => {
    refreshHealth();
    fetchDemoUsers().then(({ users: loaded }) => {
      if (loaded?.length) setUsers(loaded);
    });
  }, []);

  useEffect(() => {
    if (!currentUser) return;
    localStorage.setItem('payshield_user_id', currentUser.id);
    fetchUserTransactions(currentUser.id).then(({ items }) => {
      if (items?.length) {
        setTransactions((prev) => {
          const otherUsers = prev.filter((t) => t.userId !== currentUser.id);
          // preserve newly added simulated transactions in this session if already present
          const existingIds = new Set(items.map((i) => i.id));
          const sessionAdded = prev.filter((t) => t.userId === currentUser.id && !existingIds.has(t.id));
          return [...sessionAdded, ...items, ...otherUsers];
        });
      }
    });
    fetchUserAlerts(currentUser.id).then(({ items }) => {
      if (items?.length) {
        setAlerts((prev) => {
          const otherUsers = prev.filter((a) => a.userId !== currentUser.id);
          const existingIds = new Set(items.map((i) => i.id));
          const sessionAdded = prev.filter((a) => a.userId === currentUser.id && !existingIds.has(a.id));
          return [...sessionAdded, ...items, ...otherUsers];
        });
      }
    });
  }, [currentUser?.id]);

  const loginUser = (user) => {
    setCurrentUser(user);
    localStorage.setItem('payshield_user_id', user.id);
  };

  const logoutUser = () => {
    setCurrentUser(null);
    localStorage.removeItem('payshield_user_id');
  };

  const addAnalyzedTransaction = (txn, result) => {
    if (!currentUser) return;
    const newTx = {
      id: result.transactionId || `TXN-${Math.floor(10000 + Math.random() * 89999)}`,
      userId: currentUser.id,
      timestamp: new Date().toISOString().replace('T', ' ').slice(0, 19),
      receiverUpi: txn.receiverUpi,
      receiverName: txn.receiverName || txn.receiverUpi.split('@')[0],
      amount: Number(txn.amount),
      channel: txn.channel || 'P2P Transfer',
      isNewReceiver: Boolean(result.featuresEvaluated?.isNewReceiver ?? txn.isNewReceiver),
      txLast5Min: Number(txn.txLast5Min || 1),
      unusualHour: Boolean(result.featuresEvaluated?.isUnusualHour),
      deviceChanged: Boolean(txn.deviceChanged),
      failedAttempts: Number(txn.failedAttempts || 0),
      riskScore: result.riskScore,
      riskLevel: result.riskLevel,
      status: result.riskScore >= 80 ? 'Blocked' : result.riskScore >= 60 ? 'Warned' : 'Approved',
      mlModel: result.modelUsed || 'XGBoost + Rule Engine',
      shapFeatures: result.shapFeatures || [],
    };
    setTransactions((prev) => [newTx, ...prev]);

    if (result.riskScore >= 60) {
      const newAlert = {
        id: `ALT-${Math.floor(500 + Math.random() * 499)}`,
        userId: currentUser.id,
        severity: result.riskLevel,
        score: result.riskScore,
        module: 'Transaction Fraud ML',
        title: `${result.riskScore >= 80 ? 'Blocked' : 'Flagged'} ₹${Number(txn.amount).toLocaleString('en-IN')} transfer to ${txn.receiverUpi}`,
        timestamp: 'Just now',
        status: 'Active',
        summary: result.recommendation,
        factors: (result.shapFeatures || [])
          .filter((f) => f.impact > 0)
          .slice(0, 4)
          .map((f) => ({ name: f.feature, weight: f.impact })),
      };
      setAlerts((prev) => [newAlert, ...prev]);
    }
  };

  const updateAlertStatus = (alertId, nextStatus) => {
    setAlerts((prev) => prev.map((a) => (a.id === alertId ? { ...a, status: nextStatus } : a)));
  };

  const registerDynamicQr = (qrRecord) => {
    setDynamicQrs((prev) => [qrRecord, ...prev]);
  };

  const updateDynamicQr = (qrId, patch) => {
    setDynamicQrs((prev) => prev.map((q) => (q.id === qrId ? { ...q, ...patch } : q)));
  };

  const recordMerchantReceipt = (qrRecord, confirmation) => {
    if (!currentUser) return;
    const tx = {
      id: confirmation.paymentRef || `TXN-${Math.floor(10000 + Math.random() * 89999)}`,
      userId: currentUser.id,
      timestamp: new Date().toISOString().replace('T', ' ').slice(0, 19),
      receiverUpi: qrRecord.merchantUpi,
      receiverName: `${qrRecord.merchantName} (Dynamic QR)`,
      amount: qrRecord.amount,
      channel: 'Single-Use Dynamic QR',
      isNewReceiver: false,
      txLast5Min: 1,
      unusualHour: false,
      deviceChanged: false,
      failedAttempts: 0,
      riskScore: 4,
      riskLevel: 'Low',
      status: 'Settled (QR Dismissed)',
      mlModel: 'Dynamic Exact-Amount Lock',
      shapFeatures: [
        { feature: 'Exact Amount Verified', impact: -24, value: `₹${qrRecord.amount.toFixed(2)} matched` },
        { feature: 'Single-Use Token Consumed', impact: -18, value: `${qrRecord.id} dismissed` },
      ],
    };
    setTransactions((prev) => [tx, ...prev]);
  };

  const userTransactions = currentUser
    ? transactions.filter((t) => t.userId === currentUser.id)
    : [];
  const userAlerts = currentUser ? alerts.filter((a) => a.userId === currentUser.id) : [];

  return (
    <AppContext.Provider
      value={{
        users,
        currentUser,
        loginUser,
        logoutUser,
        transactions: userTransactions,
        alerts: userAlerts,
        addAnalyzedTransaction,
        updateAlertStatus,
        dynamicQrs,
        registerDynamicQr,
        updateDynamicQr,
        recordMerchantReceipt,
        backendStatus,
        refreshHealth,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used inside AppProvider');
  return ctx;
}
