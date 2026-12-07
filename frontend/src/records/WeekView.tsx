import { ChevronLeftIcon, ChevronRightIcon } from 'lucide-react'
import { DateTime } from 'luxon'
import { useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { errorMessageKey } from '../api/errorMessage.ts'
import { useMe } from '../auth/useMe.ts'
import { useCategories } from '../categories/queries.ts'
import ErrorMessage from '../components/ErrorMessage.tsx'
import { useMediaQuery } from '../lib/useMediaQuery.ts'
import { addDays, layoutWeek, visibleDates, weekFetchRange } from '../lib/week.ts'
import { useSummary } from '../stats/queries.ts'
import { useNow } from '../timer/useNow.ts'
import { useRecords } from './queries.ts'
import EditRecordDialog from './EditRecordDialog.tsx'
import WeekGrid from './WeekGrid.tsx'

const NAV_BUTTON = 'h-11 rounded-xl border border-line bg-raised px-4 text-sm font-semibold'

/** 週表示：週の移動と、その週の記録のグリッド。 */
export default function WeekView() {
  const { t, i18n } = useTranslation()
  const me = useMe()
  const categories = useCategories(true)
  // 「今日」は、集計と同じく、API が PostgreSQL で判定した値を使う
  const summary = useSummary()
  const today = summary.data?.range.to
  // md（768px）以上は週、それより狭いスマートフォンは1日ずつ表示する
  const wide = useMediaQuery('(min-width: 768px)')
  const compact = !wide
  // 表示している日（週表示は、その日を含む週）。null は今日
  const [shownDate, setShownDate] = useState<string | null>(null)
  // 選んだ記録（修正のダイアログを開いている）
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const anchor = shownDate ?? today
  const dates = useMemo(() => (anchor ? visibleDates(anchor, compact) : []), [anchor, compact])
  const range = anchor ? weekFetchRange(dates) : { from: '', to: '' }
  const records = useRecords({ ...range, categoryId: null }, anchor !== undefined)
  // 計測中の帯を伸ばすために、30秒ごとに描き直す
  const now = useNow(true, 30_000)

  const error = [me, categories, summary, records].find((query) => query.isError)?.error
  const timezone = me.data?.timezone

  const segments = useMemo(
    () => (records.data && timezone ? layoutWeek(records.data, dates, timezone, now) : []),
    [records.data, dates, timezone, now],
  )
  const categoryOf = useMemo(() => {
    const byId = new Map(categories.data?.map((category) => [category.id, category]))
    const byRecord = new Map(records.data?.map((record) => [record.id, record.category_id]))
    return (recordId: number) => byId.get(byRecord.get(recordId) ?? -1)
  }, [categories.data, records.data])

  const selected = records.data?.find((record) => record.id === selectedId)

  if (error !== undefined) return <ErrorMessage>{t(errorMessageKey(error))}</ErrorMessage>
  if (!anchor || !today || !timezone || !categories.data) {
    return <p className="text-muted">{t('records.loading')}</p>
  }

  // PC は1週間、スマートフォンは1日ずつ移る
  const step = compact ? 1 : 7
  const first = DateTime.fromISO(dates[0] ?? anchor).setLocale(i18n.language)
  const last = DateTime.fromISO(dates[dates.length - 1] ?? anchor)
  const label = compact
    ? first.toFormat('yyyy/M/d (ccc)')
    : `${first.toFormat('yyyy/M/d')} – ${last.toFormat('M/d')}`
  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center gap-2">
        <button type="button" className={NAV_BUTTON} onClick={() => setShownDate(null)}>
          {t(compact ? 'records.today' : 'records.thisWeek')}
        </button>
        <button
          type="button"
          aria-label={t(compact ? 'records.prevDay' : 'records.prevWeek')}
          title={t(compact ? 'records.prevDay' : 'records.prevWeek')}
          className={`${NAV_BUTTON} px-3`}
          onClick={() => setShownDate(addDays(anchor, -step))}
        >
          <ChevronLeftIcon size={18} aria-hidden="true" />
        </button>
        <p className="flex-1 text-center text-base font-bold" aria-live="polite">
          {label}
        </p>
        <button
          type="button"
          aria-label={t(compact ? 'records.nextDay' : 'records.nextWeek')}
          title={t(compact ? 'records.nextDay' : 'records.nextWeek')}
          className={`${NAV_BUTTON} px-3`}
          onClick={() => setShownDate(addDays(anchor, step))}
        >
          <ChevronRightIcon size={18} aria-hidden="true" />
        </button>
      </div>
      <WeekGrid
        dates={dates}
        today={today}
        segments={segments}
        categoryOf={categoryOf}
        locale={i18n.language}
        onSelect={setSelectedId}
      />
      {selected && <EditRecordDialog record={selected} onClose={() => setSelectedId(null)} />}
    </div>
  )
}
