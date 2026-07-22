import { useEffect, useState } from 'react'
import { getJobs, type Job } from '../api'
import { labelOf } from '../languages'
import './History.css'

const STATUS_LABEL: Record<Job['status'], string> = {
  QUEUED: 'В очереди',
  RUNNING: 'Выполняется',
  FINISHED: 'Готово',
  FAILED: 'Ошибка',
}

function formatTime(iso: string | null): string {
  if (!iso) return ''
  return new Date(iso).toLocaleString()
}

export default function History({
  selectedId,
  onSelect,
  refreshKey,
}: {
  selectedId: number | null
  onSelect: (jobId: number) => void
  refreshKey: number
}) {
  const [jobs, setJobs] = useState<Job[]>([])

  useEffect(() => {
    let cancelled = false
    const load = async () => {
      try {
        const list = await getJobs()
        if (!cancelled) setJobs(list)
      } catch {
        void 0
      }
    }
    load()
    const timer = window.setInterval(load, 2000)
    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [refreshKey])

  if (jobs.length === 0) return null

  return (
    <section className="history">
      <h3 className="history-title">История запусков</h3>
      <ul className="history-list">
        {jobs.map((job) => (
          <li key={job.id}>
            <button
              className={`history-row ${job.id === selectedId ? 'active' : ''}`}
              onClick={() => onSelect(job.id)}
            >
              <span className="h-id">#{job.id}</span>
              <span className="h-name">{job.filename}</span>
              {job.language && <span className="lang-badge">{labelOf(job.language)}</span>}
              <span className={`status status-${job.status.toLowerCase()}`}>
                {STATUS_LABEL[job.status]}
              </span>
              <span className="h-time">{formatTime(job.created_at)}</span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}
