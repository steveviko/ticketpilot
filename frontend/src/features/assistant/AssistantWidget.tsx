
import { useEffect, useRef, useState } from 'react'
import {
  clearAssistantSession,
  loadAssistantSession,
  saveAssistantSession,
} from '../../api/assistantStorage'
import {
  getAssistantConversation,
  sendAssistantMessage,
} from '../../api/assistant'
import { ApiRequestError } from '../../api/client'
import type {
  AssistantRole,
  AssistantSession,
} from '../../types/assistant'

interface AssistantWidgetProps {
  role: AssistantRole
  accessToken: string | null
}

interface ChatMessage {
  id: number
  sender: 'user' | 'assistant'
  content: string
}

export default function AssistantWidget({
  role,
  accessToken,
}: AssistantWidgetProps) {
  const [isOpen, setIsOpen] = useState(false)
  const [message, setMessage] = useState('')
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [session, setSession] = useState<AssistantSession | null>(
    () => loadAssistantSession(role),
  )
  const [isLoadingHistory, setIsLoadingHistory] = useState(false)
  const [isSending, setIsSending] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const historyLoadKey = useRef<string | null>(null)

  useEffect(() => {
    if (!isOpen || !session || messages.length > 0) {
      return
    }

    const sessionToRestore = session
    const currentSessionKey = `${role}:${sessionToRestore.conversationId}`

    if (historyLoadKey.current === currentSessionKey) {
      return
    }

    historyLoadKey.current = currentSessionKey

    let isActive = true

    setIsLoadingHistory(true)
    setError(null)

    async function restoreConversation() {
      try {
        const history = await getAssistantConversation(
          accessToken,
          sessionToRestore.conversationId,
          role === 'public'
            ? sessionToRestore.publicSessionToken
            : undefined,
        )

        if (
          history.conversation_id !== sessionToRestore.conversationId
        ) {
          throw new Error(
            'The returned conversation history did not match the saved session.',
          )
        }

        if (!isActive) {
          return
        }

        setMessages(
          history.messages.map((item) => ({
            id: item.id,
            sender: item.sender,
            content: item.content,
          })),
        )
      } catch (historyError) {
        if (!isActive) {
          return
        }

        if (
          historyError instanceof ApiRequestError &&
          historyError.status === 404
        ) {
          clearAssistantSession(role)
          historyLoadKey.current = null
          setSession(null)
          setError(
            'Your previous conversation could not be restored. Send a message to start a new one.',
          )
        } else {
          historyLoadKey.current = null
          setError(
            historyError instanceof Error
              ? historyError.message
              : 'Unable to restore your previous conversation.',
          )
        }
      } finally {
        if (isActive) {
          setIsLoadingHistory(false)
        }
      }
    }

    void restoreConversation()

    return () => {
      isActive = false

      if (historyLoadKey.current === currentSessionKey) {
        historyLoadKey.current = null
      }
    }
  }, [accessToken, isOpen, messages.length, role, session])

  async function submitMessage(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const content = message.trim()

    if (!content || isSending || isLoadingHistory) {
      return
    }

    setIsSending(true)
    setError(null)

    const userMessage: ChatMessage = {
      id: Date.now(),
      sender: 'user',
      content,
    }

    setMessages((current) => [...current, userMessage])
    setMessage('')

    try {
      const request = {
        message: content,
        ...(session
          ? {
              conversation_id: session.conversationId,
              ...(role === 'public'
                ? {
                    public_session_token: session.publicSessionToken,
                  }
                : {}),
            }
          : {}),
      }

      let response

      try {
        response = await sendAssistantMessage(accessToken, request)
      } catch (requestError) {
        if (
          !(requestError instanceof ApiRequestError) ||
          requestError.status !== 404 ||
          !session
        ) {
          throw requestError
        }

        clearAssistantSession(role)
        historyLoadKey.current = null
        setSession(null)
        setMessages([userMessage])

        response = await sendAssistantMessage(accessToken, {
          message: content,
        })
      }

      const nextSession: AssistantSession = {
        conversationId: response.conversation_id,
        ...(role === 'public' && response.public_session_token
          ? {
              publicSessionToken: response.public_session_token,
            }
          : {}),
      }

      saveAssistantSession(role, nextSession)
      setSession(nextSession)

      setMessages((current) => [
        ...current,
        {
          id: Date.now() + 1,
          sender: 'assistant',
          content: response.response,
        },
      ])
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : 'Something went wrong. Please try again.',
      )

      setMessages((current) =>
        current.filter((item) => item.id !== userMessage.id),
      )
      setMessage(content)
    } finally {
      setIsSending(false)
    }
  }

  function startNewConversation() {
    clearAssistantSession(role)
    historyLoadKey.current = null
    setSession(null)
    setMessages([])
    setMessage('')
    setError(null)
  }

  return (
    <div className="assistant-widget">
      {isOpen && (
        <section
          className="assistant-panel"
          aria-label="TicketPilot AI Assistant"
        >
          <header className="assistant-header">
            <div>
              <strong>TicketPilot Assistant</strong>
              <span>
                {role === 'agent'
                  ? 'Agent support'
                  : role === 'customer'
                    ? 'Customer support'
                    : 'General assistance'}
              </span>
            </div>

            <div className="assistant-header-actions">
              <button
                type="button"
                className="assistant-reset"
                onClick={startNewConversation}
                disabled={isSending || isLoadingHistory}
                aria-label="Start a new conversation"
                title="Start a new conversation"
              >
                New
              </button>

              <button
                type="button"
                className="assistant-close"
                onClick={() => setIsOpen(false)}
                aria-label="Close assistant"
              >
                ×
              </button>
            </div>
          </header>

          <div
            className="assistant-messages"
            aria-live="polite"
            aria-label="Conversation messages"
          >
            {messages.length === 0 && (
              <div className="assistant-welcome">
                <strong>How can I help?</strong>
                <p>
                  Ask a question and I'll do my best to assist you.
                </p>

                {session && (
                  <p className="assistant-session-notice">
                    Your previous conversation is ready to continue.
                  </p>
                )}
              </div>
            )}

            {messages.map((item) => (
              <div
                key={item.id}
                className={`assistant-message assistant-message-${item.sender}`}
              >
                <span>{item.sender === 'user' ? 'You' : 'Assistant'}</span>
                <p>{item.content}</p>
              </div>
            ))}

            {isLoadingHistory && (
              <p className="assistant-loading" role="status">
                Restoring conversation...
              </p>
            )}

            {isSending && (
              <p className="assistant-loading" role="status">
                Assistant is thinking...
              </p>
            )}

            {error && (
              <p className="assistant-error" role="alert">
                {error}
              </p>
            )}
          </div>

          <form className="assistant-form" onSubmit={submitMessage}>
            <label
              className="assistant-input-label"
              htmlFor="assistant-message"
            >
              Message
            </label>

            <textarea
              id="assistant-message"
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              placeholder="Type your message..."
              rows={2}
              maxLength={8000}
              disabled={isSending || isLoadingHistory}
            />

            <button
              type="submit"
              disabled={
                isSending || isLoadingHistory || !message.trim()
              }
            >
              {isLoadingHistory
                ? 'Restoring...'
                : isSending
                  ? 'Sending...'
                  : 'Send message'}
            </button>
          </form>
        </section>
      )}

      <button
        type="button"
        className="assistant-toggle"
        onClick={() => setIsOpen((current) => !current)}
        aria-expanded={isOpen}
        aria-label={isOpen ? 'Close AI assistant' : 'Open AI assistant'}
      >
        {isOpen ? 'Close' : 'Ask AI'}
      </button>
    </div>
  )
}
