/**
 * Графики на Recharts. Цвета по ролям: категории в фиксированном порядке,
 * упорядоченные этапы одним тоном от светлого к тёмному.
 */
import {
  Bar, BarChart, CartesianGrid, Cell, LabelList, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'

export const SERIES = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17']
export const NEUTRAL = '#c9d2dc'
export const BLUES = ['#c7dcf5', '#9cc2ee', '#6aa3e5', '#3d84d9', '#2366b8', '#164a8a']
const INK = '#5d6b7a'
const GRID = '#e6ebf0'
const fmt = (v: number) => v.toLocaleString('ru-RU')
const axis = { tick: { fill: INK, fontSize: 12 }, axisLine: false, tickLine: false }
type Size = { width?: number; height?: number }
const tooltipStyle = { borderRadius: 8, border: '1px solid #dbe2ea', fontSize: 13, boxShadow: '0 4px 16px rgb(0 0 0 / .08)' }

export function ChartBox({ title, note, height = 260, children }: { title: string; note?: string; height?: number; children: React.ReactElement }) {
  return (
    <figure className="chart">
      <figcaption><b>{title}</b>{note && <span>{note}</span>}</figcaption>
      <div style={{ height }}><ResponsiveContainer width="100%" height="100%">{children}</ResponsiveContainer></div>
    </figure>
  )
}

/** Линии по дням: несколько рядов, общая ось, перекрестие при наведении. */
export function DailyLines({ data, series , width, height}: { data: Record<string, string | number>[]; series: { key: string; name: string }[] } & Size) {
  return (
    <LineChart width={width} height={height} data={data} margin={{ top: 8, right: 16, bottom: 0, left: -8 }}>
      <CartesianGrid stroke={GRID} vertical={false} />
      <XAxis dataKey="label" {...axis} minTickGap={24} />
      <YAxis {...axis} allowDecimals={false} />
      <Tooltip contentStyle={tooltipStyle} formatter={(v: number) => fmt(v)} cursor={{ stroke: '#9aa7b5', strokeDasharray: '3 3' }} />
      <Legend iconType="plainline" wrapperStyle={{ fontSize: 13, color: INK }} />
      {series.map((s, i) => (
        <Line key={s.key} isAnimationActive={false} type="monotone" dataKey={s.key} name={s.name} stroke={SERIES[i]} strokeWidth={2} dot={false} activeDot={{ r: 4, strokeWidth: 2, stroke: '#fff' }} />
      ))}
    </LineChart>
  )
}

/** Горизонтальные полосы одного ряда с подписью значения у конца. */
export function HBars({ data, value, label, suffix = '', color = SERIES[0], format = fmt , width, height}: {
  data: Record<string, string | number | null>[]; value: string; label: string; suffix?: string; color?: string | string[]; format?: (v: number) => string
} & Size) {
  return (
    <BarChart width={width} height={height} data={data} layout="vertical" margin={{ top: 0, right: 64, bottom: 0, left: 8 }} barCategoryGap={6}>
      <XAxis type="number" hide />
      <YAxis type="category" dataKey={label} {...axis} width={170} />
      <Tooltip contentStyle={tooltipStyle} formatter={(v: number) => `${format(v)}${suffix}`} cursor={{ fill: '#f1f4f8' }} />
      <Bar dataKey={value} radius={[0, 4, 4, 0]} isAnimationActive={false} maxBarSize={26}>
        {data.map((_, i) => <Cell key={i} fill={Array.isArray(color) ? color[i % color.length] : color} />)}
        <LabelList dataKey={value} position="right" formatter={(v: number) => (v === null ? '—' : `${format(v)}${suffix}`)} style={{ fill: '#16202b', fontSize: 12 }} />
      </Bar>
    </BarChart>
  )
}

/** Сложенные горизонтальные полосы: категории по строкам, части по цветам. */
export function StackedBars({ data, label, parts , width, height}: {
  data: Record<string, string | number>[]; label: string; parts: { key: string; name: string; color: string }[]
} & Size) {
  return (
    <BarChart width={width} height={height} data={data} layout="vertical" margin={{ top: 0, right: 16, bottom: 0, left: 8 }} barCategoryGap={8}>
      <CartesianGrid stroke={GRID} horizontal={false} />
      <XAxis type="number" {...axis} allowDecimals={false} />
      <YAxis type="category" dataKey={label} {...axis} width={170} />
      <Tooltip contentStyle={tooltipStyle} formatter={(v: number) => fmt(v)} cursor={{ fill: '#f1f4f8' }} />
      <Legend wrapperStyle={{ fontSize: 13, color: INK }} iconType="square" />
      {parts.map((p, i) => (
        <Bar key={p.key} dataKey={p.key} name={p.name} stackId="s" fill={p.color} stroke="#fff" strokeWidth={2}
          radius={i === parts.length - 1 ? [0, 4, 4, 0] : 0} isAnimationActive={false} maxBarSize={30} />
      ))}
    </BarChart>
  )
}

/** Вертикальные столбцы одного ряда, подпись над столбцом. */
export function VBars({ data, label, value, unit = '', color = SERIES[0] , width, height}: {
  data: Record<string, string | number>[]; label: string; value: string; unit?: string; color?: string
} & Size) {
  return (
    <BarChart width={width} height={height} data={data} margin={{ top: 22, right: 8, bottom: 0, left: -12 }} barCategoryGap="22%">
      <CartesianGrid stroke={GRID} vertical={false} />
      <XAxis dataKey={label} {...axis} interval={0} tick={{ fill: INK, fontSize: 11 }} />
      <YAxis {...axis} />
      <Tooltip contentStyle={tooltipStyle} formatter={(v: number) => `${v.toLocaleString('ru-RU')}${unit}`} cursor={{ fill: '#f1f4f8' }} />
      <Bar dataKey={value} fill={color} radius={[4, 4, 0, 0]} isAnimationActive={false} maxBarSize={44}>
        <LabelList dataKey={value} position="top" formatter={(v: number) => v.toLocaleString('ru-RU')} style={{ fill: '#16202b', fontSize: 11 }} />
      </Bar>
    </BarChart>
  )
}

/** Сгруппированные столбцы: сравнение двух периодов по каждой категории. */
export function GroupedBars({ data, label, series, unit = '' , width, height}: {
  data: Record<string, string | number | null>[]; label: string; unit?: string; series: { key: string; name: string; color: string }[]
} & Size) {
  return (
    <BarChart width={width} height={height} data={data} margin={{ top: 22, right: 8, bottom: 0, left: -12 }} barCategoryGap="24%" barGap={2}>
      <CartesianGrid stroke={GRID} vertical={false} />
      <XAxis dataKey={label} {...axis} interval={0} tick={{ fill: INK, fontSize: 12 }} />
      <YAxis {...axis} />
      <Tooltip contentStyle={tooltipStyle} formatter={(v: number) => (v === null ? '—' : `${v.toLocaleString('ru-RU')}${unit}`)} cursor={{ fill: '#f1f4f8' }} />
      <Legend wrapperStyle={{ fontSize: 13, color: INK }} iconType="square" />
      {series.map((s, i) => (
        <Bar key={s.key} dataKey={s.key} name={s.name} fill={s.color} radius={[4, 4, 0, 0]} isAnimationActive={false} maxBarSize={36}>
          {i === series.length - 1 && <LabelList dataKey={s.key} position="top" formatter={(v: number) => (v === null ? '' : v.toLocaleString('ru-RU'))} style={{ fill: '#16202b', fontSize: 11 }} />}
        </Bar>
      ))}
    </BarChart>
  )
}
