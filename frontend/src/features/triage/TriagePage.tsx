
import { useState } from 'react'
import { triageTicket } from '../../api/triage'
import type {
  TriageRequest,
  TriageResponse,
} from '../../types/triage'
import './TriagePage.css'

interface TriagePageProps {
  accessToken: string
}

const initialForm = {
  subject: '',
  body: '',
  customer_email: '',
  order_id: '',
}

const categoryLabels: Record<string, string> = {
  billing: 'Billing',
  shipping: 'Shipping',
  bug: 'Bug',
  other: 'Other',
}

function TriagePage({ accessToken }: TriagePageProps) {
  const [form, setForm] = useState(initialForm)
  const [result, setResult] = useState<TriageResponse | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [copyMessage, setCopyMessage] = useState('')

  function handleInputChange(
    event: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>,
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
    setCopyMessage('')

    const subject = form.subject.trim()
    const body = form.body.trim()

    if (!subject || !body) {
      setError('Please enter both a ticket subject and ticket details.')
      return
    }

    const ticketData: TriageRequest = {
      subject,
      body,
      ...(form.customer_email.trim()
        ? { customer_email: form.customer_email.trim() }
        : {}),
      ...(form.order_id.trim()
        ? { order_id: form.order_id.trim() }
        : {}),
    }

    setIsSubmitting(true)
    setResult(null)

    try {
      const response = await triageTicket(accessToken, ticketData)
      setResult(response)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to complete AI triage. Please try again.',
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  async function handleCopyDraft() {
    if (!result) return

    try {
      await navigator.clipboard.writeText(result.drafted_reply)
      setCopyMessage('Draft copied to clipboard.')
    } catch {
      setCopyMessage('Unable to copy automatically. Please select and copy the draft.')
    }
  }

  function handleNewTriage() {
    setForm(initialForm)
    setResult(null)
    setError('')
    setCopyMessage('')
  }

  return (
    <section className="triage-page">
      <div className="triage-header">
        <div>
          <span className="triage-eyebrow">AI-POWERED SUPPORT</span>
          <h2>AI Triage</h2>
          <p className="triage-description">
            Analyse a support ticket, identify its category, check relevant
            order information, and generate a customer-facing reply.
          </p>
        </div>
      </div>

      <div className="triage-layout">
        <section className="triage-form-card">
          <div className="triage-card-heading">
            <div>
              <span className="triage-step">STEP 01</span>
              <h3>Ticket information</h3>
              <p>Provide the customer's support request.</p>
            </div>
            <div className="triage-icon" aria-hidden="true">
              AI
            </div>
          </div>

          <form className="triage-form" onSubmit={handleSubmit}>
            <label className="triage-field">
              Ticket subject
              <input
                name="subject"
                value={form.subject}
                onChange={handleInputChange}
                placeholder="e.g. Where is my order?"
                maxLength={200}
                required
                disabled={isSubmitting}
              />
            </label>

            <label className="triage-field">
              Ticket details
              <textarea
                name="body"
                value={form.body}
                onChange={handleInputChange}
                placeholder="Describe the customer's issue in detail..."
                rows={7}
                maxLength={10000}
                required
                disabled={isSubmitting}
              />
            </label>

            <div className="triage-optional-heading">
              Additional information
              <span>OPTIONAL</span>
            </div>

            <label className="triage-field">
              Customer email
              <input
                name="customer_email"
                type="email"
                value={form.customer_email}
                onChange={handleInputChange}
                placeholder="customer@example.com"
                maxLength={320}
                disabled={isSubmitting}
              />
            </label>

            <label className="triage-field">
              Order ID
              <input
                name="order_id"
                value={form.order_id}
                onChange={handleInputChange}
                placeholder="e.g. ORD-1001"
                maxLength={64}
                disabled={isSubmitting}
              />
            </label>

            {error && (
              <div className="triage-alert" role="alert">
                {error}
              </div>
            )}

            <button
              className="triage-submit"
              type="submit"
              disabled={isSubmitting}
            >
              {isSubmitting ? 'Analysing...' : 'Run AI Triage'}
            </button>

            {isSubmitting && (
              <p className="triage-loading" role="status">
                <span className="triage-spinner" aria-hidden="true" />
                The AI agent is analysing the ticket and executing relevant
                tools. This may take a moment.
              </p>
            )}
          </form>
        </section>

        <section className="triage-result-card">
          {!result ? (
            <div className="triage-empty-state">
              <div className="triage-empty-icon" aria-hidden="true">
                ✦
              </div>
              <h3>Your triage results will appear here</h3>
              <p>
                Submit a ticket to see its classification, tools executed,
                and suggested customer response.
              </p>
              <div className="triage-empty-steps">
                <span>01. Analyse ticket</span>
                <span>02. Execute relevant tools</span>
                <span>03. Generate response</span>
              </div>
            </div>
          ) : (
            <div className="triage-results">
              <div className="triage-result-heading">
                <div>
                  <span className="triage-step">STEP 02</span>
                  <h3>Triage results</h3>
                </div>
                <span className="triage-complete">Completed</span>
              </div>

              <div className="triage-result-section">
                <span className="triage-result-label">TICKET CATEGORY</span>
                <div className="triage-category">
                  {result.category
                    ? categoryLabels[result.category]
                    : 'Not classified'}
                </div>
              </div>

              <div className="triage-result-section">
                <span className="triage-result-label">
                  TOOLS EXECUTED ({result.tools_called.length})
                </span>

                {result.tools_called.length > 0 ? (
                  <ul className="triage-tools-list">
                    {result.tools_called.map((tool, index) => (
                      <li key={`${tool}-${index}`}>
                        <span className="triage-tool-check">✓</span>
                        <code>{tool}</code>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="triage-no-tools">
                    No tools were executed.
                  </p>
                )}
              </div>

              {result.safety_limit_reached && (
                <div className="triage-safety-warning">
                  <strong>Safety limit reached</strong>
                  <p>
                    The agent reached its maximum tool-call rounds before
                    completing its investigation. Review this result before
                    using the suggested reply.
                  </p>
                </div>
              )}

              <div className="triage-result-section triage-draft-section">
                <div className="triage-draft-heading">
                  <div>
                    <span className="triage-result-label">
                      CUSTOMER-FACING RESPONSE
                    </span>
                    <h4>Suggested reply</h4>
                  </div>

                  <button
                    className="triage-copy-button"
                    type="button"
                    onClick={() => void handleCopyDraft()}
                  >
                    Copy draft
                  </button>
                </div>

                <div className="triage-draft">
                  {result.drafted_reply}
                </div>

                {copyMessage && (
                  <p className="triage-copy-message" role="status">
                    {copyMessage}
                  </p>
                )}
              </div>

              <button
                className="triage-new-button"
                type="button"
                onClick={handleNewTriage}
              >
                Start new triage
              </button>
            </div>
          )}
        </section>
      </div>
    </section>
  )
}

export default TriagePage
