
import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiRequest } from '../client'

describe('apiRequest', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('sends a bearer token with the request', async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ message: 'Success' }),
    })

    vi.stubGlobal('fetch', mockFetch)

    await apiRequest('/api/v1/tickets', 'test-access-token')

    const [requestUrl, requestOptions] = mockFetch.mock.calls[0]

    expect(requestUrl).toContain('/api/v1/tickets')

    expect(
      new Headers(requestOptions.headers).get('Authorization'),
    ).toBe('Bearer test-access-token')
  })

  it('returns parsed JSON from a successful response', async () => {
    const responseData = { access_token: 'example-token' }

    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        json: async () => responseData,
      }),
    )

    const result = await apiRequest(
      '/api/v1/auth/login',
      null,
    )

    expect(result).toEqual(responseData)
  })

  it('throws an error when the API rejects the request', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 401,
        json: async () => ({
          detail: 'Invalid or missing authentication credentials.',
        }),
      }),
    )

    await expect(
      apiRequest('/api/v1/tickets', 'invalid-token'),
    ).rejects.toThrow(
      'Invalid or missing authentication credentials.',
    )
  })
})
