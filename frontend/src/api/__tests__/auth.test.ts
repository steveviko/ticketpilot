
import { afterEach, describe, expect, it, vi } from 'vitest'
import { login } from '../auth'
import { apiRequest } from '../client'

vi.mock('../client', () => ({
  apiRequest: vi.fn(),
}))

describe('login', () => {
  afterEach(() => {
    vi.clearAllMocks()
  })

  it('sends the email and password to the login endpoint', async () => {
    vi.mocked(apiRequest).mockResolvedValue({
      access_token: 'test-access-token',
      token_type: 'bearer',
    })

    await login({
      email: 'agent@example.com',
      password: 'secure-password',
    })

    expect(apiRequest).toHaveBeenCalledWith(
      '/api/v1/auth/login',
      null,
      {
        method: 'POST',
        body: JSON.stringify({
          email: 'agent@example.com',
          password: 'secure-password',
        }),
      },
    )
  })

  it('returns the access token after successful login', async () => {
    const response = {
      access_token: 'test-access-token',
      token_type: 'bearer' as const,
    }

    vi.mocked(apiRequest).mockResolvedValue(response)

    const result = await login({
      email: 'agent@example.com',
      password: 'secure-password',
    })

    expect(result).toEqual(response)
    expect(result.access_token).toBe('test-access-token')
  })

  it('propagates authentication errors', async () => {
    vi.mocked(apiRequest).mockRejectedValue(
      new Error('Invalid email or password.'),
    )

    await expect(
      login({
        email: 'agent@example.com',
        password: 'wrong-password',
      }),
    ).rejects.toThrow('Invalid email or password.')
  })
})
