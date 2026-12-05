import { useTranslation } from 'react-i18next'

import { setLanguage } from '../i18n/index.ts'

/** 切り替え先の言語を、その言語の名前で表示する。 */
export default function LanguageButton() {
  const { i18n } = useTranslation()
  const next = i18n.language === 'ja' ? 'en' : 'ja'

  return (
    <button
      type="button"
      lang={next}
      onClick={() => setLanguage(next)}
      className="h-11 rounded-xl border border-line bg-raised px-4 text-sm font-semibold"
    >
      {next === 'ja' ? '日本語' : 'English'}
    </button>
  )
}
