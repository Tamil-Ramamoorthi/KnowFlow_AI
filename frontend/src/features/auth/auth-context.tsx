import { createContext, useContext, useEffect, useMemo, useState, type PropsWithChildren } from 'react'
import type { AuthChangeEvent, Session, User } from '@supabase/supabase-js'
import { getProfile } from '../profile/api'
import { getAuthErrorMessage } from './auth-errors'
import { setRememberSession, supabase } from '../../lib/supabase'
import type { AuthContextValue, AuthState, Profile } from '../../types/auth'

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

function redirectUrl(path: string): string {
  return `${window.location.origin}${path}`
}

export function AuthProvider({ children }: PropsWithChildren) {
  const [state, setState] = useState<AuthState>('loading')
  const [session, setSession] = useState<Session | null>(null)
  const [profile, setProfile] = useState<Profile | null>(null)

  const loadProfile = async (activeSession: Session | null) => {
    if (!activeSession) {
      setProfile(null)
      return
    }
    try {
      setProfile(await getProfile())
    } catch {
      setProfile(null)
    }
  }

  useEffect(() => {
    let mounted = true

    void supabase.auth.getSession().then(({ data }) => {
      if (!mounted) return
      setSession(data.session)
      setState(data.session ? 'authenticated' : 'unauthenticated')
      void loadProfile(data.session)
    })

    const { data: listener } = supabase.auth.onAuthStateChange((event: AuthChangeEvent, nextSession) => {
      if (!mounted) return
      setSession(nextSession)
      setState(nextSession ? 'authenticated' : 'unauthenticated')
      if (event === 'SIGNED_IN' || event === 'TOKEN_REFRESHED' || event === 'USER_UPDATED') {
        void loadProfile(nextSession)
      }
      if (event === 'SIGNED_OUT') setProfile(null)
    })

    return () => {
      mounted = false
      listener.subscription.unsubscribe()
    }
  }, [])

  const value = useMemo<AuthContextValue>(() => ({
    state,
    session,
    user: session?.user ?? null,
    profile,
    refreshProfile: async () => loadProfile(session),
    signInWithPassword: async (email, password, remember) => {
      setRememberSession(remember)
      const { error } = await supabase.auth.signInWithPassword({ email: email.trim(), password })
      if (error) throw new Error(getAuthErrorMessage(error))
    },
    signUp: async (fullName, email, password) => {
      const { data, error } = await supabase.auth.signUp({
        email: email.trim(),
        password,
        options: {
          data: { full_name: fullName.trim() },
          emailRedirectTo: import.meta.env.VITE_AUTH_REDIRECT_URL ?? redirectUrl('/auth/callback'),
        },
      })
      if (error) throw new Error(getAuthErrorMessage(error))
      return { needsVerification: !data.session }
    },
    signInWithGoogle: async () => {
      const { error } = await supabase.auth.signInWithOAuth({
        provider: 'google',
        options: {
          redirectTo: import.meta.env.VITE_AUTH_REDIRECT_URL ?? redirectUrl('/auth/callback'),
        },
      })
      if (error) throw new Error(getAuthErrorMessage(error))
    },
    sendPasswordReset: async (email) => {
      const { error } = await supabase.auth.resetPasswordForEmail(email.trim(), {
        redirectTo: import.meta.env.VITE_AUTH_REDIRECT_URL ?? redirectUrl('/reset-password'),
      })
      if (error) throw new Error(getAuthErrorMessage(error))
    },
    resendVerification: async (email) => {
      const { error } = await supabase.auth.resend({ type: 'signup', email: email.trim() })
      if (error) throw new Error(getAuthErrorMessage(error))
    },
    updatePassword: async (password) => {
      const { error } = await supabase.auth.updateUser({ password })
      if (error) throw new Error(getAuthErrorMessage(error))
    },
    signOut: async () => {
      const { error } = await supabase.auth.signOut()
      if (error) throw new Error(getAuthErrorMessage(error))
    },
  }), [profile, session, state])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider')
  return context
}

