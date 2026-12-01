import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useCallback, useState } from 'react'
import { JobProgress } from '../../components/JobProgress'
import { api, type Asset, type Provenance } from '../../lib/api'

/** Confidence shown as Design.md §2 says: nothing when sure, a "?" below 0.5, a pencil when edited. */
function Mark({ value }: { value?: Provenance }) {
  if (value?.source === 'edited') return <span title="You set this" aria-label="edited by you"> ✎</span>
  if ((value?.confidence ?? 1) < 0.5)
    return (
      <span className="ml-1 rounded-full border border-dashed border-warning px-1.5 text-xs text-warning" title="Not sure: check this by ear">
        ?
      </span>
    )
  return null
}

export function AnalysisPanel({ projectId, asset }: { projectId: string; asset: Asset }) {
  const queryClient = useQueryClient()
  const [jobId, setJobId] = useState<string | null>(null)
  const song = useQuery({ queryKey: ['song', projectId], queryFn: () => api.getSong(projectId) })
  const start = useMutation({ mutationFn: () => api.analyze(projectId, asset.id), onSuccess: (job) => setJobId(job.id) })
  const refresh = useCallback(() => queryClient.invalidateQueries({ queryKey: ['song', projectId] }), [queryClient, projectId])

  const s = song.data?.song
  const tempo = s?.tempo_map[0]
  const meter = s?.meter?.[0]

  return (
    <div className="flex flex-col gap-3 rounded-(--radius-card) border border-border bg-surface p-4">
      <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
        <dl className="flex flex-wrap gap-x-6 gap-y-1">
          <div>
            <dt className="text-xs text-text-muted">Key</dt>
            <dd className="text-base font-semibold">
              {s?.key ? `${s.key.tonic} ${s.key.mode}` : '—'}
              <Mark value={s?.key ?? undefined} />
            </dd>
          </div>
          <div>
            <dt className="text-xs text-text-muted">Tempo</dt>
            <dd className="font-mono text-base font-semibold tabular-nums">
              {tempo ? `${Math.round(tempo.bpm)} BPM` : '—'}
              <Mark value={tempo} />
            </dd>
          </div>
          <div>
            <dt className="text-xs text-text-muted">Time signature</dt>
            <dd className="font-mono text-base font-semibold">{meter ? `${meter.numerator}/${meter.denominator}` : '—'}</dd>
          </div>
        </dl>
        <button
          type="button"
          onClick={() => start.mutate()}
          disabled={start.isPending}
          className="ml-auto rounded-(--radius-control) bg-accent px-3 py-1.5 font-medium text-accent-ink disabled:opacity-50"
        >
          Analyze this song
        </button>
      </div>
      {s?.key?.alternative && (s.key.confidence ?? 1) < 0.75 && s.key.source !== 'edited' && (
        <p className="text-text-muted">Could also be {s.key.alternative.replace(':', ' ')}.</p>
      )}
      {start.isError && <p className="text-danger">{start.error.message}</p>}
      {jobId && <JobProgress key={jobId} jobId={jobId} onDone={refresh} />}
    </div>
  )
}
