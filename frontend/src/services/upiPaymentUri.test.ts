import { describe, expect, it } from 'vitest';
import { buildUpiPaymentUri } from './upiPaymentUri';

describe('buildUpiPaymentUri', () => {
  it('builds a valid URI with only the required UPI ID', () => {
    const uri = buildUpiPaymentUri({ upiId: 'merchant@upi' });
    const parsed = new URL(uri);

    expect(parsed.protocol).toBe('upi:');
    expect(parsed.hostname).toBe('pay');
    expect(parsed.searchParams.get('pa')).toBe('merchant@upi');
    expect(parsed.searchParams.get('cu')).toBe('INR');
    expect([...parsed.searchParams.keys()]).toEqual(['pa', 'cu']);
  });

  it('encodes optional details and maps both order and transaction references', () => {
    const uri = buildUpiPaymentUri({
      upiId: 'merchant@upi',
      merchantName: 'Demo Merchant & Cafe',
      amount: '500.50',
      orderId: 'ORDER 123',
      transactionReference: 'REF/456',
      description: 'Payment for Order #123',
    });
    const parsed = new URL(uri);

    expect(parsed.searchParams.get('pn')).toBe('Demo Merchant & Cafe');
    expect(parsed.searchParams.get('am')).toBe('500.50');
    expect(parsed.searchParams.get('tid')).toBe('ORDER 123');
    expect(parsed.searchParams.get('tr')).toBe('REF/456');
    expect(parsed.searchParams.get('tn')).toBe('Payment for Order #123');
    expect(parsed.searchParams.get('cu')).toBe('INR');
  });

  it('supports merchant-name-only and amount-only QR payloads', () => {
    const nameOnly = new URL(buildUpiPaymentUri({
      upiId: 'merchant@upi',
      merchantName: 'Demo Merchant',
    }));
    expect(nameOnly.searchParams.get('pn')).toBe('Demo Merchant');
    expect(nameOnly.searchParams.has('am')).toBe(false);

    const amountOnly = new URL(buildUpiPaymentUri({
      upiId: 'merchant@upi',
      amount: '45.00',
    }));
    expect(amountOnly.searchParams.get('am')).toBe('45.00');
    expect(amountOnly.searchParams.has('pn')).toBe(false);
  });

  it('omits empty optional parameters and uses an order ID as the reference when alone', () => {
    const parsed = new URL(buildUpiPaymentUri({
      upiId: 'merchant@upi',
      merchantName: ' ',
      amount: '',
      orderId: 'ORDER-123',
      transactionReference: '',
      description: '',
    }));

    expect(parsed.searchParams.get('tr')).toBe('ORDER-123');
    expect(parsed.searchParams.has('pn')).toBe(false);
    expect(parsed.searchParams.has('am')).toBe(false);
    expect(parsed.searchParams.has('tn')).toBe(false);
  });

  it('rejects invalid UPI IDs and amounts', () => {
    expect(() => buildUpiPaymentUri({ upiId: 'not-an-upi-id' })).toThrow(/valid merchant UPI ID/);
    expect(() => buildUpiPaymentUri({ upiId: 'merchant@upi', amount: '0' })).toThrow(/positive amount/);
    expect(() => buildUpiPaymentUri({ upiId: 'merchant@upi', amount: '1.234' })).toThrow(/two decimal places/);
  });
});
