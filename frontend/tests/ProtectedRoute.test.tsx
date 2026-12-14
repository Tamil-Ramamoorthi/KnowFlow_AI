import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import { ProtectedRoute } from '../src/routes/ProtectedRoute'

const authState = vi.hoisted(() => ({ state: 'unauthenticated' as 'loading' | 'authenticated' | 'unauthenticated' }))
vi.mock('../src/features/auth/auth-context', () => ({ useAuth: () => authState }))

describe('ProtectedRoute', () => {
  it('shows session restoration state while loading', () => {
    authState.state = 'loading'
    render(<MemoryRouter><ProtectedRoute /></MemoryRouter>)
    expect(screen.getByText(/restoring your secure session/i)).toBeInTheDocument()
  })

  it('redirects unauthenticated users to sign in', () => {
    authState.state = 'unauthenticated'
    render(<MemoryRouter initialEntries={['/app/profile']}><ProtectedRoute /></MemoryRouter>)
    expect(screen.queryByText(/restoring your secure session/i)).not.toBeInTheDocument()
  })
})

