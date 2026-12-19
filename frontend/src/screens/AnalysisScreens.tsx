import { useState } from 'react';
import { Image, Platform, Pressable, Text, View } from 'react-native';
import * as Clipboard from 'expo-clipboard';
import * as ImagePicker from 'expo-image-picker';
import { Asset } from 'expo-asset';
import { Ionicons } from '@expo/vector-icons';
import { AppScreen, Badge, BulletList, Field, Notice, Panel, PrimaryButton, ScoreRing, ScreenTitle, SectionTitle, toneForStatus } from '../components/UI';
import { useRootNavigation } from '../navigation/useRootNavigation';
import { api } from '../services/api';
import { useAppData } from '../state/AppData';
import { colors, radius, spacing } from '../theme';
import type { AnalysisRecord, CommunicationResponse, ScreenshotVerificationResponse, TransactionAssessmentResponse } from '../types/api';

function icon(name: keyof typeof Ionicons.glyphMap, color = colors.primary, size = 18) {
  return <Ionicons name={name} color={color} size={size} />;
}

function ResultHeading({ title, level, score }: { title: string; level: string; score?: number | null }) {
  return (
    <Panel style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
      <View style={{ flex: 1, gap: 8 }}>
        <Text style={{ color: colors.muted, fontSize: 10, fontWeight: '800', letterSpacing: 1.4 }}>{title.toUpperCase()}</Text>
        <Badge label={level || 'RESULT RETURNED'} tone={toneForStatus(level)} />
        {score !== undefined && score !== null ? <Text style={{ color: colors.muted, fontSize: 11 }}>Backend risk score: {score}/100</Text> : null}
      </View>
      {score !== undefined && score !== null ? <ScoreRing score={score} level={level} size={96} /> : null}
    </Panel>
  );
}

function CopyableValue({ label, value }: { label: string; value: string }) {
  return (
    <View style={{ borderBottomWidth: 1, borderBottomColor: colors.border, paddingVertical: 10, gap: 5 }}>
      <Text style={{ color: colors.muted, fontSize: 10, fontWeight: '700' }}>{label}</Text>
      <Text selectable style={{ color: colors.text, fontSize: 13, lineHeight: 19 }}>{value}</Text>
    </View>
  );
}

function saveRecord(
  type: AnalysisRecord['type'],
  title: string,
  riskLevel: string,
  riskScore: number | null,
  result: AnalysisRecord['result'],
): AnalysisRecord {
  return {
    id: `${type}-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    type,
    title,
    createdAt: new Date().toISOString(),
    riskLevel,
    riskScore,
    result,
  };
}

export function CommunicationScreen() {
  const { addHistoryRecord } = useAppData();
  const [message, setMessage] = useState('');
  const [result, setResult] = useState<CommunicationResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [historyWarning, setHistoryWarning] = useState<string | null>(null);

  const samples = [
    { title: 'Safe sample', text: 'Hi, I will send the meeting notes after lunch. Please call me when you are free.' },
    { title: 'Suspicious link', text: 'Your UPI account will be blocked today. Verify immediately at http://secure-account.example.com and share your PIN.' },
    { title: 'UPI request', text: 'You won a reward. Send payment to rewards-demo@upi to claim your prize.' },
  ];

  async function analyze() {
    setError(null);
    setHistoryWarning(null);
    setResult(null);
    setBusy(true);
    try {
      const response = await api.analyzeCommunication(message);
      setResult(response);
      try {
        await addHistoryRecord(saveRecord('communication', 'Communication analysis', response.risk_level, response.risk_score, response));
      } catch (cause) {
        setHistoryWarning(cause instanceof Error ? cause.message : 'Analysis completed, but local history could not be saved.');
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Communication analysis failed.');
    } finally {
      setBusy(false);
    }
  }

  async function pasteMessage() {
    setError(null);
    try {
      const clipboard = await Clipboard.getStringAsync();
      if (!clipboard) {
        setError('Clipboard is empty.');
        return;
      }
      setMessage(clipboard);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to read clipboard.');
    }
  }

  return (
    <AppScreen>
      <ScreenTitle eyebrow="Module 01" title="Communication Shield" subtitle="Check a suspicious SMS, WhatsApp message or other text before responding." />
      <Notice title="Private by choice" tone="info">Text is sent to the configured PayShield backend only after you tap Analyze. Avoid submitting personal or real account data. Extracted links are shown for inspection and are never opened automatically.</Notice>
      <Panel>
        <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
          <Text style={{ color: colors.text, fontWeight: '800', fontSize: 14 }}>Message to analyze</Text>
          <Pressable onPress={() => void pasteMessage()} style={{ flexDirection: 'row', gap: 5, alignItems: 'center', padding: 6 }}>
            {icon('clipboard-outline', colors.primary, 15)}
            <Text style={{ color: colors.primary, fontSize: 11, fontWeight: '700' }}>Paste</Text>
          </Pressable>
        </View>
        <Field label="Message text" value={message} onChangeText={setMessage} multiline placeholder="Paste a message or choose a sample below..." maxLength={5000} />
        <Text style={{ color: colors.muted, textAlign: 'right', fontSize: 10 }}>{message.length} characters</Text>
        <View style={{ gap: 8 }}>
          <Text style={{ color: colors.muted, fontSize: 11, fontWeight: '700' }}>SAMPLE INPUTS · backend still performs the analysis</Text>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>
            {samples.map((sample) => (
              <Pressable key={sample.title} onPress={() => setMessage(sample.text)} style={{ backgroundColor: colors.surface, borderRadius: radius.pill, paddingVertical: 8, paddingHorizontal: 10 }}>
                <Text style={{ color: colors.primary, fontSize: 10, fontWeight: '700' }}>{sample.title}</Text>
              </Pressable>
            ))}
          </View>
        </View>
        <View style={{ flexDirection: 'row', gap: 9 }}>
          <View style={{ flex: 1 }}><PrimaryButton title="Analyze message" onPress={() => void analyze()} busy={busy} icon={icon('scan-outline', colors.background, 17)} /></View>
          <PrimaryButton title="Clear" onPress={() => { setMessage(''); setResult(null); setError(null); }} variant="secondary" />
        </View>
      </Panel>
      {error ? <Notice title="Analysis unavailable" tone="danger">{error}</Notice> : null}
      {historyWarning ? <Notice title="History not saved" tone="warning">{historyWarning}</Notice> : null}
      {result ? <CommunicationResult result={result} /> : null}
    </AppScreen>
  );
}

function CommunicationResult({ result }: { result: CommunicationResponse }) {
  const intelTone = result.fraud_intelligence_status === 'INDICATOR_SUBMITTED' ? 'safe' : result.fraud_intelligence_status.includes('UNAVAILABLE') ? 'warning' : 'neutral';
  return (
    <>
      <ResultHeading title="Backend communication result" level={result.risk_level} score={result.risk_score} />
      <Panel>
        <SectionTitle title="Analysis summary" />
        <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
          <Text style={{ color: colors.muted, fontSize: 12 }}>Message status</Text>
          <Badge label={result.message_status} tone={toneForStatus(result.message_status)} />
        </View>
        <CopyableValue label="Analysis ID" value={result.analysis_id} />
        <CopyableValue label="Recommended action" value={result.recommended_action} />
        <CopyableValue label="Fraud intelligence submission" value={result.fraud_intelligence_status} />
        <Badge label={result.fraud_intelligence_status} tone={intelTone} />
      </Panel>
      <Panel>
        <SectionTitle title="Risk reasons" />
        <BulletList items={result.risk_reasons} />
      </Panel>
      <Panel>
        <SectionTitle title="Extracted UPI IDs" />
        {result.extracted_upi_ids.length ? result.extracted_upi_ids.map((value) => <CopyableValue key={value} label="UPI ID" value={value} />) : <Text style={{ color: colors.muted, fontSize: 12 }}>No UPI ID was extracted.</Text>}
        {result.details?.upi_reputations?.map((item) => (
          <View key={item.upi_id} style={{ marginTop: 8, gap: 6 }}>
            <Badge label={item.status} tone={toneForStatus(item.status)} />
            <Text style={{ color: colors.muted, fontSize: 11, lineHeight: 16 }}>{item.validated_reports} validated · {item.unverified_reports} unverified · {item.source}</Text>
          </View>
        ))}
      </Panel>
      <Panel>
        <SectionTitle title="Extracted URLs" />
        {result.extracted_urls.length ? result.extracted_urls.map((value) => {
          const analysis = result.details?.url_analyses?.find((item) => item.url === value);
          return (
            <View key={value} style={{ paddingVertical: 10, borderBottomWidth: 1, borderBottomColor: colors.border, gap: 6 }}>
              <Text selectable style={{ color: colors.text, fontSize: 12 }}>{value}</Text>
              {analysis ? <Badge label={analysis.is_suspicious ? 'SUSPICIOUS' : 'NOT FLAGGED'} tone={analysis.is_suspicious ? 'warning' : 'safe'} /> : null}
              {analysis?.reasons?.length ? <BulletList items={analysis.reasons} /> : null}
            </View>
          );
        }) : <Text style={{ color: colors.muted, fontSize: 12 }}>No URL was extracted.</Text>}
      </Panel>
    </>
  );
}

export function TransactionScreen() {
  const { addHistoryRecord } = useAppData();
  const [senderId, setSenderId] = useState('');
  const [receiverUpi, setReceiverUpi] = useState('');
  const [amount, setAmount] = useState('');
  const [transactionType, setTransactionType] = useState('P2P');
  const [timestamp, setTimestamp] = useState(new Date().toISOString());
  const [location, setLocation] = useState('');
  const [result, setResult] = useState<TransactionAssessmentResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [historyWarning, setHistoryWarning] = useState<string | null>(null);

  function fillSample(suspicious: boolean) {
    setSenderId('sender-demo@upi');
    setReceiverUpi(suspicious ? 'suspicious-demo@upi' : 'shop-demo@upi');
    setAmount(suspicious ? '18500' : '350');
    setTransactionType(suspicious ? 'P2P' : 'P2M');
    setTimestamp(new Date().toISOString());
    setLocation('Hyderabad · sample only');
  }

  async function assess() {
    const parsedAmount = Number(amount);
    if (!senderId.trim() || !receiverUpi.trim() || !Number.isFinite(parsedAmount) || parsedAmount <= 0) {
      setError('Enter a sender ID, a valid receiver UPI ID and an amount greater than zero.');
      return;
    }
    setBusy(true);
    setError(null);
    setHistoryWarning(null);
    setResult(null);
    try {
      const payload = {
        transaction_id: `MOB-${Date.now()}-${Math.floor(Math.random() * 10000)}`,
        sender_id: senderId.trim(),
        receiver_upi_id: receiverUpi.trim(),
        amount: parsedAmount,
        currency: 'INR',
        transaction_type: transactionType,
        timestamp: new Date(timestamp).toISOString(),
        payment_purpose: 'demonstration_assessment',
        location_metadata: location.trim() || undefined,
      };
      const response = await api.assessTransaction(payload);
      setResult(response);
      try {
        await addHistoryRecord(saveRecord('transaction', 'Transaction assessment', response.risk_level, response.risk_score, response));
      } catch (cause) {
        setHistoryWarning(cause instanceof Error ? cause.message : 'Assessment completed, but local history could not be saved.');
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Transaction assessment failed.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <AppScreen>
      <ScreenTitle eyebrow="Module 02" title="Pre-payment Safety Check" subtitle="Assess sample transaction details before a real payment. This demo does not initiate or record payments." />
      <Notice title="Sample assessment only" tone="warning">Enter test data. The backend returns a risk assessment and shared-intelligence indicators; optional location metadata is included as assessment context.</Notice>
      <Panel>
        <View style={{ flexDirection: 'row', gap: 9 }}>
          <View style={{ flex: 1 }}><PrimaryButton title="Safe sample" variant="secondary" onPress={() => fillSample(false)} /></View>
          <View style={{ flex: 1 }}><PrimaryButton title="Suspicious sample" variant="secondary" onPress={() => fillSample(true)} /></View>
        </View>
        <Field label="Sender UPI / sender ID" value={senderId} onChangeText={setSenderId} autoCapitalize="none" placeholder="sender-demo@upi" />
        <Field label="Receiver UPI ID" value={receiverUpi} onChangeText={setReceiverUpi} autoCapitalize="none" placeholder="receiver-demo@upi" />
        <Field label="Amount (INR)" value={amount} onChangeText={setAmount} keyboardType="decimal-pad" placeholder="250.00" />
        <View style={{ gap: 8 }}>
          <Text style={{ color: colors.text, fontSize: 13, fontWeight: '700' }}>Transaction type</Text>
          <View style={{ flexDirection: 'row', gap: 8 }}>
            {['P2P', 'P2M', 'OTHER'].map((value) => (
              <Pressable key={value} onPress={() => setTransactionType(value)} style={{ paddingHorizontal: 13, paddingVertical: 9, backgroundColor: transactionType === value ? colors.cyanWash : colors.surface, borderRadius: radius.pill, borderWidth: 1, borderColor: transactionType === value ? colors.primary : colors.border }}>
                <Text style={{ color: transactionType === value ? colors.primary : colors.muted, fontSize: 11, fontWeight: '800' }}>{value}</Text>
              </Pressable>
            ))}
          </View>
        </View>
        <Field label="Timestamp (ISO 8601)" value={timestamp} onChangeText={setTimestamp} autoCapitalize="none" placeholder={new Date().toISOString()} />
        <Field label="Optional location metadata" value={location} onChangeText={setLocation} placeholder="Optional sample location" hint="The current API schema has no location field, so this value is not sent to the backend." />
        <PrimaryButton title="Assess transaction risk" onPress={() => void assess()} busy={busy} icon={icon('shield-checkmark-outline', colors.background, 17)} />
      </Panel>
      {error ? <Notice title="Assessment unavailable" tone="danger">{error}</Notice> : null}
      {historyWarning ? <Notice title="History not saved" tone="warning">{historyWarning}</Notice> : null}
      {result ? <TransactionResult result={result} /> : null}
    </AppScreen>
  );
}

function TransactionResult({ result }: { result: TransactionAssessmentResponse }) {
  return (
    <>
      <ResultHeading title="Backend transaction result" level={result.risk_level} score={result.risk_score} />
      <Panel>
        <SectionTitle title="Recommendation" />
        <Badge label={result.recommended_action} tone={toneForStatus(result.recommended_action)} />
        <Text style={{ color: colors.muted, fontSize: 11, lineHeight: 17 }}>
          This is the backend's risk recommendation, not payment authorization. The current backend does not issue ALLOW, BLOCK, or step-up authentication decisions, and no UPI provider is connected.
        </Text>
        <Text style={{ color: colors.muted, fontSize: 11 }}>Transaction ID: {result.transaction_id}</Text>
        <SectionTitle title="Risk reasons" />
        <BulletList items={result.reasons} />
      </Panel>
      {result.details ? (
        <Panel>
          <SectionTitle title="Assessment details" />
          <CopyableValue label="Sender risk score" value={String(result.details.sender_risk_score)} />
          <CopyableValue label="Receiver risk score" value={String(result.details.receiver_risk_score)} />
          <CopyableValue label="New beneficiary" value={result.details.new_beneficiary ? 'Yes' : 'No'} />
          <CopyableValue label="Intelligence status" value={result.details.intelligence_status} />
          <CopyableValue label="Sender history" value={result.details.history_availability} />
          <CopyableValue label="Assessment method" value={result.details.assessment_method} />
          <CopyableValue
            label="Fraud prediction"
            value={result.details.fraud_prediction == null ? 'Unavailable' : result.details.fraud_prediction ? 'Fraud-risk pattern predicted' : 'No fraud-risk pattern predicted'}
          />
          {result.details.fraud_probability != null ? <CopyableValue label="Model fraud probability" value={`${(result.details.fraud_probability * 100).toFixed(1)}%`} /> : null}
          {result.details.model_name ? <CopyableValue label="Model" value={result.details.model_name} /> : null}
        </Panel>
      ) : null}
      <Panel>
        <SectionTitle title="Shared fraud intelligence" />
        {result.details?.intelligence_indicators?.length ? (
          <>
            {result.details.intelligence_indicators.map((indicator) => (
              <View key={`${indicator.flag_id}-${indicator.indicator_value}`} style={{ gap: 5, borderBottomWidth: 1, borderBottomColor: colors.border, paddingVertical: 8 }}>
                <Text selectable style={{ color: colors.text, fontSize: 12 }}>{indicator.indicator_type}: {indicator.indicator_value}</Text>
                <Badge label={`${indicator.evidence_status} · risk ${indicator.risk_score}`} tone={indicator.evidence_status === 'VALIDATED' ? 'danger' : 'warning'} />
              </View>
            ))}
            <Text style={{ color: colors.muted, fontSize: 11, lineHeight: 17 }}>UNVERIFIED and REPORTED indicators are leads for review, not confirmed fraud.</Text>
          </>
        ) : <Text style={{ color: colors.muted, fontSize: 12 }}>No shared-intelligence indicators were returned for this assessment.</Text>}
      </Panel>
    </>
  );
}

export function ScreenshotScreen() {
  const navigation = useRootNavigation();
  const { merchant, addHistoryRecord } = useAppData();
  const [orderId, setOrderId] = useState('');
  const [asset, setAsset] = useState<{ uri: string; fileName: string; mimeType: string } | null>(null);
  const [result, setResult] = useState<ScreenshotVerificationResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [historyWarning, setHistoryWarning] = useState<string | null>(null);

  async function chooseImage() {
    setError(null);
    try {
      if (Platform.OS === 'ios') {
        const permission = await ImagePicker.requestMediaLibraryPermissionsAsync();
        if (!permission.granted) {
          setError('Photo-library access was not granted. You can enable it in app settings.');
          return;
        }
      }
      const selection = await ImagePicker.launchImageLibraryAsync({
        mediaTypes: ['images'],
        allowsEditing: false,
        quality: 0.9,
      });
      if (!selection.canceled) {
        const selected = selection.assets[0];
        if (!selected) {
          throw new Error('The image picker did not return a selected image.');
        }
        const uriFileName = selected.uri.split(/[\\/]/).pop()?.split(/[?#]/)[0] || '';
        const uriExtension = uriFileName.match(/\.([A-Za-z0-9]{1,6})$/)?.[1]?.toLowerCase();
        const mimeExtension = selected.mimeType === 'image/png'
          ? 'png'
          : selected.mimeType === 'image/jpeg'
            ? 'jpg'
            : undefined;
        const extension = uriExtension || mimeExtension || 'jpg';
        const mimeType = selected.mimeType || (
          extension === 'png'
            ? 'image/png'
            : ['jpg', 'jpeg'].includes(extension)
              ? 'image/jpeg'
              : 'application/octet-stream'
        );
        setAsset({
          uri: selected.uri,
          fileName: selected.fileName || `payment-screenshot-${Date.now()}.${extension}`,
          mimeType,
        });
        setResult(null);
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to open the image picker.');
    }
  }

  async function loadSampleImage() {
    setError(null);
    try {
      const sample = Asset.fromModule(require('../../assets/demo_fake_payment.png'));
      await sample.downloadAsync();
      if (!sample.localUri) throw new Error('The bundled sample screenshot could not be opened.');
      setAsset({
        uri: sample.localUri,
        fileName: 'demo_fake_payment.png',
        mimeType: 'image/png',
      });
      setResult(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to load the sample screenshot.');
    }
  }

  async function captureImage() {
    setError(null);
    try {
      const permission = await ImagePicker.requestCameraPermissionsAsync();
      if (!permission.granted) {
        setError('Camera access was not granted. Enable it in app settings.');
        return;
      }
      const selection = await ImagePicker.launchCameraAsync({
        mediaTypes: ['images'],
        allowsEditing: false,
        quality: 0.9,
      });
      if (!selection.canceled) {
        const selected = selection.assets[0];
        if (!selected) throw new Error('The camera did not return an image.');
        setAsset({
          uri: selected.uri,
          fileName: `payment-screenshot-${Date.now()}.jpg`,
          mimeType: selected.mimeType || 'image/jpeg',
        });
        setResult(null);
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to open the camera.');
    }
  }

  async function verify() {
    if (!merchant) {
      setError('Register a demo merchant first to verify screenshots against trusted demo records.');
      return;
    }
    if (!asset) {
      setError('Select or capture a screenshot first.');
      return;
    }
    setBusy(true);
    setError(null);
    setHistoryWarning(null);
    setResult(null);
    try {
      const response = await api.verifyScreenshot(
        merchant.merchant_id,
        orderId.trim() || null,
        {
          uri: asset.uri,
          name: asset.fileName || `payment-screenshot-${Date.now()}.jpg`,
          type: asset.mimeType || 'image/jpeg',
        },
      );
      setResult(response);
      try {
        await addHistoryRecord(saveRecord('screenshot', `Screenshot · ${orderId.trim()}`, response.risk_level || response.verification_status, response.risk_score ?? null, response));
      } catch (cause) {
        setHistoryWarning(cause instanceof Error ? cause.message : 'Verification completed, but local history could not be saved.');
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Screenshot analysis failed.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <AppScreen>
      <ScreenTitle eyebrow="Module 03" title="Fake Payment Verification" subtitle="Inspect an image against a server-side demo payment record." />
      <Notice title="A screenshot is not proof of payment" tone="warning">This endpoint compares OCR-extracted details with a trusted demo record. It does not confirm bank settlement or move money.</Notice>
      {!merchant ? (
        <Panel>
          <Text style={{ color: colors.text, fontWeight: '800' }}>Demo merchant required</Text>
          <Text style={{ color: colors.muted, fontSize: 12, lineHeight: 18 }}>The backend screenshot route requires a merchant profile and an order.</Text>
          <PrimaryButton title="Open Merchant Protection" onPress={() => navigation.navigate('Merchant')} />
        </Panel>
      ) : (
        <Panel>
          <Text style={{ color: colors.muted, fontSize: 12 }}>Using demo merchant: {merchant.shop_name}</Text>
          <Field label="Optional demo order ID" value={orderId} onChangeText={setOrderId} autoCapitalize="characters" placeholder="Leave blank for automatic trusted-record search" />
          <Pressable onPress={() => void chooseImage()} style={{ minHeight: 190, borderRadius: radius.md, borderWidth: 1, borderStyle: 'dashed', borderColor: colors.border, backgroundColor: colors.background, alignItems: 'center', justifyContent: 'center', overflow: 'hidden' }}>
            {asset ? (
              <Image source={{ uri: asset.uri }} resizeMode="contain" style={{ width: '100%', height: 210 }} />
            ) : (
              <View style={{ alignItems: 'center', gap: 8 }}>
                {icon('cloud-upload-outline', colors.primary, 30)}
                <Text style={{ color: colors.text, fontWeight: '800' }}>Choose screenshot</Text>
                <Text style={{ color: colors.muted, fontSize: 11 }}>Image is uploaded only after Verify</Text>
              </View>
            )}
          </Pressable>
          <PrimaryButton
            title="Capture screenshot with camera"
            variant="secondary"
            onPress={() => void captureImage()}
            icon={icon('camera-outline', colors.text, 17)}
          />
          <Pressable onPress={() => void loadSampleImage()} style={{ alignSelf: 'flex-start', paddingVertical: 5 }}>
            <Text style={{ color: colors.primary, fontSize: 11, fontWeight: '800' }}>Use synthetic fake-screenshot sample</Text>
          </Pressable>
          {asset ? <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
            <Text numberOfLines={1} style={{ color: colors.muted, fontSize: 11, flex: 1 }}>{asset.fileName || 'Selected image'}</Text>
            <Pressable onPress={() => { setAsset(null); setResult(null); }}><Text style={{ color: colors.warning, fontSize: 11, fontWeight: '800' }}>Remove</Text></Pressable>
          </View> : null}
          <PrimaryButton title="Analyze screenshot" onPress={() => void verify()} busy={busy} disabled={!asset} icon={icon('scan-outline', colors.background, 17)} />
        </Panel>
      )}
      {error ? <Notice title="Screenshot check unavailable" tone="danger">{error}</Notice> : null}
      {historyWarning ? <Notice title="History not saved" tone="warning">{historyWarning}</Notice> : null}
      {result ? <ScreenshotResult result={result} /> : null}
    </AppScreen>
  );
}

function ScreenshotResult({ result }: { result: ScreenshotVerificationResponse }) {
  const tamperingLevel = result.image_tampering_risk?.risk_level || result.image_security?.risk_level || 'LOW';
  const tamperingScore = result.image_tampering_risk?.risk_score ?? result.image_security?.risk_score ?? 0;
  const verificationRisk = result.payment_verification_risk;
  return (
    <>
      <ResultHeading title="Backend screenshot result" level={result.risk_level || result.verification_status} score={result.risk_score ?? null} />
      <Panel>
        <SectionTitle title="Verification" />
        <Badge label={result.verification_status} tone={toneForStatus(result.verification_status)} />
        <Text style={{ color: colors.text, fontSize: 13, lineHeight: 20 }}>{result.message}</Text>
        <Notice title="Payment confirmation unavailable" tone="warning">
          {result.payment_confirmation_message || 'Screenshot analysis is not confirmation of bank settlement.'}
        </Notice>
        {verificationRisk ? (
          <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 6 }}>
            <Text style={{ color: colors.muted, fontSize: 11, fontWeight: '700' }}>Payment verification risk</Text>
            <Badge label={`${verificationRisk.risk_level} · ${verificationRisk.risk_score}/100`} tone={toneForStatus(verificationRisk.risk_level)} />
          </View>
        ) : null}
        <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 6 }}>
          <Text style={{ color: colors.muted, fontSize: 11, fontWeight: '700' }}>Image tampering risk</Text>
          <Badge label={`${tamperingLevel} · ${tamperingScore}/100`} tone={toneForStatus(tamperingLevel)} />
        </View>
        {result.extracted_fields?.amount != null ? <CopyableValue label="Extracted amount" value={`₹${result.extracted_fields.amount.toFixed(2)}`} /> : null}
        {result.transaction_reference ? <CopyableValue label="Extracted transaction reference" value={result.transaction_reference} /> : null}
        {result.extracted_fields?.receiver_upi_id ? <CopyableValue label="Extracted receiver" value={result.extracted_fields.receiver_upi_id} /> : null}
        {result.extracted_fields?.payment_status ? <CopyableValue label="Extracted payment status" value={result.extracted_fields.payment_status} /> : null}
        {result.trusted_payment_status ? <CopyableValue label="Trusted demo record status" value={result.trusted_payment_status} /> : null}
        {result.matched_fields?.length ? <CopyableValue label="Matched fields" value={result.matched_fields.join(', ')} /> : null}
        {result.mismatched_fields?.length ? <CopyableValue label="Mismatched fields" value={result.mismatched_fields.join(', ')} /> : null}
        {result.recommended_action ? <><SectionTitle title="Recommended action" /><Badge label={result.recommended_action} tone={toneForStatus(result.verification_status)} /></> : null}
        {result.reasons?.length ? <><SectionTitle title="Reasons" /><BulletList items={result.reasons} /></> : null}
      </Panel>
      {result.image_security ? (
        <Panel>
          <SectionTitle title="Image security analysis" />
          <Badge label={`${result.image_security.risk_level} · ${result.image_security.risk_score}/100`} tone={toneForStatus(result.image_security.risk_level)} />
          <BulletList items={result.image_security.indicators.map((item) => `${item.severity}: ${item.detail}`)} empty="No image-security indicators were returned." />
          {result.image_security.disclaimer || result.image_security_disclaimer ? <Text style={{ color: colors.muted, fontSize: 11, lineHeight: 17 }}>{result.image_security.disclaimer || result.image_security_disclaimer}</Text> : null}
        </Panel>
      ) : null}
      {result.ocr_warnings?.length || result.ocr_missing_fields?.length || result.ocr_error ? (
        <Panel>
          <SectionTitle title="OCR availability" />
          {result.ocr_error ? <Text style={{ color: colors.warning, fontSize: 12 }}>{result.ocr_error}</Text> : null}
          {result.ocr_missing_fields?.length ? <CopyableValue label="Fields not extracted" value={result.ocr_missing_fields.join(', ')} /> : null}
          {result.ocr_warnings?.length ? <BulletList items={result.ocr_warnings} /> : null}
          <Text style={{ color: colors.muted, fontSize: 11, lineHeight: 17 }}>OCR results and image heuristics support review only; they cannot prove bank settlement.</Text>
        </Panel>
      ) : null}
    </>
  );
}
