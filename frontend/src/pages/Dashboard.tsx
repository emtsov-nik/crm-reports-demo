import { useReport, mln, num, pct, rub } from '../api'
import { Header, Period, PeriodFilter, Status } from '../components'

interface Data {
  summary: { new_leads: number; new_sales: number; won: number; revenue: number; visits: number; conversion: number | null }
  managers: { name: string; department: string; won: number; revenue: number; avg_price: number }[]
  daily: { day: string; kc: number; sales: number }[]
}

export default function Dashboard({ period, setPeriod }: { period: Period; setPeriod: (p: Period) => void }) {
  const { data, error } = useReport<Data>('/api/dashboard', period)
  const max = Math.max(1, ...(data?.daily ?? []).map((d) => d.kc + d.sales))
  return (
    <>
      <Header title="Дашборд">Главные цифры отдела продаж за период.</Header>
      <PeriodFilter value={period} onChange={setPeriod} />
      <Status error={error} loading={!data} />
      {data && (
        <>
          <section className="kpis">
            <div className="kpi"><span>Новых лидов</span><b>{num(data.summary.new_leads)}</b><small>КЦ и продажи</small></div>
            <div className="kpi"><span>Визитов в офис</span><b>{num(data.summary.visits)}</b></div>
            <div className="kpi"><span>Сделок закрыто</span><b>{num(data.summary.won)}</b></div>
            <div className="kpi"><span>Выручка</span><b>{mln(data.summary.revenue)}</b></div>
            <div className="kpi"><span>Конверсия в сделку</span><b>{pct(data.summary.conversion)}</b><small>Закрытые ÷ новые сделки продаж</small></div>
          </section>
          <div className="two">
            <section className="panel">
              <h2>Новые лиды по дням</h2>
              <div className="legend"><i className="sw kc" />Колл-центр <i className="sw sales" />Отдел продаж</div>
              <div className="bars" role="img" aria-label="Новые лиды по дням">
                {data.daily.map((d) => (
                  <div className="bar" key={d.day} title={`${d.day.slice(8)}.${d.day.slice(5, 7)}: КЦ ${d.kc}, продажи ${d.sales}`}>
                    <div className="sales" style={{ height: `${(d.sales / max) * 100}%` }} />
                    <div className="kc" style={{ height: `${(d.kc / max) * 100}%` }} />
                  </div>
                ))}
              </div>
            </section>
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
          </div>
        </>
      )}
    </>
  )
}
