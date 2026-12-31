
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  createCustomerTicket,
  getCustomerDashboard,
  getCustomerTickets,
} from '../../api/customerPortal'
import type { CustomerDashboardResponse } from '../../types/customerDashboard'
import type { CustomerTicketListResponse } from '../../types/customerTickets'
import type { TicketPriority } from '../../types/ticket'
import './CustomerDashboardPage.css'
import './CustomerDashboardNavigation.css'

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

const ticketPriorities: TicketPriority[] = [
  'low',
  'normal',
  'high',
  'urgent',
]

const PAGE_SIZE = 20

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

function CustomerDashboardBrand() {
  return (
    <Link
      to="/"
      className="customer-dashboard-brand"
      aria-label="TicketPilot home"
    >
      <span className="customer-dashboard-brand-mark">T</span>
      <span>TicketPilot</span>
    </Link>
  )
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

  const [ticketHistory, setTicketHistory] =
    useState<CustomerTicketListResponse | null>(null)
  const [isTicketHistoryLoading, setIsTicketHistoryLoading] = useState(true)
  const [hasTicketHistoryError, setHasTicketHistoryError] = useState(false)
  const [ticketOffset, setTicketOffset] = useState(0)
  const [historyRefreshCount, setHistoryRefreshCount] = useState(0)

  const [subject, setSubject] = useState('')
  const [description, setDescription] = useState('')
  const [priority, setPriority] = useState<TicketPriority>('normal')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [submissionError, setSubmissionError] = useState('')
  const [submissionSuccess, setSubmissionSuccess] = useState(false)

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

  useEffect(() => {
    let isActive = true

    async function loadTicketHistory() {
      setIsTicketHistoryLoading(true)
      setHasTicketHistoryError(false)

      try {
        const response = await getCustomerTickets(
          accessToken,
          PAGE_SIZE,
          ticketOffset,
        )

        if (isActive) {
          setTicketHistory(response)
        }
      } catch {
        if (isActive) {
          setHasTicketHistoryError(true)
        }
      } finally {
        if (isActive) {
          setIsTicketHistoryLoading(false)
        }
      }
    }

    void loadTicketHistory()

    return () => {
      isActive = false
    }
  }, [accessToken, ticketOffset, historyRefreshCount])

  function handleRetry() {
    setRetryCount((currentCount) => currentCount + 1)
  }

  async function handleTicketSubmit(
    event: React.FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    setIsSubmitting(true)
    setSubmissionError('')
    setSubmissionSuccess(false)

    try {
      await createCustomerTicket(accessToken, {
        subject: subject.trim(),
        description: description.trim(),
        priority,
      })

      setSubmissionSuccess(true)
      setSubject('')
      setDescription('')
      setPriority('normal')

      setTicketOffset(0)
      setRetryCount((currentCount) => currentCount + 1)
      setHistoryRefreshCount((currentCount) => currentCount + 1)
    } catch (error) {
      setSubmissionError(
        error instanceof Error
          ? error.message
          : "We couldn't submit your ticket. Please try again.",
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  function handleNextPage() {
    if (
      ticketHistory &&
      ticketOffset + ticketHistory.limit < ticketHistory.total
    ) {
      setTicketOffset(ticketOffset + ticketHistory.limit)
    }
  }

  function handlePreviousPage() {
    if (ticketHistory && ticketOffset > 0) {
      setTicketOffset(
        Math.max(0, ticketOffset - ticketHistory.limit),
      )
    }
  }

  if (isLoading) {
    return (
      <main className="customer-dashboard">
        <header className="customer-dashboard-header">
          <div>
            <CustomerDashboardBrand />
          </div>
        </header>

        <div className="customer-dashboard-state" role="status">
          Loading your dashboard...
        </div>
      </main>
    )
  }

  if (hasError || !dashboard) {
    return (
      <main className="customer-dashboard">
        <header className="customer-dashboard-header">
          <div>
            <CustomerDashboardBrand />
          </div>

          <button
            className="customer-dashboard-signout"
            type="button"
            onClick={onLogout}
          >
            Sign Out
          </button>
        </header>

        <div className="customer-dashboard-state customer-dashboard-error">
          <h1>We couldn't load your dashboard.</h1>
          <p>Please check your connection and try again.</p>

          <button
            className="customer-dashboard-button"
            type="button"
            onClick={handleRetry}
          >
            Try again
          </button>
        </div>
      </main>
    )
  }

  return (
    <main className="customer-dashboard">
      <header className="customer-dashboard-header">
        <div>
          <CustomerDashboardBrand />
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
                  <p>Updated {formatDate(ticket.updated_at)}</p>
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

      <section
        className="customer-dashboard-history"
        aria-labelledby="ticket-history-heading"
      >
        <div className="customer-dashboard-section-heading">
          <h2 id="ticket-history-heading">Your Ticket History</h2>
        </div>

        {isTicketHistoryLoading && (
          <p role="status">Loading your ticket history...</p>
        )}

        {hasTicketHistoryError && (
          <p role="alert">
            We couldn't load your ticket history.
          </p>
        )}

        {!isTicketHistoryLoading &&
          !hasTicketHistoryError &&
          ticketHistory && (
            <>
              {ticketHistory.items.length === 0 ? (
                <p>You don't have any tickets yet.</p>
              ) : (
                <div className="customer-dashboard-ticket-list">
                  {ticketHistory.items.map((ticket) => (
                    <article
                      className="customer-dashboard-ticket"
                      key={ticket.id}
                    >
                      <div className="customer-dashboard-ticket-main">
                        <span className="customer-dashboard-ticket-id">
                          TKT-{ticket.id}
                        </span>
                        <h3>{ticket.subject}</h3>
                        <p>Updated {formatDate(ticket.updated_at)}</p>
                      </div>
                    </article>
                  ))}
                </div>
              )}

              {ticketHistory.total > ticketHistory.limit && (
                <div className="customer-dashboard-pagination">
                  <button
                    type="button"
                    onClick={handlePreviousPage}
                    disabled={ticketOffset === 0 || isTicketHistoryLoading}
                  >
                    Previous
                  </button>

                  <span>
                    Showing {ticketOffset + 1}–
                    {Math.min(
                      ticketOffset + ticketHistory.items.length,
                      ticketHistory.total,
                    )}{' '}
                    of {ticketHistory.total}
                  </span>

                  <button
                    type="button"
                    onClick={handleNextPage}
                    disabled={
                      ticketOffset + ticketHistory.limit >=
                        ticketHistory.total ||
                      isTicketHistoryLoading
                    }
                  >
                    Next
                  </button>
                </div>
              )}
            </>
          )}
      </section>

      <section
        className="customer-dashboard-create-ticket"
        aria-labelledby="create-ticket-heading"
      >
        <h2 id="create-ticket-heading">Submit a New Ticket</h2>

        <form onSubmit={handleTicketSubmit}>
          <div>
            <label htmlFor="customer-ticket-subject">Subject</label>
            <input
              id="customer-ticket-subject"
              type="text"
              value={subject}
              onChange={(event) => setSubject(event.target.value)}
              required
              maxLength={200}
            />
          </div>

          <div>
            <label htmlFor="customer-ticket-description">
              Description
            </label>
            <textarea
              id="customer-ticket-description"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              required
              rows={5}
            />
          </div>

          <div>
            <label htmlFor="customer-ticket-priority">Priority</label>
            <select
              id="customer-ticket-priority"
              value={priority}
              onChange={(event) =>
                setPriority(event.target.value as TicketPriority)
              }
            >
              {ticketPriorities.map((ticketPriority) => (
                <option key={ticketPriority} value={ticketPriority}>
                  {formatStatus(ticketPriority)} priority
                </option>
              ))}
            </select>
          </div>

          {submissionSuccess && (
            <p role="status">
              Your ticket has been submitted successfully.
            </p>
          )}

          {submissionError && (
            <p role="alert">{submissionError}</p>
          )}

          <button
            className="customer-dashboard-button"
            type="submit"
            disabled={isSubmitting}
          >
            {isSubmitting ? 'Submitting...' : 'Submit Ticket'}
          </button>
        </form>
      </section>
    </main>
  )
}

export default CustomerDashboardPage
