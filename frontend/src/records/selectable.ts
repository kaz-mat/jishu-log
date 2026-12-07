import type { Category } from '../categories/queries.ts'

/**
 * 記録の修正で選べるカテゴリ。アーカイブしていないものに加えて、
 * 元のカテゴリがアーカイブ済みなら、それも選べる（その記録は修正できるため）。
 */
export function selectableCategories(
  current: Category | undefined,
  active: Category[],
): Category[] {
  return current?.is_archived ? [current, ...active] : active
}
