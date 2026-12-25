import { useState } from 'react'
import { useReport } from '../api'
import { Cell, Drill, DrillRequest, excelHref, Header, Period, PeriodFilter, Status } from '../components'

interface Row { key: string | number; name: string; total: number; by_complex: Record<string, number> }
interface Data { complexes: string[]; current: Row[]; period: Row[] }

export default function Mortgage({ period, setPeriod }: { period: Period; setPeriod: (p: Period) => void }) {
  const { data, error } = useReport<Data>('/api/mortgage', period)
  const [drill, setDrill] = useState<DrillRequest | null>(null)
  const open = (section: string, row: Row, complex?: string) => setDrill({
    title: [row.name, complex].filter(Boolean).join(' · '), path: '/api/mortgage/details',
    params: { ...period, section, key: row.key, complex },
  })
  const table = (section: string, rows: Row[], first: string) => (
    <div className="scroll"><table className="report">
      <thead><tr><th scope="col">{first}</th>{data!.complexes.map((c) => <th scope="col" key={c} className="num">{c}</th>)}<th scope="col" className="num">Итого</th></tr></thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.key}><th scope="row">{r.name}</th>
            {data!.complexes.map((c) => <td key={c} className="num"><Cell value={r.by_complex[c]} onOpen={() => open(section, r, c)} /></td>)}
            <td className="num"><Cell value={r.total} strong onOpen={() => open(section, r)} /></td></tr>
        ))}
        <tr className="total"><th scope="row">Итого</th>
          {data!.complexes.map((c) => <td key={c} className="num">{rows.reduce((s, r) => s + r.by_complex[c], 0)}</td>)}
          <td className="num">{rows.reduce((s, r) => s + r.total, 0)}</td></tr>
      </tbody>
    </table></div>
  )
  return (
    <>
      <Header title="Ипотека в работе">Колонки по ЖК появляются сами, когда в CRM появляется новый ЖК. Этап сделки определяется по заполненным датам.</Header>
      <PeriodFilter value={period} onChange={setPeriod} excel={excelHref('/api/mortgage.xlsx', period)} />
      <Status error={error} loading={!data} />
      {data && (
        <>
          <section className="panel"><h2>Сейчас в работе</h2><p className="muted small">Не зависит от периода: открытые ипотечные сделки на сегодня.</p>{table('current', data.current, 'Этап')}</section>
          <section className="panel"><h2>События за период</h2>{table('period', data.period, 'Событие')}</section>
        </>
      )}
      <Drill request={drill} onClose={() => setDrill(null)} />
    </>
  )
}
