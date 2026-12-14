import { Navigate, Route, Routes } from 'react-router-dom'
import { PublicOnlyRoute } from '../routes/PublicOnlyRoute'
import { ProtectedRoute } from '../routes/ProtectedRoute'
import { SignInPage } from '../features/auth/pages/SignInPage'
import { CreateAccountPage } from '../features/auth/pages/CreateAccountPage'
import { ForgotPasswordPage } from '../features/auth/pages/ForgotPasswordPage'
import { ResetPasswordPage } from '../features/auth/pages/ResetPasswordPage'
import { EmailVerificationPage } from '../features/auth/pages/EmailVerificationPage'
import { AuthCallbackPage } from '../features/auth/pages/AuthCallbackPage'
import { DashboardPage } from '../features/dashboard/pages/DashboardPage'
import { ProfilePage } from '../features/profile/pages/ProfilePage'

export function App() {
  return <Routes><Route path="/auth/callback" element={<AuthCallbackPage />} /><Route path="/reset-password" element={<ResetPasswordPage />} /><Route element={<PublicOnlyRoute />}><Route path="/sign-in" element={<SignInPage />} /><Route path="/create-account" element={<CreateAccountPage />} /><Route path="/forgot-password" element={<ForgotPasswordPage />} /><Route path="/verify-email" element={<EmailVerificationPage />} /></Route><Route element={<ProtectedRoute />}><Route path="/app/dashboard" element={<DashboardPage />} /><Route path="/app/profile" element={<ProfilePage />} /></Route><Route path="/" element={<Navigate to="/app/dashboard" replace />} /><Route path="*" element={<Navigate to="/" replace />} /></Routes>
}
