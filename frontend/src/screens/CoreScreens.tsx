import { useEffect, useMemo, useState } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { CommonActions } from '@react-navigation/native';
import { Ionicons } from '@expo/vector-icons';
import { Alert, Pressable, Text, TextInput, View } from 'react-native';
import { AppScreen, Badge, BulletList, EmptyState, LinkButton, Notice, Panel, PrimaryButton, ScreenTitle, SectionTitle, StatCard, toneForStatus } from '../components/UI';
import { useRootNavigation } from '../navigation/useRootNavigation';
import { translate } from '../i18n';
import type { AppLanguage } from '../storage/preferences';
import { api, getApiBaseUrl, saveApiBaseUrl } from '../services/api';
import { useAppData } from '../state/AppData';
import { colors, radius } from '../theme';
import type { AnalysisRecord, CommunicationResponse, MerchantAlert, ScreenshotVerificationResponse, TransactionAssessmentResponse } from '../types/api';

function icon(name: keyof typeof Ionicons.glyphMap, color = colors.primary, size = 20) {
  return <Ionicons name={name} color={color} size={size} />;
}

function riskOf(record: AnalysisRecord) {
  return toneForStatus(record.riskLevel);
}

function ModuleTile({
  title,
  description,
  iconName,
  tag,
  onPress,
  accent = colors.primary,
}: {
  title: string;
  description: string;
  iconName: keyof typeof Ionicons.glyphMap;
  tag: string;
  onPress: () => void;
  accent?: string;
}) {
  return (
    <Pressable onPress={onPress} style={({ pressed }) => ({ flex: 1, minWidth: '46%', backgroundColor: colors.card, borderRadius: radius.md, padding: 15, borderWidth: 1, borderColor: colors.border, gap: 12, opacity: pressed ? 0.78 : 1 })}>
      <View style={{ width: 42, height: 42, borderRadius: 14, alignItems: 'center', justifyContent: 'center', backgroundColor: `${accent}1C` }}>
        {icon(iconName, accent, 22)}
      </View>
      <View style={{ gap: 4 }}>
        <Text style={{ color: colors.text, fontSize: 15, fontWeight: '800' }}>{title}</Text>
        <Text style={{ color: colors.muted, fontSize: 11, lineHeight: 16 }}>{description}</Text>
      </View>
      <Text style={{ color: accent, fontSize: 10, fontWeight: '800', letterSpacing: 0.8 }}>{tag.toUpperCase()}  ›</Text>
    </Pressable>
  );
}

export function HomeScreen() {
  const navigation = useRootNavigation();
  const { history, merchant } = useAppData();
  const [connection, setConnection] = useState<'checking' | 'online' | 'offline'>('checking');
  const [alerts, setAlerts] = useState<MerchantAlert[]>([]);
  const [alertError, setAlertError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api.health().then(
      () => active && setConnection('online'),
      () => active && setConnection('offline'),
    );
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;
    if (!merchant) {
      setAlerts([]);
      setAlertError(null);
      return () => {
        active = false;
      };
    }
    api.getMerchantAlerts(merchant.merchant_id).then(
      (response) => active && setAlerts(response.items.slice(0, 3)),
      (error: unknown) => active && setAlertError(error instanceof Error ? error.message : 'Merchant alerts are unavailable.'),
    );
    return () => {
      active = false;
    };
  }, [merchant?.merchant_id]);

  const counts = useMemo(() => {
    const safeResults = history.filter((record) =>
      record.type === 'communication' && (record.result as CommunicationResponse).message_status === 'SAFE',
    ).length;
    const elevatedResults = history.filter((record) =>
      ['MEDIUM', 'HIGH', 'CRITICAL', 'SUSPICIOUS', 'MISMATCH', 'FLAGGED_FOR_REVIEW'].includes(record.riskLevel.toUpperCase()),
    ).length;
    const validatedUpis = new Set(
      history.flatMap((record) => {
        if (record.type !== 'communication') return [];
        const result = record.result as CommunicationResponse;
        return (result.details?.upi_reputations || [])
          .filter((item) => item.validated_reports > 0)
          .map((item) => item.upi_id.toLowerCase());
      }),
    ).size;
    return { safeResults, elevatedResults, validatedUpis };
  }, [history]);

  const recent = history.slice(0, 3);

  return (
    <AppScreen>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <View>
          <Text style={{ color: colors.primary, fontWeight: '900', letterSpacing: 2, fontSize: 12 }}>PAYSHIELD AI</Text>
          <Text style={{ color: colors.muted, fontSize: 12, marginTop: 4 }}>Your Intelligent UPI Security Layer</Text>
        </View>
        <Badge label={connection === 'online' ? 'BACKEND ONLINE' : connection === 'offline' ? 'BACKEND OFFLINE' : 'CONNECTING'} tone={connection === 'online' ? 'safe' : connection === 'offline' ? 'warning' : 'neutral'} />
      </View>

      <Panel style={{ padding: 20, overflow: 'hidden' }}>
        <View style={{ position: 'absolute', right: -24, top: -34, width: 150, height: 150, borderRadius: 75, backgroundColor: colors.cyanWash }} />
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 13 }}>
          <View style={{ width: 48, height: 48, borderRadius: 16, backgroundColor: colors.cyanWash, alignItems: 'center', justifyContent: 'center' }}>
            {icon('shield-checkmark', colors.primary, 26)}
          </View>
          <View style={{ flex: 1 }}>
            <Text style={{ color: colors.text, fontWeight: '800', fontSize: 17 }}>Protection overview</Text>
            <Text style={{ color: colors.muted, fontSize: 12, marginTop: 4 }}>Connected analysis, not a payment app</Text>
          </View>
        </View>
        <View style={{ flexDirection: 'row', gap: 9, marginTop: 8 }}>
          <StatCard label="Analyses on device" value={history.length} icon={icon('scan-outline', colors.primary, 16)} />
          <StatCard label="SAFE messages" value={counts.safeResults} tone="safe" icon={icon('checkmark-circle-outline', colors.safe, 16)} />
          <StatCard label="Elevated results" value={counts.elevatedResults} tone="warning" icon={icon('alert-circle-outline', colors.warning, 16)} />
        </View>
        <Text style={{ color: colors.muted, fontSize: 10 }}>UPIs with validated reports in saved responses: {counts.validatedUpis}. A risk score is not a fraud verdict.</Text>
        <Notice title="DEMO ONLY" tone="warning">No money is moved. Results appear only after the backend analyzes your submitted sample.</Notice>
      </Panel>

      <SectionTitle title="Security modules" action={<LinkButton title="View all" onPress={() => navigation.navigate('Security')} />} />
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 11 }}>
        <ModuleTile title="Communication Shield" description="Check suspicious messages and links." iconName="chatbubble-ellipses-outline" tag="Analyze text" onPress={() => navigation.navigate('Communication')} />
        <ModuleTile title="Transaction Security" description="Assess a sample transaction before action." iconName="git-branch-outline" tag="Assess risk" accent={colors.violet} onPress={() => navigation.navigate('Transaction')} />
        <ModuleTile title="Payment Screenshot" description="Compare screenshot details with a demo record." iconName="image-outline" tag="Inspect image" accent={colors.warning} onPress={() => navigation.navigate('Screenshot')} />
        <ModuleTile title="Merchant Protection" description="Create demo orders and verify sample payments." iconName="storefront-outline" tag="Open merchant" accent={colors.safe} onPress={() => navigation.navigate('Merchant')} />
      </View>

      <SectionTitle title="Connected intelligence" />
      <Panel style={{ flexDirection: 'row', alignItems: 'center' }}>
        {icon('git-network-outline', colors.primary, 24)}
        <View style={{ flex: 1 }}>
          <Text style={{ color: colors.text, fontSize: 14, fontWeight: '800' }}>One shared evidence layer</Text>
          <Text style={{ color: colors.muted, fontSize: 12, lineHeight: 18, marginTop: 3 }}>A communication signal can inform a later transaction assessment.</Text>
        </View>
        <LinkButton title="Explore" onPress={() => navigation.navigate('Intelligence')} />
      </Panel>
      <Panel style={{ flexDirection: 'row', alignItems: 'center' }}>
        {icon('sparkles-outline', colors.violet, 23)}
        <View style={{ flex: 1 }}>
          <Text style={{ color: colors.text, fontSize: 14, fontWeight: '800' }}>Understand your results</Text>
          <Text style={{ color: colors.muted, fontSize: 12, marginTop: 3 }}>Grounded explanations from actual saved analysis responses.</Text>
        </View>
        <LinkButton title="Ask" onPress={() => navigation.navigate('Agent')} />
      </Panel>

      <SectionTitle title="Recent security alerts" action={<LinkButton title="Merchant view" onPress={() => navigation.navigate('Merchant')} />} />
      {alerts.length ? alerts.map((alert) => (
        <Panel key={alert.alert_id} style={{ gap: 7 }}>
          <View style={{ flexDirection: 'row', justifyContent: 'space-between', gap: 8 }}>
            <Text style={{ color: colors.text, fontWeight: '800', fontSize: 12, flex: 1 }}>{alert.alert_type}</Text>
            <Badge label={alert.severity} tone={toneForStatus(alert.severity)} />
          </View>
          <Text style={{ color: colors.muted, fontSize: 11, lineHeight: 16 }}>{alert.message}</Text>
          <Text style={{ color: colors.muted, fontSize: 10 }}>{new Date(alert.created_at).toLocaleString()}</Text>
        </Panel>
      )) : (
        <Panel>
          <Text style={{ color: colors.muted, fontSize: 12, lineHeight: 18 }}>
            {alertError ? `Merchant alert feed unavailable: ${alertError}` : merchant ? 'The backend returned no merchant alerts.' : 'Register a demo merchant to connect its backend alert feed.'}
          </Text>
        </Panel>
      )}

      <SectionTitle title="Recent analysis" action={<LinkButton title="History" onPress={() => navigation.navigate('History')} />} />
      {recent.length ? recent.map((record) => (
        <Pressable key={record.id} onPress={() => navigation.navigate(record.type === 'communication' ? 'Communication' : record.type === 'transaction' ? 'Transaction' : 'Screenshot')}>
          <Panel style={{ flexDirection: 'row', alignItems: 'center', paddingVertical: 13 }}>
            <View style={{ flex: 1, gap: 4 }}>
              <Text style={{ color: colors.text, fontWeight: '700', fontSize: 13 }}>{record.title}</Text>
              <Text style={{ color: colors.muted, fontSize: 11 }}>{new Date(record.createdAt).toLocaleString()}</Text>
            </View>
            {record.riskScore !== null ? <Text style={{ color: colors.text, fontWeight: '800', marginRight: 9 }}>{record.riskScore}</Text> : null}
            <Badge label={record.riskLevel} tone={riskOf(record)} />
          </Panel>
        </Pressable>
      )) : (
        <Panel>
          <EmptyState title="Your first result starts here" description="Run any module with a sample or your own test data. Only backend results are saved to this device." icon={icon('sparkles-outline')} />
        </Panel>
      )}
    </AppScreen>
  );
}

export function SecurityScreen() {
  const navigation = useRootNavigation();
  return (
    <AppScreen>
      <ScreenTitle eyebrow="Protection suite" title="Security center" subtitle="Four focused checks. No payments are initiated." />
      <ModuleTile title="Communication Shield" description="Analyze SMS, WhatsApp text, UPI IDs and URLs." iconName="chatbubble-ellipses-outline" tag="Open analyzer" onPress={() => navigation.navigate('Communication')} />
      <ModuleTile title="Transaction Security" description="Get a backend risk assessment from sample transaction details." iconName="swap-horizontal-outline" tag="Assess transaction" accent={colors.violet} onPress={() => navigation.navigate('Transaction')} />
      <ModuleTile title="Fake Payment Verification" description="Upload an image and compare it with a trusted demo payment record." iconName="image-outline" tag="Check screenshot" accent={colors.warning} onPress={() => navigation.navigate('Screenshot')} />
      <ModuleTile title="Merchant Protection" description="Create a demo order, simulate a payment and review alerts." iconName="storefront-outline" tag="Merchant demo" accent={colors.safe} onPress={() => navigation.navigate('Merchant')} />
      <Panel>
        <SectionTitle title="How to try the demo" />
        <BulletList items={[
          'Paste a sample message and inspect the backend response.',
          'Submit a sample sender, receiver and amount to the transaction API.',
          'Register a demo merchant, create an order and use a simulated payment scenario.',
        ]} />
      </Panel>
    </AppScreen>
  );
}

function IndicatorRow({ value, label, detail }: { value: string; label: string; detail?: string }) {
  return (
    <View style={{ borderBottomWidth: 1, borderBottomColor: colors.border, paddingVertical: 11, gap: 5 }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
        <Text style={{ color: colors.text, flex: 1, fontWeight: '700', fontSize: 13 }}>{value}</Text>
        <Badge label={label} tone={toneForStatus(label)} />
      </View>
      {detail ? <Text style={{ color: colors.muted, fontSize: 11, lineHeight: 16 }}>{detail}</Text> : null}
    </View>
  );
}

export function IntelligenceScreen() {
  const { history } = useAppData();
  const communicationRecords = history.filter((item) => item.type === 'communication');
  const extractedUpi = communicationRecords.flatMap((record) => {
    const result = record.result as CommunicationResponse;
    return result.extracted_upi_ids.map((value) => ({
      value,
      reputation: result.details?.upi_reputations?.find((item) => item.upi_id.toLowerCase() === value.toLowerCase()),
    }));
  });
  const extractedUrls = communicationRecords.flatMap((record) => {
    const result = record.result as CommunicationResponse;
    return result.extracted_urls.map((value) => ({
      value,
      analysis: result.details?.url_analyses?.find((item) => item.url === value),
    }));
  });
  const uniqueUpi = [...new Map(extractedUpi.map((item) => [item.value.toLowerCase(), item])).values()];
  const uniqueUrls = [...new Map(extractedUrls.map((item) => [item.value, item])).values()];

  return (
    <AppScreen>
      <ScreenTitle eyebrow="Shared evidence" title="Fraud Intelligence" subtitle="Evidence is a signal to investigate, not a verdict by itself." />
      <Panel>
        <SectionTitle title="Signal flow" />
        {[
          ['chatbubble-ellipses-outline', 'Communication detection', 'Extracted indicators are submitted when the backend policy allows.'],
          ['git-network-outline', 'Shared Fraud Intelligence', 'Evidence status distinguishes reports from validated findings.'],
          ['swap-horizontal-outline', 'Transaction risk engine', 'Receiver intelligence can contribute to transaction reasons and score.'],
          ['shield-checkmark-outline', 'Risk assessment', 'The backend returns a score and recommendation for that request.'],
        ].map(([iconName, title, caption], index) => (
          <View key={title} style={{ flexDirection: 'row', alignItems: 'flex-start', gap: 12 }}>
            <View style={{ width: 34, height: 34, borderRadius: 12, backgroundColor: colors.cyanWash, justifyContent: 'center', alignItems: 'center' }}>
              {icon(iconName as keyof typeof Ionicons.glyphMap, colors.primary, 17)}
            </View>
            <View style={{ flex: 1, paddingTop: 1 }}>
              <Text style={{ color: colors.text, fontWeight: '800', fontSize: 13 }}>{title}</Text>
              <Text style={{ color: colors.muted, fontSize: 11, lineHeight: 16, marginTop: 3 }}>{caption}</Text>
            </View>
            {index < 3 ? <Text style={{ color: colors.primary, fontSize: 17 }}>↓</Text> : null}
          </View>
        ))}
      </Panel>

      <Notice title="Evidence policy" tone="warning">
        UNVERIFIED and REPORTED are not confirmed fraud. Only the backend's VALIDATED status represents validated evidence; REJECTED evidence must not be used as an adverse signal.
      </Notice>

      <Panel>
        <SectionTitle title="Evidence status guide" />
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>
          <Badge label="UNVERIFIED" tone="warning" />
          <Badge label="REPORTED" tone="warning" />
          <Badge label="VALIDATED" tone="safe" />
          <Badge label="REJECTED" tone="neutral" />
        </View>
        <Text style={{ color: colors.muted, fontSize: 11, lineHeight: 16 }}>These are policy labels, not records for a specific indicator. The backend does not expose a global indicator feed to this app.</Text>
      </Panel>

      <Panel>
        <SectionTitle title="UPI IDs from saved analyses" />
        {uniqueUpi.length ? uniqueUpi.map((item) => (
          <IndicatorRow
            key={item.value}
            value={item.value}
            label={item.reputation?.status || 'STATUS NOT RETURNED'}
            detail={item.reputation ? `${item.reputation.validated_reports} validated · ${item.reputation.unverified_reports} unverified · ${item.reputation.source}` : 'Extracted by the backend; this response did not include a reputation status.'}
          />
        )) : <Text style={{ color: colors.muted, fontSize: 12 }}>No UPI IDs have been returned in locally saved communication analyses.</Text>}
      </Panel>

      <Panel>
        <SectionTitle title="URLs from saved analyses" />
        {uniqueUrls.length ? uniqueUrls.map((item) => (
          <IndicatorRow
            key={item.value}
            value={item.value}
            label={item.analysis ? (item.analysis.is_suspicious ? 'SUSPICIOUS' : 'NOT FLAGGED') : 'ANALYSIS NOT RETURNED'}
            detail={item.analysis?.reasons.join(' · ') || item.analysis?.hostname || 'No URL-analysis details were returned.'}
          />
        )) : <Text style={{ color: colors.muted, fontSize: 12 }}>No URLs have been returned in locally saved communication analyses.</Text>}
      </Panel>

      <Panel>
        <SectionTitle title="Coverage and limits" />
        <BulletList items={[
          'The backend has no global indicator-list API. This screen shows only actual indicator details returned with analyses saved on this device.',
          'The transaction response returns an intelligence status and reasons, but not the individual communication-originated signals.',
          'Merchant reports are accepted by the merchant API, but there is no cross-merchant report feed for this screen.',
        ]} />
      </Panel>
    </AppScreen>
  );
}

interface ChatMessage {
  id: string;
  role: 'assistant' | 'user';
  text: string;
  createdAt: string;
}

function explainFromResults(question: string, records: AnalysisRecord[]): string {
  const lower = question.toLowerCase();
  if (lower.includes('intelligence') || lower.includes('unverified') || lower.includes('evidence')) {
    return 'Fraud Intelligence shares indicators across supported backend modules. UNVERIFIED and REPORTED mean a signal needs review; they are not proof of fraud. The current mobile app cannot query the full shared indicator database because the backend does not expose a listing endpoint.';
  }
  const requestedType = lower.includes('screenshot') || lower.includes('image') || lower.includes('payment screenshot')
    ? 'screenshot'
    : lower.includes('transaction') || lower.includes('risk score')
      ? 'transaction'
      : lower.includes('upi') || lower.includes('message') || lower.includes('url') || lower.includes('link')
        ? 'communication'
        : null;
  const latest = requestedType ? records.find((item) => item.type === requestedType) : records[0];
  if (!latest) return 'No matching backend analysis is saved on this device yet. Run the relevant communication, transaction, or screenshot analysis first. I will not invent a result.';
  if (latest.type === 'communication') {
    const result = latest.result as CommunicationResponse;
    if (lower.includes('upi') || lower.includes('safe')) {
      const reputation = result.details?.upi_reputations?.[0];
      if (reputation) {
        return `The backend returned reputation status ${reputation.status} for ${reputation.upi_id}: ${reputation.validated_reports} validated reports and ${reputation.unverified_reports} unverified reports. This response does not itself say that the UPI ID is safe or fraudulent.`;
      }
      return `The latest communication analysis extracted ${result.extracted_upi_ids.join(', ') || 'no UPI ID'}. It did not return a UPI reputation record, so I cannot label the ID safe or fraudulent.`;
    }
    if (lower.includes('url') || lower.includes('link')) {
      const url = result.details?.url_analyses?.[0];
      if (url) return `The backend analyzed ${url.url} and marked it ${url.is_suspicious ? 'suspicious' : 'not suspicious'}. Reasons returned: ${url.reasons.join('; ') || 'none'}.`;
    }
    if (lower.includes('next') || lower.includes('recommend')) {
      return `The backend recommendation for the latest communication result is ${result.recommended_action}. Its risk level is ${result.risk_level}, with score ${result.risk_score}/100.`;
    }
    return `The latest communication analysis returned ${result.message_status} with risk level ${result.risk_level} and score ${result.risk_score}/100. Backend reasons: ${result.risk_reasons.join('; ') || 'none were returned'}. Recommended action: ${result.recommended_action}.`;
  }
  if (latest.type === 'transaction') {
    const result = latest.result as TransactionAssessmentResponse;
    if (lower.includes('next') || lower.includes('recommend')) return `The backend recommendation is ${result.recommended_action}. The assessment returned ${result.risk_level} at ${result.risk_score}/100.`;
    return `The latest transaction assessment returned ${result.risk_level} at ${result.risk_score}/100. The backend reasons were: ${result.reasons.join('; ') || 'none were returned'}. Recommendation: ${result.recommended_action}. This is a risk assessment, not confirmation that a payment occurred.`;
  }
  const result = latest.result as ScreenshotVerificationResponse;
  return `The screenshot API returned ${result.verification_status}: ${result.message}. ${result.image_security ? `Image-security score: ${result.image_security.risk_score}/100 (${result.image_security.risk_level}).` : ''} A screenshot comparison is not independent proof of bank settlement.`;
}

export function AgentScreen() {
  const { history } = useAppData();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(true);
  const [saveError, setSaveError] = useState<string | null>(null);

  useEffect(() => {
    AsyncStorage.getItem('payshield.agentMessages')
      .then((raw) => {
        if (raw) {
          const parsed: unknown = JSON.parse(raw);
          if (!Array.isArray(parsed) || !parsed.every((item) => typeof item === 'object' && item !== null && 'text' in item && 'role' in item)) {
            throw new Error('Saved assistant conversation has an unsupported format.');
          }
          setMessages(parsed as ChatMessage[]);
        }
      })
      .catch((error: unknown) => setSaveError(error instanceof Error ? error.message : 'Unable to load saved chat.'))
      .finally(() => setLoading(false));
  }, []);

  async function sendQuestion(text = question) {
    const trimmed = text.trim();
    if (!trimmed) return;
    const now = new Date().toISOString();
    const next = [
      ...messages,
      { id: `${Date.now()}-user`, role: 'user' as const, text: trimmed, createdAt: now },
      { id: `${Date.now()}-assistant`, role: 'assistant' as const, text: explainFromResults(trimmed, history), createdAt: now },
    ].slice(-60);
    setMessages(next);
    setQuestion('');
    setSaveError(null);
    try {
      await AsyncStorage.setItem('payshield.agentMessages', JSON.stringify(next));
    } catch (error) {
      setSaveError(error instanceof Error ? error.message : 'The reply is shown but could not be saved.');
    }
  }

  const suggested = ['Explain my risk score', 'Is this UPI ID safe?', 'Is this screenshot genuine?', 'What does UNVERIFIED mean?'];

  return (
    <AppScreen>
      <ScreenTitle eyebrow="Grounded demo assistant" title="PayShield AI Agent" subtitle="Ask about results actually returned by this device's backend analyses." />
      <Notice title="Not connected to an AI model" tone="warning">
        There is no agent API in the backend. Replies here are deterministic summaries of saved backend fields, not generated by an external AI service.
      </Notice>
      {history.length ? <Panel style={{ flexDirection: 'row', alignItems: 'center' }}>
        {icon('document-text-outline', colors.primary, 20)}
        <Text style={{ color: colors.muted, flex: 1, fontSize: 12, lineHeight: 18 }}>Using {history.length} saved analysis result{history.length === 1 ? '' : 's'} from this device. No records are invented.</Text>
        <Badge label={history[0].riskLevel} tone={toneForStatus(history[0].riskLevel)} />
      </Panel> : null}
      {!messages.length ? (
        <Panel>
          <EmptyState title="Ask about a real result" description="Run an analysis first, or ask what shared evidence statuses mean." icon={icon('sparkles-outline', colors.primary, 24)} />
          {suggested.map((item) => <Pressable key={item} onPress={() => void sendQuestion(item)} style={{ padding: 12, borderRadius: radius.sm, backgroundColor: colors.surface }}>
            <Text style={{ color: colors.primary, fontSize: 12, fontWeight: '700' }}>{item}  ›</Text>
          </Pressable>)}
        </Panel>
      ) : (
        <Panel>
          <SectionTitle title="Conversation" action={<LinkButton title="Clear" onPress={() => {
            setMessages([]);
            void AsyncStorage.removeItem('payshield.agentMessages').catch((error: unknown) => setSaveError(error instanceof Error ? error.message : 'Unable to clear conversation.'));
          }} />} />
          {messages.map((message) => (
            <View key={message.id} style={{ alignSelf: message.role === 'user' ? 'flex-end' : 'flex-start', maxWidth: '92%', backgroundColor: message.role === 'user' ? '#123548' : colors.surface, borderRadius: 16, padding: 12, gap: 5 }}>
              <Text style={{ color: message.role === 'user' ? colors.primary : colors.muted, fontSize: 9, fontWeight: '800', letterSpacing: 1 }}>{message.role === 'user' ? 'YOU' : 'GROUNDED DEMO EXPLANATION'}</Text>
              <Text style={{ color: colors.text, fontSize: 13, lineHeight: 19 }}>{message.text}</Text>
            </View>
          ))}
          {loading ? <Text style={{ color: colors.muted, fontSize: 11 }}>Loading saved conversation...</Text> : null}
        </Panel>
      )}
      {saveError ? <Notice tone="danger">{saveError}</Notice> : null}
      <Panel>
        <Text style={{ color: colors.text, fontWeight: '800', fontSize: 14 }}>Suggested questions</Text>
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>
          {suggested.map((item) => <Pressable key={item} onPress={() => void sendQuestion(item)} style={{ paddingVertical: 8, paddingHorizontal: 10, backgroundColor: colors.surface, borderRadius: radius.pill }}>
            <Text style={{ color: colors.primary, fontSize: 11, fontWeight: '700' }}>{item}</Text>
          </Pressable>)}
        </View>
        <View style={{ flexDirection: 'row', gap: 9 }}>
          <View style={{ flex: 1, borderWidth: 1, borderColor: colors.border, borderRadius: radius.sm, backgroundColor: colors.background, paddingHorizontal: 12 }}>
            <TextInput value={question} onChangeText={setQuestion} placeholder="Ask about your latest result..." placeholderTextColor={colors.muted} style={{ minHeight: 46, color: colors.text, fontSize: 13 }} returnKeyType="send" onSubmitEditing={() => void sendQuestion()} />
          </View>
          <Pressable accessibilityRole="button" onPress={() => void sendQuestion()} style={{ width: 48, height: 48, borderRadius: radius.sm, backgroundColor: colors.primary, alignItems: 'center', justifyContent: 'center' }}>
            {icon('send', colors.background, 19)}
          </Pressable>
        </View>
      </Panel>
    </AppScreen>
  );
}

export function SettingsScreen() {
  const navigation = useRootNavigation();
  const {
    history,
    clearHistory,
    merchant,
    language,
    setLanguage,
    accessibleMode,
    setAccessibleMode,
    consentAccepted,
    setConsentAccepted,
    resetLocalData,
  } = useAppData();
  const [baseUrl, setBaseUrl] = useState('');
  const [status, setStatus] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getApiBaseUrl().then(setBaseUrl).catch((cause: unknown) => setError(cause instanceof Error ? cause.message : 'Unable to load API URL.'));
  }, []);

  async function saveUrl() {
    setBusy(true);
    setError(null);
    setStatus(null);
    try {
      await saveApiBaseUrl(baseUrl);
      setStatus(`Saved API base URL: ${await getApiBaseUrl()}`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not save API URL.');
    } finally {
      setBusy(false);
    }
  }

  async function checkConnection() {
    setBusy(true);
    setError(null);
    setStatus(null);
    try {
      const health = await api.health();
      setStatus(`Backend reachable (${health.status}).`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Backend connection failed.');
    } finally {
      setBusy(false);
    }
  }

  async function clearSavedHistory() {
    setError(null);
    setStatus(null);
    try {
      await clearHistory();
      setStatus('Local analysis history cleared.');
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to clear local history.');
    }
  }

  function withdrawConsent() {
    Alert.alert(
      translate(language, 'settings', 'withdrawConsent'),
      translate(language, 'settings', 'withdrawHint'),
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Withdraw and delete',
          style: 'destructive',
          onPress: () => {
            void (async () => {
              try {
                await setConsentAccepted(false);
                await resetLocalData();
                navigation.getParent()?.dispatch(CommonActions.reset({ index: 0, routes: [{ name: 'Welcome' }] }));
              } catch (cause) {
                setError(cause instanceof Error ? cause.message : 'Could not withdraw consent and delete local data.');
              }
            })();
          },
        },
      ],
    );
  }

  return (
    <AppScreen>
      <ScreenTitle eyebrow="Preferences" title="Settings & About" subtitle="Configure this demo for your emulator or development device." />
      <Panel>
        <SectionTitle title={translate(language, 'settings', 'language')} />
        <View accessibilityRole="radiogroup" style={{ flexDirection: 'row', gap: 8 }}>
          {([
            ['en', 'English'],
            ['te', 'తెలుగు'],
            ['hi', 'हिन्दी'],
          ] as const).map(([code, label]) => (
            <Pressable
              key={code}
              accessibilityRole="radio"
              accessibilityState={{ selected: language === code }}
              onPress={() => void setLanguage(code as AppLanguage).catch((cause: unknown) => setError(cause instanceof Error ? cause.message : 'Could not save language.'))}
              style={{ minHeight: 52, flex: 1, alignItems: 'center', justifyContent: 'center', borderRadius: radius.sm, borderWidth: 1, borderColor: language === code ? colors.primary : colors.border, backgroundColor: language === code ? colors.cyanWash : colors.surface }}
            >
              <Text style={{ color: language === code ? colors.primary : colors.text, fontWeight: '800' }}>{label}</Text>
            </Pressable>
          ))}
        </View>
      </Panel>
      <Panel>
        <SectionTitle title={translate(language, 'settings', 'accessibility')} />
        <Pressable
          accessibilityRole="switch"
          accessibilityState={{ checked: accessibleMode }}
          accessibilityLabel={translate(language, 'settings', 'accessibilityMode')}
          onPress={() => void setAccessibleMode(!accessibleMode).catch((cause: unknown) => setError(cause instanceof Error ? cause.message : 'Could not save accessibility setting.'))}
          style={{ minHeight: 56, flexDirection: 'row', alignItems: 'center', gap: 12, padding: 12, borderRadius: radius.sm, backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border }}
        >
          <Ionicons name={accessibleMode ? 'checkmark-circle' : 'ellipse-outline'} size={24} color={accessibleMode ? colors.primary : colors.muted} />
          <View style={{ flex: 1 }}>
            <Text style={{ color: colors.text, fontWeight: '800' }}>{translate(language, 'settings', 'accessibilityMode')}</Text>
            <Text style={{ color: colors.muted, fontSize: 11, lineHeight: 16, marginTop: 3 }}>{translate(language, 'settings', 'accessibilityHint')}</Text>
          </View>
        </Pressable>
      </Panel>
      <Panel>
        <SectionTitle title={translate(language, 'settings', 'consent')} />
        <Notice title={translate(language, 'settings', 'consent')} tone={consentAccepted ? 'success' : 'warning'}>
          {consentAccepted ? translate(language, 'settings', 'consentAccepted') : translate(language, 'welcome', 'privacyRequired')}
        </Notice>
        {consentAccepted ? (
          <PrimaryButton title={translate(language, 'settings', 'withdrawConsent')} onPress={withdrawConsent} variant="danger" />
        ) : null}
      </Panel>
      <Panel>
        <SectionTitle title="Backend connection" />
        <Text style={{ color: colors.muted, fontSize: 12, lineHeight: 18 }}>
          Android emulator default: http://10.0.2.2:8000. For a physical phone, use your computer's reachable LAN address.
        </Text>
        <View style={{ gap: 8 }}>
          <Text style={{ color: colors.text, fontSize: 12, fontWeight: '700' }}>API base URL</Text>
          <TextInput value={baseUrl} onChangeText={setBaseUrl} autoCapitalize="none" autoCorrect={false} keyboardType="url" placeholder="http://10.0.2.2:8000" placeholderTextColor={colors.muted} style={{ minHeight: 48, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.background, borderRadius: radius.sm, color: colors.text, paddingHorizontal: 12 }} />
        </View>
        <PrimaryButton title="Save API URL" onPress={() => void saveUrl()} busy={busy} />
        <PrimaryButton title="Test backend connection" onPress={() => void checkConnection()} variant="secondary" busy={busy} icon={icon('pulse-outline', colors.primary, 17)} />
        {status ? <Notice title="Connection status" tone="success">{status}</Notice> : null}
        {error ? <Notice tone="danger">{error}</Notice> : null}
      </Panel>
      <Panel>
        <SectionTitle title="Demo profile" />
        <Text style={{ color: colors.muted, fontSize: 12, lineHeight: 19 }}>
          {merchant ? `Connected demo merchant: ${merchant.shop_name} (${merchant.merchant_id}).` : 'No demo merchant is registered on this device yet.'}
          {'\n'}Merchant identity is stored locally for this demonstration; it is not account authentication.
        </Text>
      </Panel>
      <Panel>
        <SectionTitle title="Privacy & safety" />
        <BulletList items={[
          'No UPI transfers or real-money payments are initiated.',
          'Analysis history is stored locally on this device and can be cleared below.',
          'Sample messages are sent to the configured backend only when you tap Analyze.',
          'A screenshot match is not independent proof of bank settlement.',
        ]} />
      </Panel>
      <Panel>
        <SectionTitle title="About PayShield AI" />
        <Text style={{ color: colors.text, fontWeight: '800', fontSize: 16 }}>Your Intelligent UPI Security Layer</Text>
        <Text style={{ color: colors.muted, fontSize: 12, lineHeight: 19 }}>
          A standalone security demonstration that connects communication analysis, transaction risk, screenshot inspection and merchant protection.
        </Text>
        <Text style={{ color: colors.muted, fontSize: 11 }}>Backend: FastAPI · Mobile: Expo React Native · Version 1.0 demo</Text>
      </Panel>
      <Panel>
        <SectionTitle title="On-device data" />
        <Text style={{ color: colors.muted, fontSize: 12 }}>Saved analyses: {history.length}</Text>
        <PrimaryButton title="Clear analysis history" onPress={() => void clearSavedHistory()} variant="danger" />
        {status?.includes('cleared') ? <Notice tone="success">{status}</Notice> : null}
      </Panel>
    </AppScreen>
  );
}
