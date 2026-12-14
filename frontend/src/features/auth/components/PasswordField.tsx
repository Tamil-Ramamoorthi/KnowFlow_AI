import { useState } from 'react'

interface PasswordFieldProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label: string
  error?: string
}

export function PasswordField({ label, error, id = 'password', ...props }: PasswordFieldProps) {
  const [visible, setVisible] = useState(false)
  return (
    <div>
      <label htmlFor={id} className="mb-2 block text-sm font-medium text-slate-700">{label}</label>
      <div className="relative">
        <input {...props} id={id} type={visible ? 'text' : 'password'} aria-invalid={Boolean(error)} className="field pr-20" />
        <button type="button" onClick={() => setVisible((current) => !current)} className="absolute inset-y-0 right-0 px-3 text-xs font-semibold text-burgundy-600" aria-label={visible ? 'Hide password' : 'Show password'}>
          {visible ? 'Hide' : 'Show'}
        </button>
      </div>
      {error ? <p className="mt-2 text-xs text-red-700" role="alert">{error}</p> : null}
    </div>
  )
}

