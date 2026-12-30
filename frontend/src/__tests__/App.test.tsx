
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../App'
import {
  login,
  loginCustomer,
} from '../api/auth'
import { getTickets } from '../api/tickets'

vi.mock('../api/auth', () => ({
  login: vi.fn(),
  loginCustomer: vi.fn(),
  registerCustomer: vi.fn(),
}))

vi.mock('../api/tickets', () => ({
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

    await screen.findByRole('navigation', { name: /main navigation/i })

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
})
