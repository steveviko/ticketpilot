
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

type ApiErrorResponse = {
  detail?: string
}

export async function apiRequest<T>(
  path: string,
  accessToken: string | null,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers)

  headers.set('Accept', 'application/json')

  if (options.body) {
    headers.set('Content-Type', 'application/json')
  }

  if (accessToken) {
    headers.set('Authorization', `Bearer ${accessToken}`)
  }

  const response = await fetch(
    `${API_BASE_URL}${path}`,
    {
      ...options,
      headers,
    },
  )

  if (!response.ok) {
    let message = `Request failed with status ${response.status}`

    try {
      const errorData: ApiErrorResponse = await response.json()

      if (errorData.detail) {
        message = errorData.detail
      }
    } catch {
      // Keep the default HTTP error message.
    }

    throw new Error(message)
  }

  return response.json() as Promise<T>
}
