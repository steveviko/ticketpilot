
import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  login,
  loginCustomer,
  registerCustomer,
} from '../auth'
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

describe('loginCustomer', () => {
  afterEach(() => {
    vi.clearAllMocks()
  })

  it('sends credentials to the customer login endpoint', async () => {
    vi.mocked(apiRequest).mockResolvedValue({
      access_token: 'customer-access-token',
      token_type: 'bearer',
    })

    await loginCustomer({
      email: 'customer@example.com',
      password: 'secure-password',
    })

    expect(apiRequest).toHaveBeenCalledWith(
      '/api/v1/auth/customer/login',
      null,
      {
        method: 'POST',
        body: JSON.stringify({
          email: 'customer@example.com',
          password: 'secure-password',
        }),
      },
    )
  })

  it('returns the customer access token', async () => {
    const response = {
      access_token: 'customer-access-token',
      token_type: 'bearer' as const,
    }

    vi.mocked(apiRequest).mockResolvedValue(response)

    const result = await loginCustomer({
      email: 'customer@example.com',
      password: 'secure-password',
    })

    expect(result).toEqual(response)
  })
})

describe('registerCustomer', () => {
  afterEach(() => {
    vi.clearAllMocks()
  })

  it('sends registration details to the customer registration endpoint', async () => {
    const registration = {
      full_name: 'Jane Doe',
      email: 'jane@example.com',
      password: 'secure-password',
      phone: '0771234567',
    }

    vi.mocked(apiRequest).mockResolvedValue({
      id: 1,
      full_name: 'Jane Doe',
      email: 'jane@example.com',
      phone: '0771234567',
      created_at: '2026-12-29T08:00:00Z',
    })

    await registerCustomer(registration)

    expect(apiRequest).toHaveBeenCalledWith(
      '/api/v1/auth/customer/register',
      null,
      {
        method: 'POST',
        body: JSON.stringify(registration),
      },
    )
  })

  it('returns the registered customer profile', async () => {
    const response = {
      id: 1,
      full_name: 'Jane Doe',
      email: 'jane@example.com',
      phone: '0771234567',
      created_at: '2026-12-29T08:00:00Z',
    }

    vi.mocked(apiRequest).mockResolvedValue(response)

    const result = await registerCustomer({
      full_name: 'Jane Doe',
      email: 'jane@example.com',
      password: 'secure-password',
      phone: '0771234567',
    })

    expect(result).toEqual(response)
  })
})