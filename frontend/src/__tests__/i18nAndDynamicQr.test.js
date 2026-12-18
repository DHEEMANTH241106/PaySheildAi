import { beforeEach, describe, expect, it } from 'vitest';
import { TRANSLATIONS, translate } from '../i18n/translations';
import { confirmDynamicMerchantQr, createDynamicMerchantQr } from '../services/api';

describe('i18n Telugu & Hindi coverage + Dynamic Single-Use Merchant QR', () => {
  beforeEach(() => {
    localStorage.clear();
    localStorage.setItem('payshield_api_mode', 'demo');
  });

  it('provides full translation keys across English, Telugu, and Hindi', () => {
    const enKeys = Object.keys(TRANSLATIONS.en);
    for (const lang of ['te', 'hi']) {
      for (const key of enKeys) {
        expect(TRANSLATIONS[lang][key], `Missing ${lang}.${key}`).toBeTruthy();
      }
    }
    expect(translate('te', 'generateSingleUseBtn', { amount: 50 })).toContain('₹50');
    expect(translate('hi', 'generateSingleUseBtn', { amount: 50 })).toContain('₹50');
  });

  it('creates a 1-minute (60s) exact-amount ₹50 QR, rejects tampering, dismisses on exact pay, and blocks replay', async () => {
    const qr = await createDynamicMerchantQr({
      merchantName: 'Karthik Store',
      merchantUpi: 'karthik.r@ybl',
      amount: 50,
      note: 'Shop Counter Bill',
    });

    expect(qr.ttlSeconds).toBe(60);
    expect(qr.amount).toBe(50);
    expect(qr.status).toBe('ACTIVE');
    expect(qr.upiUri).toContain('am=50.00');
    expect(qr.upiUri).toContain('mode=02');

    // Underpayment / tampered amount rejected
    const mismatch = await confirmDynamicMerchantQr(qr, 5);
    expect(mismatch.accepted).toBe(false);
    expect(mismatch.amountMismatch).toBe(true);

    // Exact ₹50 payment succeeds and dismisses QR
    const paid = await confirmDynamicMerchantQr(qr, 50);
    expect(paid.accepted).toBe(true);
    expect(paid.status).toBe('PAID_AND_DISMISSED');

    // Replay scan on dismissed QR is blocked
    const dismissedRecord = { ...qr, status: 'PAID_AND_DISMISSED' };
    const replay = await confirmDynamicMerchantQr(dismissedRecord, 50);
    expect(replay.accepted).toBe(false);
  });
});
