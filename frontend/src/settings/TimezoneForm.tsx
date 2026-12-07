import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { errorMessageKey } from '../api/errorMessage.ts'
import { ApiError } from '../api/errors.ts'
import ErrorMessage from '../components/ErrorMessage.tsx'
import { browserTimezones, timezoneOptions } from '../lib/timezones.ts'
import { useUpdateTimezone } from './queries.ts'

/** タイムゾーンの変更。名前を入力して、候補から選べる。 */
export default function TimezoneForm({ current }: { current: string }) {
  const { t } = useTranslation()
  const [value, setValue] = useState(current)
  const [required, setRequired] = useState(false)
  const update = useUpdateTimezone()
  const inputId = useId()
  const listId = useId()
  const hintId = useId()

  // この画面で422になる入力は、タイムゾーンだけ
  const failure =
    update.error instanceof ApiError && update.error.status === 422
      ? 'settings.timezoneInvalid'
      : update.isError
        ? errorMessageKey(update.error)
        : undefined

  return (
    <form
      noValidate
      className="flex flex-col gap-3"
      onSubmit={(event) => {
        event.preventDefault()
        const timezone = value.trim()
        setRequired(timezone === '')
        if (timezone === '') return
        update.mutate(timezone, { onSuccess: () => setValue(timezone) })
      }}
    >
      <div className="flex flex-wrap items-end gap-3">
        <div className="flex min-w-60 flex-1 flex-col gap-1.5">
          <label htmlFor={inputId} className="text-xs font-semibold text-muted">
            {t('settings.timezone')}
          </label>
          <input
            id={inputId}
            list={listId}
            value={value}
            onChange={(event) => {
              setValue(event.target.value)
              update.reset()
            }}
            autoCapitalize="off"
            autoCorrect="off"
            spellCheck={false}
            aria-invalid={required ? true : undefined}
            aria-describedby={hintId}
            className="h-11 rounded-xl border border-line bg-bg px-3 text-base aria-invalid:border-danger-fg"
          />
          <datalist id={listId}>
            {timezoneOptions(browserTimezones(), current).map((name) => (
              <option key={name} value={name} />
            ))}
          </datalist>
        </div>
        <button
          type="submit"
          disabled={update.isPending}
          className="h-11 rounded-xl bg-accent px-5 text-sm font-bold text-on-accent disabled:opacity-60"
        >
          {t('categories.save')}
        </button>
      </div>
      <p id={hintId} className="text-xs text-muted">
        {required ? (
          <span className="text-danger-fg">{t('settings.timezoneRequired')}</span>
        ) : (
          t('settings.timezoneHint')
        )}
      </p>
      {failure !== undefined && <ErrorMessage>{t(failure)}</ErrorMessage>}
      {update.isSuccess && (
        <p role="status" className="text-sm font-semibold">
          {t('settings.saved')}
        </p>
      )}
    </form>
  )
}
