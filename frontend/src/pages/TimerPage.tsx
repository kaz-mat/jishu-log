import { useTranslation } from 'react-i18next'

import { errorMessageKey } from '../api/errorMessage.ts'
import { useMe } from '../auth/useMe.ts'
import { useCategories } from '../categories/queries.ts'
import ErrorMessage from '../components/ErrorMessage.tsx'
import { useSummary } from '../stats/queries.ts'
import TimerPanel from '../timer/TimerPanel.tsx'
import {
  useCurrentSession,
  useStartTimer,
  useStopTimer,
  useUpdateRunning,
} from '../timer/queries.ts'

/** 計測画面。ログインして最初に開く画面。 */
export default function TimerPage() {
  const { t } = useTranslation()
  const me = useMe()
  // アーカイブ済みも取得する。計測中のカテゴリがアーカイブ済みでも、名前を出すため
  const categories = useCategories(true)
  const current = useCurrentSession()
  const summary = useSummary()
  const start = useStartTimer()
  const stop = useStopTimer()
  const update = useUpdateRunning(current.data?.id ?? 0)

  const error = [me, categories, current].find((query) => query.isError)?.error
  const ready = me.data && categories.data && current.data !== undefined

  return (
    <section className="flex flex-1 flex-col items-center justify-center gap-6 rounded-3xl border border-line bg-linear-to-br from-glow to-panel p-6 md:p-10">
      <h1 className="sr-only">{t('nav.timer')}</h1>
      {error !== undefined && <ErrorMessage>{t(errorMessageKey(error))}</ErrorMessage>}
      {error === undefined && !ready && <p className="text-muted">{t('timer.loading')}</p>}
      {ready && (
        <TimerPanel
          // 計測の開始と停止で作り直し、メモの入力欄を、その記録のものにする
          key={current.data?.id ?? 'idle'}
          categories={categories.data}
          running={current.data}
          summary={summary.data}
          timezone={me.data.timezone}
          start={start}
          stop={stop}
          update={update}
        />
      )}
    </section>
  )
}
