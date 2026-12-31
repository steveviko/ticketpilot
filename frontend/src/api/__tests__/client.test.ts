import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  ApiRequestError,
  apiRequest,
} from '../client'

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

  it('preserves the HTTP status code on API errors', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 404,
        json: async () => ({
          detail: 'Conversation not found.',
        }),
      }),
    )

    try {
      await apiRequest('/api/v1/assistant/conversations', null)
      throw new Error('Expected the request to fail')
    } catch (error) {
      expect(error).toBeInstanceOf(ApiRequestError)
      expect(error).toMatchObject({
        message: 'Conversation not found.',
        status: 404,
      })
    }
  })
})
