import { useState } from 'react'
import { uploadScript } from '../api'
import { fromInput, fromDataTransfer, stripCommonRoot, type PickedFile } from '../collectFiles'
import { detectLanguage } from '../languages'
import FileTree from './FileTree'
import './JobRunner.css'

export default function JobRunner({ onCreated }: { onCreated: (jobId: number) => void }) {
  const [files, setFiles] = useState<PickedFile[]>([])
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [dragging, setDragging] = useState(false)

  function setPicked(picked: PickedFile[]) {
    setFiles(stripCommonRoot(picked))
    setError(null)
  }

  async function handleDrop(e: React.DragEvent) {
    e.preventDefault()
    setDragging(false)
    setPicked(await fromDataTransfer(e.dataTransfer))
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!files.length) return
    setError(null)
    setBusy(true)
    try {
      const job = await uploadScript(files)
      onCreated(job.id)
      setFiles([])
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const names = files.map((f) => f.path)
  const detected = detectLanguage(names)

  return (
    <form className="upload" onSubmit={handleSubmit}>
      <div
        className={`dropzone ${dragging ? 'over' : ''}`}
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >
        <p className="dz-title">Перетащите файлы или папку проекта сюда</p>
        <p className="dz-sub">Python, C, C++, Rust, Go — или выберите вручную:</p>
        <div className="dz-buttons">
          <label className="picker">
            Файлы
            <input type="file" multiple hidden onChange={(e) => setPicked(fromInput(e.target.files))} />
          </label>
          <label className="picker">
            Папка
            <input
              type="file"
              hidden
              // @ts-expect-error webkitdirectory
              webkitdirectory=""
              directory=""
              onChange={(e) => setPicked(fromInput(e.target.files))}
            />
          </label>
        </div>
      </div>

      {files.length > 0 && (
        <div className="picked">
          <div className="picked-head">
            <span>
              {files.length} файл(ов)
              {detected && <span className="lang-badge">{detected.label}</span>}
            </span>
            <button type="submit" disabled={busy || !detected}>
              {busy ? 'Загрузка…' : 'Запустить'}
            </button>
          </div>
          <FileTree paths={names} entrypoint={detected?.entrypoint ?? null} />
          {!detected && (
            <p className="hint">
              Не удалось определить язык. Нужен файл <code>.py</code>, <code>.c</code>,{' '}
              <code>.cpp</code>, <code>.rs</code> или <code>.go</code>.
            </p>
          )}
        </div>
      )}

      {error && <p className="error">{error}</p>}
    </form>
  )
}
