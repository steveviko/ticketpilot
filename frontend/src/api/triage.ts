import { apiRequest } from './client'
import type { TriageRequest, TriageResponse } from '../types/triage'

export async function triageTicket(
  accessToken: string,
  ticketData: TriageRequest,
): Promise<TriageResponse> {
  return apiRequest<TriageResponse>(
    '/api/v1/triage',
    accessToken,
    {
      method: 'POST',
      body: JSON.stringify(ticketData),
    },
  )
}