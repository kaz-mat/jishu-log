import { DateTime } from 'luxon'
import { useEffect, useRef } from 'react'
import { useTranslation } from 'react-i18next'

import type { Category } from '../categories/queries.ts'
import { readableTextColor } from '../lib/color.ts'
import type { WeekSegment } from '../lib/week.ts'

// 1時間の高さ（px）。0〜24時で768px になる
const HOUR_PX = 32
const GRID_HEIGHT = 24 * HOUR_PX
// 開いたときに、先頭に表示する時刻
const INITIAL_HOUR = 6
// 目盛りの文字が、固定の見出しに隠れないための余白（px）
const LABEL_MARGIN_PX = 8
// 短い記録も見えて、選べるように、帯の高さの最小値（px）
const MIN_BAR_PX = 14

type Props = {
  dates: string[]
  today: string
  segments: WeekSegment[]
  categoryOf: (recordId: number) => Category | undefined
  locale: string
  onSelect: (recordId: number) => void
}

/** 月曜始まりの週のグリッド。縦は0〜24時で、記録を帯で表す。 */
export default function WeekGrid({
  dates,
  today,
  segments,
  categoryOf,
  locale,
  onSelect,
}: Props) {
  const { t } = useTranslation()
  const scrollRef = useRef<HTMLDivElement>(null)

  // 開いたときだけ、6時の位置までスクロールする（週を移っても、位置は保つ）
  useEffect(() => {
    if (scrollRef.current) scrollRef.current.scrollTop = INITIAL_HOUR * HOUR_PX - LABEL_MARGIN_PX
  }, [])

  return (
    <div
      role="region"
      aria-label={t('records.weekTitle')}
      className="overflow-hidden rounded-2xl border border-line bg-panel"
    >
      <div ref={scrollRef} className="h-[min(70vh,36rem)] overflow-y-auto">
        <div
          className="grid"
          // 時刻の列と、日の列（PC は7日、スマートフォンは1日）
          style={{ gridTemplateColumns: `3.5rem repeat(${dates.length}, minmax(0, 1fr))` }}
        >
          <div className="sticky top-0 z-10 border-b border-line bg-panel" />
          {dates.map((date) => (
            <div
              key={date}
              className={`sticky top-0 z-10 border-b border-l border-line bg-panel px-1 py-3 text-center text-sm font-bold ${
                date === today ? 'text-accent' : ''
              }`}
            >
              {DateTime.fromISO(date).setLocale(locale).toFormat('ccc M/d')}
            </div>
          ))}

          <div className="relative" style={{ height: GRID_HEIGHT }} aria-hidden="true">
            {Array.from({ length: 12 }, (_, index) => index * 2).map((hour) =>
              hour === 0 ? null : (
                <span
                  key={hour}
                  className="absolute right-2 -translate-y-1/2 text-xs text-muted"
                  style={{ top: hour * HOUR_PX }}
                >
                  {hour}:00
                </span>
              ),
            )}
          </div>
          {dates.map((date) => (
            <div
              key={date}
              className={`relative border-l border-line ${date === today ? 'bg-accent/10' : ''}`}
              style={{
                height: GRID_HEIGHT,
                // 1時間ごとの横線
                backgroundImage:
                  'linear-gradient(to bottom, var(--color-line) 1px, transparent 1px)',
                backgroundSize: `100% ${HOUR_PX}px`,
              }}
            >
              {segments
                .filter((segment) => segment.date === date)
                .map((segment) => {
                  const category = categoryOf(segment.id)
                  const color = category?.color ?? '#94a3b8'
                  const top = (segment.startMinute / 60) * HOUR_PX
                  const height = Math.max(
                    ((segment.endMinute - segment.startMinute) / 60) * HOUR_PX,
                    MIN_BAR_PX,
                  )
                  // 0時で分けた側は、角を丸めず、続いていることが分かるようにする
                  const topRadius = segment.continuesFromPrevious ? 0 : 6
                  const bottomRadius = segment.continuesToNext ? 0 : 6
                  return (
                    <button
                      type="button"
                      key={`${segment.id}-${segment.date}`}
                      title={category?.name}
                      onClick={() => onSelect(segment.id)}
                      className={`absolute inset-x-1 cursor-pointer overflow-hidden px-1.5 py-px text-left text-[11px] leading-tight font-bold ${
                        segment.running ? 'ring-2 ring-fg/70' : ''
                      }`}
                      style={{
                        top,
                        height,
                        backgroundColor: color,
                        color: readableTextColor(color),
                        borderRadius: `${topRadius}px ${topRadius}px ${bottomRadius}px ${bottomRadius}px`,
                      }}
                    >
                      {category?.name ?? '—'}
                    </button>
                  )
                })}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
