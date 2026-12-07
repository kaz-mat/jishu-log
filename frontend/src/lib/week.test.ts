import { describe, expect, it } from 'vitest'

import {
  addDays,
  layoutWeek,
  visibleDates,
  weekDates,
  weekFetchRange,
  weekStart,
} from './week.ts'

describe('weekStart', () => {
  it('その日を含む週の月曜を返す', () => {
    expect(weekStart('2026-12-02')).toBe('2026-11-30') // 水曜
    expect(weekStart('2026-11-30')).toBe('2026-11-30') // 月曜
    expect(weekStart('2026-12-06')).toBe('2026-11-30') // 日曜は、前の月曜
  })
})

describe('addDays と weekDates', () => {
  it('日付を日数だけずらす（月や年をまたぐ）', () => {
    expect(addDays('2026-12-31', 1)).toBe('2027-01-01')
    expect(addDays('2026-03-01', -1)).toBe('2026-02-28')
    expect(addDays('2026-11-30', -7)).toBe('2026-11-23')
  })

  it('月曜から日曜までの7日を返す', () => {
    expect(weekDates('2026-11-30')).toEqual([
      '2026-11-30',
      '2026-12-01',
      '2026-12-02',
      '2026-12-03',
      '2026-12-04',
      '2026-12-05',
      '2026-12-06',
    ])
  })
})

describe('visibleDates', () => {
  it('PC は、その日を含む週の7日を返す', () => {
    expect(visibleDates('2026-12-02', false)).toEqual(weekDates('2026-11-30'))
  })

  it('スマートフォンは、その日だけを返す', () => {
    expect(visibleDates('2026-12-02', true)).toEqual(['2026-12-02'])
  })
})

describe('weekFetchRange', () => {
  it('1日だけの表示でも、前の日から取得する', () => {
    expect(weekFetchRange(['2026-12-02'])).toEqual({ from: '2026-12-01', to: '2026-12-02' })
  })

  it('前の日から取得する（開始した日で絞り込む API で、日をまたぐ記録を取りこぼさないため）', () => {
    expect(weekFetchRange(weekDates('2026-11-30'))).toEqual({
      from: '2026-11-29',
      to: '2026-12-06',
    })
  })
})

describe('layoutWeek', () => {
  const NOW = Date.parse('2026-12-04T03:00:00Z') // 日本では 12/4 の 12:00
  const week = weekDates('2026-11-30')
  const record = (id: number, started_at: string, ended_at: string | null) => ({
    id,
    started_at,
    ended_at,
  })
  const layout = (records: ReturnType<typeof record>[], timezone = 'Asia/Tokyo', dates = week) =>
    layoutWeek(records, dates, timezone, NOW)

  it('同じ日の記録は、0時からの分で位置を返す', () => {
    // 日本の 12/2 9:00 から 10:30
    expect(layout([record(1, '2026-12-02T00:00:00Z', '2026-12-02T01:30:00Z')])).toEqual([
      {
        id: 1,
        date: '2026-12-02',
        startMinute: 540,
        endMinute: 630,
        continuesFromPrevious: false,
        continuesToNext: false,
        running: false,
      },
    ])
  })

  it('日をまたぐ記録は、0時で2つに分ける', () => {
    // 日本の 12/1 23:30 から 12/2 0:30
    const segments = layout([record(1, '2026-12-01T14:30:00Z', '2026-12-01T15:30:00Z')])

    expect(
      segments.map((s) => [s.date, s.startMinute, s.endMinute, s.continuesFromPrevious, s.continuesToNext]),
    ).toEqual([
      ['2026-12-01', 1410, 1440, false, true],
      ['2026-12-02', 0, 30, true, false],
    ])
  })

  it('週の前に始まった記録は、週の最初の日の分だけを返す', () => {
    // 日本の 11/29（日）23:00 から 11/30（月）1:00
    const segments = layout([record(1, '2026-11-29T14:00:00Z', '2026-11-29T16:00:00Z')])

    expect(segments.map((s) => [s.date, s.startMinute, s.endMinute, s.continuesFromPrevious])).toEqual([
      ['2026-11-30', 0, 60, true],
    ])
  })

  it('週の後に終わる記録は、週の最後の日の分だけを返す', () => {
    // 日本の 12/6（日）23:00 から 12/7（月）1:00
    const segments = layout([record(1, '2026-12-06T14:00:00Z', '2026-12-06T16:00:00Z')])

    expect(segments.map((s) => [s.date, s.startMinute, s.endMinute, s.continuesToNext])).toEqual([
      ['2026-12-06', 1380, 1440, true],
    ])
  })

  it('0時ちょうどに終わる記録は、次の日に出さない', () => {
    // 日本の 12/1 23:00 から 12/2 0:00 ちょうど
    const segments = layout([record(1, '2026-12-01T14:00:00Z', '2026-12-01T15:00:00Z')])

    expect(segments.map((s) => s.date)).toEqual(['2026-12-01'])
  })

  it('週と関係ない記録は、返さない', () => {
    expect(layout([record(1, '2026-11-20T00:00:00Z', '2026-11-20T01:00:00Z')])).toEqual([])
  })

  it('計測中の記録は、現在時刻まで返す', () => {
    // 日本の 12/3 23:00 から計測中。今は 12/4 の 12:00
    const segments = layout([record(1, '2026-12-03T14:00:00Z', null)])

    expect(
      segments.map((s) => [s.date, s.startMinute, s.endMinute, s.running, s.continuesToNext]),
    ).toEqual([
      ['2026-12-03', 1380, 1440, true, true],
      ['2026-12-04', 0, 720, true, false],
    ])
  })

  it('時刻はユーザーのタイムゾーンで分ける', () => {
    // UTC の 12/1 23:30 から 12/2 0:30。UTC では日をまたぐが、日本では 12/2 の 8:30 から 9:30
    const items = [record(1, '2026-12-01T23:30:00Z', '2026-12-02T00:30:00Z')]

    expect(layout(items, 'UTC').map((s) => s.date)).toEqual(['2026-12-01', '2026-12-02'])
    expect(layout(items, 'Asia/Tokyo').map((s) => [s.date, s.startMinute])).toEqual([
      ['2026-12-02', 510],
    ])
  })

  it('夏時間の日は、壁時計の時刻で位置を返す', () => {
    // ニューヨークの 2026-03-08 は、1:59 の次が 3:00。EST の 1:30 から EDT の 3:30（実際は1時間）
    const segments = layout(
      [record(1, '2026-03-08T06:30:00Z', '2026-03-08T07:30:00Z')],
      'America/New_York',
      weekDates('2026-03-02'),
    )

    expect(segments.map((s) => [s.date, s.startMinute, s.endMinute])).toEqual([
      ['2026-03-08', 90, 210],
    ])
  })

  it('壁時計で終わりが開始以前になる記録は、実際の長さで返す', () => {
    // 2026-11-01 の 1:30 は2回ある。EDT の 1:30 から EST の 1:30（実際は1時間）
    const segments = layout(
      [record(1, '2026-11-01T05:30:00Z', '2026-11-01T06:30:00Z')],
      'America/New_York',
      weekDates('2026-10-26'),
    )

    expect(segments.map((s) => [s.date, s.startMinute, s.endMinute])).toEqual([
      ['2026-11-01', 90, 150],
    ])
  })
})
