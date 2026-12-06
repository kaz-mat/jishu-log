import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

import type { components } from '../api/schema'
import { formatMinutes, localDate, runningMinutesToday } from '../lib/time.ts'
import { useNow } from '../timer/useNow.ts'
import type { StudySession } from '../timer/queries.ts'

type Summary = components['schemas']['SummaryStats']

function Card({ title, value, note }: { title: string; value: string; note: ReactNode }) {
  return (
    <div className="rounded-2xl border border-line bg-panel p-6">
      <p className="text-sm text-muted">{title}</p>
      <p className="my-1.5 text-4xl font-extrabold">{value}</p>
      <p className="min-h-5 text-sm text-muted">{note}</p>
    </div>
  )
}

type Props = { summary: Summary; running: StudySession | null; timezone: string }

/** カード3枚。集計に計測中の記録は含まれないので、今日の分には、経過した分を足す。 */
export default function SummaryCards({ summary, running, timezone }: Props) {
  const { t } = useTranslation()
  // 1分ごとの表示なので、時刻の更新はこの部品の中だけにして、グラフは描き直さない
  const now = useNow(running !== null)
  // range.to は、API が PostgreSQL で判定した「今日」
  const today = summary.range.to
  const runningMinutes = running ? runningMinutesToday(running.started_at, now, today, timezone) : 0
  const startedToday = running !== null && localDate(running.started_at, timezone) === today
  const todayMinutes = summary.today_minutes + runningMinutes

  return (
    <div className="grid gap-4 sm:grid-cols-3">
      <Card
        title={t('dashboard.today')}
        value={formatMinutes(todayMinutes)}
        note={startedToday && t('dashboard.includesRunning', { time: formatMinutes(runningMinutes) })}
      />
      <Card
        title={t('dashboard.week')}
        value={formatMinutes(summary.range_total_minutes)}
        note={t('dashboard.average', { time: formatMinutes(summary.daily_average_minutes) })}
      />
      <Card
        title={t('dashboard.streak')}
        value={t('timer.streakDays', { count: summary.streak_days })}
        note={t(todayMinutes > 0 ? 'dashboard.studiedToday' : 'dashboard.notYetToday')}
      />
    </div>
  )
}
