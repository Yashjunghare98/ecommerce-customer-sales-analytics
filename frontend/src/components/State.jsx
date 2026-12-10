export function Loading() {
  return <div className="flex h-40 items-center justify-center text-sm text-slate-400">Loading data...</div>
}

export function ErrorBox({ message }) {
  return <div className="rounded-xl bg-red-50 p-4 text-sm text-red-600">{message || 'Could not load data. Is the backend running?'}</div>
}