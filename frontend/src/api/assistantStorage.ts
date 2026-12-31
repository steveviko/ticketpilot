
import type {
  AssistantRole,
  AssistantSession,
} from '../types/assistant'

const STORAGE_KEYS: Record<AssistantRole, string> = {
  public: 'ticketpilot.assistant.public',
  customer: 'ticketpilot.assistant.customer',
  agent: 'ticketpilot.assistant.agent',
}

function isValidSession(
  value: unknown,
  role: AssistantRole,
): value is AssistantSession {
  if (typeof value !== 'object' || value === null) {
    return false
  }

  const session = value as Record<string, unknown>

  if (
    typeof session.conversationId !== 'number' ||
    !Number.isSafeInteger(session.conversationId) ||
    session.conversationId <= 0
  ) {
    return false
  }

  if (role === 'public') {
    return (
      typeof session.publicSessionToken === 'string' &&
      session.publicSessionToken.length >= 43 &&
      session.publicSessionToken.length <= 128
    )
  }

  return session.publicSessionToken === undefined
}

export function loadAssistantSession(
  role: AssistantRole,
): AssistantSession | null {
  const key = STORAGE_KEYS[role]
  const storedValue = window.localStorage.getItem(key)

  if (storedValue === null) {
    return null
  }

  try {
    const parsed: unknown = JSON.parse(storedValue)

    if (!isValidSession(parsed, role)) {
      window.localStorage.removeItem(key)
      return null
    }

    return parsed
  } catch {
    window.localStorage.removeItem(key)
    return null
  }
}

export function saveAssistantSession(
  role: AssistantRole,
  session: AssistantSession,
): void {
  if (!isValidSession(session, role)) {
    throw new Error('Invalid assistant session')
  }

  window.localStorage.setItem(
    STORAGE_KEYS[role],
    JSON.stringify(session),
  )
}

export function clearAssistantSession(
  role: AssistantRole,
): void {
  window.localStorage.removeItem(STORAGE_KEYS[role])
}
