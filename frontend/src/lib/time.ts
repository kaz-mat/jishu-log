import { DateTime } from 'luxon'

/** 開始から今までの秒数（端数は切り捨て）。端末の時計がずれていても、負にはしない。 */
export function elapsedSeconds(startedAt: string, nowMs: number): number {
  return Math.max(0, Math.floor((nowMs - Date.parse(startedAt)) / 1000))
}

const pad = (value: number) => String(value).padStart(2, '0')

/** 秒数を「時:分:秒」にする。100時間を超えても、時は桁を増やして表示する。 */
export function formatClock(totalSeconds: number): string {
  const hours = Math.floor(totalSeconds / 3600)
  const minutes = Math.floor(totalSeconds / 60) % 60
  return `${pad(hours)}:${pad(minutes)}:${pad(totalSeconds % 60)}`
}

/** 分を「3h 11m」の形にする。1時間未満は「42m」。 */
export function formatMinutes(minutes: number): string {
  if (minutes < 60) return `${minutes}m`
  return `${Math.floor(minutes / 60)}h ${minutes % 60}m`
}

/** ISO 8601 の時刻を、指定したタイムゾーンで読む。不正な時刻やタイムゾーンは例外にする。 */
function inZone(iso: string, timezone: string): DateTime {
  const time = DateTime.fromISO(iso, { zone: timezone })
  if (!time.isValid) throw new Error(`Invalid time or time zone: ${time.invalidReason}`)
  return time
}

/** 指定したタイムゾーンでの日付（YYYY-MM-DD）。 */
export function localDate(iso: string, timezone: string): string {
  const date = inZone(iso, timezone).toISODate()
  if (date === null) throw new Error('Invalid date')
  return date
}

/** 指定したタイムゾーンでの時刻（HH:mm）。 */
export function localTime(iso: string, timezone: string): string {
  return inZone(iso, timezone).toFormat('HH:mm')
}

/**
 * 計測中の記録を、今日の合計に足す分。
 * 集計は日をまたぐ記録を0時で分けるので、足すのは「今日の0時以降」の分だけ。
 * 今日の日付は、API が PostgreSQL で判定した値を受け取る。
 */
export function runningMinutesToday(
  startedAt: string,
  nowMs: number,
  today: string,
  timezone: string,
): number {
  const midnight = inZone(today, timezone).startOf('day').toMillis()
  const from = Math.max(Date.parse(startedAt), midnight)
  return Math.floor(Math.max(0, nowMs - from) / 60000)
}

/** グラフの縦軸の目盛り用の短い表示。0、30m、1h、1h30m。 */
export function formatAxisTick(minutes: number): string {
  if (minutes === 0) return '0'
  if (minutes < 60) return `${minutes}m`
  const rest = minutes % 60
  return rest === 0 ? `${minutes / 60}h` : `${Math.floor(minutes / 60)}h${rest}m`
}
