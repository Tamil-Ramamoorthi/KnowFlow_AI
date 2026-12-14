import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { AuthLayout } from '../components/AuthLayout'
import { FormMessage } from '../components/FormMessage'
import { GoogleButton } from '../components/GoogleButton'
import { PasswordField } from '../components/PasswordField'
import { useAuth } from '../auth-context'
import { validateEmail, validatePassword, validatePasswordConfirmation } from '../validation'

export function CreateAccountPage() {
  const navigate = useNavigate(); const { signUp, signInWithGoogle } = useAuth()
  const [form, setForm] = useState({ fullName: '', email: '', password: '', confirmation: '' })
  const [busy, setBusy] = useState(false); const [googleBusy, setGoogleBusy] = useState(false); const [error, setError] = useState('')
  const update = (key: keyof typeof form, value: string) => setForm((current) => ({ ...current, [key]: value }))
  async function submit(event: React.FormEvent) {
    event.preventDefault(); setError('')
    const message = !form.fullName.trim() ? 'Full name is required.' : validateEmail(form.email) ?? validatePassword(form.password) ?? validatePasswordConfirmation(form.password, form.confirmation)
    if (message) return setError(message)
    setBusy(true)
    try { const result = await signUp(form.fullName, form.email, form.password); navigate(result.needsVerification ? `/verify-email?email=${encodeURIComponent(form.email)}` : '/app/dashboard') } catch (err) { setError(err instanceof Error ? err.message : 'Unable to create your account.') } finally { setBusy(false) }
  }
  async function google() { setGoogleBusy(true); setError(''); try { await signInWithGoogle() } catch (err) { setError(err instanceof Error ? err.message : 'Google sign-up failed.'); setGoogleBusy(false) } }
  return <AuthLayout eyebrow="Start learning" title="Create your student account" description="Set up your private KnowFlow workspace in a few moments." footer={<>Already have an account? <Link className="font-semibold text-burgundy-700 hover:underline" to="/sign-in">Sign in</Link></>}>
    <div className="space-y-5">{error ? <FormMessage type="error">{error}</FormMessage> : null}<GoogleButton onClick={() => void google()} loading={googleBusy} /><div className="flex items-center gap-3 text-xs text-slate-400"><span className="h-px flex-1 bg-slate-200" />or use email<span className="h-px flex-1 bg-slate-200" /></div>
      <form onSubmit={submit} className="space-y-5" noValidate><div><label htmlFor="full-name" className="mb-2 block text-sm font-medium text-slate-700">Full name</label><input id="full-name" autoComplete="name" value={form.fullName} onChange={(event) => update('fullName', event.target.value)} className="field" placeholder="Your full name" /></div><div><label htmlFor="create-email" className="mb-2 block text-sm font-medium text-slate-700">Email address</label><input id="create-email" type="email" autoComplete="email" value={form.email} onChange={(event) => update('email', event.target.value)} className="field" placeholder="you@example.com" /></div><PasswordField id="create-password" label="Password" autoComplete="new-password" value={form.password} onChange={(event) => update('password', event.target.value)} /><PasswordField id="confirm-password" label="Confirm password" autoComplete="new-password" value={form.confirmation} onChange={(event) => update('confirmation', event.target.value)} /><p className="text-xs leading-5 text-slate-500">Use at least 8 characters with uppercase, lowercase, and a number.</p><button className="primary-button" disabled={busy}>{busy ? 'Creating account…' : 'Create account'}</button></form>
    </div>
  </AuthLayout>
}

