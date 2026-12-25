import { useState } from 'react'
import { useReport, pct } from '../api'
import { ChartBox, GroupedBars, NEUTRAL, SERIES } from '../charts'
import { Cell, Drill, DrillRequest, excelHref, Header, Period, PeriodFilter, Status } from '../components'

type Row = Record<string, number | string | null> & { employee: string; lead_to_meeting: number | null }
interface Data {
  columns: { key: string; title: string }[]; rows: Row[]; total: Row; notes: string[]
  previous: { start: string; end: string; total: Row; rows: Record<string, Row> }
}

const short = (d: string) => d.slice(8, 10) + '.' + d.slice(5, 7)
const change = (now: number, before: number) => {
  if (!before) return null
  const v = Math.round(((now - before) / before) * 100)
  return `${v > 0 ? '+' : ''}${v}%`
}

export default function KcConversion({ period, setPeriod }: { period: Period; setPeriod: (p: Period) => void }) {
  const { data, error } = useReport<Data>('/api/kc', period)
  const [drill, setDrill] = useState<DrillRequest | null>(null)
  const open = (row: Row, key: string, title: string) => setDrill({
    title: `${title}: ${row.employee}`, path: '/api/kc/details',
    params: { ...period, category: key, employee: row.employee === 'Итого' ? undefined : row.employee },
  })
  const line = (row: Row, total = false) => (
    <tr key={row.employee} className={total ? 'total' : ''}>
      <th scope="row">{row.employee}</th>
      {data!.columns.map((c) => (
        <td key={c.key} className="num"><Cell value={row[c.key] as number} strong={total} onOpen={() => open(row, c.key, c.title)} /></td>
      ))}
      <td className="num">{pct(row.lead_to_meeting)}</td>
    </tr>
  )
  const prevName = data ? `${short(data.previous.start)}–${short(data.previous.end)}` : ''
  const steps: [string, (r: Row) => number][] = [
    ['Лиды', (r) => r.leads as number],
    ['Интерес', (r) => r.interest as number],
    ['Передано в ОП', (r) => (r.handed_meeting as number) + (r.handed_no_meeting as number)],
    ['Встречи', (r) => (r.met_direct as number) + (r.met_agency as number)],
  ]
  return (
    <>
      <Header title="Конверсия КЦ">Работа каждого сотрудника колл-центра: от лида до проведённой встречи. Нажмите на число, чтобы увидеть сделки.</Header>
      <PeriodFilter value={period} onChange={setPeriod} excel={excelHref('/api/kc.xlsx', period)} />
      <Status error={error} loading={!data} />
      {data && (
        <section className="panel">
          {data.notes.length > 0 && <p className="note">Не попали в колонки встреч: {data.notes.join(', ')}.</p>}
          <div className="scroll"><table className="report">
            <thead><tr><th scope="col">Сотрудник</th>{data.columns.map((c) => <th scope="col" key={c.key} className="num">{c.title}</th>)}
              <th scope="col" className="num">Лид → встреча</th></tr></thead>
            <tbody>{data.rows.map((r) => line(r))}{line(data.total, true)}</tbody>
          </table></div>
          <details className="how"><summary>Как считается</summary>
            <p>Лиды: сделки, созданные в воронке «Call Центр» в периоде. Интерес: лиды, дошедшие до этапов интереса или переданные в ОП.</p>
            <p>Передача в ОП: переход в «Передан в ОП». Со встречей, если в сделке КЦ заполнена дата встречи.</p>
            <p>Проведённые встречи считаются по сделкам продаж из КЦ, у которых клиент пришёл в офис в периоде. Прямая встреча засчитывается, только если МОП её подтвердил.</p>
            <p>«Лид → встреча» = прямые встречи ÷ лиды с интересом. Встречи и лиды берутся за один период, но это разные сделки, поэтому бывает больше 100%.</p>
            <p>Прошлый период на графиках той же длины и идёт сразу перед выбранным.</p>
          </details>
        </section>
      )}
      {data && (
        <div className="two">
          <section className="panel">
            <ChartBox title="Путь лида: сейчас и в прошлом периоде" note={`Все сотрудники, прошлый период ${prevName}`} height={260}>
              <GroupedBars label="step" data={steps.map(([step, get]) => ({ step, now: get(data.total), before: get(data.previous.total) }))}
                series={[{ key: 'before', name: 'Прошлый период', color: NEUTRAL }, { key: 'now', name: 'Выбранный период', color: SERIES[0] }]} />
            </ChartBox>
            <div className="deltas">{steps.map(([step, get]) => {
              const c = change(get(data.total), get(data.previous.total))
              return <span key={step}>{step}: <b className={c?.startsWith('+') ? 'up' : c?.startsWith('-') ? 'down' : ''}>{c ?? '—'}</b></span>
            })}</div>
          </section>
          <section className="panel">
            <ChartBox title="Лид → встреча по сотрудникам" note="Прямые встречи ÷ лиды с интересом, %" height={260}>
              <GroupedBars label="employee" unit="%" data={data.rows.filter((r) => r.lead_to_meeting !== null).map((r) => ({
                employee: r.employee.split(' ')[0],
                now: r.lead_to_meeting,
                before: data.previous.rows[r.employee]?.lead_to_meeting ?? null,
              }))} series={[{ key: 'before', name: 'Прошлый период', color: NEUTRAL }, { key: 'now', name: 'Выбранный период', color: SERIES[0] }]} />
            </ChartBox>
          </section>
        </div>
      )}
      <Drill request={drill} onClose={() => setDrill(null)} />
    </>
  )
}
