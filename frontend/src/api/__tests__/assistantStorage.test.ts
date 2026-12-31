
import { beforeEach, describe, expect, it } from 'vitest'
import {
  clearAssistantSession,
  loadAssistantSession,
  saveAssistantSession,
} from '../assistantStorage'
import type {
  AssistantRole,
  AssistantSession,
} from '../../types/assistant'

const roles: AssistantRole[] = ['public', 'customer', 'agent']

const mockSession: AssistantSession = {
  conversationId: 42,
}

describe('assistant conversation storage', () => {
  beforeEach(() => {
    window.localStorage.clear()
  })

  it.each(roles)(
    'returns null when no %s session exists',
    (role) => {
      expect(loadAssistantSession(role)).toBeNull()
    },
  )

  it.each(roles)(
    'saves and loads the %s conversation',
    (role) => {
      const session: AssistantSession =
        role === 'public'
          ? {
              ...mockSession,
              publicSessionToken: 'p'.repeat(43),
            }
          : mockSession

      saveAssistantSession(role, session)

      expect(loadAssistantSession(role)).toEqual(session)
    },
  )

  it('keeps public, customer, and agent sessions separate', () => {
    const publicSession: AssistantSession = {
      conversationId: 1,
      publicSessionToken: 'p'.repeat(43),
    }

    const customerSession: AssistantSession = {
      conversationId: 2,
    }

    const agentSession: AssistantSession = {
      conversationId: 3,
    }

    saveAssistantSession('public', publicSession)
    saveAssistantSession('customer', customerSession)
    saveAssistantSession('agent', agentSession)

    expect(loadAssistantSession('public')).toEqual(publicSession)
    expect(loadAssistantSession('customer')).toEqual(customerSession)
    expect(loadAssistantSession('agent')).toEqual(agentSession)
  })

  it('clears only the selected role session', () => {
    saveAssistantSession('customer', mockSession)
    saveAssistantSession('agent', { conversationId: 43 })

    clearAssistantSession('customer')

    expect(loadAssistantSession('customer')).toBeNull()
    expect(loadAssistantSession('agent')).toEqual({
      conversationId: 43,
    })
  })

  it('rejects malformed stored JSON', () => {
    window.localStorage.setItem(
      'ticketpilot.assistant.customer',
      '{invalid json',
    )

    expect(loadAssistantSession('customer')).toBeNull()
    expect(
      window.localStorage.getItem(
        'ticketpilot.assistant.customer',
      ),
    ).toBeNull()
  })

  it('rejects invalid conversation identifiers', () => {
    window.localStorage.setItem(
      'ticketpilot.assistant.agent',
      JSON.stringify({ conversationId: -1 }),
    )

    expect(loadAssistantSession('agent')).toBeNull()
  })

  it('rejects public sessions without a valid session token', () => {
    window.localStorage.setItem(
      'ticketpilot.assistant.public',
      JSON.stringify({ conversationId: 42 }),
    )

    expect(loadAssistantSession('public')).toBeNull()
  })

  it('rejects public sessions with an invalid token length', () => {
    window.localStorage.setItem(
      'ticketpilot.assistant.public',
      JSON.stringify({
        conversationId: 42,
        publicSessionToken: 'short',
      }),
    )

    expect(loadAssistantSession('public')).toBeNull()
  })

  it('rejects public session tokens on authenticated sessions', () => {
    window.localStorage.setItem(
      'ticketpilot.assistant.customer',
      JSON.stringify({
        conversationId: 42,
        publicSessionToken: 'p'.repeat(43),
      }),
    )

    expect(loadAssistantSession('customer')).toBeNull()
  })
})
