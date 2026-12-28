import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { createTicket, getTickets } from '../../api/tickets'
import type {
  CreateTicketRequest,
  Ticket,
  TicketPriority,
} from '../../types/ticket'
import './TicketsPage.css'

interface TicketsPageProps {
  accessToken: string
}

const initialForm = {
  full_name: '',
  email: '',
  phone: '',
  subject: '',
  description: '',
  priority: 'normal' as TicketPriority,
}

function TicketsPage({ accessToken }: TicketsPageProps) {
  const [tickets, setTickets] = useState<Ticket[]>([])
  const [total, setTotal] = useState(0)
  const [isLoading, setIsLoading] = useState(true)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(initialForm)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let cancelled = false

    async function fetchTickets() {
      try {
        const response = await getTickets(accessToken, 100)

        if (cancelled) return

        setTickets(response.items)
        setTotal(response.total)
        setError('')
      } catch (err) {
        if (cancelled) return

        setError(
          err instanceof Error ? err.message : 'Unable to load tickets.',
        )
      } finally {
        if (!cancelled) {
          setIsLoading(false)
        }
      }
    }

    void fetchTickets()

    return () => {
      cancelled = true
    }
  }, [accessToken, reloadKey])

  function handleInputChange(
    event: React.ChangeEvent<
      HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement
    >,
  ) {
    const { name, value } = event.target

    setForm((current) => ({
      ...current,
      [name]: value,
    }))
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setSuccess('')
    setIsSubmitting(true)

    const ticketData: CreateTicketRequest = {
      customer: {
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        ...(form.phone.trim() ? { phone: form.phone.trim() } : {}),
      },
      subject: form.subject.trim(),
      description: form.description.trim(),
      priority: form.priority,
    }

    try {
      const createdTicket = await createTicket(accessToken, ticketData)

      setForm(initialForm)
      setShowForm(false)
      setSuccess(`Ticket #${createdTicket.id} was created successfully.`)

      setIsLoading(true)
      setReloadKey((current) => current + 1)
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Unable to create ticket.',
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <section className="tickets-page">
      <div className="tickets-heading">
        <div>
          <h2>Tickets</h2>
          <p>Manage customer support requests.</p>
        </div>

        <button
          className="primary-button"
          type="button"
          onClick={() => {
            setShowForm((current) => !current)
            setError('')
            setSuccess('')
          }}
        >
          {showForm ? 'Cancel' : 'Create ticket'}
        </button>
      </div>

      {error && <div className="tickets-alert error">{error}</div>}
      {success && <div className="tickets-alert success">{success}</div>}

      {showForm && (
        <form className="ticket-form" onSubmit={handleSubmit}>
          <h3>Create a support ticket</h3>

          <div className="ticket-form-grid">
            <label>
              Customer name
              <input
                name="full_name"
                value={form.full_name}
                onChange={handleInputChange}
                maxLength={150}
                required
              />
            </label>

            <label>
              Customer email
              <input
                name="email"
                type="email"
                value={form.email}
                onChange={handleInputChange}
                maxLength={255}
                required
              />
            </label>

            <label>
              Phone number (optional)
              <input
                name="phone"
                value={form.phone}
                onChange={handleInputChange}
                maxLength={30}
              />
            </label>

            <label>
              Priority
              <select
                name="priority"
                value={form.priority}
                onChange={handleInputChange}
              >
                <option value="low">Low</option>
                <option value="normal">Normal</option>
                <option value="high">High</option>
                <option value="urgent">Urgent</option>
              </select>
            </label>

            <label className="full-width">
              Subject
              <input
                name="subject"
                value={form.subject}
                onChange={handleInputChange}
                maxLength={200}
                required
              />
            </label>

            <label className="full-width">
              Description
              <textarea
                name="description"
                value={form.description}
                onChange={handleInputChange}
                rows={5}
                required
              />
            </label>
          </div>

          <button
            className="primary-button"
            type="submit"
            disabled={isSubmitting}
          >
            {isSubmitting ? 'Creating...' : 'Submit ticket'}
          </button>
        </form>
      )}

      <div className="tickets-list-heading">
        <h3>All tickets</h3>
        <span>{total} total</span>
      </div>

      {isLoading ? (
        <p className="tickets-empty">Loading tickets...</p>
      ) : tickets.length === 0 ? (
        <div className="tickets-empty">
          <h3>No tickets yet</h3>
          <p>Create a ticket to get started.</p>
        </div>
      ) : (
        <div className="tickets-table-wrapper">
          <table className="tickets-table">
            <thead>
              <tr>
                <th>Ticket</th>
                <th>Customer</th>
                <th>Status</th>
                <th>Priority</th>
                <th>Created</th>
              </tr>
            </thead>

            <tbody>
              {tickets.map((ticket) => (
                <tr key={ticket.id}>
                  <td>
                    <strong>#{ticket.id}</strong>
                    <Link
                      className="ticket-subject ticket-subject-link"
                      to={`/tickets/${ticket.id}`}
                    >
                      {ticket.subject}
                    </Link>
                  </td>
                  <td>
                    <strong>{ticket.customer.full_name}</strong>
                    <span className="ticket-customer-email">
                      {ticket.customer.email}
                    </span>
                  </td>
                  <td>
                    <span
                      className={`ticket-badge status-${ticket.status}`}
                    >
                      {ticket.status.replaceAll('_', ' ')}
                    </span>
                  </td>
                  <td>
                    <span
                      className={`ticket-badge priority-${ticket.priority}`}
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
  )
}

export default TicketsPage