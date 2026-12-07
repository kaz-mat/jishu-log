import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'

import type { Category } from '../categories/queries.ts'
import { fromLocalInput } from '../lib/records.ts'
import { useCreateRecord } from './queries.ts'
import RecordForm from './RecordForm.tsx'

/** 手動登録のフォーム。選べるのは、アーカイブしていないカテゴリ。 */
export default function AddRecord({
  categories,
  timezone,
}: {
  categories: Category[]
  timezone: string
}) {
  const { t } = useTranslation()
  // 登録できたら、入力欄を空に戻すために作り直す
  const [formKey, setFormKey] = useState(0)
  const create = useCreateRecord()
  const active = categories.filter((category) => !category.is_archived)

  return (
    <section
      aria-label={t('records.addTitle')}
      className="rounded-2xl border border-line bg-panel p-5"
    >
      <h2 className="mb-4 text-base font-bold">{t('records.addTitle')}</h2>
      {active.length === 0 ? (
        <p className="text-sm text-muted">
          {t('records.noActiveCategory')}{' '}
          <Link to="/categories" className="font-semibold text-fg underline">
            {t('records.addCategory')}
          </Link>
        </p>
      ) : (
        <RecordForm
          key={formKey}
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
              { onSuccess: () => setFormKey((key) => key + 1) },
            )
          }}
        />
      )}
    </section>
  )
}
