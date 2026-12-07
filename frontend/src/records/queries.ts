import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api, unwrap } from '../api/client.ts'
import type { components } from '../api/schema'

type RecordCreate = components['schemas']['StudySessionCreate']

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

/** 手動で記録を登録する。登録後は、記録の一覧と集計を取得し直す。失敗した場合も、実際の状態に合わせる。 */
export function useCreateRecord() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: RecordCreate) => unwrap(api.POST('/sessions', { body })),
    onSettled: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: ['sessions'] }),
        queryClient.invalidateQueries({ queryKey: ['stats'] }),
      ]),
  })
}
