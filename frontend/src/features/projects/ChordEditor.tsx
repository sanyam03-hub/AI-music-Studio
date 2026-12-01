import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, type Chord, type SongResponse } from '../../lib/api'

const EXAMPLE = 'C:maj 0 2.667\nG:maj 2.667 5.333\nA:min 5.333 8\nF:maj 8 10.667'

/** Parse "LABEL START END" lines (seconds). Returns chords or the first problem found. */
function parseChords(text: string): Chord[] | string {
  const chords: Chord[] = []
  const lines = text.split('\n').map((l) => l.trim()).filter(Boolean)
  for (const [i, line] of lines.entries()) {
    const [label, start, end, ...rest] = line.split(/\s+/)
    const start_s = Number(start)
    const end_s = Number(end)
    if (rest.length || !label || Number.isNaN(start_s) || Number.isNaN(end_s) || end_s <= start_s) {
      return `Line ${i + 1}: write it as "C:maj 0 2" (chord, start seconds, end seconds).`
    }
    chords.push({ id: `c${i + 1}`, label, start_s, end_s, source: 'edited' })
  }
  return chords
}

const toText = (song: SongResponse['song']) => song.chords.map((c) => `${c.label} ${c.start_s} ${c.end_s}`).join('\n')

export function ChordEditor({ projectId }: { projectId: string }) {
  const song = useQuery({ queryKey: ['song', projectId], queryFn: () => api.getSong(projectId) })
  if (song.isError) return <p className="text-danger">{song.error.message}</p>
  if (!song.data) return <p className="text-text-muted">Loading chords…</p>
  return <ChordForm key={song.data.version} projectId={projectId} current={song.data} />
}

function ChordForm({ projectId, current }: { projectId: string; current: SongResponse }) {
  const queryClient = useQueryClient()
  const [text, setText] = useState(current.song.chords.length ? toText(current.song) : EXAMPLE)
  const [bpm, setBpm] = useState(String(current.song.tempo_map[0]?.bpm ?? 90))

  const parsed = parseChords(text)
  const save = useMutation({
    mutationFn: () => {
      if (typeof parsed === 'string') throw new Error(parsed)
      const tempo_map = Number(bpm) > 0 ? [{ time_s: 0, bpm: Number(bpm), source: 'edited' as const }] : []
      return api.saveSong(projectId, current.version, { ...current.song, chords: parsed, tempo_map }, 'Typed chords')
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['song', projectId] }),
  })

  return (
    <div className="flex flex-col gap-3">
      <p className="text-text-muted">
        One chord per line: name, start and end in seconds. Names look like <code className="font-mono">C:maj</code>,{' '}
        <code className="font-mono">A:min7</code>, <code className="font-mono">G:maj/B</code>.
      </p>
      <label className="sr-only" htmlFor="chord-text">Chords</label>
      <textarea
        id="chord-text"
        value={text}
        onChange={(e) => setText(e.target.value)}
        rows={6}
        spellCheck={false}
        className="rounded-(--radius-control) border border-border bg-surface-2 p-2 font-mono focus:border-accent focus:outline-none"
      />
      {typeof parsed === 'string' && <p className="text-warning">{parsed}</p>}
      <div className="flex flex-wrap items-center gap-3">
        <label className="flex items-center gap-2 text-text-muted">
          BPM
          <input
            value={bpm}
            onChange={(e) => setBpm(e.target.value)}
            inputMode="decimal"
            className="w-20 rounded-(--radius-control) border border-border bg-surface-2 px-2 py-1 font-mono text-text"
          />
        </label>
        <button
          type="button"
          onClick={() => save.mutate()}
          disabled={typeof parsed === 'string' || save.isPending}
          className="rounded-(--radius-control) bg-accent px-3 py-1.5 font-medium text-accent-ink disabled:opacity-50"
        >
          Save chords
        </button>
        {current.version > 0 && (
          <a href={api.chordsMidiUrl(projectId)} className="underline">
            Download MIDI (version {current.version})
          </a>
        )}
      </div>
      {save.isError && <p className="text-danger">{save.error.message}</p>}
    </div>
  )
}
