import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, NavLink, Route, Routes } from 'react-router-dom'
import { getJson } from './api'
import { Period } from './components'
import Dashboard from './pages/Dashboard'
import KcConversion from './pages/KcConversion'
import DealStages from './pages/DealStages'
import Mortgage from './pages/Mortgage'
import Objects from './pages/Objects'
import './style.css'

const PAGES = [
  { path: '/', title: 'Дашборд', Page: Dashboard },
  { path: '/kc-conversion', title: 'Конверсия КЦ', Page: KcConversion },
  { path: '/deal-stages', title: 'Сделки на этапах', Page: DealStages },
  { path: '/mortgage', title: 'Ипотека в работе', Page: Mortgage },
  { path: '/objects', title: 'Объекты', Page: Objects },
]

function App() {
  const [period, setPeriod] = useState<Period | null>(null)
  useEffect(() => {
    getJson<{ first: string; last: string }>('/api/meta').then((m) => setPeriod({ start: `${m.last.slice(0, 8)}01`, end: m.last }))
  }, [])
  return (
    <BrowserRouter>
      <div className="layout">
        <nav className="side" aria-label="Отчёты">
          <div className="brand">Отчёты CRM<span>демо, данные выдуманные</span></div>
          {PAGES.map((p) => <NavLink key={p.path} to={p.path} end>{p.title}</NavLink>)}
        </nav>
        <main>
          {period && (
            <Routes>
              {PAGES.map(({ path, Page }) => <Route key={path} path={path} element={<Page period={period} setPeriod={setPeriod} />} />)}
              <Route path="*" element={<p>Страница не найдена</p>} />
            </Routes>
          )}
        </main>
      </div>
    </BrowserRouter>
  )
}

createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)
