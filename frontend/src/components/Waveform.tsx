import { useQuery } from '@tanstack/react-query'
import { useEffect, useRef, useState } from 'react'
import WaveSurfer from 'wavesurfer.js'
import { api, type Asset } from '../lib/api'

const formatTime = (s: number) => `${Math.floor(s / 60)}:${Math.floor(s % 60).toString().padStart(2, '0')}`

/** Waveform drawn from server peaks; audio streams with Range requests, so long songs start fast. */
export function Waveform({ asset }: { asset: Asset }) {
  const container = useRef<HTMLDivElement>(null)
  const surfer = useRef<WaveSurfer | null>(null)
  const [playing, setPlaying] = useState(false)
  const [time, setTime] = useState(0)
  const peaks = useQuery({ queryKey: ['peaks', asset.id], queryFn: () => api.peaks(asset.id) })

  useEffect(() => {
    if (!container.current || !peaks.data) return
    const styles = getComputedStyle(document.documentElement)
    const ws = WaveSurfer.create({
      container: container.current,
      url: api.audioUrl(asset.id),
      peaks: [peaks.data.peaks],
      duration: asset.duration_s ?? undefined,
      height: 120,
      waveColor: styles.getPropertyValue('--color-text-muted'),
      progressColor: styles.getPropertyValue('--color-accent'),
      cursorColor: styles.getPropertyValue('--color-accent'),
      barWidth: 2,
      barGap: 1,
      normalize: true,
    })
    ws.on('play', () => setPlaying(true))
    ws.on('pause', () => setPlaying(false))
    ws.on('timeupdate', setTime)
    surfer.current = ws
    return () => {
      ws.destroy()
      surfer.current = null
      setPlaying(false)
      setTime(0)
    }
  }, [asset.id, asset.duration_s, peaks.data])

  return (
    <div className="rounded-(--radius-card) border border-border bg-surface p-4">
      {peaks.isPending && <p className="text-text-muted">Drawing waveform…</p>}
      {peaks.isError && <p className="text-danger">Couldn't load the waveform: {peaks.error.message}</p>}
      <div ref={container} aria-label={`Waveform of ${asset.original_name ?? 'audio'}`} />
      <div className="mt-3 flex items-center gap-3">
        <button
          type="button"
          onClick={() => surfer.current?.playPause()}
          disabled={!peaks.data}
          className="rounded-(--radius-control) bg-accent px-4 py-1.5 font-medium text-accent-ink disabled:opacity-50"
        >
          {playing ? 'Pause' : 'Play'}
        </button>
        <span className="font-mono tabular-nums text-text-muted">
          {formatTime(time)} / {formatTime(asset.duration_s ?? 0)}
        </span>
      </div>
    </div>
  )
}
