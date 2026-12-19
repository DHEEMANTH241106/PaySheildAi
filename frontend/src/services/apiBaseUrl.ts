export type ApiPlatform = 'android' | 'ios' | 'web';

function getDevelopmentHost(hostUri?: string | null): string | undefined {
  if (!hostUri) return undefined;

  try {
    const url = new URL(hostUri.includes('://') ? hostUri : `http://${hostUri}`);
    const hostname = url.hostname.toLowerCase();
    if (
      hostname === 'localhost' ||
      hostname === '0.0.0.0' ||
      hostname === '::1' ||
      hostname === '[::1]' ||
      hostname.startsWith('127.') ||
      hostname.endsWith('.exp.direct') ||
      hostname.endsWith('.expo.dev') ||
      hostname.endsWith('.expo.io')
    ) {
      return undefined;
    }
    return url.hostname;
  } catch {
    return undefined;
  }
}

export function getDefaultApiBaseUrl(
  platform: ApiPlatform,
  hostUri?: string | null,
  configuredUrl?: string,
): string {
  const configured = configuredUrl?.trim();
  if (configured) return configured.replace(/\/+$/, '');

  if (platform !== 'web') {
    const developmentHost = getDevelopmentHost(hostUri);
    if (developmentHost) return `http://${developmentHost}:8000`;
  }

  return platform === 'android' ? 'http://10.0.2.2:8000' : 'http://127.0.0.1:8000';
}
