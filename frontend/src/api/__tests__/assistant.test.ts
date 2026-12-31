
import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiRequest } from '../client'
import {
  getAssistantConversation,
  sendAssistantMessage,
} from '../assistant'
import type {
  AssistantConversationHistoryResponse,
  AssistantConversationRequest,
  AssistantConversationResponse,
} from '../../types/assistant'

vi.mock('../client', () => ({
  apiRequest: vi.fn(),
}))

const mockRequest: AssistantConversationRequest = {
  message: 'Where can I get help with my account?',
}

const mockResponse: AssistantConversationResponse = {
  conversation_id: 42,
  response: 'I can help you with your account.',
  public_session_token: 'a'.repeat(43),
}

const mockHistory: AssistantConversationHistoryResponse = {
  conversation_id: 42,
  messages: [
    {
      id: 1,
      sender: 'user',
      content: 'Hello',
      created_at: '2026-12-31T08:00:00Z',
    },
    {
      id: 2,
      sender: 'assistant',
      content: 'How can I help?',
      created_at: '2026-12-31T08:00:01Z',
    },
  ],
}

describe('sendAssistantMessage', () => {
  afterEach(() => {
    vi.clearAllMocks()
  })

  it('sends a public message without an access token', async () => {
    vi.mocked(apiRequest).mockResolvedValue(mockResponse)

    await sendAssistantMessage(null, mockRequest)

    expect(apiRequest).toHaveBeenCalledWith(
      '/api/v1/assistant/conversations',
      null,
      {
        method: 'POST',
        body: JSON.stringify(mockRequest),
      },
    )
  })

  it('sends an authenticated message with the access token', async () => {
    vi.mocked(apiRequest).mockResolvedValue({
      conversation_id: 43,
      response: 'I found your support tickets.',
    })

    const request: AssistantConversationRequest = {
      message: 'Show me my tickets.',
      conversation_id: 43,
    }

    await sendAssistantMessage('customer-access-token', request)

    expect(apiRequest).toHaveBeenCalledWith(
      '/api/v1/assistant/conversations',
      'customer-access-token',
      {
        method: 'POST',
        body: JSON.stringify(request),
      },
    )
  })

  it('returns the assistant response', async () => {
    vi.mocked(apiRequest).mockResolvedValue(mockResponse)

    const result = await sendAssistantMessage(null, mockRequest)

    expect(result).toEqual(mockResponse)
  })

  it('propagates API errors to the caller', async () => {
    vi.mocked(apiRequest).mockRejectedValue(
      new Error('Assistant service unavailable'),
    )

    await expect(
      sendAssistantMessage(null, mockRequest),
    ).rejects.toThrow('Assistant service unavailable')
  })
})

describe('getAssistantConversation', () => {
  afterEach(() => {
    vi.clearAllMocks()
  })

  it('retrieves public conversation history with the session token header', async () => {
    vi.mocked(apiRequest).mockResolvedValue(mockHistory)

    const result = await getAssistantConversation(
      null,
      42,
      'a'.repeat(43),
    )

    expect(apiRequest).toHaveBeenCalledWith(
      '/api/v1/assistant/conversations/42',
      null,
      {
        method: 'GET',
        headers: {
          'X-Assistant-Session-Token': 'a'.repeat(43),
        },
      },
    )

    expect(result).toEqual(mockHistory)
  })

  it('retrieves authenticated conversation history with the access token', async () => {
    vi.mocked(apiRequest).mockResolvedValue(mockHistory)

    const result = await getAssistantConversation(
      'customer-access-token',
      42,
    )

    expect(apiRequest).toHaveBeenCalledWith(
      '/api/v1/assistant/conversations/42',
      'customer-access-token',
      {
        method: 'GET',
      },
    )

    expect(result).toEqual(mockHistory)
  })

  it('propagates history retrieval errors', async () => {
    vi.mocked(apiRequest).mockRejectedValue(
      new Error('Conversation not found'),
    )

    await expect(
      getAssistantConversation(null, 42, 'a'.repeat(43)),
    ).rejects.toThrow('Conversation not found')
  })
})
