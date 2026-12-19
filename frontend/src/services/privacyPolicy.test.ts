import { describe, expect, it } from 'vitest';
import { requiresPrivacyConsent } from './privacyPolicy';

describe('requiresPrivacyConsent', () => {
  it('allows only the backend health check without consent', () => {
    expect(requiresPrivacyConsent('/health')).toBe(false);
    expect(requiresPrivacyConsent('/health', 'POST')).toBe(true);
    expect(requiresPrivacyConsent('/api/communication/analyze', 'POST')).toBe(true);
  });
});
