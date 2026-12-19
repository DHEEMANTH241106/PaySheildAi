import type { PropsWithChildren, ReactNode } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, TextInput, View, type TextInputProps, type ViewStyle } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { LinearGradient } from 'expo-linear-gradient';
import Svg, { Circle } from 'react-native-svg';
import { colors, radius, spacing } from '../theme';
import { useAppData } from '../state/AppData';
import { translate } from '../i18n';

export function AppScreen({ children, scroll = true, contentStyle }: PropsWithChildren<{ scroll?: boolean; contentStyle?: ViewStyle }>) {
  const content = scroll ? (
    <ScrollView contentContainerStyle={[styles.screenContent, contentStyle]} keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
      {children}
    </ScrollView>
  ) : (
    <View style={[styles.screenContent, { flex: 1 }, contentStyle]}>{children}</View>
  );
  return (
    <LinearGradient colors={['#101C30', colors.background, colors.background]} locations={[0, 0.32, 1]} style={styles.gradient}>
      <SafeAreaView style={styles.safeArea} edges={['top', 'left', 'right']}>{content}</SafeAreaView>
    </LinearGradient>
  );
}

export function ScreenTitle({ eyebrow, title, subtitle, right }: { eyebrow?: string; title: string; subtitle?: string; right?: ReactNode }) {
  return (
    <View style={styles.titleRow}>
      <View style={{ flex: 1 }}>
        {eyebrow ? <Text style={styles.eyebrow}>{eyebrow.toUpperCase()}</Text> : null}
        <Text style={styles.screenTitle}>{title}</Text>
        {subtitle ? <Text style={styles.subtitle}>{subtitle}</Text> : null}
      </View>
      {right}
    </View>
  );
}

export function Panel({ children, style }: PropsWithChildren<{ style?: ViewStyle }>) {
  return <View style={[styles.panel, style]}>{children}</View>;
}

export function SectionTitle({ title, action }: { title: string; action?: ReactNode }) {
  return (
    <View style={styles.sectionRow}>
      <Text style={styles.sectionTitle}>{title}</Text>
      {action}
    </View>
  );
}

export function PrimaryButton({
  title,
  onPress,
  icon,
  variant = 'primary',
  busy = false,
  disabled = false,
}: {
  title: string;
  onPress: () => void;
  icon?: ReactNode;
  variant?: 'primary' | 'secondary' | 'danger';
  busy?: boolean;
  disabled?: boolean;
}) {
  const { accessibleMode } = useAppData();
  const background = variant === 'primary' ? colors.primary : variant === 'danger' ? colors.danger : colors.surface;
  const foreground = variant === 'primary' ? colors.background : colors.text;
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={title}
      onPress={onPress}
      disabled={disabled || busy}
      style={({ pressed }) => [
        styles.button,
        accessibleMode && { minHeight: 60, paddingVertical: 14 },
        { backgroundColor: background, opacity: disabled || busy ? 0.55 : pressed ? 0.78 : 1 },
      ]}
    >
      {busy ? <ActivityIndicator color={foreground} /> : icon}
      <Text style={[styles.buttonText, { color: foreground }]}>{busy ? 'Working...' : title}</Text>
    </Pressable>
  );
}

export function LinkButton({ title, onPress }: { title: string; onPress: () => void }) {
  const { accessibleMode } = useAppData();
  return (
    <Pressable onPress={onPress} accessibilityRole="button" accessibilityLabel={title} style={[styles.linkButton, accessibleMode && { minHeight: 44, justifyContent: 'center' }]}>
      <Text style={styles.linkText}>{title}</Text>
    </Pressable>
  );
}

export function Field({
  label,
  hint,
  ...props
}: TextInputProps & { label: string; hint?: string }) {
  const { accessibleMode } = useAppData();
  return (
    <View style={styles.fieldWrap}>
      <Text style={styles.fieldLabel}>{label}</Text>
      <TextInput
        placeholderTextColor={colors.muted}
        selectionColor={colors.primary}
        accessibilityLabel={label}
        accessibilityHint={hint}
        style={[styles.input, accessibleMode && { minHeight: 56 }, props.multiline && styles.multiline, props.style]}
        {...props}
      />
      {hint ? <Text style={styles.hint}>{hint}</Text> : null}
    </View>
  );
}

export function Badge({ label, tone = 'neutral' }: { label: string; tone?: 'safe' | 'warning' | 'danger' | 'neutral' | 'primary' }) {
  const { language } = useAppData();
  const localizedLabel = translate(language, 'status', label);
  const palette = {
    safe: { color: colors.safe, background: colors.safeWash },
    warning: { color: colors.warning, background: colors.warningWash },
    danger: { color: colors.danger, background: colors.dangerWash },
    primary: { color: colors.primary, background: colors.cyanWash },
    neutral: { color: colors.muted, background: colors.surface },
  }[tone];
  return (
    <View style={[styles.badge, { backgroundColor: palette.background }]}>
      <Text accessibilityLabel={localizedLabel} style={[styles.badgeText, { color: palette.color }]}>{localizedLabel}</Text>
    </View>
  );
}

export function toneForStatus(value?: string): 'safe' | 'warning' | 'danger' | 'neutral' {
  const status = (value || '').toUpperCase();
  if (['SAFE', 'LOW', 'VERIFIED', 'MATCHED_TO_RECORD', 'SUCCESS', 'PROCEED', 'VALIDATED', 'VALIDATED_REPORTS'].includes(status)) return 'safe';
  if (['HIGH', 'CRITICAL', 'MISMATCH', 'FAILED', 'PAYMENT_FAILED', 'FLAGGED_FOR_REVIEW', 'AMOUNT_MISMATCH', 'RECEIVER_MISMATCH', 'DUPLICATE_REFERENCE', 'ORDER_MISMATCH'].includes(status)) return 'danger';
  if (['MEDIUM', 'SUSPICIOUS', 'PENDING', 'UNVERIFIED', 'REPORTED', 'INCOMPLETE', 'NOT_FOUND', 'ORDER_EXPIRED', 'REVIEW_REQUIRED', 'VERIFICATION_UNAVAILABLE', 'WARN_AND_VERIFY', 'WARN_AND_REVIEW'].includes(status)) return 'warning';
  return 'neutral';
}

export function Notice({ title, children, tone = 'info' }: PropsWithChildren<{ title?: string; tone?: 'info' | 'warning' | 'danger' | 'success' }>) {
  const accent = { info: colors.primary, warning: colors.warning, danger: colors.danger, success: colors.safe }[tone];
  return (
    <View accessibilityRole={tone === 'danger' ? 'alert' : 'summary'} style={[styles.notice, { borderLeftColor: accent }]}>
      {title ? <Text style={[styles.noticeTitle, { color: accent }]}>{title}</Text> : null}
      <Text accessibilityLiveRegion={tone === 'danger' || tone === 'warning' ? 'polite' : 'none'} style={styles.noticeBody}>{children}</Text>
    </View>
  );
}

export function ScoreRing({ score, level, size = 116 }: { score: number; level: string; size?: number }) {
  const { language } = useAppData();
  const safeScore = Math.max(0, Math.min(100, Math.round(score)));
  const strokeWidth = 9;
  const radiusValue = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radiusValue;
  const tone = toneForStatus(level);
  const color = tone === 'safe' ? colors.safe : tone === 'danger' ? colors.danger : tone === 'warning' ? colors.warning : colors.primary;
  return (
    <View accessible accessibilityRole="image" accessibilityLabel={`${translate(language, 'status', level)} risk score ${safeScore} out of 100`} style={{ width: size, height: size, alignItems: 'center', justifyContent: 'center' }}>
      <Svg width={size} height={size} style={{ position: 'absolute', transform: [{ rotate: '-90deg' }] }}>
        <Circle cx={size / 2} cy={size / 2} r={radiusValue} stroke={colors.surface} strokeWidth={strokeWidth} fill="none" />
        <Circle
          cx={size / 2}
          cy={size / 2}
          r={radiusValue}
          stroke={color}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={`${circumference} ${circumference}`}
          strokeDashoffset={circumference * (1 - safeScore / 100)}
          fill="none"
        />
      </Svg>
      <Text style={[styles.scoreValue, { color }]}>{safeScore}</Text>
      <Text style={styles.scoreCaption}>RISK SCORE</Text>
    </View>
  );
}

export function BulletList({ items, empty = 'No reasons provided by the backend.' }: { items?: string[]; empty?: string }) {
  if (!items?.length) return <Text style={styles.mutedText}>{empty}</Text>;
  return (
    <View style={{ gap: 10 }}>
      {items.map((item, index) => (
        <View key={`${index}-${item}`} style={styles.bulletRow}>
          <View style={styles.bullet} />
          <Text style={styles.bodyText}>{item}</Text>
        </View>
      ))}
    </View>
  );
}

export function StatCard({ label, value, icon, tone = 'primary' }: { label: string; value: string | number; icon: ReactNode; tone?: 'primary' | 'safe' | 'warning' | 'danger' }) {
  const color = { primary: colors.primary, safe: colors.safe, warning: colors.warning, danger: colors.danger }[tone];
  return (
    <View style={styles.statCard}>
      <View style={[styles.statIcon, { backgroundColor: `${color}20` }]}>{icon}</View>
      <Text style={styles.statValue}>{value}</Text>
      <Text style={styles.statLabel}>{label}</Text>
    </View>
  );
}

export function EmptyState({ title, description, icon }: { title: string; description: string; icon: ReactNode }) {
  return (
    <View style={styles.emptyState}>
      <View style={styles.emptyIcon}>{icon}</View>
      <Text style={styles.emptyTitle}>{title}</Text>
      <Text style={styles.emptyDescription}>{description}</Text>
    </View>
  );
}

export const textStyles = StyleSheet.create({
  body: { color: colors.text, fontSize: 14, lineHeight: 21 },
  muted: { color: colors.muted, fontSize: 13, lineHeight: 19 },
  label: { color: colors.muted, fontSize: 12, fontWeight: '600' },
});

const styles = StyleSheet.create({
  gradient: { flex: 1, backgroundColor: colors.background },
  safeArea: { flex: 1 },
  screenContent: { width: '100%', maxWidth: 560, alignSelf: 'center', paddingHorizontal: spacing.md, paddingTop: spacing.md, paddingBottom: 44, gap: spacing.md },
  titleRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.md, marginBottom: 2 },
  eyebrow: { color: colors.primary, fontSize: 10, fontWeight: '800', letterSpacing: 1.8, marginBottom: 6 },
  screenTitle: { color: colors.text, fontSize: 28, lineHeight: 34, fontWeight: '800', letterSpacing: -0.5 },
  subtitle: { color: colors.muted, fontSize: 14, lineHeight: 20, marginTop: 6 },
  panel: { backgroundColor: colors.card, borderRadius: radius.md, padding: spacing.md, borderWidth: 1, borderColor: colors.border, gap: spacing.md },
  sectionRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginTop: 2 },
  sectionTitle: { color: colors.text, fontSize: 17, fontWeight: '700' },
  button: { minHeight: 50, borderRadius: radius.sm, paddingHorizontal: spacing.md, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 9 },
  buttonText: { fontWeight: '800', fontSize: 14, letterSpacing: 0.2 },
  linkButton: { paddingVertical: 6, paddingHorizontal: 2 },
  linkText: { color: colors.primary, fontSize: 13, fontWeight: '700' },
  fieldWrap: { gap: 7 },
  fieldLabel: { color: colors.text, fontSize: 13, fontWeight: '700' },
  input: { minHeight: 48, borderRadius: radius.sm, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.background, color: colors.text, paddingHorizontal: 14, paddingVertical: 12, fontSize: 14 },
  multiline: { minHeight: 132, textAlignVertical: 'top', paddingTop: 14 },
  hint: { color: colors.muted, fontSize: 11, lineHeight: 16 },
  badge: { borderRadius: radius.pill, paddingVertical: 6, paddingHorizontal: 10, alignSelf: 'flex-start' },
  badgeText: { fontSize: 10, fontWeight: '800', letterSpacing: 0.65 },
  notice: { backgroundColor: colors.surface, borderRadius: radius.sm, padding: 13, borderLeftWidth: 3, gap: 4 },
  noticeTitle: { fontSize: 13, fontWeight: '800' },
  noticeBody: { color: colors.muted, fontSize: 12, lineHeight: 18 },
  scoreValue: { fontSize: 30, fontWeight: '800' },
  scoreCaption: { color: colors.muted, fontSize: 8, fontWeight: '800', letterSpacing: 1.1, marginTop: 1 },
  bulletRow: { flexDirection: 'row', gap: 10, alignItems: 'flex-start' },
  bullet: { width: 6, height: 6, borderRadius: 3, backgroundColor: colors.primary, marginTop: 7 },
  bodyText: { color: colors.text, fontSize: 13, lineHeight: 19, flex: 1 },
  mutedText: { color: colors.muted, fontSize: 13, lineHeight: 19 },
  statCard: { flex: 1, minWidth: 102, backgroundColor: colors.card, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, padding: 13, gap: 5 },
  statIcon: { width: 30, height: 30, borderRadius: 10, alignItems: 'center', justifyContent: 'center', marginBottom: 3 },
  statValue: { color: colors.text, fontSize: 21, fontWeight: '800' },
  statLabel: { color: colors.muted, fontSize: 11, lineHeight: 15 },
  emptyState: { alignItems: 'center', paddingVertical: 25, paddingHorizontal: 18, gap: 8 },
  emptyIcon: { width: 52, height: 52, borderRadius: 18, backgroundColor: colors.cyanWash, alignItems: 'center', justifyContent: 'center', marginBottom: 4 },
  emptyTitle: { color: colors.text, fontSize: 16, fontWeight: '800', textAlign: 'center' },
  emptyDescription: { color: colors.muted, fontSize: 12, lineHeight: 18, textAlign: 'center' },
});
