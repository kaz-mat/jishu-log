import { describe, expect, it } from 'vitest'

import { validateRecord, type RecordValues } from './validate.ts'

const NOW = Date.parse('2026-12-04T03:00:00Z') // 日本では 12/4 の 12:00
const valid: RecordValues = {
  categoryId: 1,
  start: '2026-12-04T09:00',
  end: '2026-12-04T10:00',
  note: '',
}
const check = (values: Partial<RecordValues>, timezone = 'Asia/Tokyo') =>
  validateRecord({ ...valid, ...values }, timezone, NOW)

describe('validateRecord', () => {
  it('正しい入力は、誤りなし', () => {
    expect(check({})).toEqual({})
  })

  it('カテゴリ、開始、終了が空なら、入力を求める', () => {
    expect(check({ categoryId: null, start: '', end: '' })).toEqual({
      category: 'validation.categoryRequired',
      start: 'validation.startRequired',
      end: 'validation.endRequired',
    })
  })

  it('終了が開始と同じか前なら、誤り', () => {
    expect(check({ end: '2026-12-04T09:00' }).end).toBe('validation.endNotAfterStart')
    expect(check({ end: '2026-12-04T08:00' }).end).toBe('validation.endNotAfterStart')
  })

  it('長さは24時間まで。ちょうど24時間は正しい', () => {
    expect(check({ start: '2026-12-03T10:00', end: '2026-12-04T10:00' }).end).toBeUndefined()
    expect(check({ start: '2026-12-03T09:59', end: '2026-12-04T10:00' }).end).toBe(
      'validation.tooLong',
    )
  })

  it('未来の時刻は誤り。今ちょうどは正しい', () => {
    expect(check({ start: '2026-12-04T11:00', end: '2026-12-04T12:00' }).end).toBeUndefined()
    expect(check({ end: '2026-12-04T12:01' }).end).toBe('validation.future')
  })

  it('未来かどうかは、ユーザーのタイムゾーンで判断する', () => {
    // UTC の 03:00 は、ニューヨークでは 12/3 の 22:00
    const values = { start: '2026-12-03T21:00', end: '2026-12-03T22:30' }
    expect(check(values, 'America/New_York').end).toBe('validation.future')
    expect(check(values, 'Asia/Tokyo').end).toBeUndefined()
  })

  it('メモは1,000文字まで（絵文字も1文字）', () => {
    expect(check({ note: 'あ'.repeat(1000) }).note).toBeUndefined()
    expect(check({ note: '😀'.repeat(1000) }).note).toBeUndefined()
    expect(check({ note: 'あ'.repeat(1001) }).note).toBe('validation.noteLength')
  })

  describe('修正のとき（元の日時を渡す）', () => {
    // 止め忘れの記録（30時間）。日時を変えなければ、メモやカテゴリは修正できる
    const original = { start: '2026-12-02T09:00', end: '2026-12-03T15:00' }
    const long = { start: original.start, end: original.end }
    const checkEdit = (values: Partial<RecordValues>) =>
      validateRecord({ ...valid, ...long, ...values }, 'Asia/Tokyo', NOW, original)

    it('日時を変えていなければ、時刻の確認はしない', () => {
      expect(checkEdit({ note: '修正' })).toEqual({})
    })

    it('日時のどちらかを変えたら、時刻の確認をする', () => {
      expect(checkEdit({ end: '2026-12-03T14:00' }).end).toBe('validation.tooLong')
      expect(checkEdit({ start: '2026-12-03T10:00' }).end).toBeUndefined()
    })

    it('日時を変えなくても、空にはできない', () => {
      expect(checkEdit({ end: '' }).end).toBe('validation.endRequired')
    })
  })
})
