import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import CustomerRegistrationPage from '../CustomerRegistrationPage'
import { registerCustomer } from '../../../api/auth'

vi.mock('../../../api/auth', () => ({
  registerCustomer: vi.fn(),
}))

describe('CustomerRegistrationPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('displays the customer registration form', () => {
    render(
      <MemoryRouter>
        <CustomerRegistrationPage onRegistrationSuccess={vi.fn()} />
      </MemoryRouter>,
    )

    expect(
      screen.getByRole('heading', { name: /create your account/i }),
    ).toBeInTheDocument()

    expect(screen.getByLabelText(/full name/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/email address/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/phone/i)).toBeInTheDocument()

    expect(
      screen.getByRole('button', { name: /create account/i }),
    ).toBeInTheDocument()
  })

  it('provides navigation to customer sign-in and the homepage', () => {
    const { container } = render(
      <MemoryRouter>
        <CustomerRegistrationPage onRegistrationSuccess={vi.fn()} />
      </MemoryRouter>,
    )

    expect(
      container.querySelector('a[href="/customer/login"]'),
    ).toBeInTheDocument()

    expect(container.querySelector('a[href="/"]')).toBeInTheDocument()
  })

  it('submits customer registration details', async () => {
    vi.mocked(registerCustomer).mockResolvedValue({
      id: 1,
      full_name: 'Jane Doe',
      email: 'jane@example.com',
      phone: '0771234567',
      created_at: '2026-12-29T08:00:00Z',
    })

    const onRegistrationSuccess = vi.fn()

    render(
      <MemoryRouter>
        <CustomerRegistrationPage
          onRegistrationSuccess={onRegistrationSuccess}
        />
      </MemoryRouter>,
    )

    fireEvent.change(screen.getByLabelText(/full name/i), {
      target: { value: 'Jane Doe' },
    })

    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'jane@example.com' },
    })

    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'secure-password' },
    })

    fireEvent.change(screen.getByLabelText(/phone/i), {
      target: { value: '0771234567' },
    })

    fireEvent.click(
      screen.getByRole('button', { name: /create account/i }),
    )

    await waitFor(() => {
      expect(registerCustomer).toHaveBeenCalledWith({
        full_name: 'Jane Doe',
        email: 'jane@example.com',
        password: 'secure-password',
        phone: '0771234567',
      })
    })

    expect(onRegistrationSuccess).toHaveBeenCalled()
  })

  it('allows registration without an optional phone number', async () => {
    vi.mocked(registerCustomer).mockResolvedValue({
      id: 2,
      full_name: 'John Doe',
      email: 'john@example.com',
      phone: null,
      created_at: '2026-12-29T08:00:00Z',
    })

    render(
      <MemoryRouter>
        <CustomerRegistrationPage onRegistrationSuccess={vi.fn()} />
      </MemoryRouter>,
    )

    fireEvent.change(screen.getByLabelText(/full name/i), {
      target: { value: 'John Doe' },
    })

    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'john@example.com' },
    })

    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'secure-password' },
    })

    fireEvent.click(
      screen.getByRole('button', { name: /create account/i }),
    )

    await waitFor(() => {
      expect(registerCustomer).toHaveBeenCalledWith({
        full_name: 'John Doe',
        email: 'john@example.com',
        password: 'secure-password',
      })
    })
  })

  it('displays an error when registration fails', async () => {
    vi.mocked(registerCustomer).mockRejectedValue(
      new Error('An account with this email already exists.'),
    )

    render(
      <MemoryRouter>
        <CustomerRegistrationPage onRegistrationSuccess={vi.fn()} />
      </MemoryRouter>,
    )

    fireEvent.change(screen.getByLabelText(/full name/i), {
      target: { value: 'Jane Doe' },
    })

    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'jane@example.com' },
    })

    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'secure-password' },
    })

    fireEvent.click(
      screen.getByRole('button', { name: /create account/i }),
    )

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent('An account with this email already exists.')
  })
})