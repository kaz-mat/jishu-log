import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { errorMessageKey } from '../api/errorMessage.ts'
import ErrorMessage from '../components/ErrorMessage.tsx'
import TextField from '../components/TextField.tsx'
import { validateCategory, type CategoryFieldErrors, type CategoryValues } from './validate.ts'

type Props = {
  initial: CategoryValues
  submitLabel: string
  pending: boolean
  error: unknown
  hasError: boolean
  onSubmit: (values: CategoryValues) => void
  onCancel?: () => void
}

/** カテゴリの追加と編集で共通の入力欄。 */
export default function CategoryForm({
  initial,
  submitLabel,
  pending,
  error,
  hasError,
  onSubmit,
  onCancel,
}: Props) {
  const { t } = useTranslation()
  const [values, setValues] = useState(initial)
  const [fieldErrors, setFieldErrors] = useState<CategoryFieldErrors>({})

  function set(field: keyof CategoryValues, value: string) {
    setValues((current) => ({ ...current, [field]: value }))
  }

  return (
    <form
      noValidate
      className="flex flex-wrap items-start gap-3"
      onSubmit={(event) => {
        event.preventDefault()
        const errors = validateCategory(values)
        setFieldErrors(errors)
        if (Object.keys(errors).length === 0) onSubmit(values)
      }}
    >
      <div className="min-w-44 flex-1 basis-44">
        <TextField
          label={t('categories.name')}
          value={values.name}
          onChange={(event) => set('name', event.target.value)}
          error={fieldErrors.name && t(fieldErrors.name)}
        />
      </div>
      <div className="min-w-60 flex-2 basis-60">
        <TextField
          label={t('categories.description')}
          value={values.description}
          onChange={(event) => set('description', event.target.value)}
          error={fieldErrors.description && t(fieldErrors.description)}
        />
      </div>
      <label className="flex flex-col gap-1.5 text-xs font-semibold text-muted">
        {t('categories.color')}
        <input
          type="color"
          value={values.color}
          onChange={(event) => set('color', event.target.value)}
          className="h-11 w-16 cursor-pointer rounded-xl border border-line bg-bg p-1"
        />
      </label>
      <div className="flex gap-2 self-end">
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
