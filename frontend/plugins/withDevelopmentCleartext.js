const { withAndroidManifest } = require('expo/config-plugins');

const withDevelopmentCleartext = (config) =>
  withAndroidManifest(config, (modConfig) => {
    const application = modConfig.modResults.manifest.application && modConfig.modResults.manifest.application[0];
    if (!application) throw new Error('Android manifest has no application element.');
    const isProduction =
      process.env.APP_ENV === 'production' || process.env.EAS_BUILD_PROFILE === 'production';
    if (isProduction) {
      delete application.$['android:usesCleartextTraffic'];
    } else {
      application.$['android:usesCleartextTraffic'] = 'true';
    }
    return modConfig;
  });

module.exports = withDevelopmentCleartext;
