import { describe, expect, it } from 'vitest'

import type { components } from '../api/schema'
import { axisTicks, formatMonthDay, toChartData } from './chart.ts'

type Day = components['schemas']['DayStats']

const english = { category_id: 1, name: 'English', color: '#4F8EF7' }
const reading = { category_id: 2, name: 'Reading', color: '#A78BFA' }
const day = (date: string, ...items: [typeof english, number][]): Day => ({
  date,
  total_minutes: items.reduce((sum, [, minutes]) => sum + minutes, 0),
  by_category: items.map(([category, minutes]) => ({ ...category, minutes })),
})

describe('formatMonthDay', () => {
  it.each([
    ['2026-12-05', '12/5'],
    ['2026-11-29', '11/29'],
    // 月や日が1桁でも、0 は付けない
    ['2026-01-01', '1/1'],
  ])('%s は %s', (date, expected) => {
    expect(formatMonthDay(date)).toBe(expected)
  })

  it('日付の形でなければ、例外を投げる', () => {
    expect(() => formatMonthDay('12/05')).toThrow()
    expect(() => formatMonthDay('')).toThrow()
  })
})

describe('toChartData', () => {
  it('カテゴリごとの分を、日ごとの1行にまとめる。記録のない日は0', () => {
    const { rows } = toChartData([
      day('2026-12-04', [english, 30], [reading, 45]),
      day('2026-12-05'),
    ])

    expect(rows).toEqual([
      { date: '2026-12-04', label: '12/4', total: 75, c1: 30, c2: 45 },
      { date: '2026-12-05', label: '12/5', total: 0, c1: 0, c2: 0 },
    ])
  })

  it('カテゴリは、期間内に記録があったものだけを、登録順（id の順）に並べる', () => {
    // 1日目は Reading だけ、2日目に English が増える。出現順ではなく登録順にする
    const { categories } = toChartData([
      day('2026-12-04', [reading, 45]),
      day('2026-12-05', [english, 30], [reading, 10]),
    ])

    expect(categories).toEqual([
      { key: 'c1', name: 'English', color: '#4F8EF7' },
      { key: 'c2', name: 'Reading', color: '#A78BFA' },
    ])
  })

  it('記録がまったくない期間は、カテゴリが空で、行は日数ぶん残る', () => {
    const data = toChartData([day('2026-12-04'), day('2026-12-05')])

    expect(data.categories).toEqual([])
    expect(data.rows.map((row) => row.total)).toEqual([0, 0])
    expect(data.hasData).toBe(false)
  })

  it('1分以上の記録が1つでもあれば、hasData が true', () => {
    expect(toChartData([day('2026-12-04', [english, 1])]).hasData).toBe(true)
  })
})

describe('axisTicks', () => {
  it.each([
    // 目盛りの間隔が4つ以内に収まる、最も細かい刻みを使う
    [1, 30, [0, 30]],
    [75, 90, [0, 30, 60, 90]],
    [120, 120, [0, 30, 60, 90, 120]],
    [121, 180, [0, 60, 120, 180]],
    [165, 180, [0, 60, 120, 180]],
    [360, 360, [0, 120, 240, 360]],
    [361, 480, [0, 120, 240, 360, 480]],
    // 止め忘れで長くなった記録（56時間）でも、目盛りが増えすぎない
    [3360, 4320, [0, 1440, 2880, 4320]],
    [10080, 11520, [0, 2880, 5760, 8640, 11520]],
    // 用意した刻みを超えても、日単位で刻みを広げる
    [100000, 103680, [0, 25920, 51840, 77760, 103680]],
  ])('最大 %i 分なら、上端は %i 分', (max, top, ticks) => {
    expect(axisTicks(max)).toEqual({ max: top, ticks })
  })

  it('記録がなくても、目盛りを返す', () => {
    expect(axisTicks(0)).toEqual({ max: 30, ticks: [0, 30] })
  })
})
