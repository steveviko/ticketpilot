export interface Customer {
  id: number
  full_name: string
  email: string
  phone: string | null
  created_at: string
  ticket_count: number
}

export interface CustomerListResponse {
  items: Customer[]
  total: number
  limit: number
  offset: number
}