import { Fragment, useState } from 'react'
import { useReport, num } from '../api'
import { Cell, Drill, DrillRequest, excelHref, Header, Period, PeriodFilter, Status } from '../components'

interface Counts { total: number; by_type: Record<string, number> }
interface Row extends Counts { status_id: number; name: string; avg_days: number | null; reasons: (Counts & { name: string })[] }
interface Data { object_types: string[]; blocks: { key: string; title: string; total: number; rows: Row[] }[] }

export default function DealStages({ period, setPeriod }: { period: Period; setPeriod: (p: Period) => void }) {
  const [allOpen, setAllOpen] = useState(false)
  const [minDays, setMinDays] = useState(0)
  const [expanded, setExpanded] = useState<Record<string, boolean>>({})
  const params = { ...period, all_open: allOpen, min_days: minDays || undefined }
  const { data, error } = useReport<Data>('/api/stages', params)
  const [drill, setDrill] = useState<DrillRequest | null>(null)
  const open = (block: string, row: Row, type?: string, reason?: string) => setDrill({
    title: [row.name, reason, type].filter(Boolean).join(' · '), path: '/api/stages/details',
    params: { ...params, block, status_id: row.status_id, object_type: type, reason },
  })
  return (
    <>
      <Header title="Сделки на этапах">На каком этапе сейчас сделки, созданные в периоде. Строку отказов можно раскрыть по причинам.</Header>
      <PeriodFilter value={period} onChange={setPeriod} excel={excelHref('/api/stages.xlsx', params)}>
        <label className="check"><input type="checkbox" checked={allOpen} onChange={(e) => setAllOpen(e.target.checked)} />Все сделки в работе</label>
        <label>На этапе дольше
          <select value={minDays} onChange={(e) => setMinDays(Number(e.target.value))}>
            <option value={0}>Не важно</option>{[7, 14, 30, 60].map((d) => <option key={d} value={d}>{d} дней</option>)}
          </select>
        </label>
      </PeriodFilter>
      <Status error={error} loading={!data} />
      {data?.blocks.map((block) => (
        <section className="panel" key={block.key}>
          <h2>{block.title} <span className="muted">· {num(block.total)}</span></h2>
          <div className="scroll"><table className="report">
            <thead><tr><th scope="col">Этап</th><th scope="col" className="num">Всего</th>
              {data.object_types.map((t) => <th scope="col" key={t} className="num">{t}</th>)}
              <th scope="col" className="num">Дней на этапе</th></tr></thead>
            <tbody>{block.rows.map((row) => {
              const id = `${block.key}-${row.status_id}`
              return (
                <Fragment key={id}>
                  <tr>
                    <th scope="row">{row.reasons.length > 0
                      ? <button className="expand" aria-expanded={!!expanded[id]} onClick={() => setExpanded({ ...expanded, [id]: !expanded[id] })}>{expanded[id] ? '▾' : '▸'} {row.name}</button>
                      : row.name}</th>
                    <td className="num"><Cell value={row.total} strong onOpen={() => open(block.key, row)} /></td>
                    {data.object_types.map((t) => <td key={t} className="num"><Cell value={row.by_type[t]} onOpen={() => open(block.key, row, t)} /></td>)}
                    <td className="num">{num(row.avg_days)}</td>
                  </tr>
                  {expanded[id] && row.reasons.map((r) => (
                    <tr key={r.name} className="sub">
                      <th scope="row">{r.name}</th>
                      <td className="num"><Cell value={r.total} onOpen={() => open(block.key, row, undefined, r.name)} /></td>
                      {data.object_types.map((t) => <td key={t} className="num"><Cell value={r.by_type[t]} onOpen={() => open(block.key, row, t, r.name)} /></td>)}
                      <td />
                    </tr>
                  ))}
                </Fragment>
              )
            })}</tbody>
          </table></div>
        </section>
      ))}
      <Drill request={drill} onClose={() => setDrill(null)} />
    </>
  )
}
