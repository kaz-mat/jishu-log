import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

import { errorMessageKey } from '../api/errorMessage.ts'
import { clearToken } from '../auth/token.ts'
import { useMe } from '../auth/useMe.ts'
import ErrorMessage from '../components/ErrorMessage.tsx'
import { setLanguage, type Language } from '../i18n/index.ts'
import TimezoneForm from '../settings/TimezoneForm.tsx'
import { setTheme, useTheme, type Theme } from '../theme.ts'

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-4 rounded-2xl border border-line bg-panel p-5">
      <h2 className="text-base font-bold">{title}</h2>
      {children}
    </section>
  )
}

/** 選択肢のボタン。今の選択は aria-pressed で伝える。 */
function Choice<T extends string>({
  label,
  options,
  value,
  onSelect,
}: {
  label: string
  options: { value: T; label: string; lang?: string }[]
  value: string
  onSelect: (value: T) => void
}) {
  return (
    <div role="group" aria-label={label} className="flex flex-col gap-1.5">
      <span className="text-xs font-semibold text-muted">{label}</span>
      <div className="flex gap-2">
        {options.map((option) => {
          const selected = option.value === value
          return (
            <button
              key={option.value}
              type="button"
              lang={option.lang}
              aria-pressed={selected}
              onClick={() => onSelect(option.value)}
              className={`h-11 min-w-28 rounded-xl border px-4 text-sm font-semibold ${
                selected
                  ? 'border-accent bg-accent text-on-accent'
                  : 'border-line bg-raised'
              }`}
            >
              {option.label}
            </button>
          )
        })}
      </div>
    </div>
  )
}

export default function SettingsPage() {
  const { t, i18n } = useTranslation()
  const me = useMe()
  const theme = useTheme()

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-5">
      <h1 className="text-2xl font-bold">{t('nav.settings')}</h1>

      <Section title={t('settings.accountTitle')}>
        {me.isError && <ErrorMessage>{t(errorMessageKey(me.error))}</ErrorMessage>}
        {me.isPending && <p className="text-muted">{t('settings.loading')}</p>}
        {me.data && (
          <>
            <p className="flex flex-col gap-1.5">
              <span className="text-xs font-semibold text-muted">{t('auth.email')}</span>
              <span>{me.data.email}</span>
            </p>
            <TimezoneForm current={me.data.timezone} />
          </>
        )}
      </Section>

      <Section title={t('settings.displayTitle')}>
        <Choice<Language>
          label={t('settings.language')}
          value={i18n.language}
          onSelect={setLanguage}
          options={[
            { value: 'ja', label: '日本語', lang: 'ja' },
            { value: 'en', label: 'English', lang: 'en' },
          ]}
        />
        <Choice<Theme>
          label={t('settings.theme')}
          value={theme}
          onSelect={setTheme}
          options={[
            { value: 'light', label: t('settings.light') },
            { value: 'dark', label: t('settings.dark') },
          ]}
        />
      </Section>

      <button
        type="button"
        onClick={clearToken}
        className="h-11 self-start rounded-xl bg-danger-bg px-5 text-sm font-bold text-danger-fg"
      >
        {t('auth.logout')}
      </button>
    </div>
  )
}
