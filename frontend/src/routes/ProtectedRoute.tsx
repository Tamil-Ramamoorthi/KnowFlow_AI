import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../features/auth/auth-context'

export function ProtectedRoute() {
  const { state } = useAuth(); const location = useLocation()
  if (state === 'loading') return <div className="grid min-h-screen place-items-center bg-[#fffaf9] text-sm text-slate-500">Restoring your secure session…</div>
  if (state !== 'authenticated') return <Navigate to="/sign-in" replace state={{ from: location.pathname }} />
  return <Outlet />
}

