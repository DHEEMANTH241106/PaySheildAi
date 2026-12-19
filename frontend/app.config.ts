import type { ConfigContext, ExpoConfig } from 'expo/config';

export default ({ config }: ConfigContext): ExpoConfig => ({
  ...config,
  name: config.name || 'PayShield AI',
  slug: config.slug || 'payshield-ai',
  version: config.version || '1.0.0',
  plugins: [...(config.plugins || []), 'expo-sharing', './plugins/withDevelopmentCleartext'],
});
