import { useMutation, useQueryClient } from '@tanstack/react-query'

import { api, unwrap } from '../api/client.ts'

/** タイムゾーンを変更する。 */
export function useUpdateTimezone() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (timezone: string) => unwrap(api.PATCH('/users/me', { body: { timezone } })),
    // 過去の記録も新しいタイムゾーンで集計し直されるので、取得済みのデータをすべて取り直す
    onSuccess: () => queryClient.invalidateQueries(),
  })
}
