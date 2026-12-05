import { useTranslation } from 'react-i18next'

import type { Translation } from '../i18n/ja.ts'

type Page = Exclude<keyof Translation['nav'], 'label' | 'dashboardShort'>

/** まだ作っていない画面の仮の表示。手順ごとに本物の画面へ置き換える。 */
export default function PlaceholderPage({ page }: { page: Page }) {
  const { t } = useTranslation()

  return (
    <>
      <h1 className="text-2xl font-bold">{t(`nav.${page}`)}</h1>
      <p className="mt-4 rounded-2xl border border-line bg-panel p-6 text-muted">
        {t('common.comingSoon')}
      </p>
    </>
  )
}
