
import type { TicketPriority, TicketStatus } from './ticket'

export interface CustomerTicketCreateRequest {
  subject: string
  description: string
  priority?: TicketPriority
}

export interface CustomerTicketSummary {
  id: number
  subject: string
  status: TicketStatus
  priority: TicketPriority
  created_at: string
  updated_at: string
}

export interface CustomerTicketListResponse {
  items: CustomerTicketSummary[]
  total: number
  limit: number
  offset: number
}
