import type { PickedFile } from './collectFiles'

export const API_BASE = 'http://127.0.0.1:8000'

export type JobStatus = 'QUEUED' | 'RUNNING' | 'FINISHED' | 'FAILED'

export interface Job {
  id: number
  filename: string
  language: string | null
  files: string[]
  status: JobStatus
  created_at: string | null
  started_at: string | null
  finished_at: string | null
  stdout: string | null
  stderr: string | null
  exit_code: number | null
}

export async function uploadScript(files: PickedFile[]): Promise<Job> {
  const form = new FormData()
  for (const { file, path } of files) form.append('files', file, path)
  const res = await fetch(`${API_BASE}/jobs/`, { method: 'POST', body: form })
  if (!res.ok) {
    const detail = await res.json().catch(() => null)
    throw new Error(detail?.detail ?? `Ошибка загрузки (${res.status})`)
  }
  return res.json()
}

export async function getJob(id: number): Promise<Job> {
  const res = await fetch(`${API_BASE}/jobs/${id}`)
  if (!res.ok) throw new Error(`Не удалось получить работу #${id}`)
  return res.json()
}

export async function getJobs(): Promise<Job[]> {
  const res = await fetch(`${API_BASE}/jobs/`)
  if (!res.ok) throw new Error('Не удалось получить список работ')
  return res.json()
}
