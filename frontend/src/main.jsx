import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import './index.css';

const pendingRedirect = sessionStorage.getItem('payshield_redirect');
if (pendingRedirect) {
  sessionStorage.removeItem('payshield_redirect');
  window.history.replaceState(null, '', pendingRedirect);
}

if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').catch(() => {
      // Service worker registration is optional in non-HTTPS/dev contexts
    });
  });
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
