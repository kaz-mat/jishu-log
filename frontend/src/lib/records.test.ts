import { describe, expect, it } from 'vitest'

import {
  durationMinutes,
  formatTimeRange,
  fromLocalInput,
  groupByLocalDate,
  toLocalInput,
} from './records.ts'

describe('durationMinutes', () => {
  it('開始から終了までの分を返す（秒は切り捨て）', () => {
    expect(durationMinutes('2026-12-04T00:00:00Z', '2026-12-04T01:30:00Z')).toBe(90)
    expect(durationMinutes('2026-12-04T00:00:00Z', '2026-12-04T00:01:59Z')).toBe(1)
  })

  it('終了が開始より前なら 0 にする', () => {
    expect(durationMinutes('2026-12-04T01:00:00Z', '2026-12-04T00:00:00Z')).toBe(0)
  })
})

describe('formatTimeRange', () => {
  it('同じ日の記録は、時刻だけを「開始 – 終了」で返す', () => {
    expect(
      formatTimeRange('2026-12-04T00:00:00Z', '2026-12-04T01:30:00Z', 'Asia/Tokyo'),
    ).toBe('09:00 – 10:30')
  })

  it('日をまたぐ記録は、終了に月日をつける（ユーザーのタイムゾーンで判定する）', () => {
    // 日本の 12/3 23:30 から 12/4 0:30
    expect(
      formatTimeRange('2026-12-03T14:30:00Z', '2026-12-03T15:30:00Z', 'Asia/Tokyo'),
    ).toBe('23:30 – 12/4 00:30')
    // 同じ時刻でも、UTC では同じ日
    expect(formatTimeRange('2026-12-03T14:30:00Z', '2026-12-03T15:30:00Z', 'UTC')).toBe(
      '14:30 – 15:30',
    )
  })

  it('計測中は、終了を空にする', () => {
    expect(formatTimeRange('2026-12-04T00:00:00Z', null, 'Asia/Tokyo')).toBe('09:00 –')
  })
})

describe('groupByLocalDate', () => {
  const item = (id: number, startedAt: string) => ({ id, started_at: startedAt })

  it('開始した日（ユーザーのタイムゾーン）ごとに、順番を保ってまとめる', () => {
    const items = [
      item(3, '2026-12-04T05:00:00Z'), // 日本では 12/4 14:00
      item(2, '2026-12-03T15:30:00Z'), // 日本では 12/4 00:30
      item(1, '2026-12-03T14:30:00Z'), // 日本では 12/3 23:30
    ]

    const groups = groupByLocalDate(items, 'Asia/Tokyo')

    expect(groups.map((g) => [g.date, g.items.map((i) => i.id)])).toEqual([
      ['2026-12-04', [3, 2]],
      ['2026-12-03', [1]],
    ])
  })

  it('タイムゾーンが違えば、まとまりも変わる', () => {
    const items = [item(2, '2026-12-03T15:30:00Z'), item(1, '2026-12-03T14:30:00Z')]

    expect(groupByLocalDate(items, 'UTC').map((g) => g.date)).toEqual(['2026-12-03'])
  })

  it('記録がなければ空の配列を返す', () => {
    expect(groupByLocalDate([], 'Asia/Tokyo')).toEqual([])
  })
})

describe('fromLocalInput', () => {
  it('入力欄の値を、ユーザーのタイムゾーンの時刻として UTC の ISO 8601 にする', () => {
    expect(fromLocalInput('2026-12-04T09:00', 'Asia/Tokyo')).toBe('2026-12-04T00:00:00.000Z')
    expect(fromLocalInput('2026-12-04T09:00', 'America/New_York')).toBe('2026-12-04T14:00:00.000Z')
  })

  it('空や不正な値は null にする', () => {
    expect(fromLocalInput('', 'Asia/Tokyo')).toBeNull()
    expect(fromLocalInput('2026-13-40T99:99', 'Asia/Tokyo')).toBeNull()
  })

  it('夏時間で存在しない時刻は、後ろにずらす', () => {
    // ニューヨークでは 2026-03-08 の 2:00 から 3:00 がない
    expect(fromLocalInput('2026-03-08T02:30', 'America/New_York')).toBe('2026-03-08T07:30:00.000Z')
  })

  it('夏時間で2回ある時刻は、後の方（標準時）になる', () => {
    // 2026-11-01 の 1:30 は、夏時間（EDT）と標準時（EST）で2回ある
    expect(fromLocalInput('2026-11-01T01:30', 'America/New_York')).toBe('2026-11-01T06:30:00.000Z')
  })
})

describe('toLocalInput', () => {
  it('UTC の時刻を、ユーザーのタイムゾーンの入力欄の値にする', () => {
    expect(toLocalInput('2026-12-04T00:00:00Z', 'Asia/Tokyo')).toBe('2026-12-04T09:00')
    expect(toLocalInput('2026-12-04T00:00:00Z', 'America/New_York')).toBe('2026-12-03T19:00')
  })

  it('fromLocalInput と往復すると、分までは元に戻る', () => {
    const iso = '2026-12-04T00:07:00.000Z'
    expect(fromLocalInput(toLocalInput(iso, 'Asia/Tokyo'), 'Asia/Tokyo')).toBe(iso)
  })
})
