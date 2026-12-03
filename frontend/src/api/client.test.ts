/**
 * Unit tests for the TenderForge API client.
 */
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { apiRequest, getAuthHeaders } from './client';

// vitest runs in jsdom; `globalThis.fetch` is the correct global in both browser + test envs
const getGlobal = (): typeof globalThis => globalThis;

describe('getAuthHeaders', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it('returns Content-Type header when no token is present', () => {
    const headers = getAuthHeaders();
    expect(headers).toEqual({ 'Content-Type': 'application/json' });
  });

  it('includes Authorization Bearer token when token exists', () => {
    localStorage.setItem('tf_token', 'test-jwt-token');
    const headers = getAuthHeaders();
    expect(headers).toEqual({
      'Content-Type': 'application/json',
      Authorization: 'Bearer test-jwt-token',
    });
  });
});

describe('apiRequest', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it('calls the correct endpoint with headers', async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      status: 200,
      json: async () => ({ success: true, data: { id: '123' } }),
    });
    getGlobal().fetch = mockFetch;

    const result = await apiRequest('/tenders', { method: 'GET' });

    expect(mockFetch).toHaveBeenCalledWith(
      '/api/v1/tenders',
      expect.objectContaining({
        method: 'GET',
        headers: expect.objectContaining({ 'Content-Type': 'application/json' }),
      })
    );
    expect(result).toEqual({ success: true, data: { id: '123' } });
  });

  it('removes token and fires event on 401', async () => {
    localStorage.setItem('tf_token', 'expired-token');
    const mockFetch = vi.fn().mockResolvedValue({
      status: 401,
      json: async () => ({ success: false, message: 'Unauthorized' }),
    });
    getGlobal().fetch = mockFetch;

    const eventListener = vi.fn();
    window.addEventListener('auth-expired', eventListener);

    await apiRequest('/tenders');

    expect(localStorage.getItem('tf_token')).toBeNull();
    expect(eventListener).toHaveBeenCalled();
  });

  it('catches network errors and returns failure envelope', async () => {
    const mockFetch = vi.fn().mockRejectedValue(new Error('Network failure'));
    getGlobal().fetch = mockFetch;

    const result = await apiRequest('/tenders');

    expect(result).toEqual({
      success: false,
      message: 'Network failure',
    });
  });

  it('removes Content-Type header for FormData body', async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      status: 200,
      json: async () => ({ success: true }),
    });
    getGlobal().fetch = mockFetch;

    const formData = new FormData();
    formData.append('file', new Blob(['test']));

    await apiRequest('/documents', { method: 'POST', body: formData });

    const callHeaders = mockFetch.mock.calls[0][1].headers;
    expect(callHeaders['Content-Type']).toBeUndefined();
  });
});
