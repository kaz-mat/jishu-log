import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

import { errorMessageKey } from '../api/errorMessage.ts'
import { useMe } from '../auth/useMe.ts'
import ErrorMessage from '../components/ErrorMessage.tsx'
import CategoryDonut from '../dashboard/CategoryDonut.tsx'
import DailyChart from '../dashboard/DailyChart.tsx'
import SummaryCards from '../dashboard/SummaryCards.tsx'
import { useByCategory, useDaily, useSummary } from '../stats/queries.ts'
import { useCurrentSession } from '../timer/queries.ts'

function Panel({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="min-w-0 rounded-2xl border border-line bg-panel p-6">
      <h2 className="mb-5 text-base font-bold">{title}</h2>
      {children}
    </section>
  )
}

export default function DashboardPage() {
  const { t } = useTranslation()
  const me = useMe()
  const summary = useSummary()
  const daily = useDaily()
  const byCategory = useByCategory()
  const current = useCurrentSession()

  const error = [me, summary, daily, byCategory, current].find((query) => query.isError)?.error

  return (
    <div className="flex flex-col gap-5">
      <h1 className="text-2xl font-bold">{t('nav.dashboard')}</h1>
      {error !== undefined && <ErrorMessage>{t(errorMessageKey(error))}</ErrorMessage>}
      {error === undefined && !(me.data && summary.data && current.data !== undefined) && (
        <p className="text-muted">{t('dashboard.loading')}</p>
      )}
      {me.data && summary.data && current.data !== undefined && (
        <SummaryCards summary={summary.data} running={current.data} timezone={me.data.timezone} />
      )}
      <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <Panel title={t('dashboard.dailyTitle')}>
          {daily.data && <DailyChart days={daily.data.days} />}
        </Panel>
        <Panel title={t('dashboard.categoryTitle')}>
          {byCategory.data && <CategoryDonut stats={byCategory.data} />}
        </Panel>
      </div>
    </div>
  )
}
