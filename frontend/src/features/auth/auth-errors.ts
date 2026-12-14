export function getAuthErrorMessage(error: unknown): string {
  const message = error instanceof Error ? error.message.toLowerCase() : ''

  if (message.includes('invalid login credentials')) return 'The email or password is incorrect.'
  if (message.includes('user already registered') || message.includes('already been registered')) {
    return 'An account with this email already exists. Try signing in instead.'
  }
  if (message.includes('email not confirmed')) return 'Please verify your email address before signing in.'
  if (message.includes('rate limit')) return 'Too many attempts. Please wait a moment and try again.'
  if (message.includes('expired') || message.includes('invalid')) return 'This authentication link is invalid or has expired.'
  if (message.includes('cancel')) return 'Google sign-in was cancelled.'
  return 'Something went wrong. Please try again.'
}

