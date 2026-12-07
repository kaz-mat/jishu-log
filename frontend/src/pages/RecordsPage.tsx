import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { DateTime } from 'luxon'

import { errorMessageKey } from '../api/errorMessage.ts'
import { useMe } from '../auth/useMe.ts'
import { useCategories } from '../categories/queries.ts'
import ErrorMessage from '../components/ErrorMessage.tsx'
import { groupByLocalDate } from '../lib/records.ts'
import AddRecord from '../records/AddRecord.tsx'
import RecordFilters from '../records/RecordFilters.tsx'
import RecordItem from '../records/RecordItem.tsx'
import { useRecords, type RecordFilter } from '../records/queries.ts'

const NO_FILTER: RecordFilter = { from: '', to: '', categoryId: null }

export default function RecordsPage() {
  const { t, i18n } = useTranslation()
  const [filter, setFilter] = useState(NO_FILTER)
  const me = useMe()
  // 過去の記録のカテゴリ名を出すために、アーカイブ済みも取得する
  const categories = useCategories(true)
  const records = useRecords(filter)

  const error = [me, categories, records].find((query) => query.isError)?.error
  const loaded = me.data && categories.data && records.data

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-5">
      <h1 className="text-2xl font-bold">{t('nav.records')}</h1>
      {me.data && categories.data && (
        <AddRecord categories={categories.data} timezone={me.data.timezone} />
      )}
      <RecordFilters filter={filter} categories={categories.data ?? []} onChange={setFilter} />

      {error !== undefined && <ErrorMessage>{t(errorMessageKey(error))}</ErrorMessage>}
      {error === undefined && !loaded && <p className="text-muted">{t('records.loading')}</p>}
      {me.data && categories.data && records.data && (
        <RecordList
          records={records.data}
          categories={categories.data}
          timezone={me.data.timezone}
          locale={i18n.language}
        />
      )}
    </div>
  )
}

type ListProps = {
  records: NonNullable<ReturnType<typeof useRecords>['data']>
  categories: NonNullable<ReturnType<typeof useCategories>['data']>
  timezone: string
  locale: string
}

function RecordList({ records, categories, timezone, locale }: ListProps) {
  const { t } = useTranslation()
  if (records.length === 0) return <p className="text-muted">{t('records.empty')}</p>

  const active = categories.filter((category) => !category.is_archived)
  const byId = new Map(categories.map((category) => [category.id, category]))
  return (
    <div className="flex flex-col gap-5">
      {groupByLocalDate(records, timezone).map((group) => (
        <section key={group.date} aria-labelledby={`day-${group.date}`}>
          <h2 id={`day-${group.date}`} className="mb-2 text-sm font-bold text-muted">
            {DateTime.fromISO(group.date)
              .setLocale(locale)
              .toLocaleString({ year: 'numeric', month: 'long', day: 'numeric', weekday: 'short' })}
          </h2>
          <ul className="flex flex-col gap-3">
            {group.items.map((record) => (
              <RecordItem
                key={record.id}
                record={record}
                category={byId.get(record.category_id)}
                activeCategories={active}
                timezone={timezone}
              />
            ))}
          </ul>
        </section>
      ))}
    </div>
  )
}
