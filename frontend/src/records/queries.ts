import { useQuery } from '@tanstack/react-query'

import { api, unwrap } from '../api/client.ts'

/** 絞り込みの条件。from、to が空なら指定なし（API が直近7日にする）。 */
export type RecordFilter = { from: string; to: string; categoryId: number | null }

/** 記録の一覧（新しい順）。計測中の記録も含まれる。 */
export function useRecords(filter: RecordFilter) {
  return useQuery({
    // 計測の開始・停止の後は、['sessions'] で始まるキーが取得し直される
    queryKey: ['sessions', 'list', filter],
    queryFn: () =>
      unwrap(
        api.GET('/sessions', {
          params: {
            query: {
              from: filter.from || undefined,
              to: filter.to || undefined,
              category_id: filter.categoryId ?? undefined,
            },
          },
        }),
      ),
  })
}
