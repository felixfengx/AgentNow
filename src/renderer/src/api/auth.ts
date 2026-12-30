import { http } from './http'
import type { components } from './types.gen'

export type SessionResponse = components['schemas']['SessionResponse']
export type LoginRequest = components['schemas']['LoginRequest']

export async function fetchSession(signal?: AbortSignal): Promise<SessionResponse> {
  const { data } = await http.get<SessionResponse>('/api/auth/session', { signal })
  return data
}

export async function loginWithCode(request: LoginRequest): Promise<SessionResponse> {
  const { data } = await http.post<SessionResponse>('/api/auth/login', request)
  return data
}

export async function logoutSession(): Promise<SessionResponse> {
  const { data } = await http.post<SessionResponse>('/api/auth/logout')
  return data
}
