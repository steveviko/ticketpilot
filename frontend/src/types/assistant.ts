
export type AssistantRole = 'public' | 'customer' | 'agent'

export interface AssistantConversationRequest {
  message: string
  conversation_id?: number
  public_session_token?: string
}

export interface AssistantConversationResponse {
  conversation_id: number
  response: string
  public_session_token?: string
}

export interface AssistantSession {
  conversationId: number
  publicSessionToken?: string
}

export type AssistantMessageSender = 'user' | 'assistant'

export interface AssistantMessage {
  id: number
  sender: AssistantMessageSender
  content: string
  created_at: string
}

export interface AssistantConversationHistoryResponse {
  conversation_id: number
  messages: AssistantMessage[]
}
