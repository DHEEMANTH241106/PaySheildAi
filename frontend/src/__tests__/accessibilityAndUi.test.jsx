import React from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import App from '../App';

vi.mock('qrcode', () => ({
  default: {
    toDataURL: vi.fn().mockResolvedValue('data:image/png;base64,stub'),
  },
}));

vi.mock('react-chartjs-2', () => ({
  Bar: () => <div data-testid="chart-bar" />,
  Line: () => <div data-testid="chart-line" />,
}));

describe('Accessibility, Multilingual (EN/TE/HI) & Merchant QR UI', () => {
  beforeEach(() => {
    localStorage.clear();
    localStorage.setItem('payshield_api_mode', 'demo');
    window.history.replaceState(null, '', '/login');
  });

  it('switches between English, Telugu, and Hindi and toggles Elder Accessibility Mode', async () => {
    render(<App />);

    const langSelect = await screen.findByRole('combobox', { name: /language|భాష|भाषा/i });
    fireEvent.change(langSelect, { target: { value: 'te' } });
    expect(document.documentElement.lang).toBe('te');
    expect(await screen.findByText('డెమో యూజర్‌ను ఎంచుకోండి')).toBeInTheDocument();

    fireEvent.change(langSelect, { target: { value: 'hi' } });
    expect(document.documentElement.lang).toBe('hi');
    expect(await screen.findByText('डेमो यूज़र प्रोफ़ाइल चुनें')).toBeInTheDocument();

    const elderBtn = screen.getByRole('button', { name: /वरिष्ठ मोड/i });
    fireEvent.click(elderBtn);
    expect(document.documentElement.classList.contains('elder-mode')).toBe(true);
    expect(elderBtn).toHaveAttribute('aria-pressed', 'true');
  });

  it('logs in as Rahul Sharma, opens Dynamic Merchant QR, generates ₹50 QR (1 min) and dismisses on payment', async () => {
    render(<App />);

    const launchBtn = await screen.findByRole('button', { name: /Launch PayShield Dashboard/i });
    fireEvent.click(launchBtn);

    const createBillLink = await screen.findByText(/Create Bill QR/i);
    fireEvent.click(createBillLink);

    const timerSelect = await screen.findByLabelText(/Auto-Dismiss Timer/i);
    expect(timerSelect.value).toBe('60');

    const generateBtn = screen.getByRole('button', { name: /Generate Single-Use ₹50 QR/i });
    fireEvent.click(generateBtn);

    const receiveBtn = await screen.findByRole('button', { name: /Receive Exact ₹50\.00 & Dismiss QR/i });
    fireEvent.click(receiveBtn);

    await waitFor(() => {
      expect(screen.getByText('₹50.00 Paid — QR Dismissed')).toBeInTheDocument();
    });

    const collapseBtn = screen.getByRole('button', { name: /Collapse sidebar/i });
    fireEvent.click(collapseBtn);
    expect(screen.getByLabelText('Sidebar navigation')).toHaveClass('collapsed');
  });
});
