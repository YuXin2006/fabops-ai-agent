import { useState, useEffect } from 'react'
import heroImg from './assets/hero.png'
import reactLogo from './assets/react.svg'
import viteLogo from './assets/vite.svg'
import './App.css'

type Equipment = {
  id: number
  name: string
  type: string
  status: string
  location: string
}


function App() {
  const [equipment, setEquipment] = useState<Equipment[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    fetch('http://127.0.0.1:8000/equipment')
      .then((response) => {
        if (!response.ok) {
          throw new Error('Failed to fetch equipment data')
        }

        return response.json()
      })
      .then((data: Equipment[]) => {
        setEquipment(data)
      })
      .catch((err: Error) => {
        setError(err.message)
      })
      .finally(() => {
        setLoading(false)
      })
  }, [])


    return (
    <main className="dashboard">
      <header className="dashboard-header">
        <div>
          <p className="eyebrow">FABOPS AI AGENT</p>
          <h1>Equipment Dashboard</h1>
          <p className="subtitle">
            Monitor equipment status across the fab.
          </p>
        </div>

        <div className="equipment-count">
          <span>Total Equipment</span>
          <strong>{equipment.length}</strong>
        </div>
      </header>

      {loading && (
        <div className="message">
          Loading equipment data...
        </div>
      )}

      {error && (
        <div className="message error">
          Failed to load equipment data: {error}
        </div>
      )}

      {!loading && !error && (
        <section className="equipment-grid">
          {equipment.map((item) => (
            <article className="equipment-card" key={item.id}>
              <div className="equipment-card-header">
                <div>
                  <p className="equipment-type">{item.type}</p>
                  <h2>{item.name}</h2>
                </div>

                <span
                  className={`status status-${item.status.toLowerCase()}`}
                >
                  {item.status}
                </span>
              </div>

              <div className="equipment-info">
                <div>
                  <span>Location</span>
                  <strong>{item.location}</strong>
                </div>

                <div>
                  <span>Equipment ID</span>
                  <strong>{item.id}</strong>
                </div>
              </div>
            </article>
          ))}
        </section>
      )}
    </main>
  )
}

export default App
