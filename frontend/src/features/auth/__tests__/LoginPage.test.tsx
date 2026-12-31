import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import LoginPage from '../LoginPage'
import { login } from '../../../api/auth'

vi.mock('../../../api/auth', () => ({
  login: vi.fn(),
}))

describe('LoginPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('displays the login form', () => {
    render(
      <MemoryRouter>
        <LoginPage onLoginSuccess={vi.fn()} />
      </MemoryRouter>,
    )

    expect(
      screen.getByRole('heading', { name: /welcome back/i }),
    ).toBeInTheDocument()

    expect(screen.getByLabelText(/email address/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument()

    expect(
      screen.getByRole('button', { name: /sign in/i }),
    ).toBeInTheDocument()
  })

  it('provides navigation to the homepage', () => {
    const { container } = render(
      <MemoryRouter>
        <LoginPage onLoginSuccess={vi.fn()} />
      </MemoryRouter>,
    )

    expect(container.querySelector('a[href="/"]')).toBeInTheDocument()
  })

  it('submits the email and password', async () => {
    vi.mocked(login).mockResolvedValue({
      access_token: 'test-access-token',
      token_type: 'bearer',
    })

    const onLoginSuccess = vi.fn()

    render(
      <MemoryRouter>
        <LoginPage onLoginSuccess={onLoginSuccess} />
      </MemoryRouter>,
    )

    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'agent@example.com' },
    })

    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'secure-password' },
    })

    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    await waitFor(() => {
      expect(login).toHaveBeenCalledWith({
        email: 'agent@example.com',
        password: 'secure-password',
      })
    })

    expect(onLoginSuccess).toHaveBeenCalledWith('test-access-token')
  })

  it('displays an error when login fails', async () => {
    vi.mocked(login).mockRejectedValue(
      new Error('Invalid email or password.'),
    )

    render(
      <MemoryRouter>
        <LoginPage onLoginSuccess={vi.fn()} />
      </MemoryRouter>,
    )

    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'agent@example.com' },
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