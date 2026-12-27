
import { useEffect, useState } from 'react'
import { getTickets } from '../../api/tickets'
import type {
  Ticket,
  TicketListResponse,
  TicketStatus,
} from '../../types/ticket'

interface DashboardPageProps {
  accessToken: string
}

function formatStatus(status: TicketStatus): string {
  const statusLabels: Record<TicketStatus, string> = {
    open: 'Open',
    in_progress: 'In progress',
    waiting_on_customer: 'Waiting on customer',
    resolved: 'Resolved',
    closed: 'Closed',
  }

  return statusLabels[status]
}

function formatPriority(priority: Ticket['priority']): string {
  return priority.charAt(0).toUpperCase() + priority.slice(1)
}

function DashboardPage({ accessToken }: DashboardPageProps) {
  const [ticketData, setTicketData] = useState<TicketListResponse | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let isActive = true

    async function loadTickets() {
      setIsLoading(true)
      setError('')

      try {
        const response = await getTickets(accessToken)

        if (isActive) {
          setTicketData(response)
        }
      } catch (error) {
        if (isActive) {
          setError(
            error instanceof Error
              ? error.message
              : 'Unable to load tickets. Please try again.',
          )
        }
      } finally {
        if (isActive) {
          setIsLoading(false)
        }
      }
    }

    void loadTickets()

    return () => {
      isActive = false
    }
  }, [accessToken])

  const tickets = ticketData?.items ?? []

  const openTickets = tickets.filter(
    (ticket) => ticket.status === 'open',
  ).length

  const waitingTickets = tickets.filter(
    (ticket) => ticket.status === 'waiting_on_customer',
  ).length

  const ticketMetrics = [
    {
      label: 'Total tickets',
      value: String(ticketData?.total ?? 0),
      description: 'Across all ticket pages',
    },
    {
      label: 'Open tickets',
      value: String(openTickets),
      description: 'On this page',
    },
    {
      label: 'Awaiting response',
      value: String(waitingTickets),
      description: 'Waiting on the customer',
    },
  ]

  return (
    <section className="dashboard-page">
      <div className="dashboard-header">
        <div>
          <h2>Dashboard</h2>
          <p className="page-description">
            Overview of your support activity.
          </p>
        </div>
      </div>

      <div className="metrics-grid">
        {ticketMetrics.map((metric) => (
          <article className="metric-card" key={metric.label}>
            <p className="metric-label">{metric.label}</p>
            <p className="metric-value">{metric.value}</p>
            <p className="metric-description">{metric.description}</p>
          </article>
        ))}
      </div>

      <section className="recent-tickets">
        <div className="section-header">
          <h3>Recent tickets</h3>
        </div>

        {isLoading && (
          <p role="status">Loading tickets...</p>
        )}

        {error && (
          <p role="alert">{error}</p>
        )}

        {!isLoading && !error && tickets.length === 0 && (
          <p>No tickets found.</p>
        )}

        {!isLoading && !error && tickets.length > 0 && (
          <div className="ticket-list">
            {tickets.map((ticket) => {
              const statusLabel = formatStatus(ticket.status)
              const priorityLabel = formatPriority(ticket.priority)

              return (
                <article className="ticket-row" key={ticket.id}>
                  <div className="ticket-main">
                    <span className="ticket-id">TKT-{ticket.id}</span>
                    <h4>{ticket.subject}</h4>
                    <p>{ticket.customer.full_name}</p>
                  </div>

                  <div className="ticket-meta">
                    <span
                      className={`ticket-status status-${ticket.status.replaceAll('_', '-')}`}
                    >
                      {statusLabel}
                    </span>

                    <span
                      className={`ticket-priority priority-${ticket.priority}`}
                    >
                      {priorityLabel}
                    </span>
                  </div>
                </article>
              )
            })}
          </div>
        )}
      </section>
    </section>
  )
}

export default DashboardPage
