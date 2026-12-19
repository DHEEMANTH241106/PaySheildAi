import { useMemo, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { AppScreen, Badge, BulletList, EmptyState, Panel, ScreenTitle, toneForStatus } from '../components/UI';
import { useAppData } from '../state/AppData';
import { colors, radius } from '../theme';
import type { AnalysisRecord, CommunicationResponse, ScreenshotVerificationResponse, TransactionAssessmentResponse } from '../types/api';

type Filter = 'ALL' | 'LOW_SAFE' | 'SUSPICIOUS' | 'CRITICAL';

function matchesFilter(record: AnalysisRecord, filter: Filter): boolean {
  if (filter === 'ALL') return true;
  const level = record.riskLevel.toUpperCase();
  if (filter === 'LOW_SAFE') return ['LOW', 'SAFE', 'VERIFIED', 'MATCHED_TO_RECORD'].includes(level);
  if (filter === 'CRITICAL') return level === 'CRITICAL';
  return ['MEDIUM', 'HIGH', 'SUSPICIOUS', 'FLAGGED_FOR_REVIEW', 'MISMATCH'].includes(level);
}

export function HistoryScreen() {
  const { history } = useAppData();
  const [filter, setFilter] = useState<Filter>('ALL');
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const visible = useMemo(() => history.filter((record) => matchesFilter(record, filter)), [history, filter]);
  const filters: Filter[] = ['ALL', 'LOW_SAFE', 'SUSPICIOUS', 'CRITICAL'];
  const filterLabels: Record<Filter, string> = { ALL: 'ALL', LOW_SAFE: 'LOW / SAFE', SUSPICIOUS: 'SUSPICIOUS', CRITICAL: 'CRITICAL' };

  function recordDetails(record: AnalysisRecord): string[] {
    if (record.type === 'communication') {
      const result = record.result as CommunicationResponse;
      return result.risk_reasons;
    }
    if (record.type === 'transaction') {
      const result = record.result as TransactionAssessmentResponse;
      return result.reasons;
    }
    const result = record.result as ScreenshotVerificationResponse;
    return [result.message, ...(result.mismatched_fields || []).map((field) => `Mismatched field: ${field}`)];
  }

  return (
    <AppScreen>
      <ScreenTitle eyebrow="On this device" title="Analysis history" subtitle="Only backend results saved by this app are shown. No historical records are fabricated." />
      <View style={{ flexDirection: 'row', gap: 7 }}>
        {filters.map((item) => {
          const selected = filter === item;
          return (
            <Pressable key={item} onPress={() => setFilter(item)} style={{ paddingVertical: 9, paddingHorizontal: 12, borderRadius: radius.pill, backgroundColor: selected ? colors.cyanWash : colors.card, borderWidth: 1, borderColor: selected ? colors.primary : colors.border }}>
              <Text style={{ color: selected ? colors.primary : colors.muted, fontSize: 10, fontWeight: '800' }}>{filterLabels[item]}</Text>
            </Pressable>
          );
        })}
      </View>
      {visible.length ? visible.map((record) => (
        <Pressable key={record.id} onPress={() => setSelectedId((current) => current === record.id ? null : record.id)}>
          <Panel>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
              <View style={{ width: 42, height: 42, borderRadius: 14, backgroundColor: colors.surface, alignItems: 'center', justifyContent: 'center' }}>
                <Ionicons name={record.type === 'communication' ? 'chatbubble-ellipses-outline' : record.type === 'transaction' ? 'swap-horizontal-outline' : 'image-outline'} color={colors.primary} size={20} />
              </View>
              <View style={{ flex: 1, gap: 4 }}>
                <Text style={{ color: colors.text, fontWeight: '800', fontSize: 13 }}>{record.title}</Text>
                <Text style={{ color: colors.muted, fontSize: 10 }}>{new Date(record.createdAt).toLocaleString()}</Text>
              </View>
              {record.riskScore !== null ? <Text style={{ color: colors.text, fontWeight: '800', marginRight: 2 }}>{record.riskScore}</Text> : null}
              <Badge label={record.riskLevel} tone={toneForStatus(record.riskLevel)} />
            </View>
            {selectedId === record.id ? <View style={{ paddingTop: 10, gap: 9 }}>
              <Text style={{ color: colors.muted, fontSize: 11 }}>Saved backend response details</Text>
              <BulletList items={recordDetails(record)} empty="No reasons were returned by the backend." />
              {record.riskScore !== null ? <Text style={{ color: colors.text, fontSize: 12, fontWeight: '700' }}>Risk score: {record.riskScore}/100</Text> : null}
            </View> : null}
          </Panel>
        </Pressable>
      )) : (
        <Panel>
          <EmptyState title={history.length ? 'No matching results' : 'No saved analyses yet'} description={history.length ? 'Try another filter.' : 'Run a module to save the real backend response locally.'} icon={<Ionicons name="time-outline" color={colors.primary} size={24} />} />
        </Panel>
      )}
      <Text style={{ color: colors.muted, fontSize: 11, textAlign: 'center', lineHeight: 17 }}>
        The backend does not expose a general analysis-history API. This list is private to the current app installation.
      </Text>
    </AppScreen>
  );
}
