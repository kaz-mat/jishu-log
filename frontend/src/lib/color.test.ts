import { describe, expect, it } from 'vitest'

import { readableTextColor } from './color.ts'

describe('readableTextColor', () => {
  it('明るい背景には黒を返す', () => {
    expect(readableTextColor('#FFFFFF')).toBe('#000000')
    expect(readableTextColor('#2DD4A0')).toBe('#000000')
    expect(readableTextColor('#4F8EF7')).toBe('#000000')
  })

  it('暗い背景には白を返す', () => {
    expect(readableTextColor('#000000')).toBe('#ffffff')
    expect(readableTextColor('#1E293B')).toBe('#ffffff')
  })

  it('大文字と小文字を区別しない', () => {
    expect(readableTextColor('#4f8ef7')).toBe(readableTextColor('#4F8EF7'))
  })

  it('色として読めない値は、黒にする', () => {
    expect(readableTextColor('red')).toBe('#000000')
    expect(readableTextColor('')).toBe('#000000')
  })
})
