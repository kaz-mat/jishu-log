import { useQuery } from '@tanstack/react-query'

import { api, unwrap } from '../api/client.ts'

// 期間を省略した集計は、どれも直近7日（今日を含む）

/** 今日の合計、直近7日の合計、連続学習日数。期間を省略すると、直近7日（今日を含む）。 */
export function useSummary() {
  return useQuery({
    queryKey: ['stats', 'summary'],
    queryFn: () => unwrap(api.GET('/stats/summary')),
  })
}

/** 日ごと・カテゴリごとの合計。記録のない日も、0として入っている。 */
export function useDaily() {
  return useQuery({
    queryKey: ['stats', 'daily'],
    queryFn: () => unwrap(api.GET('/stats/daily')),
  })
}

/** カテゴリ別の合計と割合（多い順）。 */
export function useByCategory() {
  return useQuery({
    queryKey: ['stats', 'by-category'],
    queryFn: () => unwrap(api.GET('/stats/by-category')),
  })
}
