import { useMutation, useQuery } from '@tanstack/react-query'
import { useEffect } from 'react'
import { api } from '../lib/api'

const ACTIVE = new Set(['queued', 'running'])

/** Live progress for one background job; polls while it is queued or running. */
export function JobProgress({ jobId, onDone }: { jobId: string; onDone?: () => void }) {
  const job = useQuery({
    queryKey: ['job', jobId],
    queryFn: () => api.getJob(jobId),
    refetchInterval: (query) => (ACTIVE.has(query.state.data?.status ?? 'queued') ? 300 : false),
  })
  const finished = job.data?.status === 'done'
  useEffect(() => {
    if (finished) onDone?.()
  }, [finished, onDone])
  const cancel = useMutation({ mutationFn: () => api.cancelJob(jobId), onSuccess: () => job.refetch() })

  if (!job.data) return <p className="text-text-muted">Starting…</p>
  const { status, progress, step, error } = job.data
  const percent = Math.round(progress * 100)
  const barColor = status === 'failed' ? 'bg-danger' : status === 'done' ? 'bg-success' : 'bg-accent'

  return (
    <div className="space-y-2" role="status">
      <div className="flex items-center justify-between text-xs">
        <span className="font-medium">
          {status === 'done' ? 'Done' : status === 'failed' ? 'Failed' : status === 'cancelled' ? 'Cancelled' : step ?? 'Waiting…'}
        </span>
        <span className="font-mono tabular-nums text-text-muted">{percent}%</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-surface-2" aria-hidden>
        <div className={`h-full ${barColor} transition-[width] duration-150`} style={{ width: `${percent}%` }} />
      </div>
      {error && <p className="text-danger">{error}</p>}
      {ACTIVE.has(status) && (
        <button type="button" onClick={() => cancel.mutate()} className="text-xs text-text-muted underline">
          Cancel
        </button>
      )}
    </div>
  )
}
