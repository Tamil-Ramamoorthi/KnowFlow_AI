import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../features/auth/auth-context'

export function PublicOnlyRoute() {
  const { state } = useAuth()
  if (state === 'loading') return <div className="grid min-h-screen place-items-center bg-[#fffaf9] text-sm text-slate-500">Checking your session…</div>
  if (state === 'authenticated') return <Navigate to="/app/dashboard" replace />
  return <Outlet />
}

