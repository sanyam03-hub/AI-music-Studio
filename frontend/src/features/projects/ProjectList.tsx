import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api } from '../../lib/api'

type Props = { selectedId: string | null; onSelect: (id: string) => void }

export function ProjectList({ selectedId, onSelect }: Props) {
  const queryClient = useQueryClient()
  const [title, setTitle] = useState('')
  const projects = useQuery({ queryKey: ['projects'], queryFn: api.listProjects })
  const create = useMutation({
    mutationFn: api.createProject,
    onSuccess: (project) => {
      setTitle('')
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      onSelect(project.id)
    },
  })

  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (title.trim()) create.mutate(title.trim())
  }

  return (
    <nav aria-label="Projects" className="flex h-full flex-col gap-3 p-4">
      <h2 className="text-xs font-medium uppercase tracking-wide text-text-muted">Projects</h2>
      <form onSubmit={submit} className="flex gap-2">
        <label className="sr-only" htmlFor="new-project">New project title</label>
        <input
          id="new-project"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="New song…"
          maxLength={200}
          className="min-w-0 flex-1 rounded-(--radius-control) border border-border bg-surface-2 px-2 py-1.5 placeholder:text-text-muted focus:border-accent focus:outline-none"
        />
        <button type="submit" className="rounded-(--radius-control) bg-accent px-3 font-medium text-accent-ink">
          Add
        </button>
      </form>
      {create.isError && <p className="text-danger">{create.error.message}</p>}
      {projects.isError && <p className="text-danger">Can't reach the studio server. Is `uv run studio` running?</p>}
      <ul className="flex flex-col gap-1 overflow-y-auto">
        {projects.data?.map((p) => (
          <li key={p.id}>
            <button
              type="button"
              onClick={() => onSelect(p.id)}
              aria-current={p.id === selectedId}
              className={`w-full truncate rounded-(--radius-control) px-2 py-1.5 text-left hover:bg-surface-2 ${
                p.id === selectedId ? 'bg-surface-2 text-accent' : ''
              }`}
            >
              {p.title}
            </button>
          </li>
        ))}
      </ul>
      {projects.data?.length === 0 && <p className="text-text-muted">No songs yet. Add one above.</p>}
    </nav>
  )
}
