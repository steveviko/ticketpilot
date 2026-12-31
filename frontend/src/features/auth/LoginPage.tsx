
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { login } from '../../api/auth'
import './AuthNavigation.css'

interface LoginPageProps {
  onLoginSuccess: (accessToken: string) => void
}

function LoginPage({ onLoginSuccess }: LoginPageProps) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    setError('')
    setIsLoading(true)

    try {
      const response = await login({
        email,
        password,
      })

      onLoginSuccess(response.access_token)
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : 'Unable to sign in. Please try again.',
      )
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <main className="login-page">
      <section className="login-card">
        <Link
          to="/"
          className="login-brand login-brand-link"
          aria-label="TicketPilot home"
        >
          <span className="brand-mark">T</span>
          <h1>TicketPilot</h1>
        </Link>

        <div className="login-heading">
          <h2>Welcome back</h2>
          <p>Sign in to access your support workspace.</p>
        </div>

        <form className="login-form" onSubmit={handleSubmit}>
          <div className="form-field">
            <label htmlFor="email">Email address</label>
            <input
              id="email"
              name="email"
              type="email"
              autoComplete="username"
              placeholder="agent@example.com"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </div>

          <div className="form-field">
            <label htmlFor="password">Password</label>
            <input
              id="password"
              name="password"
              type="password"
              autoComplete="current-password"
              placeholder="Enter your password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </div>

          {error && (
            <p className="login-error" role="alert">
              {error}
            </p>
          )}

          <button
            className="login-submit"
            type="submit"
            disabled={isLoading}
          >
            {isLoading ? 'Signing in...' : 'Sign in'}
          </button>
        </form>

        <div className="login-footer auth-footer">
          <span>TicketPilot Support Workspace</span>

          <Link to="/" className="auth-home-link">
            Back to Home
          </Link>
        </div>
      </section>
    </main>
  )
}

export default LoginPage
