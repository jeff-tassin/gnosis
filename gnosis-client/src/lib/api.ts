// Thin wrapper over fetch for the gnosis-server REST API (/api/*).

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

interface ApiOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE'
  // Sent as a JSON body.
  body?: unknown
  // Error message used when the server supplies no usable detail.
  fallback?: string
}

// Performs the request and returns the parsed JSON body (undefined for 204).
// A failed request throws an ApiError carrying FastAPI's error detail (e.g.
// the 409 duplicate-title message) so callers can show it verbatim.
export async function apiFetch<T>(
  path: string,
  { method = 'GET', body, fallback = 'Request failed' }: ApiOptions = {},
): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers:
      body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!response.ok) {
    let detail: unknown
    try {
      detail = (await response.json()).detail
    } catch {
      // Non-JSON error body; fall through to the fallback message.
    }
    throw new ApiError(
      response.status,
      typeof detail === 'string' ? detail : fallback,
    )
  }
  if (response.status === 204) {
    return undefined as T
  }
  return response.json()
}
