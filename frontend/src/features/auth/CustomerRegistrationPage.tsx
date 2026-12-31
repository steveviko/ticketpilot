
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import {
  registerCustomer,
  type CustomerRegistrationRequest,
} from '../../api/auth'
import './AuthNavigation.css'

interface CustomerRegistrationPageProps {
  onRegistrationSuccess: () => void
}

function CustomerRegistrationPage({
  onRegistrationSuccess,
}: CustomerRegistrationPageProps) {
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [phone, setPhone] = useState('')
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    setError('')
    setIsLoading(true)

    const registration: CustomerRegistrationRequest = {
      full_name: fullName,
      email,
      password,
      ...(phone.trim() ? { phone: phone.trim() } : {}),
    }

    try {
      await registerCustomer(registration)
      onRegistrationSuccess()
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : 'Unable to create your account. Please try again.',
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
          <h2>Create Your Account</h2>
          <p>Create an account to submit and track support requests.</p>
        </div>

        <form className="login-form" onSubmit={handleSubmit}>
          <div className="form-field">
            <label htmlFor="registration-full-name">Full name</label>
            <input
              id="registration-full-name"
              name="full_name"
              type="text"
              autoComplete="name"
              placeholder="Jane Doe"
              value={fullName}
              onChange={(event) => setFullName(event.target.value)}
              maxLength={150}
              required
            />
          </div>

          <div className="form-field">
            <label htmlFor="registration-email">Email address</label>
            <input
              id="registration-email"
              name="email"
              type="email"
              autoComplete="email"
              placeholder="you@example.com"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              maxLength={255}
              required
            />
          </div>

          <div className="form-field">
            <label htmlFor="registration-password">Password</label>
            <input
              id="registration-password"
              name="password"
              type="password"
              autoComplete="new-password"
              placeholder="At least 8 characters"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              minLength={8}
              maxLength={128}
              required
            />
          </div>

          <div className="form-field">
            <label htmlFor="registration-phone">Phone (optional)</label>
            <input
              id="registration-phone"
              name="phone"
              type="tel"
              autoComplete="tel"
              placeholder="0771234567"
              value={phone}
              onChange={(event) => setPhone(event.target.value)}
              maxLength={30}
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
            {isLoading ? 'Creating account...' : 'Create account'}
          </button>
        </form>

        <div className="login-footer auth-footer">
          <span>TicketPilot Customer Portal</span>

          <p>
            Already have an account?{' '}
            <Link to="/customer/login" className="auth-navigation-link">
              Sign in
            </Link>
          </p>

          <Link to="/" className="auth-home-link">
            Back to Home
          </Link>
        </div>
      </section>
    </main>
  )
}

export default CustomerRegistrationPage
