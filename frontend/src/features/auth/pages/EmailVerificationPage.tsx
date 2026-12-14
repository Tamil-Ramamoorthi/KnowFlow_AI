import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { AuthLayout } from '../components/AuthLayout'
import { FormMessage } from '../components/FormMessage'
import { useAuth } from '../auth-context'

export function EmailVerificationPage() {
  const location = useLocation(); const { resendVerification } = useAuth(); const email = new URLSearchParams(location.search).get('email') ?? ''; const [busy, setBusy] = useState(false); const [message, setMessage] = useState(''); const [error, setError] = useState('')
  async function resend() { if (!email) return setError('Return to account creation and enter your email again.'); setBusy(true); setError(''); try { await resendVerification(email); setMessage('A fresh verification email has been sent.') } catch (err) { setError(err instanceof Error ? err.message : 'Unable to resend the verification email.') } finally { setBusy(false) } }
  return <AuthLayout eyebrow="One last step" title="Verify your email" description="Confirm your email address to keep your account secure and finish setting up your workspace." footer={<Link className="font-semibold text-burgundy-700 hover:underline" to="/sign-in">Return to sign in</Link>}>
    <div className="space-y-5">{message ? <FormMessage type="success">{message}</FormMessage> : null}{error ? <FormMessage type="error">{error}</FormMessage> : null}<div className="rounded-2xl bg-burgundy-50 p-5 text-sm leading-6 text-burgundy-900">We sent a verification link{email ? <> to <strong>{email}</strong></> : ''}. The link may expire; if it does, request a new one below.</div><button type="button" className="secondary-button" onClick={() => void resend()} disabled={busy}>{busy ? 'Sending…' : 'Resend verification email'}</button></div>
  </AuthLayout>
}

