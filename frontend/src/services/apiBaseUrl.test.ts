import { describe, expect, it } from 'vitest';
import { getDefaultApiBaseUrl } from './apiBaseUrl';

describe('getDefaultApiBaseUrl', () => {
  it('uses the Expo Go LAN host for a physical Android device', () => {
    expect(getDefaultApiBaseUrl('android', '192.168.1.25:8081')).toBe('http://192.168.1.25:8000');
  });

  it('uses the Expo Go LAN host for a physical iOS device', () => {
    expect(getDefaultApiBaseUrl('ios', '192.168.1.25:8081')).toBe('http://192.168.1.25:8000');
  });

  it('keeps the Android emulator host when Expo reports loopback', () => {
    expect(getDefaultApiBaseUrl('android', 'localhost:8081')).toBe('http://10.0.2.2:8000');
    expect(getDefaultApiBaseUrl('android', '[::1]:8081')).toBe('http://10.0.2.2:8000');
  });

  it('does not use Expo LAN metadata in the web app', () => {
    expect(getDefaultApiBaseUrl('web', '192.168.1.25:8081')).toBe('http://127.0.0.1:8000');
  });

  it('prefers an explicitly configured API URL', () => {
    expect(getDefaultApiBaseUrl('android', '192.168.1.25:8081', 'https://api.example.test/')).toBe(
      'https://api.example.test',
    );
  });

  it('does not treat an Expo tunnel URL as a local backend host', () => {
    expect(getDefaultApiBaseUrl('android', 'demo.exp.direct:8081')).toBe('http://10.0.2.2:8000');
  });
});
