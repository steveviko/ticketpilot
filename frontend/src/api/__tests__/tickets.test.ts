
import { afterEach, describe, expect, it, vi } from 'vitest'
import { getTickets } from '../tickets'
import { apiRequest } from '../client'

vi.mock('../client', () => ({
  apiRequest: vi.fn(),
}))

describe('getTickets', () => {
  afterEach(() => {
    vi.clearAllMocks()
  })

  it('requests the first 20 tickets by default', async () => {
    vi.mocked(apiRequest).mockResolvedValue({
      items: [],
      total: 0,
      limit: 20,
      offset: 0,
    })

    await getTickets('test-access-token')

    expect(apiRequest).toHaveBeenCalledWith(
      '/api/v1/tickets?limit=20&offset=0',
      'test-access-token',
    )
  })

  it('uses the supplied limit and offset', async () => {
    vi.mocked(apiRequest).mockResolvedValue({
      items: [],
      total: 45,
      limit: 10,
      offset: 20,
    })

    await getTickets('test-access-token', 10, 20)

    expect(apiRequest).toHaveBeenCalledWith(
      '/api/v1/tickets?limit=10&offset=20',
      'test-access-token',
    )
  })

  it('returns the ticket list response', async () => {
    const response = {
      items: [],
      total: 3,
      limit: 20,
      offset: 0,
    }

    vi.mocked(apiRequest).mockResolvedValue(response)

    const result = await getTickets('test-access-token')

    expect(result).toEqual(response)
  })
})
