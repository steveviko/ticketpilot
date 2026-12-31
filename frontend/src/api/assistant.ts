import { apiRequest } from './client'
import type {
  AssistantConversationHistoryResponse,
  AssistantConversationRequest,
  AssistantConversationResponse,
} from '../types/assistant'

export async function sendAssistantMessage(
  accessToken: string | null,
  request: AssistantConversationRequest,
): Promise<AssistantConversationResponse> {
  return apiRequest<AssistantConversationResponse>(
    '/api/v1/assistant/conversations',
    accessToken,
    {
      method: 'POST',
      body: JSON.stringify(request),
    },
  )
}

export async function getAssistantConversation(
  accessToken: string | null,
  conversationId: number,
  publicSessionToken?: string,
): Promise<AssistantConversationHistoryResponse> {
  return apiRequest<AssistantConversationHistoryResponse>(
    `/api/v1/assistant/conversations/${conversationId}`,
    accessToken,
    {
      method: 'GET',
      ...(publicSessionToken
        ? {
            headers: {
              'X-Assistant-Session-Token': publicSessionToken,
            },
          }
        : {}),
    },
  )
}