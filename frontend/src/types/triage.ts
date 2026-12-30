export type TicketCategory =
  | 'billing'
  | 'shipping'
  | 'bug'
  | 'other'

export interface TriageRequest {
  subject: string
  body: string
  customer_email?: string
  order_id?: string
}

export interface TriageResponse {
  category: TicketCategory | null
  tools_called: string[]
  drafted_reply: string
  safety_limit_reached: boolean
}