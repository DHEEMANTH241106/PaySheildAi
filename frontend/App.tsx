import { useEffect, useState } from 'react';
import { NavigationContainer, DarkTheme } from '@react-navigation/native';
import { StatusBar } from 'expo-status-bar';
import { ActivityIndicator, Text, View } from 'react-native';
import { AppDataProvider } from './src/state/AppData';
import { AppNavigator } from './src/navigation/AppNavigator';
import { colors } from './src/theme';
import { getPrivacyConsent, getWelcomeSeen, setWelcomeSeen } from './src/storage/preferences';

export default function App() {
  const [bootstrap, setBootstrap] = useState<
    { ready: false } | { ready: true; welcomeSeen: boolean; consentAccepted: boolean } | { ready: true; error: string }
  >({ ready: false });

  useEffect(() => {
    Promise.all([getWelcomeSeen(), getPrivacyConsent()])
      .then(([welcomeSeen, consentAccepted]) => setBootstrap({ ready: true, welcomeSeen, consentAccepted }))
      .catch((error: unknown) =>
        setBootstrap({
          ready: true,
          error: error instanceof Error ? error.message : 'Unable to load app preferences.',
        }),
      );
  }, []);

  if (!bootstrap.ready) {
    return (
      <View style={{ flex: 1, backgroundColor: colors.background, alignItems: 'center', justifyContent: 'center' }}>
        <Text style={{ color: colors.primary, fontSize: 28, fontWeight: '800', letterSpacing: 2 }}>PAYSHIELD</Text>
        <Text style={{ color: colors.muted, marginTop: 10 }}>Your Intelligent UPI Security Layer</Text>
        <ActivityIndicator color={colors.primary} style={{ marginTop: 26 }} />
      </View>
    );
  }

  if ('error' in bootstrap) {
    return (
      <View style={{ flex: 1, backgroundColor: colors.background, alignItems: 'center', justifyContent: 'center', padding: 28 }}>
        <Text style={{ color: colors.danger, fontSize: 18, fontWeight: '700' }}>App storage unavailable</Text>
        <Text style={{ color: colors.muted, textAlign: 'center', marginTop: 12 }}>{bootstrap.error}</Text>
      </View>
    );
  }

  const navigationTheme = {
    ...DarkTheme,
    colors: { ...DarkTheme.colors, background: colors.background, card: colors.card, text: colors.text, border: colors.border, primary: colors.primary },
  };

  return (
    <AppDataProvider>
      <NavigationContainer theme={navigationTheme}>
        <StatusBar style="light" />
        <AppNavigator
          initialRoute={bootstrap.welcomeSeen && bootstrap.consentAccepted ? 'MainTabs' : 'Welcome'}
          onWelcomeComplete={async () => {
            await setWelcomeSeen();
          }}
        />
      </NavigationContainer>
    </AppDataProvider>
  );
}
