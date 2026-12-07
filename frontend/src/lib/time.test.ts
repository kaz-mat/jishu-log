import { describe, expect, it } from 'vitest'

import {
  elapsedSeconds,
  formatAxisTick,
  formatClock,
  formatMinutes,
  localDate,
  localTime,
  runningMinutesToday,
} from './time.ts'

const at = (iso: string) => Date.parse(iso)

describe('elapsedSeconds', () => {
  it('開始からの秒数を返す（端数は切り捨て）', () => {
    expect(elapsedSeconds('2026-12-05T10:00:00Z', at('2026-12-05T10:01:05.900Z'))).toBe(65)
  })

  it('端末の時計が進んでいて開始が未来になっても、負にしない', () => {
    expect(elapsedSeconds('2026-12-05T10:00:05Z', at('2026-12-05T10:00:00Z'))).toBe(0)
  })
})

describe('formatClock', () => {
  it.each([
    [0, '00:00:00'],
    [59, '00:00:59'],
    [3661, '01:01:01'],
    // 止め忘れで100時間を超えても、桁を崩さず表示する
    [100 * 3600, '100:00:00'],
  ])('%i 秒は %s', (seconds, expected) => {
    expect(formatClock(seconds)).toBe(expected)
  })
})

describe('formatMinutes', () => {
  it.each([
    [0, '0m'],
    [59, '59m'],
    [60, '1h 0m'],
    [191, '3h 11m'],
  ])('%i 分は %s', (minutes, expected) => {
    expect(formatMinutes(minutes)).toBe(expected)
  })
})

describe('formatAxisTick', () => {
  it.each([
    [0, '0'],
    [30, '30m'],
    [60, '1h'],
    [90, '1h30m'],
    [480, '8h'],
  ])('%i 分は %s', (minutes, expected) => {
    expect(formatAxisTick(minutes)).toBe(expected)
  })
})

describe('localDate', () => {
  it('同じ時刻でも、タイムゾーンで日付が変わる', () => {
    // 日本では 12/4 の 0:30、ニューヨークではまだ 12/3
    expect(localDate('2026-12-03T15:30:00Z', 'Asia/Tokyo')).toBe('2026-12-04')
    expect(localDate('2026-12-03T15:30:00Z', 'America/New_York')).toBe('2026-12-03')
  })

  it('夏時間が始まる日（23時間）の境目で日付が変わる', () => {
    expect(localDate('2026-03-08T04:59:59Z', 'America/New_York')).toBe('2026-03-07')
    expect(localDate('2026-03-08T05:00:00Z', 'America/New_York')).toBe('2026-03-08')
    // 翌日の0時は、24時間後ではなく23時間後
    expect(localDate('2026-03-09T03:59:59Z', 'America/New_York')).toBe('2026-03-08')
    expect(localDate('2026-03-09T04:00:00Z', 'America/New_York')).toBe('2026-03-09')
  })

  it('夏時間が終わる日（25時間）の境目で日付が変わる', () => {
    expect(localDate('2026-11-01T03:59:59Z', 'America/New_York')).toBe('2026-10-31')
    expect(localDate('2026-11-01T04:00:00Z', 'America/New_York')).toBe('2026-11-01')
    // 翌日の0時は、25時間後
    expect(localDate('2026-11-02T04:59:59Z', 'America/New_York')).toBe('2026-11-01')
    expect(localDate('2026-11-02T05:00:00Z', 'America/New_York')).toBe('2026-11-02')
  })

  it('時刻やタイムゾーンが不正なら、例外を投げる', () => {
    expect(() => localDate('not a date', 'Asia/Tokyo')).toThrow()
    expect(() => localDate('2026-12-03T15:30:00Z', 'Mars/Olympus')).toThrow()
  })
})

describe('localTime', () => {
  it('ユーザーのタイムゾーンの時刻を、時と分で返す', () => {
    expect(localTime('2026-12-03T15:30:00Z', 'Asia/Tokyo')).toBe('00:30')
    expect(localTime('2026-12-03T15:30:00Z', 'America/New_York')).toBe('10:30')
  })
})

describe('runningMinutesToday', () => {
  const now = at('2026-12-04T01:10:00Z') // 日本では 12/4 の 10:10
  const today = '2026-12-04'

  it('今日に始めた計測は、経過した分（秒は切り捨て）を返す', () => {
    // 日本の 9:00 開始。70 分経過
    expect(runningMinutesToday('2026-12-04T00:00:00Z', now, today, 'Asia/Tokyo')).toBe(70)
    expect(runningMinutesToday('2026-12-04T00:00:30Z', now, today, 'Asia/Tokyo')).toBe(69)
  })

  it('昨日から続く計測は、今日の0時からの経過分を返す', () => {
    // 日本の 12/3 23:30 開始。0 時をまたいで 10:10 まで続いている
    expect(runningMinutesToday('2026-12-03T14:30:00Z', now, today, 'Asia/Tokyo')).toBe(610)
  })

  it('何日も前から続く計測も、今日の分は今日の0時からだけ数える', () => {
    // 日本の 12/1 9:00 開始。止め忘れ
    expect(runningMinutesToday('2026-12-01T00:00:00Z', now, today, 'Asia/Tokyo')).toBe(610)
  })

  it('同じ時刻でも、ユーザーのタイムゾーンによって今日の0時が変わる', () => {
    // UTC では 12/3 の 15:30 開始。日本では 12/4 の 0:30、UTC の今日は 0:00 から
    const startedAt = '2026-12-03T15:30:00Z'
    expect(runningMinutesToday(startedAt, now, today, 'Asia/Tokyo')).toBe(580)
    expect(runningMinutesToday(startedAt, now, today, 'UTC')).toBe(70)
  })

  it('夏時間の日は、その日の0時から数える', () => {
    // ニューヨークの 2026-03-08 は23時間の日。0:00 は UTC の 05:00、now は 3:30 EDT（07:30Z）
    const nowMs = at('2026-03-08T07:30:00Z')
    expect(
      runningMinutesToday('2026-03-07T20:00:00Z', nowMs, '2026-03-08', 'America/New_York'),
    ).toBe(150)
  })
})
