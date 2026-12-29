
import { useState, type FormEvent } from 'react'
import { loginCustomer } from '../../api/auth'

interface CustomerLoginPageProps {
  onLoginSuccess: (accessToken: string) => void
}

function CustomerLoginPage({
  onLoginSuccess,
}: CustomerLoginPageProps) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    setError('')
    setIsLoading(true)

    try {
      const response = await loginCustomer({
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
        <div className="login-brand">
          <div className="brand-mark">T</div>
          <h1>TicketPilot</h1>
        </div>

        <div className="login-heading">
          <h2>Customer Sign In</h2>
          <p>Sign in to manage your support requests.</p>
        </div>

        <form className="login-form" onSubmit={handleSubmit}>
          <div className="form-field">
            <label htmlFor="customer-email">Email address</label>
            <input
              id="customer-email"
              name="email"
              type="email"
              autoComplete="username"
              placeholder="you@example.com"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </div>

          <div className="form-field">
            <label htmlFor="customer-password">Password</label>
            <input
              id="customer-password"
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

        <p className="login-footer">
          TicketPilot Customer Portal
        </p>
      </section>
    </main>
  )
}

export default CustomerLoginPage
