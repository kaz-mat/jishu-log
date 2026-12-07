import { useTranslation } from 'react-i18next'

import type { Category } from '../categories/queries.ts'
import { durationMinutes, formatTimeRange } from '../lib/records.ts'
import { formatMinutes } from '../lib/time.ts'
import type { StudySession } from '../timer/queries.ts'

type Props = { record: StudySession; category: Category | undefined; timezone: string }

/** 一覧の1件。 */
export default function RecordItem({ record, category, timezone }: Props) {
  const { t } = useTranslation()
  const running = record.ended_at === null

  return (
    <li className="flex flex-wrap items-center gap-3.5 rounded-2xl border border-line bg-panel p-4">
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
          {formatTimeRange(record.started_at, record.ended_at, timezone)}
          {record.ended_at !== null &&
            `（${formatMinutes(durationMinutes(record.started_at, record.ended_at))}）`}
        </p>
        {record.note && <p className="mt-1 whitespace-pre-line text-sm">{record.note}</p>}
      </div>
    </li>
  )
}
