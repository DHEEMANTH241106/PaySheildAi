import React, { useState } from 'react';
import { Server, X } from 'lucide-react';
import { getApiConfig, saveApiConfig } from '../services/api';

export function ApiSettingsModal({ open, onClose, onSaved }) {
  const initial = getApiConfig();
  const [baseUrl, setBaseUrl] = useState(initial.baseUrl);
  const [mode, setMode] = useState(initial.mode);

  if (!open) return null;

  const handleSave = (e) => {
    e.preventDefault();
    saveApiConfig({ baseUrl, mode });
    onSaved?.();
    onClose();
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="api-modal-title">
      <div className="modal-card">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 14 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <Server size={20} color="#2563eb" />
            <h3 id="api-modal-title" style={{ margin: 0, fontSize: '1.05rem' }}>
              FastAPI Backend Connection
            </h3>
          </div>
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClose} aria-label="Close">
            <X size={18} />
          </button>
        </div>

        <p style={{ margin: '0 0 16px', fontSize: '0.86rem', color: 'var(--text-secondary)' }}>
          Configure how the React frontend connects to your Python FastAPI ML backend. In <strong>Auto</strong> mode,
          requests target FastAPI first and automatically fall back to the local demo engine if the server is offline.
        </p>

        <form onSubmit={handleSave} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div className="form-group">
            <label className="form-label" htmlFor="api-base-url">
              Backend Base URL
            </label>
            <input
              id="api-base-url"
              className="input mono"
              value={baseUrl}
              onChange={(e) => setBaseUrl(e.target.value)}
              placeholder="http://localhost:8000"
              required
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="api-mode-select">
              Execution Mode
            </label>
            <select
              id="api-mode-select"
              className="select"
              value={mode}
              onChange={(e) => setMode(e.target.value)}
            >
              <option value="auto">Auto (FastAPI Live + Local Fallback)</option>
              <option value="live">Live Only (Require FastAPI Backend)</option>
              <option value="demo">Local Demo Engine Only</option>
            </select>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 8 }}>
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary">
              Save & Reconnect
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
