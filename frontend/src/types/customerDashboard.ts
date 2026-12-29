import type { TicketPriority, TicketStatus } from './ticket'

export interface CustomerDashboardProfile {
  id: number
  full_name: string
  email: string
  phone: string | null
  created_at: string
}

export interface CustomerDashboardTicket {
  id: number
  subject: string
  status: TicketStatus
  priority: TicketPriority
  created_at: string
  updated_at: string
}

export interface CustomerDashboardResponse {
  customer: CustomerDashboardProfile
  total_tickets: number
  ticket_counts: Record<TicketStatus, number>
  recent_tickets: CustomerDashboardTicket[]
}