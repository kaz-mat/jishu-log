import { DateTime } from 'luxon'


import { localDate, localTime } from './time.ts'

/** 開始から終了までの分（秒は切り捨て）。終了が開始より前なら 0。 */
export function durationMinutes(startedAt: string, endedAt: string): number {
  return Math.max(0, Math.floor((Date.parse(endedAt) - Date.parse(startedAt)) / 60000))
}

/**
 * 「開始 – 終了」の表示。時刻はユーザーのタイムゾーン。
 * 開始と違う日に終わった記録は、終了に月日をつける。計測中は終了を空にする。
 */
export function formatTimeRange(
  startedAt: string,
  endedAt: string | null,
  timezone: string,
): string {
  const start = localTime(startedAt, timezone)
  if (endedAt === null) return `${start} –`
  const end = localTime(endedAt, timezone)
  const endDate = localDate(endedAt, timezone)
  if (endDate === localDate(startedAt, timezone)) return `${start} – ${end}`
  const [, month, day] = endDate.split('-')
  return `${start} – ${Number(month)}/${Number(day)} ${end}`
}

/** 開始した日（ユーザーのタイムゾーン）ごとに、順番を保ってまとめる。 */
export function groupByLocalDate<T extends { started_at: string }>(
  items: T[],
  timezone: string,
): { date: string; items: T[] }[] {
  // Map は、入れた順番を覚えている
  const groups = new Map<string, T[]>()
  for (const item of items) {
    const date = localDate(item.started_at, timezone)
    const group = groups.get(date)
    if (group) group.push(item)
    else groups.set(date, [item])
  }
  return [...groups].map(([date, items]) => ({ date, items }))
}

// <input type="datetime-local"> の値の形（秒なし、タイムゾーンなし）
const INPUT_FORMAT = "yyyy-MM-dd'T'HH:mm"

/**
 * 入力欄の値を、ユーザーのタイムゾーンの時刻として読み、UTC の ISO 8601 にする。
 * 空や不正な値は null。夏時間で存在しない時刻は後ろにずれ、2回ある時刻は後の方（標準時）になる。
 */
export function fromLocalInput(value: string, timezone: string): string | null {
  // datetime-local はブラウザのタイムゾーンで解釈されてしまうので、値の文字列だけを使う
  const time = DateTime.fromFormat(value, INPUT_FORMAT, { zone: timezone })
  return time.isValid ? time.toUTC().toISO() : null
}

/** UTC の ISO 8601 を、ユーザーのタイムゾーンの入力欄の値にする（分まで）。 */
export function toLocalInput(iso: string, timezone: string): string {
  const time = DateTime.fromISO(iso, { zone: timezone })
  if (!time.isValid) throw new Error(`Invalid time or time zone: ${time.invalidReason}`)
  return time.toFormat(INPUT_FORMAT)
}
