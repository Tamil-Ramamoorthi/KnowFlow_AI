import { useState } from 'react'
import { Link } from 'react-router-dom'
import { AuthLayout } from '../components/AuthLayout'
import { FormMessage } from '../components/FormMessage'
import { useAuth } from '../auth-context'
import { validateEmail } from '../validation'

export function ForgotPasswordPage() {
  const { sendPasswordReset } = useAuth(); const [email, setEmail] = useState(''); const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [sent, setSent] = useState(false)
  async function submit(event: React.FormEvent) { event.preventDefault(); const emailError = validateEmail(email); if (emailError) return setError(emailError); setBusy(true); setError(''); try { await sendPasswordReset(email); setSent(true) } catch (err) { setError(err instanceof Error ? err.message : 'Unable to send the reset email.') } finally { setBusy(false) } }
  return <AuthLayout eyebrow="Account recovery" title="Reset your password" description="We’ll send a secure reset link to the email attached to your account." footer={<>Remembered it? <Link className="font-semibold text-burgundy-700 hover:underline" to="/sign-in">Return to sign in</Link></>}>
    <div className="space-y-5">{error ? <FormMessage type="error">{error}</FormMessage> : null}{sent ? <FormMessage type="success">If an account exists for this email, a password reset link is on its way. Check your inbox and spam folder.</FormMessage> : null}<form onSubmit={submit} className="space-y-5" noValidate><div><label htmlFor="reset-email" className="mb-2 block text-sm font-medium text-slate-700">Email address</label><input id="reset-email" type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} className="field" placeholder="you@example.com" /></div><button className="primary-button" disabled={busy}>{busy ? 'Sending link…' : 'Send reset link'}</button></form></div>
  </AuthLayout>
}

