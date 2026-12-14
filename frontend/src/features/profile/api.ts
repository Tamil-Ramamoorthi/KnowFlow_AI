import { apiRequest } from '../../lib/api'
import type { Profile, ProfileUpdate } from '../../types/auth'

export function getProfile(): Promise<Profile> {
  return apiRequest<Profile>('/profiles/me')
}

export function updateProfile(update: ProfileUpdate): Promise<Profile> {
  return apiRequest<Profile>('/profiles/me', {
    method: 'PATCH',
    body: JSON.stringify(update),
  })
}

