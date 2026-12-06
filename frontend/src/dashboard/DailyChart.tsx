import { useTranslation } from 'react-i18next'
import { Bar, BarChart, CartesianGrid, Tooltip, XAxis, YAxis } from 'recharts'

import type { components } from '../api/schema'
import { axisTicks, toChartData } from '../lib/chart.ts'
import { formatAxisTick, formatMinutes } from '../lib/time.ts'

type Days = components['schemas']['DayStats'][]

// 軸や線の色は、テーマの色（CSS 変数）をそのまま使う
const AXIS = { fill: 'var(--muted)', fontSize: 12 }

/** 日ごとの積み上げ棒グラフ。カテゴリの色で塗り分ける。 */
export default function DailyChart({ days }: { days: Days }) {
  const { t } = useTranslation()
  const { rows, categories, hasData } = toChartData(days)
  const { max, ticks } = axisTicks(Math.max(...rows.map((row) => row.total)))

  if (!hasData) return <p className="text-muted">{t('dashboard.empty')}</p>

  return (
    <div>
      {/* 画像として扱い、数値は読み上げ用の一覧で伝える */}
      <div role="img" aria-label={t('dashboard.dailyLabel')}>
        <BarChart
          responsive
          data={rows}
          margin={{ top: 8, right: 8, bottom: 0, left: 0 }}
          style={{ width: '100%', height: 260 }}
        >
          <CartesianGrid vertical={false} stroke="var(--line)" />
          <XAxis dataKey="label" tick={AXIS} stroke="var(--line)" tickLine={false} />
          <YAxis
            tick={AXIS}
            stroke="var(--line)"
            tickLine={false}
            width={48}
            domain={[0, max]}
            ticks={ticks}
            tickFormatter={formatAxisTick}
          />
          <Tooltip
            cursor={{ fill: 'var(--raised)' }}
            formatter={(minutes) => formatMinutes(Number(minutes))}
            contentStyle={{
              background: 'var(--panel)',
              border: '1px solid var(--line)',
              borderRadius: 12,
            }}
            itemStyle={{ color: 'var(--fg)' }}
            labelStyle={{ color: 'var(--muted)' }}
          />
          {categories.map((category) => (
            <Bar
              key={category.key}
              dataKey={category.key}
              name={category.name}
              stackId="day"
              fill={category.color}
              maxBarSize={48}
              isAnimationActive={false}
            />
          ))}
        </BarChart>
      </div>
      <ul className="sr-only">
        {rows.map((row) => (
          <li key={row.date}>
            {row.label}: {formatMinutes(row.total)}
          </li>
        ))}
      </ul>
      <ul className="mt-4 flex flex-wrap gap-4 text-xs text-muted">
        {categories.map((category) => (
          <li key={category.key} className="flex items-center gap-1.5">
            <span
              aria-hidden="true"
              className="size-2.5 rounded-full"
              style={{ backgroundColor: category.color }}
            />
            {category.name}
          </li>
        ))}
      </ul>
    </div>
  )
}
