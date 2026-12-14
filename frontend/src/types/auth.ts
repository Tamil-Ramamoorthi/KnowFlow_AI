import type { Session, User } from '@supabase/supabase-js'

export type AuthState = 'loading' | 'authenticated' | 'unauthenticated'

export interface Profile {
  id: string
  fullName: string
  email: string
  university: string | null
  degree: string | null
  department: string | null
  academicYear: string | null
  primaryStudyGoal: string | null
  profileImageUrl: string | null
  timezone: string
  createdAt: string
  updatedAt: string
}

export interface ProfileUpdate {
  fullName?: string
  university?: string | null
  degree?: string | null
  department?: string | null
  academicYear?: string | null
  primaryStudyGoal?: string | null
  profileImageUrl?: string | null
  timezone?: string
}

export interface AuthContextValue {
  state: AuthState
  session: Session | null
  user: User | null
  profile: Profile | null
  refreshProfile: () => Promise<void>
  signInWithPassword: (email: string, password: string, remember: boolean) => Promise<void>
  signUp: (fullName: string, email: string, password: string) => Promise<{ needsVerification: boolean }>
  signInWithGoogle: () => Promise<void>
  sendPasswordReset: (email: string) => Promise<void>
  resendVerification: (email: string) => Promise<void>
  updatePassword: (password: string) => Promise<void>
  signOut: () => Promise<void>
}

