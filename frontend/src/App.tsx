import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { ProjectList } from './features/projects/ProjectList'
import { ProjectWorkspace } from './features/projects/ProjectWorkspace'
import { api } from './lib/api'

export default function App() {
  const [projectId, setProjectId] = useState<string | null>(null)
  const projects = useQuery({ queryKey: ['projects'], queryFn: api.listProjects })
  const project = projects.data?.find((p) => p.id === projectId)

  return (
    <div className="grid h-full grid-cols-[260px_1fr] grid-rows-[48px_1fr]">
      <header className="col-span-2 flex items-center gap-3 border-b border-border bg-surface px-4">
        <span className="font-semibold text-accent">AI Music Studio</span>
        {project && <span className="text-text-muted">· {project.title}</span>}
      </header>
      <aside className="border-r border-border bg-surface">
        <ProjectList selectedId={projectId} onSelect={setProjectId} />
      </aside>
      <main className="overflow-y-auto">
        {project ? (
          <ProjectWorkspace key={project.id} projectId={project.id} />
        ) : (
          <div className="grid h-full place-items-center text-text-muted">Pick a song on the left, or add a new one.</div>
        )}
      </main>
    </div>
  )
}
