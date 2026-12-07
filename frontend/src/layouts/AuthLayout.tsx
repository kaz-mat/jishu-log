import { Outlet } from 'react-router'

import LanguageButton from '../components/LanguageButton.tsx'

/** ログインと登録の画面の枠。テーマの設定にかかわらず、ライトで表示する。 */
export default function AuthLayout() {
  return (
    <div data-theme="light" className="flex min-h-dvh flex-col bg-bg p-4 text-fg">
      <div className="flex justify-end">
        <LanguageButton />
      </div>
      <main className="flex flex-1 flex-col items-center justify-center gap-6 py-8">
        <p className="text-3xl font-extrabold tracking-wide">Jishu</p>
        <div className="w-full max-w-sm rounded-2xl border border-line bg-panel p-6">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
