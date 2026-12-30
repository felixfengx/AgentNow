import { create } from 'zustand'
import type { SessionResponse } from '@/api/auth'

interface AuthState {
  loggedIn: boolean
  phoneMasked: string
  setSession: (session: SessionResponse) => void
}

export const useAuthStore = create<AuthState>((set) => ({
  loggedIn: false,
  phoneMasked: '',
  setSession: (session) =>
    set({
      loggedIn: session.logged_in,
      phoneMasked: session.phone_masked ?? ''
    })
}))
