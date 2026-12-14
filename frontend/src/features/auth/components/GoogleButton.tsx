export function GoogleButton({ onClick, loading }: { onClick: () => void; loading: boolean }) {
  return (
    <button type="button" onClick={onClick} disabled={loading} className="flex w-full items-center justify-center gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-700 transition hover:border-burgundy-300 hover:bg-burgundy-50 disabled:cursor-not-allowed disabled:opacity-60">
      <span className="grid h-5 w-5 place-items-center rounded-full border border-slate-200 text-xs font-bold text-burgundy-600">G</span>
      {loading ? 'Connecting to Google…' : 'Continue with Google'}
    </button>
  )
}

