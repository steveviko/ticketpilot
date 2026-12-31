
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../App'
import {
  login,
  loginCustomer,
} from '../api/auth'
import { getTickets } from '../api/tickets'
import { triageTicket } from '../api/triage'
import {
  getCustomerDashboard,
  getCustomerTickets,
} from '../api/customerPortal'
import type { CustomerDashboardResponse } from '../types/customerDashboard'
import type { CustomerTicketListResponse } from '../types/customerTickets'

vi.mock('../api/auth', () => ({
  login: vi.fn(),
  loginCustomer: vi.fn(),
  registerCustomer: vi.fn(),
}))

vi.mock('../api/tickets', () => ({
  getTickets: vi.fn(),
}))

vi.mock('../api/triage', () => ({
  triageTicket: vi.fn(),
}))

vi.mock('../api/customerPortal', () => ({
  getCustomerDashboard: vi.fn(),
  createCustomerTicket: vi.fn(),
  getCustomerTickets: vi.fn(),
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
  ],
  total: 1,
  limit: 20,
  offset: 0,
}

const mockCustomerDashboard: CustomerDashboardResponse = {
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

const mockCustomerTickets: CustomerTicketListResponse = {
  items: [
    {
      id: 1043,
      subject: 'I need help with my account',
      status: 'open',
      priority: 'normal',
      created_at: '2026-12-29T09:00:00Z',
      updated_at: '2026-12-29T09:00:00Z',
    },
  ],
  total: 1,
  limit: 20,
  offset: 0,
}

describe('TicketPilot application shell', () => {
  beforeEach(() => {
    vi.clearAllMocks()

    window.history.pushState({}, '', '/')

    vi.mocked(getTickets).mockResolvedValue(mockTicketsResponse)

    vi.mocked(getCustomerDashboard).mockResolvedValue(
      mockCustomerDashboard,
    )

    vi.mocked(getCustomerTickets).mockResolvedValue(
      mockCustomerTickets,
    )
  })

  it('displays the public homepage at the root route', () => {
    render(<App />)

    expect(
      screen.getByRole('heading', {
        name: /support that keeps things moving/i,
      }),
    ).toBeInTheDocument()

    expect(
      screen.getByRole('link', { name: /ticketpilot home/i }),
    ).toHaveAttribute('href', '/')
  })

  it('displays the login page at the login route', () => {
    window.history.pushState({}, '', '/login')
    render(<App />)

    expect(
      screen.getByRole('heading', { name: /welcome back/i }),
    ).toBeInTheDocument()
  })

  it('redirects unauthenticated users from protected routes to login', () => {
    window.history.pushState({}, '', '/dashboard')
    render(<App />)

    expect(
      screen.getByRole('heading', { name: /welcome back/i }),
    ).toBeInTheDocument()
  })

  it('displays the dashboard after successful login', async () => {
    vi.mocked(login).mockResolvedValue({
      access_token: 'test-access-token',
      token_type: 'bearer',
    })

    window.history.pushState({}, '', '/login')
    render(<App />)

    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'agent@example.com' },
    })

    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'secure-password' },
    })

    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    await waitFor(() => {
      expect(
        screen.getByRole('navigation', { name: /main navigation/i }),
      ).toBeInTheDocument()
    })

    expect(
      screen.getByRole('link', { name: /dashboard/i }),
    ).toBeInTheDocument()

    expect(
      screen.getByRole('link', { name: /tickets/i }),
    ).toBeInTheDocument()

    expect(
      await screen.findByText('Where is my order?'),
    ).toBeInTheDocument()

    expect(getTickets).toHaveBeenCalledWith('test-access-token')
  })

  it('returns to the login page after signing out', async () => {
    vi.mocked(login).mockResolvedValue({
      access_token: 'test-access-token',
      token_type: 'bearer',
    })

    window.history.pushState({}, '', '/login')
    render(<App />)

    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'agent@example.com' },
    })

    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'secure-password' },
    })

    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    await screen.findByRole('navigation', {
      name: /main navigation/i,
    })

    fireEvent.click(screen.getByRole('button', { name: /sign out/i }))

    expect(
      screen.getByRole('heading', { name: /welcome back/i }),
    ).toBeInTheDocument()
  })

  it('displays the customer login page at the customer login route', () => {
    window.history.pushState({}, '', '/customer/login')
    render(<App />)

    expect(
      screen.getByRole('heading', { name: /customer sign in/i }),
    ).toBeInTheDocument()
  })

  it('displays the customer registration page at the register route', () => {
    window.history.pushState({}, '', '/register')
    render(<App />)

    expect(
      screen.getByRole('heading', { name: /create your account/i }),
    ).toBeInTheDocument()
  })

  it('does not use the agent login endpoint for customer login', async () => {
    vi.mocked(loginCustomer).mockResolvedValue({
      access_token: 'customer-access-token',
      token_type: 'bearer',
    })

    window.history.pushState({}, '', '/customer/login')
    render(<App />)

    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'customer@example.com' },
    })

    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'secure-password' },
    })

    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    await waitFor(() => {
      expect(loginCustomer).toHaveBeenCalledWith({
        email: 'customer@example.com',
        password: 'secure-password',
      })
    })

    expect(login).not.toHaveBeenCalled()
  })

  it('displays AI Triage in the authenticated agent navigation', async () => {
    vi.mocked(login).mockResolvedValue({
      access_token: 'test-access-token',
      token_type: 'bearer',
    })

    window.history.pushState({}, '', '/login')
    render(<App />)

    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'agent@example.com' },
    })

    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'secure-password' },
    })

    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    const triageLink = await screen.findByRole('link', {
      name: /ai triage/i,
    })

    expect(triageLink).toHaveAttribute('href', '/ai-triage')
  })

  it('allows an authenticated agent to open and submit AI Triage', async () => {
    vi.mocked(login).mockResolvedValue({
      access_token: 'test-access-token',
      token_type: 'bearer',
    })

    vi.mocked(triageTicket).mockResolvedValue({
      category: 'shipping',
      tools_called: [
        'classify_ticket_category',
        'lookup_order_status',
      ],
      drafted_reply: 'Your order has been shipped.',
      safety_limit_reached: false,
    })

    window.history.pushState({}, '', '/login')
    render(<App />)

    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'agent@example.com' },
    })

    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'secure-password' },
    })

    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    fireEvent.click(
      await screen.findByRole('link', { name: /ai triage/i }),
    )

    expect(
      await screen.findByRole('heading', { name: /ai triage/i }),
    ).toBeInTheDocument()

    fireEvent.change(screen.getByLabelText(/ticket subject/i), {
      target: { value: 'Where is my order?' },
    })

    fireEvent.change(screen.getByLabelText(/ticket details/i), {
      target: { value: 'My package has not arrived.' },
    })

    fireEvent.click(
      screen.getByRole('button', { name: /run ai triage/i }),
    )

    await waitFor(() => {
      expect(triageTicket).toHaveBeenCalledWith(
        'test-access-token',
        {
          subject: 'Where is my order?',
          body: 'My package has not arrived.',
        },
      )
    })

    expect(
      await screen.findByText('Your order has been shipped.'),
    ).toBeInTheDocument()
  })

  it('redirects unauthenticated users from AI Triage to agent login', () => {
    window.history.pushState({}, '', '/ai-triage')
    render(<App />)

    expect(
      screen.getByRole('heading', { name: /welcome back/i }),
    ).toBeInTheDocument()
  })

  it('makes the global assistant available to public visitors', () => {
    window.history.pushState({}, '', '/')
    render(<App />)

    fireEvent.click(
      screen.getByRole('button', { name: /open ai assistant/i }),
    )

    expect(
      screen.getByRole('region', {
        name: /ticketpilot ai assistant/i,
      }),
    ).toBeInTheDocument()

    expect(screen.getByText('General assistance')).toBeInTheDocument()
  })

  it('makes the customer assistant available after customer login', async () => {
    vi.mocked(loginCustomer).mockResolvedValue({
      access_token: 'customer-access-token',
      token_type: 'bearer',
    })

    window.history.pushState({}, '', '/customer/login')
    render(<App />)

    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'customer@example.com' },
    })

    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'secure-password' },
    })

    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    await waitFor(() => {
      expect(loginCustomer).toHaveBeenCalledWith({
        email: 'customer@example.com',
        password: 'secure-password',
      })
    })

    fireEvent.click(
      screen.getByRole('button', { name: /open ai assistant/i }),
    )

    expect(
      screen.getByRole('region', {
        name: /ticketpilot ai assistant/i,
      }),
    ).toBeInTheDocument()

    expect(screen.getByText('Customer support')).toBeInTheDocument()
  })

  it('makes the agent assistant available after agent login', async () => {
    vi.mocked(login).mockResolvedValue({
      access_token: 'test-access-token',
      token_type: 'bearer',
    })

    window.history.pushState({}, '', '/login')
    render(<App />)

    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'agent@example.com' },
    })

    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'secure-password' },
    })

    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    await screen.findByRole('navigation', {
      name: /main navigation/i,
    })

    fireEvent.click(
      screen.getByRole('button', { name: /open ai assistant/i }),
    )

    expect(
      screen.getByRole('region', {
        name: /ticketpilot ai assistant/i,
      }),
    ).toBeInTheDocument()

    expect(screen.getByText('Agent support')).toBeInTheDocument()
  })

  it('navigates from the public homepage to customer sign in', () => {
    window.history.pushState({}, '', '/')
    render(<App />)

    const customerSignInLink = screen
      .getAllByRole('link')
      .find((link) => link.getAttribute('href') === '/customer/login')

    expect(customerSignInLink).toBeDefined()
    fireEvent.click(customerSignInLink!)

    expect(
      screen.getByRole('heading', { name: /customer sign in/i }),
    ).toBeInTheDocument()
  })

  it('navigates from customer sign in to registration', () => {
    window.history.pushState({}, '', '/customer/login')
    render(<App />)

    const registrationLink = screen
      .getAllByRole('link')
      .find((link) => link.getAttribute('href') === '/register')

    expect(registrationLink).toBeDefined()
    fireEvent.click(registrationLink!)

    expect(
      screen.getByRole('heading', { name: /create your account/i }),
    ).toBeInTheDocument()
  })

  it('navigates from customer registration back to customer sign in', () => {
    window.history.pushState({}, '', '/register')
    render(<App />)

    const customerSignInLink = screen
      .getAllByRole('link')
      .find((link) => link.getAttribute('href') === '/customer/login')

    expect(customerSignInLink).toBeDefined()
    fireEvent.click(customerSignInLink!)

    expect(
      screen.getByRole('heading', { name: /customer sign in/i }),
    ).toBeInTheDocument()
  })

  it('allows an authenticated customer to navigate from dashboard to homepage and back', async () => {
    vi.mocked(loginCustomer).mockResolvedValue({
      access_token: 'customer-access-token',
      token_type: 'bearer',
    })

    window.history.pushState({}, '', '/customer/login')
    render(<App />)

    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'customer@example.com' },
    })

    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'secure-password' },
    })

    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    // Wait for successful authentication and dashboard data loading.
    expect(
      await screen.findByRole('heading', {
        name: /welcome, jane doe/i,
      }),
    ).toBeInTheDocument()

    expect(window.location.pathname).toBe('/customer/dashboard')

    // Navigate from the customer dashboard to the homepage.
    const dashboardHomeLink = screen.getByRole('link', {
      name: /ticketpilot home/i,
    })

    expect(dashboardHomeLink).toHaveAttribute('href', '/')

    fireEvent.click(dashboardHomeLink)

    expect(
      await screen.findByRole('heading', {
        name: /support that keeps things moving/i,
      }),
    ).toBeInTheDocument()

    expect(window.location.pathname).toBe('/')

    // The authenticated homepage must provide a route back to the dashboard.
    const customerDashboardLink = screen.getByRole('link', {
      name: /my dashboard/i,
    })

    expect(customerDashboardLink).toHaveAttribute(
      'href',
      '/customer/dashboard',
    )

    fireEvent.click(customerDashboardLink)

    // Confirm that the customer returns to the dashboard without signing in again.
    expect(
      await screen.findByRole('heading', {
        name: /welcome, jane doe/i,
      }),
    ).toBeInTheDocument()

    expect(window.location.pathname).toBe('/customer/dashboard')

    expect(getCustomerDashboard).toHaveBeenCalledWith(
      'customer-access-token',
    )
  })
})
