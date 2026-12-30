
import { apiRequest } from './client'
import type { CustomerDashboardResponse } from '../types/customerDashboard'
import type {
  CustomerTicketCreateRequest,
  CustomerTicketListResponse,
  CustomerTicketSummary,
} from '../types/customerTickets'

export async function getCustomerDashboard(
  accessToken: string,
): Promise<CustomerDashboardResponse> {
  return apiRequest<CustomerDashboardResponse>(
    '/api/v1/customers/me/dashboard',
    accessToken,
  )
}

export async function createCustomerTicket(
  accessToken: string,
  ticketData: CustomerTicketCreateRequest,
): Promise<CustomerTicketSummary> {
  return apiRequest<CustomerTicketSummary>(
    '/api/v1/customers/me/tickets',
    accessToken,
    {
      method: 'POST',
      body: JSON.stringify(ticketData),
    },
  )
}

export async function getCustomerTickets(
  accessToken: string,
  limit = 20,
  offset = 0,
): Promise<CustomerTicketListResponse> {
  return apiRequest<CustomerTicketListResponse>(
    `/api/v1/customers/me/tickets?limit=${limit}&offset=${offset}`,
    accessToken,
  )
}
