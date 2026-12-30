
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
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
    render(<CustomerLoginPage onLoginSuccess={vi.fn()} />)

    expect(
      screen.getByRole('heading', { name: /customer sign in/i }),
    ).toBeInTheDocument()

    expect(screen.getByLabelText(/email address/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument()

    expect(
      screen.getByRole('button', { name: /sign in/i }),
    ).toBeInTheDocument()
  })

  it('submits customer credentials and returns the access token', async () => {
    vi.mocked(loginCustomer).mockResolvedValue({
      access_token: 'customer-access-token',
      token_type: 'bearer',
    })

    const onLoginSuccess = vi.fn()

    render(<CustomerLoginPage onLoginSuccess={onLoginSuccess} />)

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

    render(<CustomerLoginPage onLoginSuccess={vi.fn()} />)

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
