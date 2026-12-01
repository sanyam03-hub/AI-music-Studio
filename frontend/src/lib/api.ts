// Typed client for the backend. Contract: docs/Backend-Schema.md §3.

export type Project = {
  id: string
  title: string
  current_version: number
  created_at: string
  updated_at: string
}

export type Asset = {
  id: string
  project_id: string
  kind: string
  label: string | null
  original_name: string | null
  sample_rate: number | null
  channels: number | null
  duration_s: number | null
  created_at: string
}

export type Job = {
  id: string
  kind: string
  status: 'queued' | 'running' | 'done' | 'failed' | 'cancelled'
  progress: number
  step: string | null
  result: unknown
  error: string | null
}

export type Chord = { id: string; start_s: number; end_s: number; label: string; source?: string }
export type Provenance = { confidence?: number; source?: 'detected' | 'edited' | 'suggested' }
export type KeyInfo = Provenance & { tonic: string; mode: 'major' | 'minor'; alternative?: string | null }
export type Song = {
  key?: KeyInfo | null
  tempo_map: (Provenance & { time_s: number; bpm: number })[]
  meter?: (Provenance & { time_s: number; numerator: number; denominator: number })[]
  chords: Chord[]
  [key: string]: unknown
}
export type SongResponse = { version: number; song: Song }

export class ApiError extends Error {
  status: number
  code: string

  constructor(status: number, code: string, message: string) {
    super(message)
    this.status = status
    this.code = code
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, init)
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new ApiError(response.status, body.error ?? 'error', body.message ?? response.statusText)
  }
  return response.status === 204 ? (undefined as T) : response.json()
}

const json = (method: string, body: unknown): RequestInit => ({
  method,
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify(body),
})

export const api = {
  listProjects: () => request<Project[]>('/projects'),
  createProject: (title: string) => request<Project>('/projects', json('POST', { title })),
  deleteProject: (id: string) => request<void>(`/projects/${id}`, { method: 'DELETE' }),

  listAssets: (projectId: string) => request<Asset[]>(`/projects/${projectId}/assets`),
  uploadAsset: (projectId: string, file: File, kind: string) => {
    const form = new FormData()
    form.append('file', file)
    form.append('kind', kind)
    return request<Asset>(`/projects/${projectId}/assets`, { method: 'POST', body: form })
  },
  peaks: (assetId: string) => request<{ peaks: number[] }>(`/assets/${assetId}/peaks?points=2000`),
  audioUrl: (assetId: string) => `/api/assets/${assetId}/audio`,

  getSong: (projectId: string) => request<SongResponse>(`/projects/${projectId}/song`),
  saveSong: (projectId: string, baseVersion: number, song: Song, note?: string) =>
    request<{ version: number }>(`/projects/${projectId}/song`, json('PUT', { base_version: baseVersion, song, note })),
  chordsMidiUrl: (projectId: string) => `/api/projects/${projectId}/song/chords.mid`,

  startDemoJob: (projectId: string, fail = false) =>
    request<Job>('/jobs/demo', json('POST', { project_id: projectId, steps: 30, delay_s: 0.1, fail })),
  analyze: (projectId: string, assetId: string) =>
    request<Job>(`/projects/${projectId}/analyze`, json('POST', { asset_id: assetId })),
  getJob: (jobId: string) => request<Job>(`/jobs/${jobId}`),
  cancelJob: (jobId: string) => request<Job>(`/jobs/${jobId}/cancel`, { method: 'POST' }),
}
