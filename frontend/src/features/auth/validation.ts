export const PASSWORD_MIN_LENGTH = 8

export function validateEmail(value: string): string | null {
  const email = value.trim()
  if (!email) return 'Email address is required.'
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return 'Enter a valid email address.'
  return null
}

export function validatePassword(value: string): string | null {
  if (!value) return 'Password is required.'
  if (value.length < PASSWORD_MIN_LENGTH) return `Password must be at least ${PASSWORD_MIN_LENGTH} characters.`
  if (!/[A-Z]/.test(value)) return 'Password must include an uppercase letter.'
  if (!/[a-z]/.test(value)) return 'Password must include a lowercase letter.'
  if (!/[0-9]/.test(value)) return 'Password must include a number.'
  return null
}

export function validatePasswordConfirmation(password: string, confirmation: string): string | null {
  if (!confirmation) return 'Confirm your password.'
  if (password !== confirmation) return 'Passwords do not match.'
  return null
}

