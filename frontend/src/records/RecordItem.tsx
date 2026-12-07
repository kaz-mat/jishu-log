import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'

import { errorMessageKey } from '../api/errorMessage.ts'
import type { Category } from '../categories/queries.ts'
import ErrorMessage from '../components/ErrorMessage.tsx'
import { durationMinutes, formatTimeRange, toLocalInput } from '../lib/records.ts'
import { formatMinutes } from '../lib/time.ts'
import type { StudySession } from '../timer/queries.ts'
import { useDeleteRecord, useUpdateRecord } from './queries.ts'
import RecordForm from './RecordForm.tsx'
import { buildRecordUpdate } from './update.ts'
import type { RecordValues } from './validate.ts'

type Props = {
  record: StudySession
  category: Category | undefined
  /** 修正で選べるカテゴリ（アーカイブしていないもの） */
  activeCategories: Category[]
  timezone: string
}

const BUTTON = 'h-11 rounded-xl border border-line bg-raised px-4 text-sm font-semibold'

/** 一覧の1件。修正は、その場で入力欄に切り替える。 */
export default function RecordItem({ record, category, activeCategories, timezone }: Props) {
  const { t } = useTranslation()
  const [editing, setEditing] = useState(false)
  const update = useUpdateRecord(record.id)
  const remove = useDeleteRecord(record.id)
  const failure = remove.isError ? remove.error : undefined
  const endedAt = record.ended_at
  const running = endedAt === null
  const range = formatTimeRange(record.started_at, endedAt, timezone)

  function save(values: RecordValues) {
    if (endedAt === null) return
    const body = buildRecordUpdate({ ...record, ended_at: endedAt }, values, timezone)
    if (Object.keys(body).length === 0) return setEditing(false)
    update.mutate(body, { onSuccess: () => setEditing(false) })
  }

  // 元のカテゴリがアーカイブ済みでも、その記録は修正できる
  const selectable =
    category?.is_archived && !activeCategories.includes(category)
      ? [category, ...activeCategories]
      : activeCategories

  return (
    <li className="rounded-2xl border border-line bg-panel p-4">
      {editing && endedAt !== null ? (
        <RecordForm
          categories={selectable}
          initial={{
            categoryId: record.category_id,
            start: toLocalInput(record.started_at, timezone),
            end: toLocalInput(endedAt, timezone),
            note: record.note ?? '',
          }}
          timezone={timezone}
          submitLabel={t('categories.save')}
          pending={update.isPending}
          error={update.error}
          hasError={update.isError}
          onSubmit={save}
          onCancel={() => {
            update.reset()
            setEditing(false)
          }}
        />
      ) : (
        <div className="flex flex-wrap items-center gap-3.5">
          <span
            aria-hidden="true"
            className="h-10 w-3.5 flex-none rounded-full"
            style={{ backgroundColor: category?.color ?? 'var(--color-line)' }}
          />
          <div className="min-w-48 flex-1">
            <p className="flex flex-wrap items-center gap-2 font-bold">
              {category?.name ?? '—'}
              {running && (
                <span className="rounded-full bg-accent px-2 py-0.5 text-xs font-semibold text-on-accent">
                  {t('records.running')}
                </span>
              )}
            </p>
            <p className="mt-0.5 text-sm text-muted">
              {range}
              {endedAt !== null &&
                `（${formatMinutes(durationMinutes(record.started_at, endedAt))}）`}
            </p>
            {record.note && <p className="mt-1 whitespace-pre-line text-sm">{record.note}</p>}
          </div>
          <div className="flex flex-wrap gap-2">
            {running ? (
              // 計測中の記録は、計測画面で変更する
              <Link to="/" className={`${BUTTON} inline-flex items-center`}>
                {t('records.editOnTimer')}
              </Link>
            ) : (
              <button type="button" className={BUTTON} onClick={() => setEditing(true)}>
                {t('categories.edit')}
              </button>
            )}
            <button
              type="button"
              className="h-11 rounded-xl bg-danger-bg px-4 text-sm font-bold text-danger-fg"
              disabled={remove.isPending}
              onClick={() => {
                const message = t('records.deleteConfirm', {
                  name: category?.name ?? '—',
                  range,
                })
                if (window.confirm(message)) remove.mutate()
              }}
            >
              {t('categories.delete')}
            </button>
          </div>
          {failure !== undefined && (
            <div className="basis-full">
              <ErrorMessage>{t(errorMessageKey(failure))}</ErrorMessage>
            </div>
          )}
        </div>
      )}
    </li>
  )
}
