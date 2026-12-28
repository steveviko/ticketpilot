import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  createTicketMessage,
  getTicket,
  getTicketMessages,
  updateTicketPriority,
  updateTicketStatus,
} from '../../../api/tickets'
import type {
  Ticket,
  TicketMessage,
  TicketPriority,
  TicketStatus,
  MessageVisibility,
} from '../../../types/ticket'
import './TicketDetailPage.css'

interface TicketDetailPageProps {
  accessToken: string
}

function TicketDetailPage({ accessToken }: TicketDetailPageProps) {
  const { ticketId } = useParams<{ ticketId: string }>()
  const navigate = useNavigate()
  const id = Number(ticketId)

  const [ticket, setTicket] = useState<Ticket | null>(null)
  const [messages, setMessages] = useState<TicketMessage[]>([])
  const [messageBody, setMessageBody] = useState('')
  const [visibility, setVisibility] = useState<MessageVisibility>('public')
  const [isLoading, setIsLoading] = useState(true)
  const [isSending, setIsSending] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  useEffect(() => {
    if (!Number.isInteger(id) || id < 1) {
      return
    }

    let cancelled = false

    async function fetchTicket() {
      try {
        const [ticketData, messageData] = await Promise.all([
          getTicket(accessToken, id),
          getTicketMessages(accessToken, id),
        ])

        if (cancelled) return

        setTicket(ticketData)
        setMessages(messageData)
        setError('')
      } catch (err) {
        if (cancelled) return

        setError(
          err instanceof Error ? err.message : 'Unable to load this ticket.',
        )
      } finally {
        if (!cancelled) {
          setIsLoading(false)
        }
      }
    }

    void fetchTicket()

    return () => {
      cancelled = true
    }
  }, [accessToken, id])

  async function handleStatusChange(value: string) {
    if (!ticket) return

    const newStatus = value as TicketStatus
    setError('')
    setSuccess('')

    try {
      const updatedTicket = await updateTicketStatus(
        accessToken,
        ticket.id,
        newStatus,
      )
      setTicket(updatedTicket)
      setSuccess('Ticket status updated.')
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Unable to update status.',
      )
    }
  }

  async function handlePriorityChange(value: string) {
    if (!ticket) return

    const newPriority = value as TicketPriority
    setError('')
    setSuccess('')

    try {
      const updatedTicket = await updateTicketPriority(
        accessToken,
        ticket.id,
        newPriority,
      )
      setTicket(updatedTicket)
      setSuccess('Ticket priority updated.')
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Unable to update priority.',
      )
    }
  }

  async function handleSendMessage(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!ticket || !messageBody.trim()) return

    setIsSending(true)
    setError('')
    setSuccess('')

    try {
      const newMessage = await createTicketMessage(
        accessToken,
        ticket.id,
        {
          body: messageBody.trim(),
          visibility,
        },
      )

      setMessages((current) => [...current, newMessage])
      setMessageBody('')
      setSuccess(
        visibility === 'internal'
          ? 'Internal note added.'
          : 'Public reply sent.',
      )
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Unable to send message.',
      )
    } finally {
      setIsSending(false)
    }
  }

  if (!Number.isInteger(id) || id < 1) {
    return (
      <section className="ticket-detail-page">
        <p className="ticket-detail-alert error">
          Invalid ticket ID.
        </p>
        <button
          className="detail-secondary-button"
          type="button"
          onClick={() => navigate('/tickets')}
        >
          Back to tickets
        </button>
      </section>
    )
  }

  if (isLoading) {
    return <p className="ticket-detail-loading">Loading ticket...</p>
  }

  if (!ticket) {
    return (
      <section className="ticket-detail-page">
        <p className="ticket-detail-alert error">
          {error || 'Ticket not found.'}
        </p>
        <button
          className="detail-secondary-button"
          type="button"
          onClick={() => navigate('/tickets')}
        >
          Back to tickets
        </button>
      </section>
    )
  }

  return (
    <section className="ticket-detail-page">
      <div className="ticket-detail-heading">
        <div>
          <Link to="/tickets" className="back-to-tickets">
            ← Back to tickets
          </Link>
          <h2>Ticket #{ticket.id}</h2>
          <p>{ticket.subject}</p>
        </div>
      </div>

      {error && (
        <div className="ticket-detail-alert error">{error}</div>
      )}

      {success && (
        <div className="ticket-detail-alert success">{success}</div>
      )}

      <div className="ticket-detail-grid">
        <div className="ticket-detail-main">
          <section className="detail-card">
            <h3>Ticket description</h3>
            <p className="ticket-description">{ticket.description}</p>
          </section>

          <section className="detail-card conversation-card">
            <div className="conversation-heading">
              <h3>Conversation</h3>
              <span>{messages.length} messages</span>
            </div>

            {messages.length === 0 ? (
              <p className="conversation-empty">
                No messages yet. Send the first reply or add an internal note.
              </p>
            ) : (
              <div className="conversation-messages">
                {messages.map((message) => (
                  <article
                    key={message.id}
                    className={`conversation-message ${
                      message.visibility === 'internal'
                        ? 'internal-message'
                        : ''
                    }`}
                  >
                    <div className="message-heading">
                      <strong>
                        {message.author_type === 'agent'
                          ? 'Support agent'
                          : 'Customer'}
                      </strong>

                      <span
                        className={`message-visibility ${message.visibility}`}
                      >
                        {message.visibility === 'internal'
                          ? 'Internal note'
                          : 'Public reply'}
                      </span>

                      <time>
                        {new Date(message.created_at).toLocaleString()}
                      </time>
                    </div>

                    <p>{message.body}</p>
                  </article>
                ))}
              </div>
            )}

            <form
              className="message-composer"
              onSubmit={handleSendMessage}
            >
              <label htmlFor="message-visibility">
                Message type
              </label>

              <select
                id="message-visibility"
                value={visibility}
                onChange={(event) =>
                  setVisibility(event.target.value as MessageVisibility)
                }
              >
                <option value="public">Public reply</option>
                <option value="internal">Internal note</option>
              </select>

              <label htmlFor="message-body">
                {visibility === 'internal'
                  ? 'Internal note'
                  : 'Your reply'}
              </label>

              <textarea
                id="message-body"
                value={messageBody}
                onChange={(event) => setMessageBody(event.target.value)}
                placeholder={
                  visibility === 'internal'
                    ? 'Write a private note for your team...'
                    : 'Write a reply to the customer...'
                }
                rows={4}
                required
              />

              {visibility === 'internal' && (
                <p className="internal-warning">
                  Internal notes are for agents only and are not visible to
                  customers.
                </p>
              )}

              <button
                className="detail-primary-button"
                type="submit"
                disabled={isSending || !messageBody.trim()}
              >
                {isSending
                  ? 'Sending...'
                  : visibility === 'internal'
                    ? 'Add internal note'
                    : 'Send public reply'}
              </button>
            </form>
          </section>
        </div>

        <aside className="ticket-detail-sidebar">
          <section className="detail-card">
            <h3>Ticket properties</h3>

            <label htmlFor="ticket-status">Status</label>
            <select
              id="ticket-status"
              value={ticket.status}
              onChange={(event) => void handleStatusChange(event.target.value)}
            >
              <option value="open">Open</option>
              <option value="in_progress">In progress</option>
              <option value="waiting_on_customer">
                Waiting on customer
              </option>
              <option value="resolved">Resolved</option>
              <option value="closed">Closed</option>
            </select>

            <label htmlFor="ticket-priority">Priority</label>
            <select
              id="ticket-priority"
              value={ticket.priority}
              onChange={(event) =>
                void handlePriorityChange(event.target.value)
              }
            >
              <option value="low">Low</option>
              <option value="normal">Normal</option>
              <option value="high">High</option>
              <option value="urgent">Urgent</option>
            </select>
          </section>

          <section className="detail-card customer-detail-card">
            <h3>Customer</h3>
            <strong>{ticket.customer.full_name}</strong>
            <a href={`mailto:${ticket.customer.email}`}>
              {ticket.customer.email}
            </a>
          </section>

          <section className="detail-card ticket-dates-card">
            <h3>Dates</h3>
            <span>Created</span>
            <strong>{new Date(ticket.created_at).toLocaleString()}</strong>
            <span>Last updated</span>
            <strong>{new Date(ticket.updated_at).toLocaleString()}</strong>
          </section>
        </aside>
      </div>
    </section>
  )
}

export default TicketDetailPage