import { useTranslation } from 'react-i18next'

import { clearToken } from '../auth/token.ts'
import PlaceholderPage from './PlaceholderPage.tsx'

/** 設定画面。今はログアウトだけで、他の設定は後の手順で作る。 */
export default function SettingsPage() {
  const { t } = useTranslation()

  return (
    <>
      <PlaceholderPage page="settings" />
      <button
        type="button"
        onClick={clearToken}
        className="mt-4 h-11 self-start rounded-xl bg-danger-bg px-5 text-sm font-bold text-danger-fg"
      >
        {t('auth.logout')}
      </button>
    </>
  )
}
