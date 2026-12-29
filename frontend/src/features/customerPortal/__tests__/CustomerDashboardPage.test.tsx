
import { afterEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import { getCustomerDashboard } from '../../../api/customerPortal'
import type { CustomerDashboardResponse } from '../../../types/customerDashboard'
import CustomerDashboardPage from '../CustomerDashboardPage'

vi.mock('../../../api/customerPortal', () => ({
  getCustomerDashboard: vi.fn(),
}))

const mockDashboardResponse: CustomerDashboardResponse = {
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

describe('CustomerDashboardPage', () => {
  afterEach(() => {
    vi.clearAllMocks()
  })

  it('shows a loading state while fetching dashboard data', () => {
    vi.mocked(getCustomerDashboard).mockReturnValue(
      new Promise(() => {}),
    )

    render(
      <CustomerDashboardPage
        accessToken="customer-access-token"
        onLogout={vi.fn()}
      />,
    )

    expect(screen.getByText('Loading your dashboard...')).toBeInTheDocument()
  })

  it('loads and displays the customer profile and ticket statistics', async () => {
    vi.mocked(getCustomerDashboard).mockResolvedValue(
      mockDashboardResponse,
    )

    render(
      <CustomerDashboardPage
        accessToken="customer-access-token"
        onLogout={vi.fn()}
      />,
    )

    expect(
      await screen.findByRole('heading', { name: 'Welcome, Jane Doe' }),
    ).toBeInTheDocument()

    expect(screen.getByText('jane@example.com')).toBeInTheDocument()
    expect(screen.getByText('3')).toBeInTheDocument()

    expect(screen.getAllByText('Open')).toHaveLength(2)
    expect(screen.getByText('In Progress')).toBeInTheDocument()
    expect(screen.getByText('Waiting on Customer')).toBeInTheDocument()
    expect(screen.getByText('Resolved')).toBeInTheDocument()
    expect(screen.getByText('Closed')).toBeInTheDocument()

    expect(getCustomerDashboard).toHaveBeenCalledWith(
      'customer-access-token',
    )
  })

  it('displays recent ticket summaries without exposing descriptions', async () => {
    vi.mocked(getCustomerDashboard).mockResolvedValue(
      mockDashboardResponse,
    )

    render(
      <CustomerDashboardPage
        accessToken="customer-access-token"
        onLogout={vi.fn()}
      />,
    )

    expect(
      await screen.findByText('Where is my order?'),
    ).toBeInTheDocument()

    expect(screen.getByText('TKT-1042')).toBeInTheDocument()
    expect(screen.getByText('High')).toBeInTheDocument()
  })

  it('displays an error and allows the customer to retry', async () => {
    vi.mocked(getCustomerDashboard)
      .mockRejectedValueOnce(new Error('Network error'))
      .mockResolvedValueOnce(mockDashboardResponse)

    render(
      <CustomerDashboardPage
        accessToken="customer-access-token"
        onLogout={vi.fn()}
      />,
    )

    expect(
      await screen.findByText("We couldn't load your dashboard."),
    ).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))

    expect(
      await screen.findByRole('heading', { name: 'Welcome, Jane Doe' }),
    ).toBeInTheDocument()

    expect(getCustomerDashboard).toHaveBeenCalledTimes(2)
  })

  it('calls the logout handler when the customer signs out', async () => {
    vi.mocked(getCustomerDashboard).mockResolvedValue(
      mockDashboardResponse,
    )

    const onLogout = vi.fn()

    render(
      <CustomerDashboardPage
        accessToken="customer-access-token"
        onLogout={onLogout}
      />,
    )

    await screen.findByRole('heading', { name: 'Welcome, Jane Doe' })

    fireEvent.click(screen.getByRole('button', { name: 'Sign Out' }))

    expect(onLogout).toHaveBeenCalledOnce()
  })
})
