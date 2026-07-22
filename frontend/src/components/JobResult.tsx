import { useEffect, useRef, useState } from 'react'
import { getJob, type Job } from '../api'
import { labelOf } from '../languages'
import FileTree from './FileTree'
import './JobRunner.css'

const STATUS_LABEL: Record<Job['status'], string> = {
  QUEUED: 'В очереди',
  RUNNING: 'Выполняется',
  FINISHED: 'Готово',
  FAILED: 'Ошибка',
}

export default function JobResult({ jobId }: { jobId: number }) {
  const [job, setJob] = useState<Job | null>(null)
  const [error, setError] = useState<string | null>(null)
  const pollRef = useRef<number | null>(null)

  useEffect(() => {
    let cancelled = false
    setJob(null)
    setError(null)
    getJob(jobId)
      .then((j) => !cancelled && setJob(j))
      .catch((e) => !cancelled && setError((e as Error).message))
    return () => {
      cancelled = true
    }
  }, [jobId])

  useEffect(() => {
    if (!job || job.status === 'FINISHED' || job.status === 'FAILED') return
    pollRef.current = window.setInterval(async () => {
      try {
        setJob(await getJob(jobId))
      } catch (e) {
        setError((e as Error).message)
      }
    }, 1000)
    return () => {
      if (pollRef.current) window.clearInterval(pollRef.current)
    }
  }, [job?.status, jobId])

  if (error) return <p className="error">{error}</p>
  if (!job) return null

  const running = job.status === 'QUEUED' || job.status === 'RUNNING'

  return (
    <div className="result">
      <div className="meta">
        <span className="filename">{job.filename}</span>
        {job.language && <span className="lang-badge">{labelOf(job.language)}</span>}
        {job.files.length > 1 && <span className="filecount">{job.files.length} файл(ов)</span>}
        <span className={`status status-${job.status.toLowerCase()}`}>
          {STATUS_LABEL[job.status]}
          {running && <span className="spinner" />}
        </span>
        {job.exit_code !== null && <span className="exit">exit code: {job.exit_code}</span>}
      </div>

      {job.files.length > 1 && (
        <section>
          <h3>файлы проекта</h3>
          <FileTree paths={job.files} entrypoint={job.filename} />
        </section>
      )}
      {job.stdout && (
        <section>
          <h3>stdout</h3>
          <pre className="stdout">{job.stdout}</pre>
        </section>
      )}
      {job.stderr && (
        <section>
          <h3>stderr</h3>
          <pre className="stderr">{job.stderr}</pre>
        </section>
      )}
    </div>
  )
}
