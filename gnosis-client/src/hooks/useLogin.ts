import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiError, apiFetch } from '@/lib/api'
import { resetUiState } from '@/lib/uiState'

// Mirrors LoginResponse in ../gnosis-server/src/routes/api_schemas.py
export interface LoginResponse {
  message: string
  username: string
  first_name: string
}

// Mirrors MeResponse in ../gnosis-server/src/routes/api_schemas.py
export interface MeResponse {
  username: string
  first_name: string | null
  last_name: string | null
  email: string | null
}

// Mirrors LoginRequest
export interface LoginCredentials {
  username: string
  password: string
}

// POST /login checks the credentials and sets an httponly session cookie.
async function login(credentials: LoginCredentials): Promise<LoginResponse> {
  try {
    return await apiFetch<LoginResponse>('/login', {
      method: 'POST',
      body: credentials,
      fallback: 'Failed to log in',
    })
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      throw new Error('Invalid username or password')
    }
    throw error
  }
}

// DELETE /login revokes the session and clears the cookie.
async function logout(): Promise<void> {
  await apiFetch<void>('/login', {
    method: 'DELETE',
    fallback: 'Failed to log out',
  })
}

// GET /me returns the current user based on the session cookie, or 401 when no
// valid session exists. A 401 is a normal "not logged in" signal, so it resolves
// to null rather than throwing.
async function fetchMe(): Promise<MeResponse | null> {
  try {
    return await apiFetch<MeResponse>('/me', {
      fallback: 'Failed to fetch current user',
    })
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      return null
    }
    throw error
  }
}

// Source of truth for whether someone is logged in. Because the session lives in
// an httponly cookie, this query re-establishes login state across page reloads.
export function useMe() {
  return useQuery({
    queryKey: ['me'],
    queryFn: fetchMe,
    retry: false,
  })
}

export function useLogin() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: login,
    onSuccess: (data) => {
      // Reflect the new session immediately, then refetch /me for the
      // authoritative profile.
      queryClient.setQueryData<MeResponse>(['me'], {
        username: data.username,
        first_name: data.first_name,
        last_name: null,
        email: null,
      })
      queryClient.invalidateQueries({ queryKey: ['me'] })
    },
  })
}

export function useLogout() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: logout,
    onSuccess: () => {
      // The session is gone, so wipe the entire cache and the view state to
      // ensure nothing from the previous session leaks into the next.
      queryClient.clear()
      resetUiState()
      // Re-seed /me to null so the root layout immediately shows the login
      // page instead of waiting on a refetch.
      queryClient.setQueryData<MeResponse | null>(['me'], null)
    },
  })
}
