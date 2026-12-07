import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { errorMessageKey } from '../api/errorMessage.ts'
import type { Category } from '../categories/queries.ts'
import ErrorMessage from '../components/ErrorMessage.tsx'
import TextField from '../components/TextField.tsx'
import { validateRecord, type RecordFieldErrors, type RecordValues } from './validate.ts'

type Props = {
  /** 選べるカテゴリ */
  categories: Category[]
  initial: RecordValues
  timezone: string
  submitLabel: string
  pending: boolean
  error: unknown
  hasError: boolean
  onSubmit: (values: RecordValues) => void
  onCancel?: () => void
}

/** 記録の手動登録と修正で共通の入力欄。日時は、ユーザーのタイムゾーンの時刻として入力する。 */
export default function RecordForm({
  categories,
  initial,
  timezone,
  submitLabel,
  pending,
  error,
  hasError,
  onSubmit,
  onCancel,
}: Props) {
  const { t } = useTranslation()
  const [values, setValues] = useState(initial)
  const [fieldErrors, setFieldErrors] = useState<RecordFieldErrors>({})
  const categoryId = useId()
  const noteId = useId()

  function set<K extends keyof RecordValues>(field: K, value: RecordValues[K]) {
    setValues((current) => ({ ...current, [field]: value }))
  }

  return (
    <form
      noValidate
      className="flex flex-wrap items-start gap-3"
      onSubmit={(event) => {
        event.preventDefault()
        const errors = validateRecord(values, timezone, Date.now())
        setFieldErrors(errors)
        if (Object.keys(errors).length === 0) onSubmit(values)
      }}
    >
      <div className="flex min-w-44 flex-1 basis-44 flex-col gap-1.5">
        <label htmlFor={categoryId} className="text-xs font-semibold text-muted">
          {t('records.category')}
        </label>
        <select
          id={categoryId}
          value={values.categoryId ?? ''}
          onChange={(event) =>
            set('categoryId', event.target.value === '' ? null : Number(event.target.value))
          }
          aria-invalid={fieldErrors.category ? true : undefined}
          className="h-11 rounded-xl border border-line bg-bg px-3 text-base aria-invalid:border-danger-fg"
        >
          <option value="" />
          {categories.map((category) => (
            <option key={category.id} value={category.id}>
              {category.is_archived
                ? `${category.name}（${t('categories.archivedBadge')}）`
                : category.name}
            </option>
          ))}
        </select>
        {fieldErrors.category && (
          <p className="text-xs text-danger-fg">{t(fieldErrors.category)}</p>
        )}
      </div>
      <div className="min-w-48 flex-1 basis-48">
        <TextField
          type="datetime-local"
          label={t('records.start')}
          value={values.start}
          onChange={(event) => set('start', event.target.value)}
          error={fieldErrors.start && t(fieldErrors.start)}
        />
      </div>
      <div className="min-w-48 flex-1 basis-48">
        <TextField
          type="datetime-local"
          label={t('records.end')}
          value={values.end}
          onChange={(event) => set('end', event.target.value)}
          error={fieldErrors.end && t(fieldErrors.end)}
        />
      </div>
      <div className="flex basis-full flex-col gap-1.5">
        <label htmlFor={noteId} className="text-xs font-semibold text-muted">
          {t('records.note')}
        </label>
        <textarea
          id={noteId}
          rows={2}
          value={values.note}
          onChange={(event) => set('note', event.target.value)}
          aria-invalid={fieldErrors.note ? true : undefined}
          className="rounded-xl border border-line bg-bg px-3 py-2 text-base aria-invalid:border-danger-fg"
        />
        {fieldErrors.note && <p className="text-xs text-danger-fg">{t(fieldErrors.note)}</p>}
      </div>
      <div className="flex gap-2">
        <button
          type="submit"
          disabled={pending}
          className="h-11 rounded-xl bg-accent px-5 text-sm font-bold text-on-accent disabled:opacity-60"
        >
          {submitLabel}
        </button>
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="h-11 rounded-xl border border-line bg-raised px-4 text-sm font-semibold"
          >
            {t('categories.cancel')}
          </button>
        )}
      </div>
      {hasError && (
        <div className="basis-full">
          <ErrorMessage>{t(errorMessageKey(error))}</ErrorMessage>
        </div>
      )}
    </form>
  )
}
