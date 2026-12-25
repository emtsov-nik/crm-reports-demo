import { useEffect, useState } from 'react'

export type Params = Record<string, string | number | boolean | undefined | null>

export function qs(params: Params): string {
  const p = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '' && v !== false) p.set(k, String(v))
  })
  return p.toString()
}

export async function getJson<T>(path: string, params: Params = {}): Promise<T> {
  const res = await fetch(`${path}?${qs(params)}`)
  if (!res.ok) throw new Error(`Ошибка ${res.status}`)
  return res.json() as Promise<T>
}

/** Загружает отчёт и перезагружает его при смене параметров. Старые ответы отбрасываются. */
export function useReport<T>(path: string, params: Params) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState('')
  const key = qs(params)
  useEffect(() => {
    let alive = true
    setError('')
    getJson<T>(path, params)
      .then((d) => alive && setData(d))
      .catch((e: Error) => alive && setError(e.message))
    return () => { alive = false }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, key])
  return { data, error }
}

export const num = (v: number | null | undefined) => (v === null || v === undefined ? '—' : v.toLocaleString('ru-RU'))
export const rub = (v: number | null | undefined) => (v === null || v === undefined ? '—' : `${Math.round(v).toLocaleString('ru-RU')} ₽`)
export const mln = (v: number) => `${(v / 1_000_000).toLocaleString('ru-RU', { maximumFractionDigits: 1 })} млн ₽`
export const pct = (v: number | null | undefined) => (v === null || v === undefined ? '—' : `${v.toLocaleString('ru-RU')}%`)
