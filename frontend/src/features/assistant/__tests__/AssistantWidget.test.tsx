
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import AssistantWidget from '../AssistantWidget'
import {
  getAssistantConversation,
  sendAssistantMessage,
} from '../../../api/assistant'
import {
  clearAssistantSession,
  loadAssistantSession,
  saveAssistantSession,
} from '../../../api/assistantStorage'
import { ApiRequestError } from '../../../api/client'

vi.mock('../../../api/assistant', () => ({
  getAssistantConversation: vi.fn(),
  sendAssistantMessage: vi.fn(),
}))

describe('AssistantWidget', () => {
  beforeEach(() => {
    vi.resetAllMocks()
    window.localStorage.clear()

    vi.mocked(getAssistantConversation).mockImplementation(
      async (_accessToken, conversationId) => ({
        conversation_id: conversationId,
        messages: [],
      }),
    )
  })

  it('starts closed and opens when the user clicks Ask AI', () => {
    render(<AssistantWidget role="public" accessToken={null} />)

    expect(
      screen.queryByRole('region', {
        name: /ticketpilot ai assistant/i,
      }),
    ).not.toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /open ai assistant/i }))

    expect(
      screen.getByRole('region', {
        name: /ticketpilot ai assistant/i,
      }),
    ).toBeInTheDocument()
  })

  it('sends a public message and saves the returned session', async () => {
    vi.mocked(sendAssistantMessage).mockResolvedValue({
      conversation_id: 12,
      response: 'Hello! How can I help?',
      public_session_token: 'p'.repeat(43),
    })

    render(<AssistantWidget role="public" accessToken={null} />)

    fireEvent.click(screen.getByRole('button', { name: /open ai assistant/i }))

    fireEvent.change(screen.getByRole('textbox', { name: 'Message' }), {
      target: { value: 'Hello assistant' },
    })

    fireEvent.click(screen.getByRole('button', { name: /send message/i }))

    await screen.findByText('Hello! How can I help?')

    expect(sendAssistantMessage).toHaveBeenCalledWith(null, {
      message: 'Hello assistant',
    })

    expect(loadAssistantSession('public')).toEqual({
      conversationId: 12,
      publicSessionToken: 'p'.repeat(43),
    })
  })

  it('sends an authenticated customer request without a public token', async () => {
    vi.mocked(sendAssistantMessage).mockResolvedValue({
      conversation_id: 20,
      response: 'Here is your support information.',
    })

    render(
      <AssistantWidget
        role="customer"
        accessToken="customer-access-token"
      />,
    )

    fireEvent.click(screen.getByRole('button', { name: /open ai assistant/i }))

    fireEvent.change(screen.getByRole('textbox', { name: 'Message' }), {
      target: { value: 'Show my tickets' },
    })

    fireEvent.click(screen.getByRole('button', { name: /send message/i }))

    await screen.findByText('Here is your support information.')

    expect(sendAssistantMessage).toHaveBeenCalledWith(
      'customer-access-token',
      { message: 'Show my tickets' },
    )

    expect(loadAssistantSession('customer')).toEqual({
      conversationId: 20,
    })
  })

  it('restores public conversation history with the public session token', async () => {
    const publicSessionToken = 'p'.repeat(43)

    saveAssistantSession('public', {
      conversationId: 31,
      publicSessionToken,
    })

    vi.mocked(getAssistantConversation).mockResolvedValue({
      conversation_id: 31,
      messages: [
        {
          id: 101,
          sender: 'user',
          content: 'I need help with my order.',
          created_at: '2026-12-31T08:00:00Z',
        },
        {
          id: 102,
          sender: 'assistant',
          content: 'I can help you with that.',
          created_at: '2026-12-31T08:00:05Z',
        },
      ],
    })

    render(<AssistantWidget role="public" accessToken={null} />)

    fireEvent.click(screen.getByRole('button', { name: /open ai assistant/i }))

    expect(
      await screen.findByText('I need help with my order.'),
    ).toBeInTheDocument()

    expect(
      screen.getByText('I can help you with that.'),
    ).toBeInTheDocument()

    expect(getAssistantConversation).toHaveBeenCalledWith(
      null,
      31,
      publicSessionToken,
    )
  })

  it('restores authenticated customer history using the access token', async () => {
    saveAssistantSession('customer', {
      conversationId: 40,
    })

    vi.mocked(getAssistantConversation).mockResolvedValue({
      conversation_id: 40,
      messages: [
        {
          id: 201,
          sender: 'user',
          content: 'Where is my ticket?',
          created_at: '2026-12-31T08:00:00Z',
        },
        {
          id: 202,
          sender: 'assistant',
          content: 'Your ticket is being reviewed.',
          created_at: '2026-12-31T08:00:05Z',
        },
      ],
    })

    render(
      <AssistantWidget
        role="customer"
        accessToken="customer-access-token"
      />,
    )

    fireEvent.click(screen.getByRole('button', { name: /open ai assistant/i }))

    expect(
      await screen.findByText('Where is my ticket?'),
    ).toBeInTheDocument()

    expect(
      screen.getByText('Your ticket is being reviewed.'),
    ).toBeInTheDocument()

    expect(getAssistantConversation).toHaveBeenCalledWith(
      'customer-access-token',
      40,
      undefined,
    )
  })

  it('continues an existing public conversation', async () => {
    saveAssistantSession('public', {
      conversationId: 31,
      publicSessionToken: 'p'.repeat(43),
    })

    vi.mocked(sendAssistantMessage).mockResolvedValue({
      conversation_id: 31,
      response: 'Continuing our conversation.',
      public_session_token: 'p'.repeat(43),
    })

    render(<AssistantWidget role="public" accessToken={null} />)

    fireEvent.click(screen.getByRole('button', { name: /open ai assistant/i }))

    await waitFor(() => {
      expect(
        screen.getByRole('button', { name: /start a new conversation/i }),
      ).toBeEnabled()
    })

    fireEvent.change(screen.getByRole('textbox', { name: 'Message' }), {
      target: { value: 'Continue please' },
    })

    fireEvent.click(screen.getByRole('button', { name: /send message/i }))

    await screen.findByText('Continuing our conversation.')

    expect(sendAssistantMessage).toHaveBeenCalledWith(null, {
      message: 'Continue please',
      conversation_id: 31,
      public_session_token: 'p'.repeat(43),
    })
  })

  it('starts a new conversation when a saved conversation returns 404', async () => {
    saveAssistantSession('customer', {
      conversationId: 44,
    })

    vi.mocked(sendAssistantMessage)
      .mockRejectedValueOnce(
        new ApiRequestError('Conversation not found.', 404),
      )
      .mockResolvedValueOnce({
        conversation_id: 45,
        response: 'A new conversation has started.',
      })

    render(
      <AssistantWidget
        role="customer"
        accessToken="customer-access-token"
      />,
    )

    fireEvent.click(screen.getByRole('button', { name: /open ai assistant/i }))

    await waitFor(() => {
      expect(
        screen.getByRole('button', { name: /start a new conversation/i }),
      ).toBeEnabled()
    })

    fireEvent.change(screen.getByRole('textbox', { name: 'Message' }), {
      target: { value: 'Continue my conversation' },
    })

    fireEvent.click(screen.getByRole('button', { name: /send message/i }))

    await screen.findByText('A new conversation has started.')

    expect(sendAssistantMessage).toHaveBeenNthCalledWith(
      1,
      'customer-access-token',
      {
        message: 'Continue my conversation',
        conversation_id: 44,
      },
    )

    expect(sendAssistantMessage).toHaveBeenNthCalledWith(
      2,
      'customer-access-token',
      {
        message: 'Continue my conversation',
      },
    )

    expect(loadAssistantSession('customer')).toEqual({
      conversationId: 45,
    })
  })

  it('starts a new conversation if restoring saved history returns 404', async () => {
    saveAssistantSession('customer', {
      conversationId: 46,
    })

    vi.mocked(getAssistantConversation).mockRejectedValue(
      new ApiRequestError('Conversation not found.', 404),
    )

    vi.mocked(sendAssistantMessage).mockResolvedValue({
      conversation_id: 47,
      response: 'Your new conversation has started.',
    })

    render(
      <AssistantWidget
        role="customer"
        accessToken="customer-access-token"
      />,
    )

    fireEvent.click(screen.getByRole('button', { name: /open ai assistant/i }))

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(/previous conversation could not be restored/i)

    await waitFor(() => {
      expect(loadAssistantSession('customer')).toBeNull()
      expect(
        screen.getByRole('textbox', { name: 'Message' }),
      ).toBeEnabled()
    })

    fireEvent.change(screen.getByRole('textbox', { name: 'Message' }), {
      target: { value: 'Start again' },
    })

    fireEvent.click(screen.getByRole('button', { name: /send message/i }))

    await screen.findByText('Your new conversation has started.')

    expect(sendAssistantMessage).toHaveBeenCalledWith(
      'customer-access-token',
      { message: 'Start again' },
    )
  })

  it('does not retry non-404 errors', async () => {
    vi.mocked(sendAssistantMessage).mockRejectedValue(
      new ApiRequestError('Service unavailable.', 503),
    )

    render(<AssistantWidget role="public" accessToken={null} />)

    fireEvent.click(screen.getByRole('button', { name: /open ai assistant/i }))

    fireEvent.change(screen.getByRole('textbox', { name: 'Message' }), {
      target: { value: 'Hello' },
    })

    fireEvent.click(screen.getByRole('button', { name: /send message/i }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Service unavailable.',
    )

    expect(sendAssistantMessage).toHaveBeenCalledTimes(1)
  })

  it('clears the current conversation when New is clicked', async () => {
    saveAssistantSession('agent', {
      conversationId: 52,
    })

    render(
      <AssistantWidget
        role="agent"
        accessToken="agent-access-token"
      />,
    )

    fireEvent.click(screen.getByRole('button', { name: /open ai assistant/i }))

    expect(
      screen.getByText(/previous conversation is ready to continue/i),
    ).toBeInTheDocument()

    await waitFor(() => {
      expect(
        screen.getByRole('button', { name: /start a new conversation/i }),
      ).toBeEnabled()
    })

    fireEvent.click(
      screen.getByRole('button', { name: /start a new conversation/i }),
    )

    await waitFor(() => {
      expect(loadAssistantSession('agent')).toBeNull()
    })

    expect(
      screen.queryByText(/previous conversation is ready to continue/i),
    ).not.toBeInTheDocument()

    expect(clearAssistantSession).toBeDefined()
  })
})
