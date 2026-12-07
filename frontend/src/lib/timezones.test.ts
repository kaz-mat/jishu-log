import { describe, expect, it } from 'vitest'

import { timezoneOptions } from './timezones.ts'

describe('timezoneOptions', () => {
  it('ブラウザの一覧に UTC を足して、名前順に返す', () => {
    expect(timezoneOptions(['Asia/Tokyo', 'America/New_York'], 'Asia/Tokyo')).toEqual([
      'America/New_York',
      'Asia/Tokyo',
      'UTC',
    ])
  })

  it('ブラウザの一覧にない現在の値も、候補に入れる', () => {
    expect(timezoneOptions(['Asia/Tokyo'], 'Asia/Calcutta')).toContain('Asia/Calcutta')
  })

  it('重複は1つにする', () => {
    const options = timezoneOptions(['UTC', 'Asia/Tokyo', 'Asia/Tokyo'], 'UTC')
    expect(options).toEqual(['Asia/Tokyo', 'UTC'])
  })

  it('一覧が空でも、UTC と現在の値は選べる', () => {
    expect(timezoneOptions([], 'Asia/Tokyo')).toEqual(['Asia/Tokyo', 'UTC'])
  })
})
