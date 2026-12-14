import { createClient, type SupportedStorage } from '@supabase/supabase-js'

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY

if (!supabaseUrl || !supabaseAnonKey) {
  console.warn('Supabase frontend environment variables are not configured.')
}

const rememberKey = 'knowflow:remember-session'

const sessionStorageAdapter: SupportedStorage = {
  getItem(key) {
    const remember = window.localStorage.getItem(rememberKey)
    const primary = remember === 'false' ? window.sessionStorage : window.localStorage
    return primary.getItem(key) ?? window.localStorage.getItem(key) ?? window.sessionStorage.getItem(key)
  },
  setItem(key, value) {
    const remember = window.localStorage.getItem(rememberKey)
    const primary = remember === 'false' ? window.sessionStorage : window.localStorage
    primary.setItem(key, value)
  },
  removeItem(key) {
    window.localStorage.removeItem(key)
    window.sessionStorage.removeItem(key)
  },
}

export function setRememberSession(remember: boolean): void {
  window.localStorage.setItem(rememberKey, String(remember))
}

export const supabase = createClient(supabaseUrl ?? 'https://invalid.local', supabaseAnonKey ?? 'missing-anon-key', {
  auth: {
    persistSession: true,
    autoRefreshToken: true,
    detectSessionInUrl: true,
    storage: sessionStorageAdapter,
  },
})

