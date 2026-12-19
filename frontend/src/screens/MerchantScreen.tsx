import { useEffect, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { AppScreen, Badge, BulletList, Field, Notice, Panel, PrimaryButton, ScreenTitle, SectionTitle, toneForStatus } from '../components/UI';
import { UpiQrGenerator } from '../components/UpiQrGenerator';
import { api } from '../services/api';
import { useAppData } from '../state/AppData';
import { colors, radius } from '../theme';
import type { FraudReportResponse, MerchantAlert, MerchantDashboard, MerchantOrder, PaymentStatus, PaymentVerification, SimulatedPayment } from '../types/api';

type Scenario = 'SUCCESS' | 'PENDING' | 'FAILED' | 'INCORRECT_AMOUNT' | 'INCORRECT_RECEIVER' | 'DUPLICATE' | 'HIGH_RISK' | 'MISSING';

const SCENARIOS: Scenario[] = ['SUCCESS', 'PENDING', 'FAILED', 'INCORRECT_AMOUNT', 'INCORRECT_RECEIVER', 'DUPLICATE', 'HIGH_RISK', 'MISSING'];

export function MerchantScreen() {
  const { merchant, setMerchant } = useAppData();
  const [userId, setUserId] = useState('demo-user-01');
  const [merchantName, setMerchantName] = useState('');
  const [shopName, setShopName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [upi, setUpi] = useState('shop-demo@upi');
  const [productName, setProductName] = useState('');
  const [description, setDescription] = useState('');
  const [orderAmount, setOrderAmount] = useState('');
  const [orders, setOrders] = useState<MerchantOrder[]>([]);
  const [activeOrderId, setActiveOrderId] = useState('');
  const [scenario, setScenario] = useState<Scenario>('SUCCESS');
  const [reference, setReference] = useState('');
  const [verification, setVerification] = useState<PaymentVerification | null>(null);
  const [paymentStatus, setPaymentStatus] = useState<PaymentStatus | null>(null);
  const [simulation, setSimulation] = useState<SimulatedPayment | null>(null);
  const [alerts, setAlerts] = useState<MerchantAlert[]>([]);
  const [dashboard, setDashboard] = useState<MerchantDashboard | null>(null);
  const [reportDescription, setReportDescription] = useState('');
  const [reportUpi, setReportUpi] = useState('');
  const [reportResult, setReportResult] = useState<FraudReportResponse | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function runAction(key: string, operation: () => Promise<void>) {
    setBusy(key);
    setError(null);
    setNotice(null);
    try {
      await operation();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : `${key} failed.`);
    } finally {
      setBusy(null);
    }
  }

  async function refreshMerchantData(merchantId = merchant?.merchant_id) {
    if (!merchantId) return;
    const [profile, orderPage, alertPage, dashboardResult] = await Promise.all([
      api.getMerchantProfile(merchantId),
      api.listOrders(merchantId),
      api.getMerchantAlerts(merchantId),
      api.getMerchantDashboard(merchantId),
    ]);
    await setMerchant(profile);
    setUpi(profile.registered_upi_id);
    setOrders(orderPage.items);
    setAlerts(alertPage.items);
    setDashboard(dashboardResult);
  }

  useEffect(() => {
    if (!merchant) return;
    void refreshMerchantData().catch((cause: unknown) => setError(cause instanceof Error ? cause.message : 'Unable to load merchant data.'));
  }, [merchant?.merchant_id]);

  async function register() {
    await runAction('Registration', async () => {
      const profile = await api.registerMerchant({
        user_id: userId.trim(),
        merchant_name: merchantName.trim(),
        shop_name: shopName.trim(),
        email: email.trim(),
        phone_number: phone.trim(),
        registered_upi_id: upi.trim(),
      });
      await setMerchant(profile);
      setNotice(`Demo profile registered for ${profile.shop_name}.`);
    });
  }

  async function createOrder() {
    if (!merchant) return;
    const amount = Number(orderAmount);
    if (!Number.isFinite(amount) || amount <= 0) {
      setError('Enter an order amount greater than zero.');
      return;
    }
    await runAction('Create order', async () => {
      const order = await api.createOrder(merchant.merchant_id, {
        product_name: productName.trim(),
        description: description.trim() || undefined,
        amount_paise: Math.round(amount * 100),
      });
      setOrders((current) => [order, ...current]);
      setActiveOrderId(order.order_id);
      setReference('');
      setVerification(null);
      setPaymentStatus(null);
      setSimulation(null);
      setNotice(`Demo order ${order.order_id} created. No payment has been made.`);
    });
  }

  async function simulate() {
    if (!merchant || !activeOrderId) {
      setError('Create or select a demo order before simulating a payment.');
      return;
    }
    await runAction('Simulation', async () => {
      const result = await api.simulatePayment(merchant.merchant_id, {
        order_id: activeOrderId,
        scenario,
        transaction_reference: reference.trim() || undefined,
        ...(scenario === 'INCORRECT_AMOUNT' && orderAmount
          ? { amount_paise: Math.max(1, Math.round(Number(orderAmount) * 100 / 2)) }
          : {}),
      });
      setSimulation(result);
      if (result.transaction_reference) setReference(result.transaction_reference);
      setNotice(result.created ? `DEMO payment record created (${result.scenario}).` : `Demo scenario returned without creating a payment record (${result.scenario}).`);
      await refreshMerchantData();
    });
  }

  async function verifyPayment() {
    if (!merchant || !activeOrderId || !reference.trim()) {
      setError('Select a demo order and enter a transaction reference to verify.');
      return;
    }
    await runAction('Verification', async () => {
      const result = await api.verifyPayment(merchant.merchant_id, activeOrderId, reference.trim());
      setVerification(result);
      setPaymentStatus({
        order_id: result.order_id,
        verification_status: result.verification_status,
        transaction_reference: result.transaction_reference,
      });
      setNotice(`Backend verification result: ${result.verification_status}.`);
      await refreshMerchantData();
    });
  }

  async function refreshStatus() {
    if (!merchant || !activeOrderId) {
      setError('Select a demo order first.');
      return;
    }
    await runAction('Status refresh', async () => {
      setPaymentStatus(await api.getPaymentStatus(merchant.merchant_id, activeOrderId));
      setNotice('Payment status refreshed from the backend.');
    });
  }

  async function reportSuspiciousActivity() {
    if (!merchant) return;
    if (reportDescription.trim().length < 5) {
      setError('Add a short description of at least five characters.');
      return;
    }
    await runAction('Report', async () => {
      const response = await api.reportFraud(merchant.merchant_id, {
        description: reportDescription.trim(),
        order_id: activeOrderId || undefined,
        transaction_reference: reference.trim() || undefined,
        suspicious_upi_id: reportUpi.trim() || undefined,
      });
      setReportResult(response);
      setReportDescription('');
      setNotice(`Report submitted to the backend with status ${response.review_status}.`);
      await refreshMerchantData();
    });
  }

  if (!merchant) {
    return (
      <AppScreen>
        <ScreenTitle eyebrow="Module 04 · demo" title="Merchant Protection" subtitle="Register a local demonstration profile to use the merchant APIs." />
        <Notice title="No real merchant account" tone="warning">This profile uses the backend's demo registration flow. Merchant ID is stored on this device for API requests; it is not sign-in authentication.</Notice>
        <Panel>
          <SectionTitle title="Demo merchant profile" />
          <Field label="User ID" value={userId} onChangeText={setUserId} placeholder="demo-user-01" />
          <Field label="Merchant name" value={merchantName} onChangeText={setMerchantName} placeholder="Demo Merchant" />
          <Field label="Shop name" value={shopName} onChangeText={setShopName} placeholder="Shield Cafe" />
          <Field label="Email" value={email} onChangeText={setEmail} keyboardType="email-address" autoCapitalize="none" placeholder="merchant@example.test" />
          <Field label="Phone number" value={phone} onChangeText={setPhone} keyboardType="phone-pad" placeholder="+91 9000000000" />
          <Field label="Demo receiver UPI ID" value={upi} onChangeText={setUpi} autoCapitalize="none" placeholder="shop-demo@upi" />
          <PrimaryButton title="Register demo merchant" onPress={() => void register()} busy={busy === 'Registration'} icon={<Ionicons name="storefront-outline" size={17} color={colors.background} />} />
          {error ? <Notice tone="danger">{error}</Notice> : null}
          {notice ? <Notice tone="success">{notice}</Notice> : null}
        </Panel>
        <UpiQrGenerator initialUpiId={upi} initialMerchantName={merchantName} />
      </AppScreen>
    );
  }

  const activeOrder = orders.find((order) => order.order_id === activeOrderId);

  return (
    <AppScreen>
      <ScreenTitle eyebrow="Module 04 · demo" title="Merchant Protection" subtitle="Create an order, simulate a payment outcome and verify the backend record." />
      <Notice title="DEMO PAYMENT · NO REAL MONEY" tone="warning">
        QR requests are demonstration artifacts. A simulated record is not a real UPI payment or bank confirmation.
      </Notice>
      <Panel style={{ flexDirection: 'row', alignItems: 'center' }}>
        <View style={{ width: 42, height: 42, borderRadius: 14, backgroundColor: colors.safeWash, alignItems: 'center', justifyContent: 'center' }}>
          <Ionicons name="storefront-outline" size={21} color={colors.safe} />
        </View>
        <View style={{ flex: 1 }}>
          <Text style={{ color: colors.text, fontSize: 14, fontWeight: '800' }}>{merchant.shop_name}</Text>
          <Text style={{ color: colors.muted, fontSize: 11, marginTop: 3 }}>Demo profile · registration details are not stored on this device</Text>
        </View>
        <Pressable onPress={() => void runAction('Switch profile', async () => { await setMerchant(null); setOrders([]); setActiveOrderId(''); })}>
          <Text style={{ color: colors.warning, fontSize: 11, fontWeight: '800' }}>Disconnect</Text>
        </Pressable>
      </Panel>

      {dashboard ? (
        <Panel>
          <SectionTitle title="Backend merchant summary" />
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>
            {[
              ['Orders', dashboard.total_orders],
              ['Verified demo records', dashboard.verified_payments],
              ['Pending', dashboard.pending_payments],
              ['Alerts', dashboard.fraud_alerts],
            ].map(([label, value]) => (
              <View key={String(label)} style={{ minWidth: '46%', flex: 1, backgroundColor: colors.background, borderRadius: radius.sm, padding: 12, gap: 4 }}>
                <Text style={{ color: colors.text, fontSize: 19, fontWeight: '800' }}>{value}</Text>
                <Text style={{ color: colors.muted, fontSize: 10 }}>{label}</Text>
              </View>
            ))}
          </View>
          <Text style={{ color: colors.muted, fontSize: 11 }}>Verified demo amount: ₹{(dashboard.total_verified_amount_paise / 100).toFixed(2)} · not real-money settlement.</Text>
        </Panel>
      ) : null}

      <UpiQrGenerator
        initialUpiId={merchant.registered_upi_id || upi}
        initialMerchantName={merchant.merchant_name || merchant.shop_name}
        suggestedAmount={activeOrder ? (activeOrder.expected_amount_paise / 100).toFixed(2) : ''}
        suggestedOrderId={activeOrderId}
        suggestedTransactionReference={reference}
        merchantId={merchant.merchant_id}
      />

      <Panel>
        <SectionTitle title="Create demo order" />
        <Field label="Product or service" value={productName} onChangeText={setProductName} placeholder="Sample order" />
        <Field label="Amount (INR)" value={orderAmount} onChangeText={setOrderAmount} keyboardType="decimal-pad" placeholder="499.00" />
        <Field label="Description (optional)" value={description} onChangeText={setDescription} placeholder="Demo purchase" />
        <PrimaryButton title="Create pending order" onPress={() => void createOrder()} busy={busy === 'Create order'} icon={<Ionicons name="add-circle-outline" size={17} color={colors.background} />} />
      </Panel>

      <Panel>
        <SectionTitle title="Order & payment simulator" />
        <Text style={{ color: colors.muted, fontSize: 11 }}>Select an order to simulate demo payment scenarios. UPI QR generation above is independent of order creation.</Text>
        <View style={{ gap: 7 }}>
          {orders.length ? orders.slice(0, 6).map((order) => (
            <Pressable key={order.order_id} onPress={() => { setActiveOrderId(order.order_id); setOrderAmount((order.expected_amount_paise / 100).toFixed(2)); }} style={{ backgroundColor: activeOrderId === order.order_id ? colors.cyanWash : colors.background, borderWidth: 1, borderColor: activeOrderId === order.order_id ? colors.primary : colors.border, padding: 11, borderRadius: radius.sm, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
              <View style={{ flex: 1 }}>
                <Text style={{ color: colors.text, fontWeight: '700', fontSize: 12 }}>{order.product_name} · {order.order_id}</Text>
                <Text style={{ color: colors.muted, fontSize: 10, marginTop: 3 }}>₹{(order.expected_amount_paise / 100).toFixed(2)} · {order.order_status}</Text>
              </View>
              <Badge label={order.order_status} tone={toneForStatus(order.order_status)} />
            </Pressable>
          )) : <Text style={{ color: colors.muted, fontSize: 12 }}>No backend orders returned yet.</Text>}
        </View>
        {activeOrderId ? <Field label="Selected order ID" value={activeOrderId} onChangeText={setActiveOrderId} autoCapitalize="characters" /> : null}
        {activeOrderId ? (
          <>
            <Text style={{ color: colors.text, fontWeight: '700', fontSize: 12 }}>Simulation scenario</Text>
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 7 }}>
              {SCENARIOS.map((item) => (
                <Pressable key={item} onPress={() => setScenario(item)} style={{ paddingVertical: 7, paddingHorizontal: 9, backgroundColor: scenario === item ? colors.cyanWash : colors.surface, borderRadius: radius.pill, borderWidth: 1, borderColor: scenario === item ? colors.primary : colors.border }}>
                  <Text style={{ color: scenario === item ? colors.primary : colors.muted, fontSize: 9, fontWeight: '800' }}>{item.replaceAll('_', ' ')}</Text>
                </Pressable>
              ))}
            </View>
            <Field label="Transaction reference (optional for simulation)" value={reference} onChangeText={setReference} autoCapitalize="characters" placeholder="Generated by backend when blank" />
            <PrimaryButton title="Simulate demo payment" onPress={() => void simulate()} busy={busy === 'Simulation'} icon={<Ionicons name="flask-outline" size={17} color={colors.background} />} />
          </>
        ) : null}
        {simulation ? (
          <Notice title="Backend simulation response" tone="info">
            {simulation.created ? 'Demo record created' : 'No payment record created'} · scenario {simulation.scenario}
            {simulation.transaction_reference ? ` · reference ${simulation.transaction_reference}` : ''}
          </Notice>
        ) : null}
      </Panel>

      <Panel>
        <SectionTitle title="Verify & check status" />
        <Field label="Transaction reference" value={reference} onChangeText={setReference} autoCapitalize="characters" placeholder="Use the simulator result" />
        <View style={{ flexDirection: 'row', gap: 9 }}>
          <View style={{ flex: 1 }}><PrimaryButton title="Verify payment record" onPress={() => void verifyPayment()} busy={busy === 'Verification'} /></View>
          <PrimaryButton title="Refresh" onPress={() => void refreshStatus()} variant="secondary" busy={busy === 'Status refresh'} />
        </View>
        {paymentStatus ? (
          <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
            <Text style={{ color: colors.muted, fontSize: 12 }}>Current backend status</Text>
            <Badge label={paymentStatus.verification_status} tone={toneForStatus(paymentStatus.verification_status)} />
          </View>
        ) : null}
        {verification ? (
          <View style={{ gap: 10 }}>
            <Text style={{ color: colors.text, fontSize: 13, fontWeight: '800' }}>Verification details</Text>
            <Text style={{ color: colors.muted, fontSize: 11 }}>Order: {verification.order_id} · source: {verification.source}</Text>
            <Badge label={`Order ${verification.order_status}`} tone={toneForStatus(verification.order_status)} />
            <BulletList items={[...verification.reasons, ...verification.risk_reasons]} empty="The backend returned no verification or risk reasons." />
          </View>
        ) : null}
      </Panel>

      <Panel>
        <SectionTitle title="Merchant alerts" />
        {alerts.length ? alerts.slice(0, 5).map((alert) => (
          <View key={alert.alert_id} style={{ borderBottomWidth: 1, borderBottomColor: colors.border, paddingVertical: 10, gap: 6 }}>
            <View style={{ flexDirection: 'row', justifyContent: 'space-between', gap: 8 }}>
              <Text style={{ color: colors.text, fontWeight: '700', fontSize: 12, flex: 1 }}>{alert.alert_type}</Text>
              <Badge label={alert.severity} tone={toneForStatus(alert.severity)} />
            </View>
            <Text style={{ color: colors.muted, fontSize: 11, lineHeight: 16 }}>{alert.message}</Text>
            {alert.order_id ? <Text style={{ color: colors.muted, fontSize: 10 }}>Order {alert.order_id}</Text> : null}
          </View>
        )) : <Text style={{ color: colors.muted, fontSize: 12 }}>No merchant alerts were returned.</Text>}
      </Panel>

      {dashboard?.recent_transactions.length ? (
        <Panel>
          <SectionTitle title="Recent demo records" />
          {dashboard.recent_transactions.slice(0, 5).map((item) => (
            <View key={`${item.order_id}-${item.transaction_reference}`} style={{ borderBottomWidth: 1, borderBottomColor: colors.border, paddingVertical: 10, gap: 5 }}>
              <Text style={{ color: colors.text, fontSize: 11, fontWeight: '700' }}>{item.transaction_reference}</Text>
              <Text style={{ color: colors.muted, fontSize: 10 }}>Order {item.order_id} · ₹{((item.received_amount_paise || 0) / 100).toFixed(2)}</Text>
              <View style={{ flexDirection: 'row', gap: 7 }}>
                <Badge label={item.verification_status} tone={toneForStatus(item.verification_status)} />
                {item.risk_level ? <Badge label={`RISK ${item.risk_level}`} tone={toneForStatus(item.risk_level)} /> : null}
              </View>
            </View>
          ))}
        </Panel>
      ) : null}

      <Panel>
        <SectionTitle title="Report suspicious activity" />
        <Field label="Description" value={reportDescription} onChangeText={setReportDescription} multiline placeholder="Describe what you observed..." maxLength={2000} />
        <Field label="Suspicious UPI ID (optional)" value={reportUpi} onChangeText={setReportUpi} autoCapitalize="none" placeholder="unknown-demo@upi" />
        <Text style={{ color: colors.muted, fontSize: 11, lineHeight: 16 }}>A submitted merchant report is reported evidence, not confirmed fraud.</Text>
        <PrimaryButton title="Submit merchant report" onPress={() => void reportSuspiciousActivity()} busy={busy === 'Report'} variant="secondary" />
        {reportResult ? <Notice title="Report submitted" tone="success">ID {reportResult.report_id} · status {reportResult.review_status}</Notice> : null}
      </Panel>

      {error ? <Notice title="Merchant API request failed" tone="danger">{error}</Notice> : null}
      {notice ? <Notice tone="info">{notice}</Notice> : null}
    </AppScreen>
  );
}
