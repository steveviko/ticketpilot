
import { apiRequest } from './client'

export interface LoginRequest {
  email: string
  password: string
}

export interface LoginResponse {
  access_token: string
  token_type: 'bearer'
}

export async function login(
  credentials: LoginRequest,
): Promise<LoginResponse> {
  return apiRequest<LoginResponse>(
    '/api/v1/auth/login',
    null,
    {
      method: 'POST',
      body: JSON.stringify(credentials),
    },
  )
}

export interface CustomerRegistrationRequest {
  full_name: string
  email: string
  password: string
  phone?: string
}

export interface CustomerRegistrationResponse {
  id: number
  full_name: string
  email: string
  phone: string | null
  created_at: string
}

export async function loginCustomer(
  credentials: LoginRequest,
): Promise<LoginResponse> {
  return apiRequest<LoginResponse>(
    '/api/v1/auth/customer/login',
    null,
    {
      method: 'POST',
      body: JSON.stringify(credentials),
    },
  )
}

export async function registerCustomer(
  registration: CustomerRegistrationRequest,
): Promise<CustomerRegistrationResponse> {
  return apiRequest<CustomerRegistrationResponse>(
    '/api/v1/auth/customer/register',
    null,
    {
      method: 'POST',
      body: JSON.stringify(registration),
    },
  )
}
