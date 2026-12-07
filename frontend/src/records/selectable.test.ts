import { describe, expect, it } from 'vitest'

import type { Category } from '../categories/queries.ts'
import { selectableCategories } from './selectable.ts'

const category = (id: number, isArchived: boolean): Category => ({
  id,
  name: `Category ${id}`,
  description: null,
  color: '#4F8EF7',
  is_archived: isArchived,
  created_at: '2026-12-01T00:00:00Z',
  updated_at: '2026-12-01T00:00:00Z',
})

describe('selectableCategories', () => {
  const active = [category(1, false), category(2, false)]

  it('記録のカテゴリがアーカイブしていなければ、アーカイブしていないカテゴリだけ', () => {
    expect(selectableCategories(category(1, false), active)).toEqual(active)
  })

  it('記録のカテゴリがアーカイブ済みなら、先頭に足す（その記録は修正できる）', () => {
    const archived = category(3, true)

    expect(selectableCategories(archived, active)).toEqual([archived, ...active])
  })

  it('記録のカテゴリが分からなければ、アーカイブしていないカテゴリだけ', () => {
    expect(selectableCategories(undefined, active)).toEqual(active)
  })
})
