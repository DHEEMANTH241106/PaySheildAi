import { useEffect, useMemo, useRef, useState } from 'react';
import * as Clipboard from 'expo-clipboard';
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
  const [validityMinutes, setValidityMinutes] = useState(5);
  const [validitySeconds, setValiditySeconds] = useState<number | null>(null);
  const [session, setSession] = useState<QrPaymentSession | null>(null);
  const [remainingSeconds, setRemainingSeconds] = useState(0);
  const [polled, setPolled] = useState(false);
  const [confirmingReceipt, setConfirmingReceipt] = useState(false);
  const [confirmBusy, setConfirmBusy] = useState(false);
  const [notificationMonitoring, setNotificationMonitoring] = useState(false);
  const [notificationText, setNotificationText] = useState('');
  const [verifyingNotification, setVerifyingNotification] = useState(false);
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
  const totalSessionSeconds = session
    ? Math.max(1, Math.round((new Date(session.expires_at).getTime() - new Date(session.created_at).getTime()) / 1000))
    : (validitySeconds ?? validityMinutes * 60);
  const progressRatio = session?.payment_status === 'PENDING'
    ? Math.max(0, Math.min(1, remainingSeconds / totalSessionSeconds))
    : 0;
  const qrLifecycleLabel = session?.payment_status === 'SUCCESS'
    ? 'PAYMENT RECEIVED'
    : session?.payment_status === 'EXPIRED'
      ? 'EXPIRED'
      : remainingSeconds > 0 && remainingSeconds < 60
        ? 'EXPIRING SOON'
        : 'ACTIVE';
  const qrLifecycleTone = qrLifecycleLabel === 'PAYMENT RECEIVED'
    ? 'safe'
    : qrLifecycleLabel === 'EXPIRING SOON'
      ? 'warning'
      : qrLifecycleLabel === 'EXPIRED'
        ? 'danger'
        : 'primary';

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
    if (
      session.payment_status === 'SUCCESS' ||
      session.payment_status === 'EXPIRED' ||
      session.payment_status === 'FAILED'
    ) {
      setRemainingSeconds(0);
      return;
    }
    const parseBackendUtc = (value: string) => {
      const normalized = /(?:Z|[+-]\d{2}:?\d{2})$/.test(value) ? value : `${value}Z`;
      return new Date(normalized).getTime();
    };
    const update = () => {
      const remaining = Math.max(0, Math.ceil((parseBackendUtc(session.expires_at) - Date.now()) / 1000));
      setRemainingSeconds(remaining);
      if (remaining === 0) setSession((current) => current ? { ...current, payment_status: 'EXPIRED' } : current);
    };
    update();
    const timer = setInterval(update, 1000);
    return () => clearInterval(timer);
  }, [session?.session_id, session?.expires_at, session?.payment_status]);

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
    let builtLocalUri = false;
    try {
      const localUri = buildUpiPaymentUri({ upiId, merchantName, amount, orderId, transactionReference, description, currency });
      builtLocalUri = true;
      setError(null);
      setSession(null);
      setNotificationText('');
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
          validity_minutes: validitySeconds ? 1 : validityMinutes,
          validity_seconds: validitySeconds ?? undefined,
          currency: currency.trim().toUpperCase() || 'INR',
        });
        setSession(created);
        setGenerationVersion((current) => current + 1);
      } else {
        const totalSec = validitySeconds ?? validityMinutes * 60;
        const nowIso = new Date().toISOString();
        const expiresIso = new Date(Date.now() + totalSec * 1000).toISOString();
        setSession({
          session_id: `LOCAL-${Date.now()}`,
          merchant_upi_id: upiId.trim().toLowerCase(),
          merchant_name: merchantName.trim() || null,
          amount_paise: amount.trim() ? Math.round(Number(amount) * 100) : null,
          currency: currency.trim().toUpperCase() || 'INR',
          order_id: orderId.trim() || null,
          order_reference: orderId.trim() || null,
          transaction_reference: transactionReference.trim() || null,
          upi_uri: localUri,
          payment_status: 'PENDING',
          transaction_id: null,
          received_amount_paise: null,
          payment_timestamp: null,
          verification_status: null,
          created_at: nowIso,
          expires_at: expiresIso,
        });
      }
    } catch (cause) {
      if (!builtLocalUri) {
        setGenerated(false);
      } else {
        const fallbackUri = buildUpiPaymentUri({ upiId, merchantName, amount, orderId, transactionReference, description, currency });
        const totalSec = validitySeconds ?? validityMinutes * 60;
        const nowIso = new Date().toISOString();
        const expiresIso = new Date(Date.now() + totalSec * 1000).toISOString();
        setSession({
          session_id: `LOCAL-${Date.now()}`,
          merchant_upi_id: upiId.trim().toLowerCase(),
          merchant_name: merchantName.trim() || null,
          amount_paise: amount.trim() ? Math.round(Number(amount) * 100) : null,
          currency: currency.trim().toUpperCase() || 'INR',
          order_id: orderId.trim() || null,
          order_reference: orderId.trim() || null,
          transaction_reference: transactionReference.trim() || null,
          upi_uri: fallbackUri,
          payment_status: 'PENDING',
          transaction_id: null,
          received_amount_paise: null,
          payment_timestamp: null,
          verification_status: null,
          created_at: nowIso,
          expires_at: expiresIso,
        });
      }
      setError(cause instanceof Error ? cause.message : 'Unable to generate a payment QR.');
    }
  }

  function markLocalPaymentReceived(sourceLabel: string, extractedRef?: string | null, extractedAmountPaise?: number | null) {
    const nowIso = new Date().toISOString();
    setSession((current) => {
      if (!current) return current;
      return {
        ...current,
        payment_status: 'SUCCESS',
        transaction_id: extractedRef || current.transaction_reference || `PROTO-${Date.now()}`,
        received_amount_paise: extractedAmountPaise ?? current.amount_paise ?? null,
        payment_timestamp: nowIso,
        verification_status: sourceLabel,
        expires_at: nowIso,
      };
    });
  }

  async function handlePaymentReceived() {
    setError(null);
    if (!session || session.payment_status !== 'PENDING' || confirmBusy) return;
    setConfirmBusy(true);
    try {
      if (merchantId && !session.session_id.startsWith('LOCAL-')) {
        const updated = await api.demoConfirmQrSession(merchantId, session.session_id, 'SUCCESS');
        setSession(updated);
      } else {
        markLocalPaymentReceived('PROTOTYPE_RECEIVED_BUTTON');
      }
      setConfirmingReceipt(false);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to confirm payment.');
    } finally {
      setConfirmBusy(false);
    }
  }

  async function pasteNotification() {
    setError(null);
    try {
      const clip = await Clipboard.getStringAsync();
      if (!clip) {
        setError('Clipboard is empty.');
        return;
      }
      setNotificationText(clip);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to read clipboard.');
    }
  }

  function fillSampleNotification() {
    const amt = amount.trim() || '100.00';
    const ref = transactionReference.trim() || '435218901234';
    setNotificationText(`Received Rs.${amt} from customer@upi to ${upiId.trim() || 'merchant@upi'}. UPI Ref: ${ref}`);
    setError(null);
  }

  async function verifyNotification() {
    if (!session) return;
    const text = notificationText.trim();
    if (text.length < 5) {
      setError('Paste or enter a payment received notification message first.');
      return;
    }
    setError(null);
    setVerifyingNotification(true);
    try {
      if (merchantId && !session.session_id.startsWith('LOCAL-')) {
        const updated = await api.verifyQrNotification(merchantId, session.session_id, text);
        setSession(updated);
      } else {
        const lower = text.toLowerCase();
        if (/\b(?:failed|declined|cancelled|rejected)\b/.test(lower)) {
          throw new Error('Notification indicates a failed payment, not money received.');
        }
        if (!/\b(?:received|credited|paid you|sent you|deposited)\b/.test(lower)) {
          throw new Error('Could not find a received/credited payment confirmation in the notification.');
        }
        const amtMatch = text.match(/(?:₹|rs\.?|inr)\s*([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)/i);
        if (!amtMatch) {
          throw new Error('Could not extract payment amount from the notification.');
        }
        const extractedPaise = Math.round(Number(amtMatch[1].replace(/,/g, '')) * 100);
        if (session.amount_paise != null && Math.abs(extractedPaise - session.amount_paise) > 1) {
          throw new Error(`Notification amount (₹${(extractedPaise / 100).toFixed(2)}) does not match QR amount (₹${(session.amount_paise / 100).toFixed(2)}).`);
        }
        const refMatch = text.match(/(?:utr|upi\s*ref(?:\.|erence)?\s*(?:no\.?|id)?|ref(?:\.|erence)?\s*(?:no\.?|id)?|txn\s*id)\s*[:\-#]?\s*([A-Za-z0-9]{8,35})/i) || text.match(/\b([0-9]{12})\b/);
        markLocalPaymentReceived('VERIFIED_BY_NOTIFICATION', refMatch?.[1] || null, extractedPaise);
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Notification verification failed.');
    } finally {
      setVerifyingNotification(false);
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
    setSession(null);
    setRemainingSeconds(0);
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
        <Pressable
          key="30sec"
          onPress={() => {
            setValiditySeconds(30);
            setValidityMinutes(1);
          }}
          style={{
            paddingHorizontal: 12,
            paddingVertical: 8,
            borderRadius: 999,
            borderWidth: 1,
            borderColor: validitySeconds === 30 ? colors.primary : colors.border,
            backgroundColor: validitySeconds === 30 ? colors.cyanWash : colors.surface,
          }}
        >
          <Text style={{ color: validitySeconds === 30 ? colors.primary : colors.muted, fontSize: 11, fontWeight: '800' }}>30 sec</Text>
        </Pressable>
        {[1, 5, 10, 15, 30].map((minutes) => (
          <Pressable
            key={minutes}
            onPress={() => {
              setValiditySeconds(null);
              setValidityMinutes(minutes);
            }}
            style={{
              paddingHorizontal: 12,
              paddingVertical: 8,
              borderRadius: 999,
              borderWidth: 1,
              borderColor: validitySeconds === null && validityMinutes === minutes ? colors.primary : colors.border,
              backgroundColor: validitySeconds === null && validityMinutes === minutes ? colors.cyanWash : colors.surface,
            }}
          >
            <Text style={{ color: validitySeconds === null && validityMinutes === minutes ? colors.primary : colors.muted, fontSize: 11, fontWeight: '800' }}>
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
          <Text style={{ color: '#087443', fontSize: 20, fontWeight: '900' }}>PAYMENT SUCCESSFUL</Text>
          <Badge
            label={
              session.confirmation_method === 'NOTIFICATION_MATCH' || session.verification_status === 'VERIFIED_BY_NOTIFICATION'
                ? 'PAYMENT NOTIFICATION MATCHED'
                : 'STATUS: DEMO PAYMENT CONFIRMED'
            }
            tone="safe"
          />
          <Text style={{ color: colors.muted, fontSize: 11, fontWeight: '700' }}>
            QR STATUS: EXPIRED · REASON: PAYMENT RECEIVED
          </Text>
          <Text style={{ color: colors.muted, fontSize: 11, textAlign: 'center' }}>
            Manual demo / notification confirmation – not verified bank settlement.
          </Text>
          {session.received_amount_paise != null ? <Text style={{ color: colors.text, fontSize: 15, fontWeight: '800' }}>Amount: ₹{(session.received_amount_paise / 100).toFixed(2)}</Text> : null}
          {session.transaction_id ? <Text selectable style={{ color: colors.muted, fontSize: 12 }}>Reference: {session.transaction_id}</Text> : null}
          {session.payment_timestamp ? <Text style={{ color: colors.muted, fontSize: 12 }}>Confirmed at: {new Date(session.payment_timestamp).toLocaleString()}</Text> : null}
          <PrimaryButton title="Generate New QR" onPress={() => void generate()} />
        </View>
      ) : session?.payment_status === 'EXPIRED' ? (
        <View style={{ alignItems: 'center', gap: 10, paddingVertical: 12 }}>
          <Badge label="QR CODE EXPIRED" tone="danger" />
          <Text style={{ color: colors.muted, fontSize: 12, textAlign: 'center' }}>
            This payment request is no longer active.
          </Text>
          <PrimaryButton title="GENERATE NEW QR" onPress={() => void generate()} />
        </View>
      ) : session?.payment_status === 'FAILED' ? (
        <View style={{ alignItems: 'center', gap: 10, paddingVertical: 12 }}>
          <Badge label="Payment Failed (Demo)" tone="danger" />
          <PrimaryButton title="GENERATE NEW QR" onPress={() => void generate()} />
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
              <View style={{ width: '100%', alignItems: 'center', gap: 6, padding: 12, borderRadius: 12, backgroundColor: colors.background, borderWidth: 1, borderColor: colors.border }}>
                <Text style={{ color: colors.muted, fontSize: 10, fontWeight: '800', letterSpacing: 1.4 }}>QR VALIDITY</Text>
                <Text style={{ color: qrLifecycleLabel === 'EXPIRING SOON' ? colors.warning : colors.primary, fontSize: 28, fontWeight: '900', fontVariant: ['tabular-nums'] }}>
                  {countdownText}
                </Text>
                <View style={{ width: '100%', height: 6, borderRadius: 3, backgroundColor: colors.surface, overflow: 'hidden' }}>
                  <View style={{ width: `${Math.round(progressRatio * 100)}%`, height: 6, backgroundColor: qrLifecycleLabel === 'EXPIRING SOON' ? colors.warning : colors.primary }} />
                </View>
                <Badge label={qrLifecycleLabel} tone={qrLifecycleTone} />
                <Text style={{ color: colors.muted, fontSize: 10 }}>
                  Expires at: {new Date(session.expires_at).toLocaleTimeString()}
                </Text>
              </View>

              {!confirmingReceipt ? (
                <View style={{ width: '100%', gap: 6 }}>
                  <PrimaryButton title="PAYMENT RECEIVED" onPress={() => setConfirmingReceipt(true)} />
                  <Text style={{ color: colors.muted, fontSize: 10, textAlign: 'center' }}>
                    Manual demo confirmation – not verified bank settlement.
                  </Text>
                </View>
              ) : (
                <View style={{ width: '100%', gap: 8, padding: 10, borderRadius: 10, backgroundColor: colors.background, borderWidth: 1, borderColor: colors.warning }}>
                  <Text style={{ color: colors.text, fontSize: 12, fontWeight: '700', textAlign: 'center' }}>
                    Confirm manual demo payment? This is not verified by a bank.
                  </Text>
                  <View style={{ flexDirection: 'row', gap: 8 }}>
                    <View style={{ flex: 1 }}>
                      <PrimaryButton title="Confirm Received" busy={confirmBusy} onPress={() => void handlePaymentReceived()} />
                    </View>
                    <View style={{ flex: 1 }}>
                      <PrimaryButton title="Cancel" variant="secondary" onPress={() => setConfirmingReceipt(false)} />
                    </View>
                  </View>
                </View>
              )}

              <View style={{ width: '100%', gap: 8, paddingTop: 8, borderTopWidth: 1, borderTopColor: colors.border }}>
                <Pressable
                  onPress={() => setNotificationMonitoring((v) => !v)}
                  style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 4 }}
                >
                  <Text style={{ color: colors.text, fontSize: 12, fontWeight: '800' }}>
                    Notification monitoring (opt-in prototype)
                  </Text>
                  <Badge label={notificationMonitoring ? 'ENABLED' : 'DISABLED'} tone={notificationMonitoring ? 'safe' : 'neutral'} />
                </Pressable>
                <Text style={{ color: colors.muted, fontSize: 11, lineHeight: 16 }}>
                  Optional: Only payment-related notifications pasted here are checked. Expo Go cannot read Android OS notifications automatically without a native NotificationListenerService dev build.
                </Text>
                {notificationMonitoring ? (
                  <>
                    <Field
                      label="Payment received notification"
                      value={notificationText}
                      onChangeText={setNotificationText}
                      multiline
                      placeholder="Received Rs.250.00 from customer@upi. UPI Ref: 435218901234"
                    />
                    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 7 }}>
                      <PrimaryButton title="Paste" variant="secondary" onPress={() => void pasteNotification()} />
                      <PrimaryButton title="Sample notification" variant="secondary" onPress={fillSampleNotification} />
                    </View>
                    <PrimaryButton
                      title="Extract & Verify Notification"
                      variant="secondary"
                      busy={verifyingNotification}
                      onPress={() => void verifyNotification()}
                    />
                  </>
                ) : null}
              </View>
              {merchantId && !session.session_id.startsWith('LOCAL-') ? (
                <View style={{ flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'center', gap: 7 }}>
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
