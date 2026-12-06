import type { components } from '../api/schema'

type DayStats = components['schemas']['DayStats']

/** グラフの1本ぶん。date と label と total のほか、カテゴリごとの分が `c<id>` の名前で入る。 */
export type ChartRow = {
  date: string
  label: string
  total: number
  [categoryKey: string]: string | number
}

export type ChartCategory = { key: string; name: string; color: string }

/** 「2026-12-05」を「12/5」にする。日付だけの文字列なので、タイムゾーンは関係しない。 */
export function formatMonthDay(date: string): string {
  const match = /^\d{4}-(\d{2})-(\d{2})$/.exec(date)
  if (!match) throw new Error(`Invalid date: ${date}`)
  return `${Number(match[1])}/${Number(match[2])}`
}

/**
 * 日ごとの集計を、積み上げ棒グラフ用の形にする。
 * カテゴリは、期間内に記録があったものだけを、登録順（id の順）に並べる。
 */
export function toChartData(days: DayStats[]): {
  rows: ChartRow[]
  categories: ChartCategory[]
  hasData: boolean
} {
  const found = new Map<number, ChartCategory>()
  for (const day of days) {
    for (const item of day.by_category) {
      found.set(item.category_id, {
        key: `c${item.category_id}`,
        name: item.name,
        color: item.color,
      })
    }
  }
  const categories = [...found.entries()].sort(([a], [b]) => a - b).map(([, category]) => category)

  const rows = days.map((day) => {
    const row: ChartRow = { date: day.date, label: formatMonthDay(day.date), total: day.total_minutes }
    for (const category of categories) row[category.key] = 0
    for (const item of day.by_category) row[`c${item.category_id}`] = item.minutes
    return row
  })

  return { rows, categories, hasData: rows.some((row) => row.total > 0) }
}

// 目盛りの刻み（分）。30分、1時間、2時間、3時間、6時間、12時間、1日、2日
const TICK_STEPS = [30, 60, 120, 180, 360, 720, 1440, 2880]
const MAX_INTERVALS = 4
const DAY = 1440

/**
 * 縦軸の目盛り（分）。目盛りの間隔が4つ以内に収まる、最も細かい刻みを使い、
 * 上端は、最大の値が収まる目盛りにする。止め忘れで1日の合計が何十時間にもなっても、
 * 目盛りが増えすぎないように、刻みは最大2日まで広げ、それでも足りなければ日単位で広げる。
 */
export function axisTicks(maxMinutes: number): { max: number; ticks: number[] } {
  const step =
    TICK_STEPS.find((candidate) => Math.ceil(maxMinutes / candidate) <= MAX_INTERVALS) ??
    Math.ceil(maxMinutes / MAX_INTERVALS / DAY) * DAY
  const max = Math.max(step, Math.ceil(maxMinutes / step) * step)
  const ticks = Array.from({ length: max / step + 1 }, (_, i) => i * step)
  return { max, ticks }
}
