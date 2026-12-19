export interface UpiPaymentQrInput {
  upiId: string;
  merchantName?: string;
  amount?: string;
  orderId?: string;
  transactionReference?: string;
  description?: string;
  currency?: string;
}

const UPI_ID_PATTERN = /^[A-Za-z0-9._-]{2,100}@[A-Za-z0-9.-]{2,50}$/;

export function buildUpiPaymentUri(input: UpiPaymentQrInput): string {
  const upiId = input.upiId.trim();
  if (!UPI_ID_PATTERN.test(upiId)) {
    throw new Error('Enter a valid merchant UPI ID, such as merchant@upi.');
  }

  const params = [`pa=${encodeURIComponent(upiId)}`];
  const merchantName = input.merchantName?.trim();
  const amount = input.amount?.trim();
  const orderId = input.orderId?.trim();
  const transactionReference = input.transactionReference?.trim();
  const description = input.description?.trim();
  const currency = (input.currency?.trim() || 'INR').toUpperCase();

  if (merchantName) params.push(`pn=${encodeURIComponent(merchantName)}`);
  if (amount) {
    if (!/^\d+(?:\.\d{1,2})?$/.test(amount) || !Number.isFinite(Number(amount)) || Number(amount) <= 0) {
      throw new Error('Enter a positive amount with no more than two decimal places.');
    }
    params.push(`am=${encodeURIComponent(amount)}`);
  }
  if (orderId && transactionReference) {
    params.push(`tid=${encodeURIComponent(orderId)}`);
    params.push(`tr=${encodeURIComponent(transactionReference)}`);
  } else if (orderId || transactionReference) {
    params.push(`tr=${encodeURIComponent(transactionReference || orderId || '')}`);
  }
  if (description) params.push(`tn=${encodeURIComponent(description)}`);
  if (!/^[A-Z]{3}$/.test(currency)) {
    throw new Error('Currency must be a three-letter code, such as INR.');
  }
  params.push(`cu=${encodeURIComponent(currency)}`);

  return `upi://pay?${params.join('&')}`;
}
