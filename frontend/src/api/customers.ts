import { apiRequest } from './client'
import type { Customer, CustomerListResponse } from '../types/customer'
import type { Ticket } from '../types/ticket'

export async function getCustomers(
  accessToken: string,
  limit = 20,
  offset = 0,
): Promise<CustomerListResponse> {
  const queryParams = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  })

  return apiRequest<CustomerListResponse>(
    `/api/v1/customers?${queryParams.toString()}`,
    accessToken,
  )
}

export async function getCustomer(
  accessToken: string,
  customerId: number,
): Promise<Customer> {
  return apiRequest<Customer>(
    `/api/v1/customers/${customerId}`,
    accessToken,
  )
}

export async function getCustomerTickets(
  accessToken: string,
  customerId: number,
): Promise<Ticket[]> {
  return apiRequest<Ticket[]>(
    `/api/v1/customers/${customerId}/tickets`,
    accessToken,
  )
}