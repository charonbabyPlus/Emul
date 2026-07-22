import { useState } from 'react'
import './App.css'
import Header from './components/header/Header'
import JobRunner from './components/JobRunner'
import JobResult from './components/JobResult'
import History from './components/History'

export default function App() {
  const [viewJobId, setViewJobId] = useState<number | null>(null)
  const [refreshKey, setRefreshKey] = useState(0)

  function handleCreated(jobId: number) {
    setViewJobId(jobId)
    setRefreshKey((k) => k + 1)
  }

  return (
    <div>
      <Header />
      <main>
        <section className="hero">
          <h2 className="serif hero-title">Запускайте код в изоляции</h2>
          <p className="hero-sub">
            Загрузите проект на Python, C, C++, Rust или Go — мы выполним его в защищённом
            контейнере с лимитами ресурсов и вернём результат.
          </p>
        </section>

        <div className="runner">
          <JobRunner onCreated={handleCreated} />
          {viewJobId !== null && <JobResult jobId={viewJobId} />}
          <History selectedId={viewJobId} onSelect={setViewJobId} refreshKey={refreshKey} />
        </div>
      </main>
    </div>
  )
}
