
export type TicketStatus =
  | 'open'
  | 'in_progress'
  | 'waiting_on_customer'
  | 'resolved'
  | 'closed'

export type TicketPriority =
  | 'low'
  | 'normal'
  | 'high'
  | 'urgent'

export interface CustomerSummary {
  id: number
  full_name: string
  email: string
}

export interface Ticket {
  id: number
  customer_id: number
  subject: string
  description: string
  status: TicketStatus
  priority: TicketPriority
  created_at: string
  updated_at: string
  customer: CustomerSummary
}

export interface TicketListResponse {
  items: Ticket[]
  total: number
  limit: number
  offset: number
}

export interface CreateTicketRequest {
  customer: {
    full_name: string
    email: string
    phone?: string
  }
  subject: string
  description: string
  priority: TicketPriority
}

export type MessageAuthorType = 'customer' | 'agent'

export type MessageVisibility = 'public' | 'internal'

export interface TicketMessage {
  id: number
  ticket_id: number
  author_type: MessageAuthorType
  visibility: MessageVisibility
  body: string
  created_at: string
}

export interface CreateMessageRequest {
  body: string
  visibility: MessageVisibility
}