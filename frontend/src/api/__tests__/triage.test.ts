import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiRequest } from '../client'
import { triageTicket } from '../triage'
import type { TriageRequest, TriageResponse } from '../../types/triage'

vi.mock('../client', () => ({
  apiRequest: vi.fn(),
}))

const mockRequest: TriageRequest = {
  subject: 'Where is my order?',
  body: 'I have not received my package. Please check the delivery.',
  customer_email: 'customer@example.com',
  order_id: 'ORD-1001',
}

const mockResponse: TriageResponse = {
  category: 'shipping',
  tools_called: [
    'classify_ticket_category',
    'lookup_order_status',
  ],
  drafted_reply:
    'Thank you for contacting us. Your order has been shipped.',
  safety_limit_reached: false,
}

describe('triageTicket', () => {
  afterEach(() => {
    vi.clearAllMocks()
  })

  it('sends the ticket to the authenticated triage endpoint', async () => {
    vi.mocked(apiRequest).mockResolvedValue(mockResponse)

    await triageTicket('test-access-token', mockRequest)

    expect(apiRequest).toHaveBeenCalledWith(
      '/api/v1/triage',
      'test-access-token',
      {
        method: 'POST',
        body: JSON.stringify(mockRequest),
      },
    )
  })

  it('returns the structured triage response', async () => {
    vi.mocked(apiRequest).mockResolvedValue(mockResponse)

    const result = await triageTicket(
      'test-access-token',
      mockRequest,
    )

    expect(result).toEqual(mockResponse)
  })

  it('propagates API errors to the caller', async () => {
    vi.mocked(apiRequest).mockRejectedValue(
      new Error('Triage service unavailable'),
    )

    await expect(
      triageTicket('test-access-token', mockRequest),
    ).rejects.toThrow('Triage service unavailable')
  })
})