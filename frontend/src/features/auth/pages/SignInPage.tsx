import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { AuthLayout } from '../components/AuthLayout'
import { FormMessage } from '../components/FormMessage'
import { GoogleButton } from '../components/GoogleButton'
import { PasswordField } from '../components/PasswordField'
import { useAuth } from '../auth-context'
import { getAuthErrorMessage } from '../auth-errors'
import { validateEmail, validatePassword } from '../validation'

export function SignInPage() {
  const navigate = useNavigate()
  const { signInWithPassword, signInWithGoogle } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [remember, setRemember] = useState(true)
  const [busy, setBusy] = useState(false)
  const [googleBusy, setGoogleBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    const emailError = validateEmail(email)
    const passwordError = validatePassword(password)
    if (emailError || passwordError) return setError(emailError ?? passwordError ?? 'Check your details.')
    setBusy(true); setError('')
    try { await signInWithPassword(email, password, remember); navigate('/app/dashboard') } catch (err) { setError(err instanceof Error ? err.message : getAuthErrorMessage(err)) } finally { setBusy(false) }
  }

  async function google() {
    setGoogleBusy(true); setError('')
    try { await signInWithGoogle() } catch (err) { setError(err instanceof Error ? err.message : getAuthErrorMessage(err)); setGoogleBusy(false) }
  }

  return <AuthLayout eyebrow="Welcome back" title="Sign in to your learning flow" description="Continue building understanding from the material that matters to you." footer={<>New to KnowFlow? <Link className="font-semibold text-burgundy-700 hover:underline" to="/create-account">Create an account</Link></>}>
    <div className="space-y-5">
      {error ? <FormMessage type="error">{error}</FormMessage> : null}
      <GoogleButton onClick={() => void google()} loading={googleBusy} />
      <div className="flex items-center gap-3 text-xs text-slate-400"><span className="h-px flex-1 bg-slate-200" />or continue with email<span className="h-px flex-1 bg-slate-200" /></div>
      <form onSubmit={submit} className="space-y-5" noValidate>
        <div><label htmlFor="email" className="mb-2 block text-sm font-medium text-slate-700">Email address</label><input id="email" type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} className="field" placeholder="you@example.com" /></div>
        <PasswordField id="signin-password" label="Password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} />
        <div className="flex items-center justify-between gap-4 text-sm"><label className="flex items-center gap-2 text-slate-500"><input type="checkbox" checked={remember} onChange={(event) => setRemember(event.target.checked)} className="accent-burgundy-600" />Keep me signed in</label><Link to="/forgot-password" className="font-semibold text-burgundy-700 hover:underline">Forgot password?</Link></div>
        <button className="primary-button" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
      </form>
    </div>
  </AuthLayout>
}

