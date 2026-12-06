import { ChartColumnIcon, ListIcon, SettingsIcon, TagIcon, TimerIcon } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { NavLink, Outlet } from 'react-router'

import { errorMessageKey } from '../api/errorMessage.ts'
import { useMe } from '../auth/useMe.ts'
import ErrorMessage from '../components/ErrorMessage.tsx'
import LanguageButton from '../components/LanguageButton.tsx'
import ThemeButton from '../components/ThemeButton.tsx'

const LINKS = [
  { to: '/', label: 'nav.timer', shortLabel: 'nav.timer', Icon: TimerIcon },
  { to: '/dashboard', label: 'nav.dashboard', shortLabel: 'nav.dashboardShort', Icon: ChartColumnIcon },
  { to: '/records', label: 'nav.records', shortLabel: 'nav.records', Icon: ListIcon },
  { to: '/categories', label: 'nav.categories', shortLabel: 'nav.categories', Icon: TagIcon },
  { to: '/settings', label: 'nav.settings', shortLabel: 'nav.settings', Icon: SettingsIcon },
] as const

/** ログイン後の画面の枠。PC では上に、スマートフォンでは下にメニューを置く。 */
export default function AppLayout() {
  const { t } = useTranslation()
  // 開いた時点で自分の情報を取得し、期限切れのトークンはここで分かる
  const me = useMe()

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="flex items-center gap-4 border-b border-line px-4 py-3 md:px-7">
        <strong className="text-xl tracking-wide">Jishu</strong>
        <nav aria-label={t('nav.label')} className="hidden gap-1 md:flex">
          {LINKS.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              end
              className={({ isActive }) =>
                `flex h-11 items-center rounded-xl px-3.5 text-sm font-semibold ${
                  isActive ? 'bg-raised text-fg' : 'text-muted hover:text-fg'
                }`
              }
            >
              {t(link.label)}
            </NavLink>
          ))}
        </nav>
        <div className="ml-auto flex gap-2">
          <LanguageButton />
          <ThemeButton />
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col p-4 md:p-7">
        {me.isError && (
          <div className="mb-4">
            <ErrorMessage>{t(errorMessageKey(me.error))}</ErrorMessage>
          </div>
        )}
        <Outlet />
      </main>

      <nav
        aria-label={t('nav.label')}
        className="sticky bottom-0 flex border-t border-line bg-panel md:hidden"
      >
        {LINKS.map(({ Icon, ...link }) => (
          <NavLink
            key={link.to}
            to={link.to}
            end
            className={({ isActive }) =>
              `flex h-14 flex-1 flex-col items-center justify-center gap-1 text-[11px] font-bold ${
                isActive ? 'text-accent' : 'text-muted'
              }`
            }
          >
            <Icon size={20} aria-hidden="true" />
            {t(link.shortLabel)}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}
