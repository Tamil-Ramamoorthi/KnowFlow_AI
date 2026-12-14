import { describe, expect, it } from 'vitest'
import { validateEmail, validatePassword, validatePasswordConfirmation } from '../src/features/auth/validation'

describe('authentication validation', () => {
  it('accepts a valid email', () => expect(validateEmail('student@example.com')).toBeNull())
  it('rejects malformed email addresses', () => expect(validateEmail('student@')).toBeTruthy())
  it('requires a strong password', () => {
    expect(validatePassword('weak')).toContain('at least')
    expect(validatePassword('StrongPass1')).toBeNull()
  })
  it('requires matching password confirmation', () => {
    expect(validatePasswordConfirmation('StrongPass1', 'Different1')).toContain('do not match')
    expect(validatePasswordConfirmation('StrongPass1', 'StrongPass1')).toBeNull()
  })
})

