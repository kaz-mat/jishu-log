import { useTranslation } from 'react-i18next'
import { Pie, PieChart } from 'recharts'

import type { components } from '../api/schema'
import { formatMinutes } from '../lib/time.ts'

type Stats = components['schemas']['CategoryStats']

const SIZE = 180

/** カテゴリ別のドーナツグラフと、割合・時間の一覧。 */
export default function CategoryDonut({ stats }: { stats: Stats }) {
  const { t } = useTranslation()

  if (stats.categories.length === 0) return <p className="text-muted">{t('dashboard.empty')}</p>

  // 色は、データの fill で1つずつ指定する
  const slices = stats.categories.map((category) => ({ ...category, fill: category.color }))

  return (
    <div>
      <div className="relative mx-auto" style={{ width: SIZE, height: SIZE }}>
        <div role="img" aria-label={t('dashboard.categoryLabel')}>
          <PieChart width={SIZE} height={SIZE}>
            <Pie
              data={slices}
              dataKey="minutes"
              nameKey="name"
              innerRadius={70}
              outerRadius={90}
              stroke="none"
              isAnimationActive={false}
            />
          </PieChart>
        </div>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
          <strong className="text-xl">{formatMinutes(stats.total_minutes)}</strong>
          <span className="text-sm text-muted">{t('dashboard.centerLabel')}</span>
        </div>
      </div>
      <ul className="mt-5">
        {stats.categories.map((category) => (
          <li
            key={category.category_id}
            className="flex items-center gap-2.5 border-t border-line py-2.5 text-sm"
          >
            <span
              aria-hidden="true"
              className="size-2.5 flex-none rounded-full"
              style={{ backgroundColor: category.color }}
            />
            <span className="flex-1">{category.name}</span>
            <span className="text-muted">{Math.round(category.ratio * 100)}%</span>
            <strong>{formatMinutes(category.minutes)}</strong>
          </li>
        ))}
      </ul>
    </div>
  )
}
