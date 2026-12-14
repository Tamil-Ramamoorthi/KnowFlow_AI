import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ProfileForm } from '../components/ProfileForm'
import { getProfile, updateProfile } from '../api'
import type { Profile, ProfileUpdate } from '../../../types/auth'
import { useAuth } from '../../auth/auth-context'

export function ProfilePage() {
  const { signOut, refreshProfile } = useAuth(); const [profile, setProfile] = useState<Profile | null>(null); const [error, setError] = useState(''); const [loading, setLoading] = useState(true)
  useEffect(() => { void getProfile().then(setProfile).catch((err) => setError(err instanceof Error ? err.message : 'Unable to load your profile.')).finally(() => setLoading(false)) }, [])
  async function save(update: ProfileUpdate) { const next = await updateProfile(update); setProfile(next); await refreshProfile() }
  return <main className="min-h-screen bg-[#fffaf9] text-slate-900"><header className="border-b border-slate-200 bg-white"><div className="mx-auto flex max-w-5xl items-center justify-between px-5 py-4"><Link to="/app/dashboard" className="flex items-center gap-3"><div className="grid h-10 w-10 place-items-center rounded-xl bg-burgundy-700 font-black text-white">K</div><span className="font-bold text-burgundy-700">KnowFlow AI</span></Link><button onClick={() => void signOut()} className="text-sm font-semibold text-burgundy-700 hover:underline">Sign out</button></div></header><section className="mx-auto max-w-5xl px-5 py-10"><Link to="/app/dashboard" className="text-sm font-semibold text-burgundy-700 hover:underline">← Back to dashboard</Link><div className="mt-6 rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-10"><p className="text-sm font-semibold uppercase tracking-[0.18em] text-burgundy-600">Student profile</p><h1 className="mt-3 text-3xl font-semibold tracking-tight">Shape your learning context</h1><p className="mt-3 max-w-2xl text-sm leading-6 text-slate-500">Your academic details stay private and will help future KnowFlow recommendations become more relevant.</p><div className="mt-8">{loading ? <p className="text-sm text-slate-500">Loading your profile…</p> : error ? <p className="text-sm text-red-700" role="alert">{error}</p> : profile ? <ProfileForm profile={profile} onSave={save} /> : null}</div></div></section></main>
}

