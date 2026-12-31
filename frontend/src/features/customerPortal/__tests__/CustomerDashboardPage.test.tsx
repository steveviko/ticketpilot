
import { afterEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import {
  createCustomerTicket,
  getCustomerDashboard,
  getCustomerTickets,
} from '../../../api/customerPortal'
import type { CustomerDashboardResponse } from '../../../types/customerDashboard'
import type {
  CustomerTicketListResponse,
  CustomerTicketSummary,
} from '../../../types/customerTickets'
import CustomerDashboardPage from '../CustomerDashboardPage'

vi.mock('../../../api/customerPortal', () => ({
  getCustomerDashboard: vi.fn(),
  createCustomerTicket: vi.fn(),
  getCustomerTickets: vi.fn(),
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

const mockCustomerTicket: CustomerTicketSummary = {
  id: 1043,
  subject: 'I need help with my account',
  status: 'open',
  priority: 'normal',
  created_at: '2026-12-29T09:00:00Z',
  updated_at: '2026-12-29T09:00:00Z',
}

const mockTicketList: CustomerTicketListResponse = {
  items: [mockCustomerTicket],
  total: 1,
  limit: 20,
  offset: 0,
}

describe('CustomerDashboardPage', () => {
  afterEach(() => {
    vi.clearAllMocks()
  })

  function mockInitialDashboard(
    dashboard = mockDashboardResponse,
    tickets = mockTicketList,
  ) {
    vi.mocked(getCustomerDashboard).mockResolvedValue(dashboard)
    vi.mocked(getCustomerTickets).mockResolvedValue(tickets)
  }

  function renderDashboard() {
    return render(
      <MemoryRouter>
        <CustomerDashboardPage
          accessToken="customer-access-token"
          onLogout={vi.fn()}
        />
      </MemoryRouter>,
    )
  }

  it('shows a loading state while fetching dashboard data', () => {
    vi.mocked(getCustomerDashboard).mockReturnValue(
      new Promise(() => {}),
    )
    vi.mocked(getCustomerTickets).mockReturnValue(
      new Promise(() => {}),
    )

    renderDashboard()

    expect(screen.getByText('Loading your dashboard...')).toBeInTheDocument()
  })

  it('loads and displays the customer profile and ticket statistics', async () => {
    mockInitialDashboard()

    renderDashboard()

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

  it('provides a navigation link to the public homepage', async () => {
    mockInitialDashboard()

    renderDashboard()

    const homeLink = await screen.findByRole('link', {
      name: /ticketpilot home/i,
    })

    expect(homeLink).toHaveAttribute('href', '/')
  })

  it('displays recent ticket summaries without exposing descriptions', async () => {
    mockInitialDashboard()

    renderDashboard()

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
    vi.mocked(getCustomerTickets).mockResolvedValue(mockTicketList)

    renderDashboard()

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
    mockInitialDashboard()

    const onLogout = vi.fn()

    render(
      <MemoryRouter>
        <CustomerDashboardPage
          accessToken="customer-access-token"
          onLogout={onLogout}
        />
      </MemoryRouter>,
    )

    await screen.findByRole('heading', { name: 'Welcome, Jane Doe' })

    fireEvent.click(screen.getByRole('button', { name: 'Sign Out' }))

    expect(onLogout).toHaveBeenCalledOnce()
  })

  it('loads and displays the complete customer ticket history', async () => {
    mockInitialDashboard()

    renderDashboard()

    expect(
      await screen.findByRole('heading', { name: 'Your Ticket History' }),
    ).toBeInTheDocument()

    expect(
      screen.getByText('I need help with my account'),
    ).toBeInTheDocument()

    expect(screen.getByText('TKT-1043')).toBeInTheDocument()
    expect(getCustomerTickets).toHaveBeenCalledWith(
      'customer-access-token',
      20,
      0,
    )
  })

  it('displays an empty state when the customer has no tickets', async () => {
    mockInitialDashboard(mockDashboardResponse, {
      items: [],
      total: 0,
      limit: 20,
      offset: 0,
    })

    renderDashboard()

    expect(
      await screen.findByText("You don't have any tickets yet."),
    ).toBeInTheDocument()
  })

  it('submits a new ticket and refreshes dashboard and history', async () => {
    mockInitialDashboard()

    vi.mocked(createCustomerTicket).mockResolvedValue(mockCustomerTicket)

    renderDashboard()

    await screen.findByRole('heading', { name: 'Welcome, Jane Doe' })

    fireEvent.change(screen.getByLabelText('Subject'), {
      target: { value: 'I need help with my account' },
    })

    fireEvent.change(screen.getByLabelText('Description'), {
      target: { value: 'I cannot access my account.' },
    })

    fireEvent.change(screen.getByLabelText('Priority'), {
      target: { value: 'high' },
    })

    fireEvent.click(screen.getByRole('button', { name: 'Submit Ticket' }))

    await waitFor(() => {
      expect(createCustomerTicket).toHaveBeenCalledWith(
        'customer-access-token',
        {
          subject: 'I need help with my account',
          description: 'I cannot access my account.',
          priority: 'high',
        },
      )
    })

    expect(
      await screen.findByText('Your ticket has been submitted successfully.'),
    ).toBeInTheDocument()

    expect(getCustomerDashboard).toHaveBeenCalledTimes(2)
    expect(getCustomerTickets).toHaveBeenCalledTimes(2)
  })

  it('displays an error when ticket submission fails', async () => {
    mockInitialDashboard()

    vi.mocked(createCustomerTicket).mockRejectedValue(
      new Error('Submission failed'),
    )

    renderDashboard()

    await screen.findByRole('heading', { name: 'Welcome, Jane Doe' })

    fireEvent.change(screen.getByLabelText('Subject'), {
      target: { value: 'Account problem' },
    })

    fireEvent.change(screen.getByLabelText('Description'), {
      target: { value: 'I cannot sign in.' },
    })

    fireEvent.click(screen.getByRole('button', { name: 'Submit Ticket' }))

    expect(
      await screen.findByText('Submission failed'),
    ).toBeInTheDocument()
  })

  it('loads the next page of ticket history', async () => {
    const secondPageTicket: CustomerTicketSummary = {
      ...mockCustomerTicket,
      id: 1044,
      subject: 'A different support request',
    }

    mockInitialDashboard(mockDashboardResponse, {
      items: [mockCustomerTicket],
      total: 21,
      limit: 20,
      offset: 0,
    })

    vi.mocked(getCustomerTickets).mockResolvedValueOnce({
      items: [mockCustomerTicket],
      total: 21,
      limit: 20,
      offset: 0,
    }).mockResolvedValueOnce({
      items: [secondPageTicket],
      total: 21,
      limit: 20,
      offset: 20,
    })

    renderDashboard()

    expect(
      await screen.findByText('I need help with my account'),
    ).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Next' }))

    expect(
      await screen.findByText('A different support request'),
    ).toBeInTheDocument()

    expect(getCustomerTickets).toHaveBeenLastCalledWith(
      'customer-access-token',
      20,
      20,
    )
  })
})
