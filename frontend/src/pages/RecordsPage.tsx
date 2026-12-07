import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useSearchParams } from 'react-router'

import AddRecordDialog from '../records/AddRecordDialog.tsx'
import { useMediaQuery } from '../lib/useMediaQuery.ts'
import RecordListView from '../records/RecordListView.tsx'
import WeekView from '../records/WeekView.tsx'

type View = 'week' | 'list'

/** 記録の画面。一覧と週表示を切り替える。選んだ表示は URL（?view=list）に入れる。 */
export default function RecordsPage() {
  const { t } = useTranslation()
  const [params, setParams] = useSearchParams()
  const [adding, setAdding] = useState(false)
  // 週表示は、狭い画面では1日ずつ表示するので、ボタンの文言もそれに合わせる（WeekView と同じ幅）
  const compact = !useMediaQuery('(min-width: 768px)')
  // 初めに開くのは週表示
  const view: View = params.get('view') === 'list' ? 'list' : 'week'
  const options: { value: View; label: string }[] = [
    { value: 'list', label: t('records.viewList') },
    { value: 'week', label: t(compact ? 'records.viewDay' : 'records.viewWeek') },
  ]

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="flex-1 text-2xl font-bold">{t('nav.records')}</h1>
        <div role="group" aria-label={t('records.viewLabel')} className="flex gap-2">
          {options.map((option) => (
            <button
              key={option.value}
              type="button"
              aria-pressed={view === option.value}
              onClick={() => setParams(option.value === 'week' ? {} : { view: option.value })}
              className={`h-11 rounded-xl px-4 text-sm font-semibold ${
                view === option.value ? 'bg-raised text-fg' : 'text-muted hover:text-fg'
              }`}
            >
              {option.label}
            </button>
          ))}
        </div>
        <button
          type="button"
          onClick={() => setAdding(true)}
          className="h-11 rounded-xl bg-accent px-5 text-sm font-bold text-on-accent"
        >
          {t('records.addButton')}
        </button>
      </div>
      {adding && <AddRecordDialog onClose={() => setAdding(false)} />}
      {view === 'week' ? <WeekView /> : <RecordListView />}
    </div>
  )
}
