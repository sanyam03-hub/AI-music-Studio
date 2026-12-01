import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type ChangeEvent } from 'react'
import { JobProgress } from '../../components/JobProgress'
import { Waveform } from '../../components/Waveform'
import { api } from '../../lib/api'
import { AnalysisPanel } from './AnalysisPanel'
import { ChordEditor } from './ChordEditor'

const UPLOAD_KINDS = [
  ['upload_song', 'Song'],
  ['upload_vocal', 'My vocal'],
  ['upload_backing', 'Backing track / karaoke'],
  ['upload_take', 'Harmony take'],
  ['upload_mix', 'Mix'],
] as const

export function ProjectWorkspace({ projectId }: { projectId: string }) {
  const queryClient = useQueryClient()
  const [kind, setKind] = useState<string>('upload_song')
  const [selectedAssetId, setSelectedAssetId] = useState<string | null>(null)
  const [jobId, setJobId] = useState<string | null>(null)
  const assets = useQuery({ queryKey: ['assets', projectId], queryFn: () => api.listAssets(projectId) })
  const upload = useMutation({
    mutationFn: (file: File) => api.uploadAsset(projectId, file, kind),
    onSuccess: (asset) => {
      queryClient.invalidateQueries({ queryKey: ['assets', projectId] })
      setSelectedAssetId(asset.id)
    },
  })
  const demo = useMutation({ mutationFn: (fail: boolean) => api.startDemoJob(projectId, fail), onSuccess: (j) => setJobId(j.id) })

  const onFile = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (file) upload.mutate(file)
    event.target.value = ''
  }

  const selected = assets.data?.find((a) => a.id === selectedAssetId) ?? assets.data?.at(-1)

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6 p-6">
      <section aria-labelledby="audio-heading" className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <h2 id="audio-heading" className="mr-auto text-lg font-semibold">Audio</h2>
          <label className="sr-only" htmlFor="upload-kind">What is this file?</label>
          <select
            id="upload-kind"
            value={kind}
            onChange={(e) => setKind(e.target.value)}
            className="rounded-(--radius-control) border border-border bg-surface-2 px-2 py-1.5"
          >
            {UPLOAD_KINDS.map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
          <label className="cursor-pointer rounded-(--radius-control) bg-accent px-3 py-1.5 font-medium text-accent-ink">
            {upload.isPending ? 'Uploading…' : 'Upload audio'}
            <input type="file" accept="audio/*,.wav,.mp3,.flac,.m4a,.ogg" onChange={onFile} className="sr-only" disabled={upload.isPending} />
          </label>
        </div>
        {upload.isError && <p className="text-danger">{upload.error.message}</p>}
        {selected ? <Waveform asset={selected} /> : <p className="text-text-muted">Upload a WAV or MP3 to see its waveform.</p>}
        {selected && <AnalysisPanel projectId={projectId} asset={selected} />}
        {assets.data && assets.data.length > 0 && (
          <ul className="flex flex-wrap gap-2">
            {assets.data.map((a) => (
              <li key={a.id}>
                <button
                  type="button"
                  onClick={() => setSelectedAssetId(a.id)}
                  aria-pressed={a.id === selected?.id}
                  className={`rounded-full border px-3 py-1 text-xs ${a.id === selected?.id ? 'border-accent text-accent' : 'border-border text-text-muted'}`}
                >
                  {a.original_name} · {UPLOAD_KINDS.find(([v]) => v === a.kind)?.[1] ?? a.kind}
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="chords-heading" className="rounded-(--radius-card) border border-border bg-surface p-4">
        <h2 id="chords-heading" className="mb-3 text-lg font-semibold">Chords → MIDI</h2>
        <ChordEditor projectId={projectId} />
      </section>

      <section aria-labelledby="jobs-heading" className="rounded-(--radius-card) border border-border bg-surface p-4">
        <h2 id="jobs-heading" className="mb-1 text-lg font-semibold">Background jobs (test)</h2>
        <p className="mb-3 text-text-muted">Analysis will run like this in Phase 1. This one just counts to 100%.</p>
        <div className="mb-3 flex gap-2">
          <button type="button" onClick={() => demo.mutate(false)} className="rounded-(--radius-control) border border-border px-3 py-1.5 hover:bg-surface-2">
            Run demo job
          </button>
          <button type="button" onClick={() => demo.mutate(true)} className="rounded-(--radius-control) border border-border px-3 py-1.5 text-text-muted hover:bg-surface-2">
            Run one that fails
          </button>
        </div>
        {jobId && <JobProgress key={jobId} jobId={jobId} />}
      </section>
    </div>
  )
}
