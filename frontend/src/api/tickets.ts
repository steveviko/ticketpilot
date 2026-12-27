import { apiRequest } from './client'
import type {
  CreateMessageRequest,
  CreateTicketRequest,
  Ticket,
  TicketListResponse,
  TicketMessage,
  TicketPriority,
  TicketStatus,
} from '../types/ticket'

export async function getTickets(
  accessToken: string,
  limit = 20,
  offset = 0,
): Promise<TicketListResponse> {
  const queryParams = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  })

  return apiRequest<TicketListResponse>(
    `/api/v1/tickets?${queryParams.toString()}`,
    accessToken,
  )
}

export async function createTicket(
  accessToken: string,
  ticketData: CreateTicketRequest,
): Promise<Ticket> {
  return apiRequest<Ticket>(
    '/api/v1/tickets',
    accessToken,
    {
      method: 'POST',
      body: JSON.stringify(ticketData),
    },
  )
}

export async function getTicket(
  accessToken: string,
  ticketId: number,
): Promise<Ticket> {
  return apiRequest<Ticket>(
    `/api/v1/tickets/${ticketId}`,
    accessToken,
  )
}

export async function getTicketMessages(
  accessToken: string,
  ticketId: number,
): Promise<TicketMessage[]> {
  return apiRequest<TicketMessage[]>(
    `/api/v1/tickets/${ticketId}/messages`,
    accessToken,
  )
}

export async function createTicketMessage(
  accessToken: string,
  ticketId: number,
  messageData: CreateMessageRequest,
): Promise<TicketMessage> {
  return apiRequest<TicketMessage>(
    `/api/v1/tickets/${ticketId}/messages`,
    accessToken,
    {
      method: 'POST',
      body: JSON.stringify(messageData),
    },
  )
}

export async function updateTicketStatus(
  accessToken: string,
  ticketId: number,
  newStatus: TicketStatus,
): Promise<Ticket> {
  return apiRequest<Ticket>(
    `/api/v1/tickets/${ticketId}/status`,
    accessToken,
    {
      method: 'PATCH',
      body: JSON.stringify({ status: newStatus }),
    },
  )
}

export async function updateTicketPriority(
  accessToken: string,
  ticketId: number,
  newPriority: TicketPriority,
): Promise<Ticket> {
  return apiRequest<Ticket>(
    `/api/v1/tickets/${ticketId}/priority`,
    accessToken,
    {
      method: 'PATCH',
      body: JSON.stringify({ priority: newPriority }),
    },
  )
}