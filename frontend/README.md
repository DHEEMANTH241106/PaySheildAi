# HWA-26-PayShield-project-Frontend — PayShield AI (Frontend)

**Role:** 5. Eswar — Frontend & User Experience Developer  
Frontend web application for the **AI-Based UPI and Digital Payment Fraud Detection** platform built with **React + Vite**.

## Features Implemented
- **Multilingual Support (English, తెలుగు Telugu, हिन्दी Hindi)**: Instant language switching (`src/i18n/translations.js`) across navigation, dashboards, fraud verdicts, and Merchant QR flows.
- **Accessible & Elder-Friendly UI**: Dedicated **Elder Mode** (larger `18px` scale, `48px` WCAG touch targets, high-contrast borders, simplified safety guidance), keyboard skip links, `aria-live` announcements, and Web Speech **Listen** voice alerts in `en-IN`, `te-IN`, and `hi-IN`.
- **MC-3 / NFR-5 Performance**: Route-level `React.lazy()` code splitting (`src/App.jsx`) and Vite manual vendor chunking (`react-vendor`, `chart-vendor`, `qr-vendor`, `icons-vendor`) keeping bundles compact for mobile networks.
- **Mobile-First Installable PWA**: Bottom tab navigation on mobile (`Home`, `Shop QR`, `Pay ML`, `Shield`, `Alerts`), PWA manifest + service worker (`public/manifest.webmanifest`, `public/sw.js`), and a desktop **Mobile View** phone-frame preview toggle.
- **Merchant Dynamic Single-Use QR** (`/merchant-qr`): Shopkeepers generate an exact-amount locked QR (e.g. `₹50.00`, `mode=02` with unique `tr` token) with a **1-minute** default auto-dismiss timer. Once exact payment is received, the QR is immediately dismissed and invalidated; tampered amounts and replay scans on dismissed QRs are blocked.
- **Login & Demo Persona Selection** (`/login`): Switch between realistic user behavioral baselines (`Rahul Sharma`, `Ananya Verma`, `Karthik Reddy`) or sign in with a custom UPI VPA.
- **Security Overview Dashboard** (`/`): KPI cards, Chart.js 7-day behavioral spend baseline, module quick launch, and recent risk verdicts.
- **Module 1 — Transaction Fraud Detection** (`/transactions`): Feature simulator (amount, receiver UPI ID, channel, hour, 5-min velocity, failed attempts, new receiver, device change, rapid drain sequence) with Risk Gauge (0–100) and SHAP-style feature attributions.
- **Module 2 — QR Code & UPI ID Risk Analyzer** (`/qr-analyzer`): Paste `upi://pay?...` strings or upload QR PNG/JPG images (decoded in-browser via `jsqr`) to detect pre-filled cash traps, scam handles, and brand spoofing.
- **Module 3 — Phishing SMS, WhatsApp & URL Detector** (`/scam-detector`): Screen suspicious messages for urgency threats, shortened phishing links, remote screen-share traps, and UPI PIN reversal scams.
- **Module 4 — Personalized Alerts & Transaction History** (`/alerts-history`): Interactive alert triage, hourly behavioral curve (Chart.js), filterable transaction ledger, and clickable SHAP feature explanations.
- **FastAPI Connection Manager**: Configurable backend URL (`VITE_API_BASE_URL` or topbar button) with **Auto**, **Live Only**, and **Local Demo** modes. See [`API_CONTRACT.md`](./API_CONTRACT.md) for backend endpoint schemas.

## One-Command Setup & Testing
Windows PowerShell (installs dependencies, runs Vitest automated tests, builds production bundle, and optionally starts dev server):
```powershell
.\setup.ps1 -Start
```
Cross-platform npm one-command setup:
```bash
npm run setup
```
Linux/macOS:
```bash
./setup.sh
```
Run automated tests only:
```bash
npm run test
```

## Quick Start (Manual)
```bash
npm install
npm run dev
```

Build for production:
```bash
npm run build
```

---

## Install as a Mobile or Desktop App (PWA)

Browsers require **`localhost`** or **`HTTPS`** for full PWA installation (service worker + standalone window).

### Option 1: Install on Android or iPhone (via HTTPS Hosting — Recommended)
Deploy this repository to **Vercel** or **Netlify** (SPA routing configs `vercel.json` and `public/_redirects` are included):
1. Import `eswar0533/HWA-26-PayShield-project-Frontend` in Vercel or Netlify.
2. Build settings:
   - **Build command:** `npm run build`
   - **Output directory:** `dist`
3. Open the generated `https://...` URL on your phone:
   - **Android (Chrome):** Tap **Install App** in the PayShield AI top bar, or Chrome **⋮ → Install app / Add to Home screen**.
   - **iPhone / iPad (Safari):** Tap the **Share (`↑`)** button → **Add to Home Screen** → **Add**.

### Option 2: Install Locally on Desktop (`localhost`)
```bash
npm run build
npm run preview
```
Open the `http://localhost:...` URL in **Chrome** or **Edge** and click **Install App** in the top bar (or the install icon in the browser's address bar).

### Option 3: Access on Phone Without Same Wi-Fi (Public HTTPS Tunnel)
`vite.config.js` is pre-configured with `host: true` and `allowedHosts: true`, and `src/services/api.js` automatically skips `localhost:8000` when accessed from a public URL so mobile actions respond instantly:
```bash
# Terminal 1
npm run dev

# Terminal 2 (creates a public https://... URL reachable from mobile 4G/5G)
ssh -R 80:localhost:5173 nokey@localhost.run
```
Then open the printed `https://...` link on your phone (or click **Phone QR** in the top bar and scan the QR code).
