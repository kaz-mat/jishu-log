import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'

import { useMe } from '../auth/useMe.ts'
import { useCategories } from '../categories/queries.ts'
import Dialog from '../components/Dialog.tsx'
import { fromLocalInput } from '../lib/records.ts'
import { useCreateRecord } from './queries.ts'
import RecordForm from './RecordForm.tsx'

/** 手動登録のダイアログ。選べるのは、アーカイブしていないカテゴリ。登録できたら閉じる。 */
export default function AddRecordDialog({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation()
  const me = useMe()
  const categories = useCategories(true)
  const create = useCreateRecord()
  const timezone = me.data?.timezone
  const active = categories.data?.filter((category) => !category.is_archived)

  return (
    <Dialog title={t('records.addTitle')} onClose={onClose}>
      {active === undefined || timezone === undefined ? (
        <p className="text-muted">{t('records.loading')}</p>
      ) : active.length === 0 ? (
        <p className="text-sm text-muted">
          {t('records.noActiveCategory')}{' '}
          <Link to="/categories" className="font-semibold text-fg underline">
            {t('records.addCategory')}
          </Link>
        </p>
      ) : (
        <RecordForm
          categories={active}
          initial={{ categoryId: null, start: '', end: '', note: '' }}
          timezone={timezone}
          submitLabel={t('records.add')}
          pending={create.isPending}
          error={create.error}
          hasError={create.isError}
          onSubmit={(values) => {
            const startedAt = fromLocalInput(values.start, timezone)
            const endedAt = fromLocalInput(values.end, timezone)
            // 入力の確認を通っているので、ここでは必ず値がある
            if (values.categoryId === null || startedAt === null || endedAt === null) return
            create.mutate(
              {
                category_id: values.categoryId,
                started_at: startedAt,
                ended_at: endedAt,
                note: values.note === '' ? null : values.note,
              },
              { onSuccess: onClose },
            )
          }}
          onCancel={onClose}
        />
      )}
    </Dialog>
  )
}
