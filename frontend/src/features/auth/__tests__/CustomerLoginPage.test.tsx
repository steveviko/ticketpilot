import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import CustomerLoginPage from '../CustomerLoginPage'
import { loginCustomer } from '../../../api/auth'

vi.mock('../../../api/auth', () => ({
  loginCustomer: vi.fn(),
}))

describe('CustomerLoginPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('displays the customer login form', () => {
    render(
      <MemoryRouter>
        <CustomerLoginPage onLoginSuccess={vi.fn()} />
      </MemoryRouter>,
    )

    expect(
      screen.getByRole('heading', { name: /customer sign in/i }),
    ).toBeInTheDocument()

    expect(screen.getByLabelText(/email address/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument()

    expect(
      screen.getByRole('button', { name: /sign in/i }),
    ).toBeInTheDocument()
  })

  it('provides navigation to registration and the homepage', () => {
    const { container } = render(
      <MemoryRouter>
        <CustomerLoginPage onLoginSuccess={vi.fn()} />
      </MemoryRouter>,
    )

    expect(container.querySelector('a[href="/register"]')).toBeInTheDocument()
    expect(container.querySelector('a[href="/"]')).toBeInTheDocument()
  })

  it('submits customer credentials and returns the access token', async () => {
    vi.mocked(loginCustomer).mockResolvedValue({
      access_token: 'customer-access-token',
      token_type: 'bearer',
    })

    const onLoginSuccess = vi.fn()

    render(
      <MemoryRouter>
        <CustomerLoginPage onLoginSuccess={onLoginSuccess} />
      </MemoryRouter>,
    )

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

    expect(onLoginSuccess).toHaveBeenCalledWith(
      'customer-access-token',
    )
  })

  it('displays an error when customer login fails', async () => {
    vi.mocked(loginCustomer).mockRejectedValue(
      new Error('Invalid email or password.'),
    )

    render(
      <MemoryRouter>
        <CustomerLoginPage onLoginSuccess={vi.fn()} />
      </MemoryRouter>,
    )

    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'customer@example.com' },
    })

    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'wrong-password' },
    })

    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent('Invalid email or password.')
  })
})