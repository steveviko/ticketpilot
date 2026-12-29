
import { afterEach, describe, expect, it, vi } from 'vitest'
import { getCustomerDashboard } from '../customerPortal'
import { apiRequest } from '../client'

vi.mock('../client', () => ({
  apiRequest: vi.fn(),
}))

const mockDashboardResponse = {
  customer: {
    id: 12,
    full_name: 'Jane Doe',
    email: 'jane@example.com',
    phone: null,
    created_at: '2026-12-28T10:00:00Z',
  },
  total_tickets: 3,
  ticket_counts: {
    open: 1,
    in_progress: 1,
    waiting_on_customer: 0,
    resolved: 1,
    closed: 0,
  },
  recent_tickets: [
    {
      id: 1042,
      subject: 'Where is my order?',
      status: 'open',
      priority: 'high',
      created_at: '2026-12-28T11:00:00Z',
      updated_at: '2026-12-28T12:00:00Z',
    },
  ],
}

describe('getCustomerDashboard', () => {
  afterEach(() => {
    vi.clearAllMocks()
  })

  it('requests the authenticated customer dashboard endpoint', async () => {
    vi.mocked(apiRequest).mockResolvedValue(mockDashboardResponse)

    await getCustomerDashboard('customer-access-token')

    expect(apiRequest).toHaveBeenCalledWith(
      '/api/v1/customers/me/dashboard',
      'customer-access-token',
    )
  })

  it('returns the customer dashboard data from the API', async () => {
    vi.mocked(apiRequest).mockResolvedValue(mockDashboardResponse)

    const result = await getCustomerDashboard('customer-access-token')

    expect(result).toEqual(mockDashboardResponse)
    expect(result.customer.full_name).toBe('Jane Doe')
    expect(result.total_tickets).toBe(3)
    expect(result.ticket_counts.open).toBe(1)
    expect(result.recent_tickets).toHaveLength(1)
  })
})
