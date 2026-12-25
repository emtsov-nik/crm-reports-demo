import { useReport, mln, num, pct, rub } from '../api'
import { BLUES, ChartBox, DailyLines, HBars, SERIES, VBars } from '../charts'
import { Header, Period, PeriodFilter, Status } from '../components'

interface Summary { new_leads: number; new_sales: number; won: number; revenue: number; visits: number; conversion: number | null }
interface Data {
  summary: Summary; previous: Summary
  managers: { name: string; department: string; won: number; revenue: number; avg_price: number }[]
  daily: { day: string; kc: number; sales: number }[]
  weekly: { week_start: string; won: number; revenue: number }[]
}

function Delta({ now, before, points }: { now: number | null; before: number | null; points?: boolean }) {
  if (now === null || before === null || (!points && !before)) return <small>Нет данных за прошлый период</small>
  const v = points ? Math.round((now - before) * 10) / 10 : Math.round(((now - before) / before) * 100)
  const text = points ? `${v > 0 ? '+' : ''}${v.toLocaleString('ru-RU')} п.п.` : `${v > 0 ? '+' : ''}${v}%`
  return <small><b className={v > 0 ? 'up' : v < 0 ? 'down' : ''}>{text}</b> к прошлому периоду</small>
}

export default function Dashboard({ period, setPeriod }: { period: Period; setPeriod: (p: Period) => void }) {
  const { data, error } = useReport<Data>('/api/dashboard', period)
  const daily = (data?.daily ?? []).map((d) => ({ ...d, label: `${d.day.slice(8)}.${d.day.slice(5, 7)}` }))
  const weekly = (data?.weekly ?? []).map((w) => ({ ...w, label: `с ${w.week_start.slice(8)}.${w.week_start.slice(5, 7)}`, mln: Math.round(w.revenue / 100_000) / 10 }))
  const s = data?.summary, p = data?.previous
  return (
    <>
      <Header title="Дашборд">Главные цифры отдела продаж за период и сравнение с прошлым периодом такой же длины.</Header>
      <PeriodFilter value={period} onChange={setPeriod} />
      <Status error={error} loading={!data} />
      {data && s && p && (
        <>
          <section className="kpis">
            <div className="kpi"><span>Новых лидов</span><b>{num(s.new_leads)}</b><Delta now={s.new_leads} before={p.new_leads} /></div>
            <div className="kpi"><span>Визитов в офис</span><b>{num(s.visits)}</b><Delta now={s.visits} before={p.visits} /></div>
            <div className="kpi"><span>Сделок закрыто</span><b>{num(s.won)}</b><Delta now={s.won} before={p.won} /></div>
            <div className="kpi"><span>Выручка</span><b>{mln(s.revenue)}</b><Delta now={s.revenue} before={p.revenue} /></div>
            <div className="kpi"><span>Конверсия в сделку</span><b>{pct(s.conversion)}</b><Delta now={s.conversion} before={p.conversion} points /></div>
          </section>
          <div className="two">
            <section className="panel">
              <ChartBox title="Новые лиды по дням"><DailyLines data={daily} series={[{ key: 'kc', name: 'Колл-центр' }, { key: 'sales', name: 'Отдел продаж' }]} /></ChartBox>
            </section>
            <section className="panel">
              <ChartBox title="Выручка по неделям" note="Закрытые сделки, млн ₽">
                <VBars data={weekly} label="label" value="mln" unit=" млн ₽" color={SERIES[2]} />
              </ChartBox>
            </section>
          </div>
          <div className="two">
            <section className="panel">
              <ChartBox title="Воронка за период" note="Числа за один период, это не одни и те же сделки" height={210}>
                <HBars data={[
                  { step: 'Новые лиды', value: s.new_leads }, { step: 'Новые сделки продаж', value: s.new_sales },
                  { step: 'Визиты в офис', value: s.visits }, { step: 'Закрытые сделки', value: s.won },
                ]} value="value" label="step" color={[BLUES[2], BLUES[3], BLUES[4], BLUES[5]]} />
              </ChartBox>
            </section>
            <section className="panel">
              <ChartBox title="Выручка по менеджерам" height={Math.max(160, data.managers.length * 36)}>
                <HBars data={data.managers} value="revenue" label="name" format={(v) => `${(v / 1e6).toLocaleString('ru-RU', { maximumFractionDigits: 1 })} млн ₽`} />
              </ChartBox>
            </section>
          </div>
          <section className="panel">
            <h2>Менеджеры</h2>
            <div className="scroll"><table>
              <thead><tr><th scope="col">Менеджер</th><th scope="col">Отдел</th><th scope="col" className="num">Сделок</th>
                <th scope="col" className="num">Выручка</th><th scope="col" className="num">Средний чек</th></tr></thead>
              <tbody>{data.managers.map((m) => (
                <tr key={m.name}><td>{m.name}</td><td>{m.department}</td><td className="num">{m.won}</td>
                  <td className="num">{rub(m.revenue)}</td><td className="num">{rub(m.avg_price)}</td></tr>))}
              </tbody>
            </table></div>
          </section>
        </>
      )}
    </>
  )
}
