export function requiresPrivacyConsent(path: string, method = 'GET'): boolean {
  return !(method.toUpperCase() === 'GET' && path === '/health');
}
