import { useEffect, useState } from 'react'
import { getCustomerDashboard } from '../../api/customerPortal'
import type { CustomerDashboardResponse } from '../../types/customerDashboard'
import './CustomerDashboardPage.css'

interface CustomerDashboardPageProps {
  accessToken: string
  onLogout: () => void
}

const ticketStatuses = [
  { key: 'open', label: 'Open' },
  { key: 'in_progress', label: 'In Progress' },
  { key: 'waiting_on_customer', label: 'Waiting on Customer' },
  { key: 'resolved', label: 'Resolved' },
  { key: 'closed', label: 'Closed' },
] as const

function formatDate(dateString: string): string {
  return new Date(dateString).toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })
}

function formatStatus(status: string): string {
  return status
    .split('_')
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ')
}

function CustomerDashboardPage({
  accessToken,
  onLogout,
}: CustomerDashboardPageProps) {
  const [dashboard, setDashboard] =
    useState<CustomerDashboardResponse | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [hasError, setHasError] = useState(false)
  const [retryCount, setRetryCount] = useState(0)

  useEffect(() => {
    let isActive = true

    async function loadDashboard() {
      setIsLoading(true)
      setHasError(false)

      try {
        const response = await getCustomerDashboard(accessToken)

        if (isActive) {
          setDashboard(response)
        }
      } catch {
        if (isActive) {
          setHasError(true)
        }
      } finally {
        if (isActive) {
          setIsLoading(false)
        }
      }
    }

    void loadDashboard()

    return () => {
      isActive = false
    }
  }, [accessToken, retryCount])

  function handleRetry() {
    setRetryCount((currentCount) => currentCount + 1)
  }

  if (isLoading) {
    return (
      <main className="customer-dashboard">
        <div className="customer-dashboard-state" role="status">
          Loading your dashboard...
        </div>
      </main>
    )
  }

  if (hasError || !dashboard) {
    return (
      <main className="customer-dashboard">
        <div className="customer-dashboard-state customer-dashboard-error">
          <h1>We couldn't load your dashboard.</h1>
          <p>
            Please check your connection and try again.
          </p>
          <button
            className="customer-dashboard-button"
            type="button"
            onClick={handleRetry}
          >
            Try again
          </button>
          <button
            className="customer-dashboard-signout"
            type="button"
            onClick={onLogout}
          >
            Sign Out
          </button>
        </div>
      </main>
    )
  }

  return (
    <main className="customer-dashboard">
      <header className="customer-dashboard-header">
        <div>
          <p className="customer-dashboard-brand">TicketPilot</p>
          <h1>Welcome, {dashboard.customer.full_name}</h1>
          <p className="customer-dashboard-subtitle">
            Here's an overview of your support requests.
          </p>
        </div>

        <button
          className="customer-dashboard-signout"
          type="button"
          onClick={onLogout}
        >
          Sign Out
        </button>
      </header>

      <section
        className="customer-dashboard-profile"
        aria-labelledby="customer-profile-heading"
      >
        <div>
          <h2 id="customer-profile-heading">Your Profile</h2>
          <p>{dashboard.customer.full_name}</p>
          <p>{dashboard.customer.email}</p>
          {dashboard.customer.phone && (
            <p>{dashboard.customer.phone}</p>
          )}
        </div>
      </section>

      <section
        className="customer-dashboard-overview"
        aria-labelledby="ticket-overview-heading"
      >
        <div className="customer-dashboard-section-heading">
          <h2 id="ticket-overview-heading">Ticket Overview</h2>
          <p>{dashboard.total_tickets} total tickets</p>
        </div>

        <div className="customer-dashboard-metrics">
          <article className="customer-dashboard-total">
            <span className="customer-dashboard-metric-label">
              Total Tickets
            </span>
            <strong>{dashboard.total_tickets}</strong>
          </article>

          {ticketStatuses.map((status) => (
            <article
              className="customer-dashboard-metric"
              key={status.key}
            >
              <span className="customer-dashboard-metric-label">
                {status.label}
              </span>
              <strong>{dashboard.ticket_counts[status.key]}</strong>
            </article>
          ))}
        </div>
      </section>

      <section
        className="customer-dashboard-recent"
        aria-labelledby="recent-tickets-heading"
      >
        <div className="customer-dashboard-section-heading">
          <h2 id="recent-tickets-heading">Recent Tickets</h2>
        </div>

        {dashboard.recent_tickets.length === 0 ? (
          <p className="customer-dashboard-empty">
            You haven't submitted any tickets yet.
          </p>
        ) : (
          <div className="customer-dashboard-ticket-list">
            {dashboard.recent_tickets.map((ticket) => (
              <article
                className="customer-dashboard-ticket"
                key={ticket.id}
              >
                <div className="customer-dashboard-ticket-main">
                  <span className="customer-dashboard-ticket-id">
                    TKT-{ticket.id}
                  </span>
                  <h3>{ticket.subject}</h3>
                  <p>
                    Updated {formatDate(ticket.updated_at)}
                  </p>
                </div>

                <div className="customer-dashboard-ticket-meta">
                  <span className="customer-dashboard-ticket-status">
                    {formatStatus(ticket.status)}
                  </span>
                  <span className="customer-dashboard-ticket-priority">
                    {formatStatus(ticket.priority)}
                  </span>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </main>
  )
}

export default CustomerDashboardPage