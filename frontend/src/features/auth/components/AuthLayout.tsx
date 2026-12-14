import type { PropsWithChildren, ReactNode } from 'react'

interface AuthLayoutProps extends PropsWithChildren {
  eyebrow: string
  title: string
  description: string
  footer?: ReactNode
}

export function AuthLayout({ eyebrow, title, description, footer, children }: AuthLayoutProps) {
  return (
    <main className="min-h-screen bg-[#fffaf9] px-4 py-8 text-slate-900 sm:px-6 lg:px-10">
      <div className="mx-auto grid min-h-[calc(100vh-4rem)] max-w-6xl overflow-hidden rounded-[2rem] bg-white shadow-soft lg:grid-cols-[0.9fr_1.1fr]">
        <aside className="relative hidden overflow-hidden bg-burgundy-700 p-10 text-white lg:flex lg:flex-col lg:justify-between">
          <div className="absolute -right-24 -top-20 h-72 w-72 rounded-full bg-burgundy-500/50 blur-3xl" />
          <div className="relative">
            <div className="mb-10 flex items-center gap-3">
              <div className="grid h-11 w-11 place-items-center rounded-2xl bg-white text-lg font-black text-burgundy-700">K</div>
              <div>
                <p className="text-lg font-bold tracking-tight">KnowFlow AI</p>
                <p className="text-xs text-white/70">Upload. Understand. Visualize. Master.</p>
              </div>
            </div>
            <p className="max-w-sm text-4xl font-semibold leading-tight">Make every study session feel more focused.</p>
            <p className="mt-5 max-w-sm text-sm leading-6 text-white/75">Your private learning workspace for evidence-backed understanding and steady progress.</p>
          </div>
          <div className="relative rounded-2xl border border-white/15 bg-white/10 p-5 text-sm text-white/80">Your documents stay yours. KnowFlow only uses material you choose to learn from.</div>
        </aside>
        <section className="flex items-center justify-center p-6 sm:p-10 lg:p-16">
          <div className="w-full max-w-md">
            <div className="mb-8 lg:hidden">
              <div className="mb-5 flex items-center gap-3">
                <div className="grid h-10 w-10 place-items-center rounded-xl bg-burgundy-700 text-lg font-black text-white">K</div>
                <p className="text-lg font-bold text-burgundy-700">KnowFlow AI</p>
              </div>
            </div>
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-burgundy-600">{eyebrow}</p>
            <h1 className="mt-3 text-3xl font-semibold tracking-tight text-slate-950">{title}</h1>
            <p className="mt-3 text-sm leading-6 text-slate-500">{description}</p>
            <div className="mt-8">{children}</div>
            {footer ? <div className="mt-8 border-t border-slate-100 pt-6 text-center text-sm text-slate-500">{footer}</div> : null}
          </div>
        </section>
      </div>
    </main>
  )
}

