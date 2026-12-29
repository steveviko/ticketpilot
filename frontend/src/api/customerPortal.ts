import { apiRequest } from './client'
import type { CustomerDashboardResponse } from '../types/customerDashboard'

export async function getCustomerDashboard(
  accessToken: string,
): Promise<CustomerDashboardResponse> {
  return apiRequest<CustomerDashboardResponse>(
    '/api/v1/customers/me/dashboard',
    accessToken,
  )
}