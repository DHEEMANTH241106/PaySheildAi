import { useEffect, useMemo, useRef, useState } from 'react';
import { File, Paths } from 'expo-file-system';
import * as Sharing from 'expo-sharing';
import QRCode from 'react-native-qrcode-svg';
import { Animated, Pressable, Text, View } from 'react-native';
import { Badge, Field, Notice, Panel, PrimaryButton, SectionTitle } from './UI';
import { colors } from '../theme';
import { buildUpiPaymentUri } from '../services/upiPaymentUri';
import { api } from '../services/api';
import type { QrPaymentSession } from '../types/api';

interface QrSvgHandle {
  toDataURL: (callback: (data: string) => void) => void;
}

interface UpiQrGeneratorProps {
  initialUpiId?: string;
  initialMerchantName?: string;
  suggestedAmount?: string;
  suggestedOrderId?: string;
  suggestedTransactionReference?: string;
  merchantId?: string;
}

export function UpiQrGenerator({
  initialUpiId = '',
  initialMerchantName = '',
  suggestedAmount = '',
  suggestedOrderId = '',
  suggestedTransactionReference = '',
  merchantId,
}: UpiQrGeneratorProps) {
  const [upiId, setUpiId] = useState(initialUpiId);
  const [merchantName, setMerchantName] = useState(initialMerchantName);
  const [amount, setAmount] = useState(suggestedAmount);
  const [orderId, setOrderId] = useState(suggestedOrderId);
  const [transactionReference, setTransactionReference] = useState(suggestedTransactionReference);
  const [description, setDescription] = useState('');
  const [currency, setCurrency] = useState('INR');
  const [generated, setGenerated] = useState(false);
  const [generationVersion, setGenerationVersion] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [sharing, setSharing] = useState(false);
  const [validityMinutes, setValidityMinutes] = useState(10);
  const [session, setSession] = useState<QrPaymentSession | null>(null);
  const [remainingSeconds, setRemainingSeconds] = useState(0);
  const [polled, setPolled] = useState(false);
  const tickScale = useRef(new Animated.Value(0)).current;
  const qrRef = useRef<QrSvgHandle | null>(null);

  useEffect(() => {
    setUpiId(initialUpiId);
    setMerchantName(initialMerchantName);
    setAmount(suggestedAmount);
    setOrderId(suggestedOrderId);
    setTransactionReference(suggestedTransactionReference);
  }, [
    initialUpiId,
    initialMerchantName,
    suggestedAmount,
    suggestedOrderId,
    suggestedTransactionReference,
  ]);

  const qrValue = useMemo(() => {
    if (!generated) return null;
    try {
      return buildUpiPaymentUri({
        upiId,
        merchantName,
        amount,
        orderId,
        transactionReference,
        description,
        currency,
      });
    } catch (cause) {
      return cause instanceof Error ? cause.message : 'Unable to build a payment URI.';
    }
  }, [amount, currency, description, generated, merchantName, orderId, transactionReference, upiId]);
  const qrError = generated && qrValue && !qrValue.startsWith('upi://pay?') ? qrValue : null;
  const validQrValue = qrValue && !qrError ? qrValue : null;
  const displayQrValue = session?.upi_uri || validQrValue;
  const countdownText = `${String(Math.floor(remainingSeconds / 60)).padStart(2, '0')}:${String(remainingSeconds % 60).padStart(2, '0')}`;

  useEffect(() => {
    if (session?.payment_status !== 'SUCCESS') return;
    Animated.sequence([
      Animated.timing(tickScale, { toValue: 1.12, duration: 220, useNativeDriver: true }),
      Animated.spring(tickScale, { toValue: 1, useNativeDriver: true }),
    ]).start();
  }, [session?.payment_status, tickScale]);

  useEffect(() => {
    if (!session) {
      setRemainingSeconds(0);
      return;
    }
    if (session.payment_status === 'SUCCESS' || session.payment_status === 'EXPIRED') {
      setRemainingSeconds(0);
      return;
    }
    const update = () => {
      const expiresTime = Date.parse(session.expires_at);
      const remaining = Number.isNaN(expiresTime) ? 0 : Math.max(0, Math.ceil((expiresTime - Date.now()) / 1000));
      setRemainingSeconds(remaining);
      if (remaining === 0) setSession((current) => current ? { ...current, payment_status: 'EXPIRED' } : current);
    };
    update();
    const timer = setInterval(update, 1000);
    return () => clearInterval(timer);
  }, [session]);

  useEffect(() => {
    if (!merchantId || !session || session.payment_status === 'SUCCESS' || session.payment_status === 'EXPIRED' || session.payment_status === 'FAILED') return;
    setPolled(true);
    const poll = setInterval(() => {
      api.getQrSession(merchantId, session.session_id)
        .then(setSession)
        .catch(() => undefined);
    }, 3000);
    return () => clearInterval(poll);
  }, [merchantId, session?.session_id, session?.payment_status]);

  async function generate() {
    try {
      const localUri = buildUpiPaymentUri({ upiId, merchantName, amount, orderId, transactionReference, description, currency });
      setError(null);
      setGenerated(true);
      setGenerationVersion((current) => current + 1);
      if (merchantId) {
        const created = await api.createQrSession(merchantId, {
          merchant_upi_id: upiId.trim(),
          merchant_name: merchantName.trim() || undefined,
          amount_paise: amount.trim() ? Math.round(Number(amount) * 100) : undefined,
          order_id: orderId.trim() || undefined,
          order_reference: orderId.trim() || undefined,
          transaction_reference: transactionReference.trim() || undefined,
          description: description.trim() || undefined,
          validity_minutes: validityMinutes,
          currency: currency.trim().toUpperCase() || 'INR',
        });
        setSession(created);
        setGenerationVersion((current) => current + 1);
      } else {
        setSession(null);
      }
      void localUri;
    } catch (cause) {
      setGenerated(false);
      setError(cause instanceof Error ? cause.message : 'Unable to generate a payment QR.');
    }
  }

  function clearFields() {
    setUpiId('');
    setMerchantName('');
    setAmount('');
    setOrderId('');
    setTransactionReference('');
    setDescription('');
    setCurrency('INR');
    setGenerated(false);
    setError(null);
  }

  async function shareQr() {
    setSharing(true);
    setError(null);
    try {
      if (!validQrValue || !qrRef.current) {
        throw new Error('Generate a valid QR code before sharing it.');
      }
      if (!(await Sharing.isAvailableAsync())) {
        throw new Error('Sharing is not available on this device.');
      }
      const base64 = await new Promise<string>((resolve, reject) => {
        const currentQr = qrRef.current;
        if (!currentQr) {
          reject(new Error('The QR image is not ready yet.'));
          return;
        }
        currentQr.toDataURL(resolve);
      });
      const imageFile = new File(Paths.cache, `payshield-upi-qr-${Date.now()}.png`);
      await imageFile.create({ intermediates: true, overwrite: true });
      await imageFile.write(base64, { encoding: 'base64' });
      await Sharing.shareAsync(imageFile.uri, { mimeType: 'image/png', UTI: 'public.png' });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to share the QR image.');
    } finally {
      setSharing(false);
    }
  }

  return (
    <Panel>
      <SectionTitle title="Dynamic UPI payment QR" />
      <Notice title="QR is not payment confirmation" tone="warning">
        Generating or scanning this QR does not confirm payment. Scanning may open a payment app; only verify payment through a trusted provider.
      </Notice>
      <Field label="Merchant UPI ID (required)" value={upiId} onChangeText={setUpiId} autoCapitalize="none" placeholder="merchant@upi" />
      <Field label="Merchant name (optional)" value={merchantName} onChangeText={setMerchantName} placeholder="Demo Merchant" />
      <Field label="Amount (optional)" value={amount} onChangeText={setAmount} keyboardType="decimal-pad" placeholder="500.00" />
      <Field label="Order ID (optional)" value={orderId} onChangeText={setOrderId} placeholder="ORDER-123" />
      <Field label="Transaction reference (optional)" value={transactionReference} onChangeText={setTransactionReference} placeholder="REF-123" />
      <Field label="Description (optional)" value={description} onChangeText={setDescription} placeholder="Payment for order" />
      <Field label="Currency" value={currency} onChangeText={setCurrency} autoCapitalize="characters" placeholder="INR" />
      <Text style={{ color: colors.text, fontSize: 13, fontWeight: '700' }}>QR validity</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 7 }}>
        {[1, 5, 10, 15, 30].map((minutes) => (
          <Pressable
            key={minutes}
            onPress={() => setValidityMinutes(minutes)}
            style={{
              paddingHorizontal: 12,
              paddingVertical: 8,
              borderRadius: 999,
              borderWidth: 1,
              borderColor: validityMinutes === minutes ? colors.primary : colors.border,
              backgroundColor: validityMinutes === minutes ? colors.cyanWash : colors.surface,
            }}
          >
            <Text style={{ color: validityMinutes === minutes ? colors.primary : colors.muted, fontSize: 11, fontWeight: '800' }}>
              {minutes} min
            </Text>
          </Pressable>
        ))}
      </View>
      <View style={{ gap: 9 }}>
        <PrimaryButton title={session?.payment_status === 'EXPIRED' ? 'Regenerate QR' : 'Generate QR'} onPress={() => void generate()} />
        {generated ? <PrimaryButton title="Regenerate QR" variant="secondary" onPress={() => void generate()} /> : null}
        <PrimaryButton title="Clear fields" variant="secondary" onPress={clearFields} />
      </View>
      {error || qrError ? <Notice title="QR unavailable" tone="danger">{error || qrError}</Notice> : null}
      {session?.payment_status === 'SUCCESS' ? (
        <View style={{ alignItems: 'center', gap: 10, paddingVertical: 12 }}>
          <Animated.View style={{ width: 112, height: 112, borderRadius: 56, backgroundColor: '#D7F8E8', alignItems: 'center', justifyContent: 'center', transform: [{ scale: tickScale }] }}>
            <Text style={{ color: '#087443', fontSize: 64, lineHeight: 70 }}>✓</Text>
          </Animated.View>
          <Text style={{ color: '#087443', fontSize: 20, fontWeight: '900' }}>Payment Successful</Text>
          {session.received_amount_paise != null ? <Text style={{ color: colors.text, fontSize: 14 }}>Received ₹{(session.received_amount_paise / 100).toFixed(2)}</Text> : null}
          {session.transaction_id ? <Text selectable style={{ color: colors.muted, fontSize: 12 }}>Transaction ID: {session.transaction_id}</Text> : null}
          {session.payment_timestamp ? <Text style={{ color: colors.muted, fontSize: 12 }}>Timestamp: {new Date(session.payment_timestamp).toLocaleString()}</Text> : null}
          <Badge label={`DEMO · ${session.verification_status || 'VERIFIED'}`} tone="safe" />
          <PrimaryButton title="Generate a new QR" onPress={() => void generate()} />
        </View>
      ) : session?.payment_status === 'EXPIRED' ? (
        <View style={{ alignItems: 'center', gap: 10, paddingVertical: 12 }}>
          <Badge label="QR Expired" tone="warning" />
          <PrimaryButton title="Regenerate QR" onPress={() => void generate()} />
        </View>
      ) : displayQrValue ? (
        <View style={{ alignItems: 'center', gap: 12, paddingVertical: 8 }}>
          <View style={{ padding: 14, backgroundColor: '#FFFFFF', borderRadius: 12 }}>
            <QRCode
              key={`${displayQrValue}-${generationVersion}`}
              value={displayQrValue}
              size={220}
              color="#000000"
              backgroundColor="#FFFFFF"
              quietZone={12}
              getRef={(ref: QrSvgHandle | null) => { qrRef.current = ref; }}
            />
          </View>
          <Badge label="DEMO UPI QR · NOT A PAYMENT RECORD" tone="warning" />
          <Text selectable style={{ color: colors.text, fontSize: 13, fontWeight: '700' }}>{upiId.trim()}</Text>
          {merchantName.trim() ? <Text style={{ color: colors.muted, fontSize: 12 }}>{merchantName.trim()}</Text> : null}
          {amount.trim() ? <Text style={{ color: colors.muted, fontSize: 12 }}>{currency.trim().toUpperCase()} {amount.trim()}</Text> : null}
          {orderId.trim() ? <Text style={{ color: colors.muted, fontSize: 12 }}>Order: {orderId.trim()}</Text> : null}
          {transactionReference.trim() ? <Text style={{ color: colors.muted, fontSize: 12 }}>Reference: {transactionReference.trim()}</Text> : null}
          {session ? (
            <>
              <Badge label={`QR valid · ${countdownText}`} tone="primary" />
              {merchantId ? (
                <View style={{ flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'center', gap: 7 }}>
                  <PrimaryButton title="Demo successful" variant="secondary" onPress={() => {
                    void api.demoConfirmQrSession(merchantId, session.session_id, 'SUCCESS').then(setSession).catch((cause) => setError(cause instanceof Error ? cause.message : 'Demo confirmation failed.'));
                  }} />
                  <PrimaryButton title="Demo pending" variant="secondary" onPress={() => {
                    void api.demoConfirmQrSession(merchantId, session.session_id, 'PENDING').then(setSession).catch((cause) => setError(cause instanceof Error ? cause.message : 'Demo status update failed.'));
                  }} />
                  <PrimaryButton title="Demo failed" variant="secondary" onPress={() => {
                    void api.demoConfirmQrSession(merchantId, session.session_id, 'FAILED').then(setSession).catch((cause) => setError(cause instanceof Error ? cause.message : 'Demo status update failed.'));
                  }} />
                </View>
              ) : null}
            </>
          ) : null}
          <PrimaryButton title="Share QR image" variant="secondary" onPress={() => void shareQr()} busy={sharing} />
        </View>
      ) : null}
    </Panel>
  );
}
