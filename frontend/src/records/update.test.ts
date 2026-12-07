import { describe, expect, it } from 'vitest'

import { buildRecordUpdate } from './update.ts'
import type { RecordValues } from './validate.ts'

const TZ = 'Asia/Tokyo'
const record = {
  category_id: 1,
  // 日本の 9:00:30 から 10:00:45。秒がある
  started_at: '2026-12-04T00:00:30Z',
  ended_at: '2026-12-04T01:00:45Z',
  note: '文法',
}
const same: RecordValues = {
  categoryId: 1,
  start: '2026-12-04T09:00',
  end: '2026-12-04T10:00',
  note: '文法',
}
const build = (values: Partial<RecordValues>) => buildRecordUpdate(record, { ...same, ...values }, TZ)

describe('buildRecordUpdate', () => {
  it('何も変えていなければ、空にする（秒の違いは変更と見なさない）', () => {
    expect(build({})).toEqual({})
  })

  it('変えた項目だけを返す', () => {
    expect(build({ categoryId: 2 })).toEqual({ category_id: 2 })
    expect(build({ note: '読解' })).toEqual({ note: '読解' })
  })

  it('日時は、ユーザーのタイムゾーンの時刻として UTC にして返す', () => {
    expect(build({ end: '2026-12-04T11:30' })).toEqual({ ended_at: '2026-12-04T02:30:00.000Z' })
    expect(build({ start: '2026-12-04T08:00' })).toEqual({ started_at: '2026-12-03T23:00:00.000Z' })
  })

  it('メモを空にしたら null で消す。もとが null で空のままなら送らない', () => {
    expect(build({ note: '' })).toEqual({ note: null })
    expect(
      buildRecordUpdate({ ...record, note: null }, { ...same, note: '' }, TZ),
    ).toEqual({})
  })
})
