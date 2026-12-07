import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api, unwrap } from '../api/client.ts'
import type { components } from '../api/schema'

type RecordCreate = components['schemas']['StudySessionCreate']
type RecordUpdate = components['schemas']['StudySessionUpdate']

/** 絞り込みの条件。from、to が空なら指定なし（API が直近7日にする）。 */
export type RecordFilter = { from: string; to: string; categoryId: number | null }

/** 記録の一覧（新しい順）。計測中の記録も含まれる。enabled が false の間は取得しない。 */
export function useRecords(filter: RecordFilter, enabled = true) {
  return useQuery({
    enabled,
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

/** 変更の後に、記録の一覧（計測中の記録を含む）と集計を取得し直す。失敗した場合も、実際の状態に合わせる。 */
function useRefreshRecords() {
  const queryClient = useQueryClient()
  return () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: ['sessions'] }),
      queryClient.invalidateQueries({ queryKey: ['stats'] }),
    ])
}

/** 手動で記録を登録する。 */
export function useCreateRecord() {
  const refresh = useRefreshRecords()
  return useMutation({
    mutationFn: (body: RecordCreate) => unwrap(api.POST('/sessions', { body })),
    onSettled: refresh,
  })
}

/** 記録を修正する。 */
export function useUpdateRecord(id: number) {
  const refresh = useRefreshRecords()
  return useMutation({
    mutationFn: (body: RecordUpdate) =>
      unwrap(api.PATCH('/sessions/{record_id}', { params: { path: { record_id: id } }, body })),
    onSettled: refresh,
  })
}

/** 記録を削除する。計測中の記録も削除できる。 */
export function useDeleteRecord(id: number) {
  const refresh = useRefreshRecords()
  return useMutation({
    mutationFn: () =>
      unwrap(api.DELETE('/sessions/{record_id}', { params: { path: { record_id: id } } })),
    onSettled: refresh,
  })
}
