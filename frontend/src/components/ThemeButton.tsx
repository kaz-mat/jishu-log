import { MoonIcon, SunIcon } from 'lucide-react'
import { useTranslation } from 'react-i18next'

import { setTheme, useTheme } from '../theme.ts'

/** ダークのときは太陽（ライトへ）、ライトのときは月（ダークへ）を表示する。 */
export default function ThemeButton() {
  const { t } = useTranslation()
  const isDark = useTheme() === 'dark'
  const label = isDark ? t('theme.toLight') : t('theme.toDark')

  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      onClick={() => setTheme(isDark ? 'light' : 'dark')}
      className="inline-flex size-11 items-center justify-center rounded-xl border border-line bg-raised"
    >
      {isDark ? <SunIcon size={20} aria-hidden="true" /> : <MoonIcon size={20} aria-hidden="true" />}
    </button>
  )
}
