import { Fragment, useState } from 'react'
import { useReport, num, pct, rub, mln } from '../api'
import { ChartBox, NEUTRAL, SERIES, StackedBars } from '../charts'
import { excelHref, Header, Period, PeriodFilter, Status } from '../components'

interface Group {
  complex: string; type: string; total: number; free: number; booked: number; sold: number; sold_share: number | null
  sold_area: number; revenue: number; price_m2: number | null; sold_in_period: number; revenue_in_period: number
}
interface Mismatch { id: number; complex: string; object: string; type: string; pb: string; crm: string; lead_id: number | null }
interface Data { rows: Group[]; mismatches: Mismatch[]; complexes: string[] }

export default function Objects({ period, setPeriod }: { period: Period; setPeriod: (p: Period) => void }) {
  const [complex, setComplex] = useState('')
  const params = { ...period, complex }
  const { data, error } = useReport<Data>('/api/objects', params)
  const byComplex = new Map<string, Group[]>()
  data?.rows.forEach((g) => byComplex.set(g.complex, [...(byComplex.get(g.complex) ?? []), g]))
  const sum = (k: keyof Group) => (data?.rows ?? []).reduce((s, g) => s + (g[k] as number), 0)
  return (
    <>
      <Header title="Объекты">Шахматка Profitbase вместе со сделками amoCRM, связанными по «ID помещения». Раньше такую сводку собирали руками из двух выгрузок.</Header>
      <PeriodFilter value={period} onChange={setPeriod} excel={excelHref('/api/objects.xlsx', params)}>
        <label>ЖК<select value={complex} onChange={(e) => setComplex(e.target.value)}>
          <option value="">Все</option>{data?.complexes.map((c) => <option key={c}>{c}</option>)}
        </select></label>
      </PeriodFilter>
      <Status error={error} loading={!data} />
      {data && (
        <>
          <section className="kpis">
            <div className="kpi"><span>Объектов</span><b>{num(sum('total'))}</b></div>
            <div className="kpi"><span>Свободно</span><b>{num(sum('free'))}</b></div>
            <div className="kpi"><span>Продано за период</span><b>{num(sum('sold_in_period'))}</b><small>{mln(sum('revenue_in_period'))}</small></div>
            <div className="kpi"><span>Продано всего</span><b>{num(sum('sold'))}</b><small>{mln(sum('revenue'))}</small></div>
            <div className={`kpi${data.mismatches.length ? ' warn' : ''}`}><span>Расхождений</span><b>{num(data.mismatches.length)}</b><small>Profitbase ≠ amoCRM</small></div>
          </section>
          <section className="panel">
            <ChartBox title="Квартиры по ЖК" note="Продано, в брони и свободно по данным amoCRM" height={Math.max(180, byComplex.size * 46 + 40)}>
              <StackedBars label="complex" data={[...byComplex.entries()].map(([complex, groups]) => {
                const flats = groups.find((g) => g.type === 'Квартира')
                return { complex, sold: flats?.sold ?? 0, booked: flats?.booked ?? 0, free: flats?.free ?? 0 }
              })} parts={[{ key: 'sold', name: 'Продано', color: SERIES[0] }, { key: 'booked', name: 'Бронь', color: SERIES[1] }, { key: 'free', name: 'Свободно', color: NEUTRAL }]} />
            </ChartBox>
          </section>
          <section className="panel">
            <div className="scroll"><table className="report">
              <thead><tr><th scope="col">ЖК и тип</th><th scope="col" className="num">Всего</th><th scope="col" className="num">Свободно</th>
                <th scope="col" className="num">Бронь</th><th scope="col" className="num">Продано</th><th scope="col" className="num">Продано, %</th>
                <th scope="col" className="num">Продано, м²</th><th scope="col" className="num">Цена м²</th><th scope="col" className="num">Выручка</th></tr></thead>
              <tbody>{[...byComplex.entries()].map(([name, groups]) => (
                <Fragment key={name}>
                  <tr className="group"><th scope="rowgroup" colSpan={9}>{name}</th></tr>
                  {groups.map((g) => (
                    <tr key={g.type}><th scope="row" className="indent">{g.type}</th><td className="num">{num(g.total)}</td><td className="num">{num(g.free)}</td>
                      <td className="num">{num(g.booked)}</td><td className="num">{num(g.sold)}</td><td className="num">{pct(g.sold_share)}</td>
                      <td className="num">{num(g.sold_area)}</td><td className="num">{rub(g.price_m2)}</td><td className="num">{rub(g.revenue)}</td></tr>
                  ))}
                </Fragment>
              ))}</tbody>
            </table></div>
          </section>
          <section className="panel">
            <h2>Расхождения статусов</h2>
            <p className="muted small">Объект в Profitbase числится в одном статусе, а по сделке в amoCRM в другом. Обычно в одной из систем забыли обновить статус.</p>
            {data.mismatches.length === 0 ? <p className="muted">Расхождений нет</p> : (
              <div className="scroll"><table>
                <thead><tr><th scope="col">ЖК</th><th scope="col">Объект</th><th scope="col">Тип</th><th scope="col">В Profitbase</th><th scope="col">В amoCRM</th><th scope="col">Сделка</th></tr></thead>
                <tbody>{data.mismatches.map((m) => (
                  <tr key={m.id}><td>{m.complex}</td><td>{m.object}</td><td>{m.type}</td><td>{m.pb}</td><td>{m.crm}</td><td>{m.lead_id ? `№ ${m.lead_id}` : '—'}</td></tr>
                ))}</tbody>
              </table></div>
            )}
          </section>
        </>
      )}
    </>
  )
}
