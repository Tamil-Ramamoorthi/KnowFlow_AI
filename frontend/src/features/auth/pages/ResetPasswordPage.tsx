import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { AuthLayout } from '../components/AuthLayout'
import { FormMessage } from '../components/FormMessage'
import { PasswordField } from '../components/PasswordField'
import { useAuth } from '../auth-context'
import { validatePassword, validatePasswordConfirmation } from '../validation'

export function ResetPasswordPage() {
  const navigate = useNavigate(); const { updatePassword, session } = useAuth(); const [password, setPassword] = useState(''); const [confirmation, setConfirmation] = useState(''); const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [done, setDone] = useState(false)
  async function submit(event: React.FormEvent) { event.preventDefault(); const message = validatePassword(password) ?? validatePasswordConfirmation(password, confirmation); if (message) return setError(message); setBusy(true); setError(''); try { await updatePassword(password); setDone(true); setTimeout(() => navigate('/app/dashboard'), 600) } catch (err) { setError(err instanceof Error ? err.message : 'This reset link is invalid or expired.') } finally { setBusy(false) } }
  return <AuthLayout eyebrow="New password" title="Choose a fresh password" description="Use a password you have not used elsewhere. Your reset link is single-purpose and time-limited." footer={<Link className="font-semibold text-burgundy-700 hover:underline" to="/sign-in">Back to sign in</Link>}>
    <div className="space-y-5">{error ? <FormMessage type="error">{error}</FormMessage> : null}{done ? <FormMessage type="success">Your password has been updated. Redirecting to your workspace…</FormMessage> : null}{!session && !done ? <FormMessage type="info">Open this page from the password reset email to continue.</FormMessage> : null}<form onSubmit={submit} className="space-y-5" noValidate><PasswordField id="new-password" label="New password" autoComplete="new-password" value={password} onChange={(event) => setPassword(event.target.value)} /><PasswordField id="new-password-confirmation" label="Confirm new password" autoComplete="new-password" value={confirmation} onChange={(event) => setConfirmation(event.target.value)} /><button className="primary-button" disabled={busy || !session}>{busy ? 'Updating password…' : 'Update password'}</button></form></div>
  </AuthLayout>
}

