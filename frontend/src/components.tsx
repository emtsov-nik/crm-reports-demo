import { ReactNode, useEffect, useRef, useState } from 'react'
import { getJson, num, Params, qs, rub } from './api'

export type Period = { start: string; end: string }

export function PeriodFilter({ value, onChange, children, excel }: {
  value: Period; onChange: (p: Period) => void; children?: ReactNode; excel?: string
}) {
  return (
    <div className="filters">
      <label>С<input type="date" value={value.start} onChange={(e) => onChange({ ...value, start: e.target.value })} /></label>
      <label>По<input type="date" value={value.end} onChange={(e) => onChange({ ...value, end: e.target.value })} /></label>
      {children}
      {excel && <a className="btn" href={excel}>Скачать Excel</a>}
    </div>
  )
}

export function Header({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <header className="page-head">
      <h1>{title}</h1>
      {children && <p className="lead">{children}</p>}
    </header>
  )
}

export interface Lead {
  id: number; created_at: string; pipeline: string; status: string; responsible: string
  complex: string | null; object_type: string; meeting_at: string | null; office_visit_at: string | null
  sale_type: string | null; loss_reason: string | null; price: number | null
}

export interface DrillRequest { title: string; path: string; params: Params }

/** Расшифровка числа: список сделок, из которых оно сложилось. */
export function Drill({ request, onClose }: { request: DrillRequest | null; onClose: () => void }) {
  const ref = useRef<HTMLDialogElement>(null)
  const [rows, setRows] = useState<Lead[] | null>(null)
  useEffect(() => {
    const dialog = ref.current
    if (!dialog) return
    if (!request) { if (dialog.open) dialog.close(); return }
    setRows(null)
    if (!dialog.open) dialog.showModal()
    let alive = true
    getJson<Lead[]>(request.path, request.params).then((r) => alive && setRows(r)).catch(() => alive && setRows([]))
    return () => { alive = false }
  }, [request])
  const date = (v: string | null) => (v ? v.slice(0, 10).split('-').reverse().join('.') : '—')
  return (
    <dialog ref={ref} className="drill" onClose={onClose} aria-labelledby="drill-title">
      <div className="drill-head">
        <h2 id="drill-title">{request?.title}</h2>
        <button className="ghost" onClick={onClose} autoFocus>Закрыть</button>
      </div>
      {rows === null ? <p className="muted">Загружаю…</p> : rows.length === 0 ? <p className="muted">Сделок нет</p> : (
        <>
          <p className="muted">Сделок: {num(rows.length)}</p>
          <div className="scroll">
            <table>
              <thead><tr>
                <th scope="col">Сделка</th><th scope="col">Создана</th><th scope="col">Воронка и этап</th>
                <th scope="col">Ответственный</th><th scope="col">ЖК</th><th scope="col">Тип</th>
                <th scope="col">Встреча</th><th scope="col">Тип продажи</th><th scope="col">Причина отказа</th>
                <th scope="col" className="num">Сумма</th>
              </tr></thead>
              <tbody>{rows.map((r) => (
                <tr key={r.id}>
                  <td>№ {r.id}</td><td>{date(r.created_at)}</td><td>{r.pipeline}: {r.status}</td>
                  <td>{r.responsible}</td><td>{r.complex ?? '—'}</td><td>{r.object_type}</td>
                  <td>{date(r.office_visit_at ?? r.meeting_at)}</td><td>{r.sale_type ?? '—'}</td>
                  <td>{r.loss_reason ?? '—'}</td><td className="num">{r.price ? rub(r.price) : '—'}</td>
                </tr>))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </dialog>
  )
}

/** Число, по которому можно открыть расшифровку. Ноль не кликается. */
export function Cell({ value, onOpen, strong }: { value: number; onOpen: () => void; strong?: boolean }) {
  if (!value) return <span className="zero">0</span>
  return <button className={`cell${strong ? ' strong' : ''}`} onClick={onOpen}>{num(value)}</button>
}

export const excelHref = (path: string, params: Params) => `${path}?${qs(params)}`
export const Status = ({ error, loading }: { error: string; loading: boolean }) =>
  error ? <p className="error">Не удалось загрузить отчёт: {error}</p> : loading ? <p className="muted">Загружаю…</p> : null
