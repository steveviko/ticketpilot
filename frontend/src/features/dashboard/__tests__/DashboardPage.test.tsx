
import { render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import DashboardPage from '../DashboardPage'
import { getTickets } from '../../../api/tickets'

vi.mock('../../../api/tickets', () => ({
  getTickets: vi.fn(),
}))

const mockTicketsResponse = {
  items: [
    {
      id: 1042,
      customer_id: 1,
      subject: 'Where is my order?',
      description: 'Customer wants an order update.',
      status: 'open' as const,
      priority: 'high' as const,
      created_at: '2026-12-27T08:00:00Z',
      updated_at: '2026-12-27T08:00:00Z',
      customer: {
        id: 1,
        full_name: 'John Smith',
        email: 'john@example.com',
      },
    },
    {
      id: 1041,
      customer_id: 2,
      subject: 'Unable to update my account',
      description: 'Customer cannot update account details.',
      status: 'in_progress' as const,
      priority: 'normal' as const,
      created_at: '2026-12-26T08:00:00Z',
      updated_at: '2026-12-26T08:00:00Z',
      customer: {
        id: 2,
        full_name: 'Sarah Johnson',
        email: 'sarah@example.com',
      },
    },
    {
      id: 1040,
      customer_id: 3,
      subject: 'Refund request for order',
      description: 'Customer requested a refund.',
      status: 'waiting_on_customer' as const,
      priority: 'urgent' as const,
      created_at: '2026-12-25T08:00:00Z',
      updated_at: '2026-12-25T08:00:00Z',
      customer: {
        id: 3,
        full_name: 'Michael Brown',
        email: 'michael@example.com',
      },
    },
  ],
  total: 3,
  limit: 20,
  offset: 0,
}

describe('DashboardPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(getTickets).mockResolvedValue(mockTicketsResponse)
  })

  it('displays the dashboard heading and introduction', async () => {
    render(<DashboardPage accessToken="test-access-token" />)

    expect(
      screen.getByRole('heading', { name: /dashboard/i }),
    ).toBeInTheDocument()

    expect(
      screen.getByText(/overview of your support activity/i),
    ).toBeInTheDocument()

    await screen.findByText('Where is my order?')
  })

  it('requests tickets using the authenticated access token', async () => {
    render(<DashboardPage accessToken="test-access-token" />)

    await screen.findByText('Where is my order?')

    expect(getTickets).toHaveBeenCalledWith('test-access-token')
  })

  it('displays tickets returned by the API', async () => {
    render(<DashboardPage accessToken="test-access-token" />)

    expect(await screen.findByText('Where is my order?')).toBeInTheDocument()
    expect(
      screen.getByText('Unable to update my account'),
    ).toBeInTheDocument()
    expect(
      screen.getByText('Refund request for order'),
    ).toBeInTheDocument()

    expect(screen.getByText('John Smith')).toBeInTheDocument()
    expect(screen.getByText('Sarah Johnson')).toBeInTheDocument()
    expect(screen.getByText('Michael Brown')).toBeInTheDocument()
  })

  it('displays the recent tickets section', async () => {
    render(<DashboardPage accessToken="test-access-token" />)

    expect(
      screen.getByRole('heading', { name: /recent tickets/i }),
    ).toBeInTheDocument()

    await screen.findByText('Where is my order?')
  })
})
