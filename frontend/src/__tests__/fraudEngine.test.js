import { describe, expect, it } from 'vitest';
import { DEMO_USERS } from '../data/mockProfiles';
import {
  analyzeMessageFallback,
  analyzeQrFallback,
  evaluateTransactionFallback,
  getRiskTier,
} from '../services/fraudEngine';

describe('fraudEngine ML & risk evaluation', () => {
  const rahul = DEMO_USERS[0];

  it('maps risk tiers accurately across thresholds', () => {
    expect(getRiskTier(10).level).toBe('Low');
    expect(getRiskTier(45).level).toBe('Medium');
    expect(getRiskTier(65).level).toBe('High');
    expect(getRiskTier(90).level).toBe('Very High');
  });

  it('flags Rahul ₹25,000 @ 2:30 AM transfer as Very High risk with SHAP reasons', () => {
    const res = evaluateTransactionFallback(
      {
        amount: 25000,
        receiverUpi: 'claim.prize992@ybl',
        channel: 'Collect Request',
        hour: 2,
        txLast5Min: 4,
        failedAttempts: 2,
        isNewReceiver: true,
        deviceChanged: true,
      },
      rahul
    );
    expect(res.riskScore).toBeGreaterThanOrEqual(80);
    expect(res.riskLevel).toBe('Very High');
    expect(res.shapFeatures.length).toBeGreaterThan(2);
  });

  it('approves Rahul normal ₹450 trusted merchant QR payment as Low risk', () => {
    const res = evaluateTransactionFallback(
      {
        amount: 450,
        receiverUpi: 'freshmart.blr@ybl',
        channel: 'QR Scan',
        hour: 18,
        txLast5Min: 1,
        failedAttempts: 0,
        isNewReceiver: false,
        deviceChanged: false,
      },
      rahul
    );
    expect(res.riskScore).toBeLessThan(30);
    expect(res.riskLevel).toBe('Low');
  });

  it('detects scam QR spoofing and blocks replay of dismissed dynamic QRs', () => {
    const spoofed = analyzeQrFallback(
      'upi://pay?pa=kyc.update.hdfc@ibl&pn=HDFC%20Bank%20KYC&am=9999&tn=Verify%20KYC'
    );
    expect(spoofed.riskScore).toBeGreaterThanOrEqual(80);
    expect(spoofed.flags.length).toBeGreaterThan(0);

    const dismissedQr = { id: 'PSQR-505050', amount: 50, status: 'PAID_AND_DISMISSED' };
    const replay = analyzeQrFallback(
      'upi://pay?pa=karthik.r@ybl&pn=Store&am=50.00&cu=INR&tr=PSQR-505050&mode=02',
      [dismissedQr]
    );
    expect(replay.mode).toBe('Single-Use Dynamic QR');
    expect(replay.riskScore).toBeGreaterThanOrEqual(80);
  });

  it('classifies phishing electricity-cut SMS vs legitimate bank debit alert', () => {
    const scam = analyzeMessageFallback(
      'URGENT: Electricity will be disconnected tonight 9:30 PM. Pay via bit.ly/bescom-pay9'
    );
    expect(scam.riskScore).toBeGreaterThanOrEqual(60);
    expect(scam.extractedUrls).toContain('bit.ly/bescom-pay9');

    const safe = analyzeMessageFallback(
      'Dear Customer, Rs.349.00 is debited from A/c **4821 to Swiggy (UPI Ref 63481920411). Available balance: Rs.18,420.50.'
    );
    expect(safe.riskScore).toBeLessThan(30);
  });
});
