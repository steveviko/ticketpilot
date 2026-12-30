
import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  createCustomerTicket,
  getCustomerDashboard,
  getCustomerTickets,
} from '../customerPortal'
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

const mockCustomerTicket = {
  id: 1043,
  subject: 'I need help with my account',
  status: 'open',
  priority: 'normal',
  created_at: '2026-12-29T09:00:00Z',
  updated_at: '2026-12-29T09:00:00Z',
}

const mockCustomerTicketList = {
  items: [mockCustomerTicket],
  total: 1,
  limit: 20,
  offset: 0,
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

describe('createCustomerTicket', () => {
  afterEach(() => {
    vi.clearAllMocks()
  })

  it('sends the ticket details to the authenticated customer endpoint', async () => {
    const ticketData = {
      subject: 'I need help with my account',
      description: 'I cannot access my account.',
      priority: 'normal' as const,
    }

    vi.mocked(apiRequest).mockResolvedValue(mockCustomerTicket)

    await createCustomerTicket('customer-access-token', ticketData)

    expect(apiRequest).toHaveBeenCalledWith(
      '/api/v1/customers/me/tickets',
      'customer-access-token',
      {
        method: 'POST',
        body: JSON.stringify(ticketData),
      },
    )
  })

  it('returns the created ticket summary', async () => {
    const ticketData = {
      subject: 'I need help with my account',
      description: 'I cannot access my account.',
    }

    vi.mocked(apiRequest).mockResolvedValue(mockCustomerTicket)

    const result = await createCustomerTicket(
      'customer-access-token',
      ticketData,
    )

    expect(result).toEqual(mockCustomerTicket)
    expect(result.id).toBe(1043)
    expect(result.status).toBe('open')
  })
})

describe('getCustomerTickets', () => {
  afterEach(() => {
    vi.clearAllMocks()
  })

  it('requests the authenticated customer ticket history with default pagination', async () => {
    vi.mocked(apiRequest).mockResolvedValue(mockCustomerTicketList)

    await getCustomerTickets('customer-access-token')

    expect(apiRequest).toHaveBeenCalledWith(
      '/api/v1/customers/me/tickets?limit=20&offset=0',
      'customer-access-token',
    )
  })

  it('includes custom pagination values in the request', async () => {
    vi.mocked(apiRequest).mockResolvedValue(mockCustomerTicketList)

    await getCustomerTickets('customer-access-token', 10, 20)

    expect(apiRequest).toHaveBeenCalledWith(
      '/api/v1/customers/me/tickets?limit=10&offset=20',
      'customer-access-token',
    )
  })

  it('returns the paginated customer ticket history', async () => {
    vi.mocked(apiRequest).mockResolvedValue(mockCustomerTicketList)

    const result = await getCustomerTickets('customer-access-token')

    expect(result).toEqual(mockCustomerTicketList)
    expect(result.items).toHaveLength(1)
    expect(result.total).toBe(1)
    expect(result.items[0].subject).toBe(
      'I need help with my account',
    )
  })
})
