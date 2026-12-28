
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import CustomersPage from '../features/customers/CustomersPage'
import CustomerDetailPage from '../features/customers/CustomerDetailPage'
import {
  getCustomer,
  getCustomerTickets,
  getCustomers,
} from '../api/customers'

vi.mock('../api/customers', () => ({
  getCustomer: vi.fn(),
  getCustomerTickets: vi.fn(),
  getCustomers: vi.fn(),
}))

const mockCustomer = {
  id: 1,
  full_name: 'James Okello',
  email: 'jamesokello@gmail.com',
  phone: '0772384775',
  created_at: '2026-12-27T08:00:00Z',
  ticket_count: 1,
}

const mockTicket = {
  id: 1,
  customer_id: 1,
  subject: 'No able to login',
  description: 'Customer cannot log in.',
  status: 'in_progress' as const,
  priority: 'high' as const,
  created_at: '2026-12-27T08:00:00Z',
  updated_at: '2026-12-27T08:00:00Z',
  customer: {
    id: 1,
    full_name: 'James Okello',
    email: 'jamesokello@gmail.com',
  },
}

const mockCustomersResponse = {
  items: [mockCustomer],
  total: 1,
  limit: 20,
  offset: 0,
}

const accessToken = 'test-access-token'

describe('Customer directory', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(getCustomers).mockResolvedValue(mockCustomersResponse)
  })

  it('displays customers returned by the API', async () => {
    render(
      <MemoryRouter>
        <CustomersPage accessToken={accessToken} />
      </MemoryRouter>,
    )

    expect(await screen.findByText('James Okello')).toBeInTheDocument()
    expect(screen.getByText('jamesokello@gmail.com')).toBeInTheDocument()
    expect(screen.getByText('0772384775')).toBeInTheDocument()

    expect(getCustomers).toHaveBeenCalledWith(accessToken, 20, 0)
  })

  it('displays an error when the customer request fails', async () => {
    vi.mocked(getCustomers).mockRejectedValue(
      new Error('Unable to load customers.'),
    )

    render(
      <MemoryRouter>
        <CustomersPage accessToken={accessToken} />
      </MemoryRouter>,
    )

    expect(
      await screen.findByText('Unable to load customers.'),
    ).toBeInTheDocument()

    expect(
      screen.getByRole('button', { name: /retry/i }),
    ).toBeInTheDocument()
  })
})

describe('Customer profile', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(getCustomer).mockResolvedValue(mockCustomer)
    vi.mocked(getCustomerTickets).mockResolvedValue([mockTicket])
  })

  it('displays customer information and ticket history', async () => {
    render(
      <MemoryRouter initialEntries={['/customers/1']}>
        <Routes>
          <Route
            path="/customers/:customerId"
            element={<CustomerDetailPage accessToken={accessToken} />}
          />
        </Routes>
      </MemoryRouter>,
    )

    expect(
      await screen.findByRole('heading', { name: 'James Okello' }),
    ).toBeInTheDocument()

    expect(screen.getByText('jamesokello@gmail.com')).toBeInTheDocument()
    expect(screen.getByText('0772384775')).toBeInTheDocument()
    expect(
    screen.getByRole('link', { name: /no able to login/i }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('link', { name: /#1 - no able to login/i }),
    ).toHaveAttribute('href', '/tickets/1')

    expect(getCustomer).toHaveBeenCalledWith(accessToken, 1)
    expect(getCustomerTickets).toHaveBeenCalledWith(accessToken, 1)
  })

  it('displays a message when the customer has no tickets', async () => {
    vi.mocked(getCustomerTickets).mockResolvedValue([])

    render(
      <MemoryRouter initialEntries={['/customers/1']}>
        <Routes>
          <Route
            path="/customers/:customerId"
            element={<CustomerDetailPage accessToken={accessToken} />}
          />
        </Routes>
      </MemoryRouter>,
    )

    expect(
      await screen.findByText(
        'This customer has not created any tickets yet.',
      ),
    ).toBeInTheDocument()
  })

  it('rejects an invalid customer ID without calling the API', async () => {
    render(
      <MemoryRouter initialEntries={['/customers/invalid']}>
        <Routes>
          <Route
            path="/customers/:customerId"
            element={<CustomerDetailPage accessToken={accessToken} />}
          />
        </Routes>
      </MemoryRouter>,
    )

    expect(
      await screen.findByText('Invalid customer ID.'),
    ).toBeInTheDocument()

    await waitFor(() => {
      expect(getCustomer).not.toHaveBeenCalled()
      expect(getCustomerTickets).not.toHaveBeenCalled()
    })
  })
})
