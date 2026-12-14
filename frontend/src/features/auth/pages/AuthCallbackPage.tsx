import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { AuthLayout } from '../components/AuthLayout'
import { FormMessage } from '../components/FormMessage'
import { supabase } from '../../../lib/supabase'

export function AuthCallbackPage() {
  const navigate = useNavigate()
  useEffect(() => { void supabase.auth.getSession().then(({ data }) => navigate(data.session ? '/app/dashboard' : '/sign-in', { replace: true })) }, [navigate])
  return <AuthLayout eyebrow="Secure sign-in" title="Finishing authentication" description="We are securely returning you to KnowFlow AI."><FormMessage type="info">Checking your session…</FormMessage></AuthLayout>
}

