import { useState } from 'react';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { createNativeStackNavigator, type NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useNavigation } from '@react-navigation/native';
import { Ionicons } from '@expo/vector-icons';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { ActivityIndicator, Alert, Pressable, Text, View } from 'react-native';
import { AppScreen, Notice, PrimaryButton } from '../components/UI';
import { colors, radius } from '../theme';
import { HomeScreen, SecurityScreen, IntelligenceScreen, AgentScreen, SettingsScreen } from '../screens/CoreScreens';
import { CommunicationScreen, TransactionScreen, ScreenshotScreen } from '../screens/AnalysisScreens';
import { MerchantScreen } from '../screens/MerchantScreen';
import { HistoryScreen } from '../screens/HistoryScreen';
import { useAppData } from '../state/AppData';
import { translate } from '../i18n';
import type { RootStackParamList, TabParamList } from './types';

const Tabs = createBottomTabNavigator<TabParamList>();
const Stack = createNativeStackNavigator<RootStackParamList>();
const ICONS: Record<keyof TabParamList, keyof typeof Ionicons.glyphMap> = {
  Home: 'home-outline',
  Security: 'shield-checkmark-outline',
  Intelligence: 'pulse-outline',
  Agent: 'sparkles-outline',
  Settings: 'person-circle-outline',
};

function MainTabs() {
  const { language } = useAppData();
  return (
    <Tabs.Navigator
      screenOptions={({ route }) => ({
        headerShown: false,
        tabBarActiveTintColor: colors.primary,
        tabBarInactiveTintColor: colors.muted,
        tabBarStyle: {
          backgroundColor: '#0D1728',
          borderTopColor: colors.border,
          height: 66,
          paddingTop: 8,
          paddingBottom: 8,
        },
        tabBarLabelStyle: { fontSize: 10, fontWeight: '700' },
        tabBarIcon: ({ color, size }) => <Ionicons name={ICONS[route.name]} size={size} color={color} />,
      })}
    >
      <Tabs.Screen name="Home" component={HomeScreen} options={{ title: translate(language, 'tabs', 'Home') }} />
      <Tabs.Screen name="Security" component={SecurityScreen} options={{ title: translate(language, 'tabs', 'Security') }} />
      <Tabs.Screen name="Intelligence" component={IntelligenceScreen} options={{ title: translate(language, 'tabs', 'Intelligence') }} />
      <Tabs.Screen name="Agent" component={AgentScreen} options={{ title: translate(language, 'tabs', 'Agent') }} />
      <Tabs.Screen name="Settings" component={SettingsScreen} options={{ title: translate(language, 'tabs', 'Settings') }} />
    </Tabs.Navigator>
  );
}

function WelcomeScreen({ onComplete }: { onComplete: () => Promise<void> }) {
  const navigation = useNavigation<NativeStackNavigationProp<RootStackParamList>>();
  const { language, setLanguage, consentAccepted, setConsentAccepted } = useAppData();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function startDemo() {
    if (!consentAccepted) {
      setError(translate(language, 'welcome', 'privacyRequired'));
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onComplete();
      navigation.replace('MainTabs');
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not save your preference.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <AppScreen contentStyle={{ flex: 1, justifyContent: 'center', paddingBottom: 24 }}>
      <View style={{ alignItems: 'center', gap: 18, paddingHorizontal: 8 }}>
        <View style={{ width: 108, height: 108, borderRadius: 36, borderWidth: 1, borderColor: colors.primary, backgroundColor: colors.cyanWash, alignItems: 'center', justifyContent: 'center' }}>
          <Ionicons name="shield-checkmark" size={58} color={colors.primary} />
        </View>
        <Text style={{ color: colors.primary, fontSize: 12, fontWeight: '800', letterSpacing: 3 }}>{translate(language, 'welcome', 'eyebrow')}</Text>
        <Text accessibilityRole="header" style={{ color: colors.text, fontSize: 32, fontWeight: '800', lineHeight: 38, textAlign: 'center' }}>{translate(language, 'welcome', 'title')}</Text>
        <Text style={{ color: colors.muted, fontSize: 15, lineHeight: 23, textAlign: 'center' }}>{translate(language, 'welcome', 'description')}</Text>
      </View>
      <View style={{ marginTop: 34, gap: 14 }}>
        <Text accessibilityRole="header" style={{ color: colors.muted, fontSize: 12, fontWeight: '800' }}>{translate(language, 'welcome', 'chooseLanguage')}</Text>
        <View style={{ flexDirection: 'row', gap: 8 }}>
          {([
            ['en', 'English'],
            ['te', 'తెలుగు'],
            ['hi', 'हिन्दी'],
          ] as const).map(([code, label]) => (
            <Pressable
              key={code}
              accessibilityRole="radio"
              accessibilityState={{ selected: language === code }}
              onPress={() => void setLanguage(code).catch((cause: unknown) => setError(cause instanceof Error ? cause.message : 'Could not save language.'))}
              style={{ minHeight: 50, flex: 1, alignItems: 'center', justifyContent: 'center', borderRadius: radius.sm, borderWidth: 1, borderColor: language === code ? colors.primary : colors.border, backgroundColor: language === code ? colors.cyanWash : colors.surface }}
            >
              <Text style={{ color: language === code ? colors.primary : colors.text, fontWeight: '800' }}>{label}</Text>
            </Pressable>
          ))}
        </View>
        <Notice title={translate(language, 'welcome', 'demoTitle')} tone="warning">
          {translate(language, 'welcome', 'demoBody')}
        </Notice>
        <Notice title={translate(language, 'welcome', 'consentTitle')} tone="info">
          {translate(language, 'welcome', 'consentBody')}
        </Notice>
        <Pressable
          accessibilityRole="checkbox"
          accessibilityState={{ checked: consentAccepted }}
          onPress={() => void setConsentAccepted(!consentAccepted).catch((cause: unknown) => setError(cause instanceof Error ? cause.message : 'Could not save privacy consent.'))}
          style={{ minHeight: 58, flexDirection: 'row', alignItems: 'center', gap: 12, padding: 12, borderRadius: radius.sm, backgroundColor: colors.surface, borderWidth: 1, borderColor: consentAccepted ? colors.primary : colors.border }}
        >
          <Ionicons name={consentAccepted ? 'checkbox' : 'square-outline'} size={24} color={consentAccepted ? colors.primary : colors.muted} />
          <Text style={{ flex: 1, color: colors.text, fontSize: 13, lineHeight: 19 }}>{translate(language, 'welcome', 'consentLabel')}</Text>
        </Pressable>
        {error ? <Notice tone="danger">{error}</Notice> : null}
        <PrimaryButton title={translate(language, 'welcome', 'continue')} onPress={() => void startDemo()} busy={busy} disabled={!consentAccepted} icon={<Ionicons name="arrow-forward" size={17} color={colors.background} />} />
      </View>
    </AppScreen>
  );
}

function StorageIssue({ onRetry }: { onRetry: () => void }) {
  return (
    <AppScreen>
      <Notice title="Local data needs attention" tone="danger">
        Saved app data could not be read. You can retry; no analysis result will be invented or discarded silently.
      </Notice>
      <PrimaryButton title="Retry loading local data" onPress={onRetry} />
    </AppScreen>
  );
}

export function AppNavigator({
  initialRoute,
  onWelcomeComplete,
}: {
  initialRoute: 'Welcome' | 'MainTabs';
  onWelcomeComplete: () => Promise<void>;
}) {
  const { ready, storageError, refreshStorage, resetLocalData } = useAppData();

  if (!ready) {
    return (
      <View style={{ flex: 1, backgroundColor: colors.background, alignItems: 'center', justifyContent: 'center' }}>
        <ActivityIndicator color={colors.primary} />
        <Text style={{ color: colors.muted, marginTop: 12 }}>Loading local PayShield data...</Text>
      </View>
    );
  }

  if (storageError) {
    return (
      <AppScreen>
        <Notice title="Local data needs attention" tone="danger">{storageError}</Notice>
        <PrimaryButton title="Retry loading local data" onPress={() => void refreshStorage()} />
        <PrimaryButton title="Clear corrupted local history/profile" variant="secondary" onPress={() => {
          void resetLocalData().catch((error: unknown) => {
            Alert.alert('Could not clear local data', error instanceof Error ? error.message : 'Storage reset failed.');
          });
        }} />
      </AppScreen>
    );
  }

  return (
    <Stack.Navigator
      initialRouteName={initialRoute}
      screenOptions={{
        headerStyle: { backgroundColor: colors.background },
        headerTintColor: colors.text,
        headerTitleStyle: { fontWeight: '700' },
        headerShadowVisible: false,
        contentStyle: { backgroundColor: colors.background },
        animation: 'slide_from_right',
      }}
    >
      <Stack.Screen name="Welcome" options={{ headerShown: false }}>
        {() => <WelcomeScreen onComplete={onWelcomeComplete} />}
      </Stack.Screen>
      <Stack.Screen name="MainTabs" component={MainTabs} options={{ headerShown: false }} />
      <Stack.Screen name="Communication" component={CommunicationScreen} options={{ title: 'Communication Shield' }} />
      <Stack.Screen name="Transaction" component={TransactionScreen} options={{ title: 'Transaction Security' }} />
      <Stack.Screen name="Screenshot" component={ScreenshotScreen} options={{ title: 'Screenshot Check' }} />
      <Stack.Screen name="Merchant" component={MerchantScreen} options={{ title: 'Merchant Protection' }} />
      <Stack.Screen name="History" component={HistoryScreen} options={{ title: 'Analysis History' }} />
    </Stack.Navigator>
  );
}
