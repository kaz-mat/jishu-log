import { DateTime } from 'luxon'

/** 週表示に置く、1日分の帯。位置は、その日の0時からの分（壁時計の時刻）。 */
export type WeekSegment = {
  /** 記録の id */
  id: number
  /** 帯を置く日（YYYY-MM-DD） */
  date: string
  startMinute: number
  endMinute: number
  /** 前の日から続いている（0時で分けた）。 */
  continuesFromPrevious: boolean
  /** 次の日へ続いている（0時で分けた）。 */
  continuesToNext: boolean
  running: boolean
}

type WeekRecord = { id: number; started_at: string; ended_at: string | null }

const MINUTES_PER_DAY = 24 * 60

/** 日付（YYYY-MM-DD）を、日数だけずらす。 */
export function addDays(date: string, days: number): string {
  return DateTime.fromISO(date, { zone: 'utc' }).plus({ days }).toISODate() ?? date
}

/** その日を含む週の月曜（ISO の週は月曜始まり）。 */
export function weekStart(date: string): string {
  return DateTime.fromISO(date, { zone: 'utc' }).startOf('week').toISODate() ?? date
}

/** 月曜から日曜までの7日。 */
export function weekDates(start: string): string[] {
  return Array.from({ length: 7 }, (_, index) => addDays(start, index))
}

/** 表示する日付。PC は、その日を含む週の7日。スマートフォン（compact）は、その日だけ。 */
export function visibleDates(date: string, compact: boolean): string[] {
  return compact ? [date] : weekDates(weekStart(date))
}

/**
 * 記録の取得に使う期間。API は開始した日で絞り込むので、前の日から取得し、
 * 前の日に始まって0時をまたぐ記録を取りこぼさないようにする。
 */
export function weekFetchRange(dates: string[]): { from: string; to: string } {
  const first = dates[0]
  const last = dates[dates.length - 1]
  if (first === undefined || last === undefined) throw new Error('No dates')
  return { from: addDays(first, -1), to: last }
}

/** 0時からの分。夏時間の日も、壁時計に見える時刻で数える。 */
function wallMinute(time: DateTime): number {
  return time.hour * 60 + time.minute + time.second / 60
}

/**
 * 記録を、指定した日ごとの帯に変える。日をまたぐ記録は、ユーザーのタイムゾーンの0時で分ける。
 * 計測中の記録は、現在時刻まで。0時ちょうどに終わった記録は、次の日には置かない。
 */
export function layoutWeek(
  records: WeekRecord[],
  dates: string[],
  timezone: string,
  nowMs: number,
): WeekSegment[] {
  const segments: WeekSegment[] = []
  for (const date of dates) {
    const dayStart = DateTime.fromISO(date, { zone: timezone }).startOf('day')
    // plus は壁時計で進めるので、夏時間の日も、次の日の0時になる
    const dayEnd = dayStart.plus({ days: 1 }).startOf('day')
    for (const record of records) {
      const start = Date.parse(record.started_at)
      const end = record.ended_at === null ? nowMs : Date.parse(record.ended_at)
      const from = Math.max(start, dayStart.toMillis())
      const to = Math.min(end, dayEnd.toMillis())
      if (to <= from) continue

      const startMinute = from === dayStart.toMillis() ? 0 : wallMinute(DateTime.fromMillis(from, { zone: timezone }))
      let endMinute =
        to === dayEnd.toMillis()
          ? MINUTES_PER_DAY
          : wallMinute(DateTime.fromMillis(to, { zone: timezone }))
      // 夏時間が終わる日は、壁時計では終わりが開始以前に見えることがある。実際の長さで補う
      if (endMinute <= startMinute) endMinute = startMinute + (to - from) / 60000

      segments.push({
        id: record.id,
        date,
        startMinute,
        endMinute,
        continuesFromPrevious: start < dayStart.toMillis(),
        continuesToNext: end > dayEnd.toMillis(),
        running: record.ended_at === null,
      })
    }
  }
  return segments
}
