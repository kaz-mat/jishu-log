import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'

import { errorMessageKey } from '../api/errorMessage.ts'
import { useMe } from '../auth/useMe.ts'
import { useCategories } from '../categories/queries.ts'
import Dialog from '../components/Dialog.tsx'
import ErrorMessage from '../components/ErrorMessage.tsx'
import { formatTimeRange, toLocalInput } from '../lib/records.ts'
import type { StudySession } from '../timer/queries.ts'
import { useDeleteRecord, useUpdateRecord } from './queries.ts'
import RecordForm from './RecordForm.tsx'
import { selectableCategories } from './selectable.ts'
import { buildRecordUpdate } from './update.ts'

const DELETE_BUTTON = 'h-11 rounded-xl bg-danger-bg px-4 text-sm font-bold text-danger-fg'

/** 記録の修正と削除のダイアログ。計測中の記録は、計測画面で変更するので、削除だけできる。 */
export default function EditRecordDialog({
  record,
  onClose,
}: {
  record: StudySession
  onClose: () => void
}) {
  const { t } = useTranslation()
  const me = useMe()
  const categories = useCategories(true)
  const update = useUpdateRecord(record.id)
  const remove = useDeleteRecord(record.id)
  const timezone = me.data?.timezone
  const category = categories.data?.find((item) => item.id === record.category_id)
  const endedAt = record.ended_at

  function confirmDelete() {
    if (timezone === undefined) return
    const message = t('records.deleteConfirm', {
      name: category?.name ?? '—',
      range: formatTimeRange(record.started_at, endedAt, timezone),
    })
    if (window.confirm(message)) remove.mutate(undefined, { onSuccess: onClose })
  }

  return (
    <Dialog title={t('records.editTitle')} onClose={onClose}>
      {timezone === undefined || categories.data === undefined ? (
        <p className="text-muted">{t('records.loading')}</p>
      ) : (
        <>
          {endedAt === null ? (
            <div className="flex flex-col gap-3">
              <p className="font-bold">
                {category?.name ?? '—'}{' '}
                <span className="rounded-full bg-accent px-2 py-0.5 text-xs font-semibold text-on-accent">
                  {t('records.running')}
                </span>
              </p>
              <p className="text-sm text-muted">
                {formatTimeRange(record.started_at, null, timezone)}
              </p>
              <Link to="/" className="text-sm font-semibold underline">
                {t('records.editOnTimer')}
              </Link>
            </div>
          ) : (
            <RecordForm
              categories={selectableCategories(
                category,
                categories.data.filter((item) => !item.is_archived),
              )}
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
              onSubmit={(values) => {
                const body = buildRecordUpdate({ ...record, ended_at: endedAt }, values, timezone)
                if (Object.keys(body).length === 0) return onClose()
                update.mutate(body, { onSuccess: onClose })
              }}
              onCancel={onClose}
            />
          )}
          <div className="flex flex-col gap-3 border-t border-line pt-4">
            <button
              type="button"
              className={`${DELETE_BUTTON} self-start`}
              disabled={remove.isPending}
              onClick={confirmDelete}
            >
              {t('categories.delete')}
            </button>
            {remove.isError && <ErrorMessage>{t(errorMessageKey(remove.error))}</ErrorMessage>}
          </div>
        </>
      )}
    </Dialog>
  )
}
