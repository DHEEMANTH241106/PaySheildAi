# PayShield AI Mobile Demo

Expo React Native app for the PayShield AI security demonstration. It does not initiate UPI transfers or process real payments.

## Run

```powershell
cd frontend
npm install
npm start
```

Press `a` in the Expo terminal to launch an Android emulator. For an Android emulator, the default backend address is `http://10.0.2.2:8000`. Expo Go on a physical phone detects the development computer's LAN host; you can override it in Settings or with `EXPO_PUBLIC_API_BASE_URL`.

For Expo Go on a physical phone, start with `npm start` and scan the QR code while the phone and computer are on the same Wi-Fi. The app uses the LAN host from the Expo Go development URL for its backend default; if it cannot detect that host, set the computer's reachable LAN address in Settings.

Onboarding now asks for explicit on-device consent before any analysis or merchant API request is sent (the health check is exempt). Consent is a local demo gate only; the backend does not authenticate, store, or enforce it. Withdrawing consent clears local history, chat, and demo merchant details, but cannot delete data already sent to the backend.

Language selection and the accessible-controls setting are available during onboarding and in Settings. This release translates onboarding text, navigation labels, and common risk/evidence badges into English, Telugu, and Hindi; the remaining module content is still English. Accessibility mode enlarges shared controls; device text scaling and screen readers remain available.

Start the backend separately from `backend`:

```powershell
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

The app also supports a configurable API base URL on the Settings screen. Use HTTPS outside local development.

Android builds allow local HTTP for the development API. Production builds must set `APP_ENV=production` (or use the EAS `production` build profile) so cleartext traffic is disabled.

## Backend-dependent limitations

- The backend has no global fraud-indicator listing endpoint, so Shared Intelligence shows only information returned with saved analyses and identifies missing feeds.
- Transaction responses do not include individual intelligence signals or location metadata.
- Screenshot verification requires a demo merchant, order ID and a server-side trusted demo record. The API does not return all extracted OCR fields or a unified recommendation.
- The backend has no AI-agent API. The assistant screen explicitly identifies itself as a deterministic, result-grounded demo explanation, not a connected AI model.
- Analysis history and the demo merchant ID are stored on this device.
- Tesseract OCR must be installed on the backend host for meaningful screenshot text extraction.
- The backend currently has no user authentication, role management, MFA, account recovery, consent records/deletion endpoint, global security audit API, or notification registration API. The mobile app does not simulate these security controls.
- The current transaction API only returns `PROCEED`, `WARN_AND_VERIFY`, or `WARN_AND_REVIEW`; it does not implement a production payment authorization policy or return `ALLOW`, `BLOCK`, or step-up authentication decisions.
- No benchmark dataset or evaluation API is present for comparing the ten requested ML algorithms. The current mobile app does not show fabricated model metrics or change the production risk engine.
- The demo uses local AsyncStorage for its consent flag, settings, and analysis history; this is not encrypted secure storage or a production account/session system. Configure HTTPS for non-local backend deployments.
