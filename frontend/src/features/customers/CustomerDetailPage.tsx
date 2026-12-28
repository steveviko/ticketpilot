import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  getCustomer,
  getCustomerTickets,
} from '../../api/customers'
import type { Customer } from '../../types/customer'
import type { Ticket } from '../../types/ticket'
import './CustomerDetailPage.css'

interface CustomerDetailPageProps {
  accessToken: string
}

function CustomerDetailPage({ accessToken }: CustomerDetailPageProps) {
  const { customerId } = useParams<{ customerId: string }>()
  const navigate = useNavigate()
  const id = Number(customerId)

  const [customer, setCustomer] = useState<Customer | null>(null)
  const [tickets, setTickets] = useState<Ticket[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!Number.isSafeInteger(id) || id < 1) {
      return
    }

    let cancelled = false

    async function fetchCustomer() {
      try {
        const [customerData, ticketData] = await Promise.all([
          getCustomer(accessToken, id),
          getCustomerTickets(accessToken, id),
        ])

        if (cancelled) return

        setCustomer(customerData)
        setTickets(ticketData)
        setError('')
      } catch (err) {
        if (cancelled) return

        setError(
          err instanceof Error
            ? err.message
            : 'Unable to load this customer.',
        )
      } finally {
        if (!cancelled) {
          setIsLoading(false)
        }
      }
    }

    void fetchCustomer()

    return () => {
      cancelled = true
    }
  }, [accessToken, id])

  if (!Number.isSafeInteger(id) || id < 1) {
    return (
      <section className="customer-detail-page">
        <p className="customer-detail-alert error">
          Invalid customer ID.
        </p>

        <button
          className="customer-detail-secondary-button"
          type="button"
          onClick={() => navigate('/customers')}
        >
          Back to customers
        </button>
      </section>
    )
  }

  if (isLoading) {
    return <p className="customer-detail-loading">Loading customer...</p>
  }

  if (!customer) {
    return (
      <section className="customer-detail-page">
        <p className="customer-detail-alert error">
          {error || 'Customer not found.'}
        </p>

        <button
          className="customer-detail-secondary-button"
          type="button"
          onClick={() => navigate('/customers')}
        >
          Back to customers
        </button>
      </section>
    )
  }

  return (
    <section className="customer-detail-page">
      <div className="customer-detail-heading">
        <Link to="/customers" className="back-to-customers">
          &larr; Back to customers
        </Link>

        <h2>{customer.full_name}</h2>
        <p>Customer profile and support history</p>
      </div>

      {error && (
        <div className="customer-detail-alert error">{error}</div>
      )}

      <div className="customer-profile-grid">
        <section className="customer-profile-card">
          <h3>Customer information</h3>

          <div className="customer-profile-field">
            <span>Full name</span>
            <strong>{customer.full_name}</strong>
          </div>

          <div className="customer-profile-field">
            <span>Email address</span>
            <a href={`mailto:${customer.email}`}>
              {customer.email}
            </a>
          </div>

          <div className="customer-profile-field">
            <span>Phone number</span>
            <strong>{customer.phone || 'Not provided'}</strong>
          </div>

          <div className="customer-profile-field">
            <span>Customer since</span>
            <strong>
              {new Date(customer.created_at).toLocaleDateString()}
            </strong>
          </div>

          <div className="customer-profile-field">
            <span>Total tickets</span>
            <strong>{customer.ticket_count}</strong>
          </div>
        </section>

        <section className="customer-history-card">
          <div className="customer-history-heading">
            <h3>Ticket history</h3>
            <span>{tickets.length} tickets</span>
          </div>

          {tickets.length === 0 ? (
            <p className="customer-history-empty">
              This customer has not created any tickets yet.
            </p>
          ) : (
            <div className="customer-history-table-wrapper">
              <table className="customer-history-table">
                <thead>
                  <tr>
                    <th>Ticket</th>
                    <th>Status</th>
                    <th>Priority</th>
                    <th>Created</th>
                  </tr>
                </thead>

                <tbody>
                  {tickets.map((ticket) => (
                    <tr key={ticket.id}>
                      <td>
                        <Link
                          to={`/tickets/${ticket.id}`}
                          className="customer-ticket-link"
                        >
                          #{ticket.id} - {ticket.subject}
                        </Link>
                      </td>

                      <td>
                        <span
                          className={`customer-ticket-badge status-${ticket.status}`}
                        >
                          {ticket.status.replaceAll('_', ' ')}
                        </span>
                      </td>

                      <td>
                        <span
                          className={`customer-ticket-badge priority-${ticket.priority}`}
                        >
                          {ticket.priority}
                        </span>
                      </td>

                      <td>
                        {new Date(ticket.created_at).toLocaleDateString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </section>
  )
}

export default CustomerDetailPage