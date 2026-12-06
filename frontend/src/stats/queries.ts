import { useQuery } from '@tanstack/react-query'

import { api, unwrap } from '../api/client.ts'

/** 今日の合計、直近7日の合計、連続学習日数。期間を省略すると、直近7日（今日を含む）。 */
export function useSummary() {
  return useQuery({
    queryKey: ['stats', 'summary'],
    queryFn: () => unwrap(api.GET('/stats/summary')),
  })
}
