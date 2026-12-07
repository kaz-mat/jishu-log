import { useId } from 'react'
import { useTranslation } from 'react-i18next'

import TextField from '../components/TextField.tsx'
import type { Category } from '../categories/queries.ts'
import type { RecordFilter } from './queries.ts'

type Props = {
  filter: RecordFilter
  categories: Category[]
  onChange: (filter: RecordFilter) => void
}

/** 期間とカテゴリの絞り込み。 */
export default function RecordFilters({ filter, categories, onChange }: Props) {
  const { t } = useTranslation()
  const selectId = useId()

  return (
    <section
      aria-label={t('records.filterTitle')}
      className="flex flex-wrap items-start gap-3 rounded-2xl border border-line bg-panel p-5"
    >
      <div className="min-w-40 flex-1 basis-40">
        <TextField
          type="date"
          label={t('records.from')}
          value={filter.from}
          onChange={(event) => onChange({ ...filter, from: event.target.value })}
        />
      </div>
      <div className="min-w-40 flex-1 basis-40">
        <TextField
          type="date"
          label={t('records.to')}
          value={filter.to}
          onChange={(event) => onChange({ ...filter, to: event.target.value })}
        />
      </div>
      <div className="flex min-w-44 flex-1 basis-44 flex-col gap-1.5">
        <label htmlFor={selectId} className="text-xs font-semibold text-muted">
          {t('records.category')}
        </label>
        <select
          id={selectId}
          value={filter.categoryId ?? ''}
          onChange={(event) =>
            onChange({
              ...filter,
              categoryId: event.target.value === '' ? null : Number(event.target.value),
            })
          }
          className="h-11 rounded-xl border border-line bg-bg px-3 text-base"
        >
          <option value="">{t('records.allCategories')}</option>
          {categories.map((category) => (
            <option key={category.id} value={category.id}>
              {category.is_archived ? `${category.name}（${t('categories.archivedBadge')}）` : category.name}
            </option>
          ))}
        </select>
      </div>
      <p className="basis-full text-xs text-muted">{t('records.periodHint')}</p>
    </section>
  )
}
