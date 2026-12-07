import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api, unwrap } from '../api/client.ts'
import type { components } from '../api/schema'

export type StudySession = components['schemas']['StudySessionPublic']
type TimerStart = components['schemas']['TimerStart']
type TimerStop = components['schemas']['TimerStop']

const CURRENT_KEY = ['sessions', 'current'] as const

/** 計測中の記録。なければ null。 */
export function useCurrentSession() {
  return useQuery({
    queryKey: CURRENT_KEY,
    // TanStack Query は undefined を保存できないので、null にそろえる
    queryFn: async () => (await unwrap(api.GET('/sessions/current'))) ?? null,
  })
}

export function useStartTimer() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: TimerStart) => unwrap(api.POST('/sessions/start', { body })),
    onSuccess: (session) => {
      queryClient.setQueryData(CURRENT_KEY, session)
      // 計測中の記録も、記録の一覧に出る
      void queryClient.invalidateQueries({ queryKey: ['sessions', 'list'] })
    },
    // 別の端末で先に開始していた場合（409）などに、実際の状態へ合わせる
    onError: () => queryClient.invalidateQueries({ queryKey: CURRENT_KEY }),
  })
}

export function useStopTimer() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: TimerStop) => unwrap(api.POST('/sessions/stop', { body })),
    onSuccess: () => {
      queryClient.setQueryData(CURRENT_KEY, null)
      // 止めた分が、集計と記録の一覧に入る
      void queryClient.invalidateQueries({ queryKey: ['stats'] })
      void queryClient.invalidateQueries({ queryKey: ['sessions'] })
    },
    onError: () => queryClient.invalidateQueries({ queryKey: CURRENT_KEY }),
  })
}

/** 計測中の記録のメモとカテゴリを変更する。 */
export function useUpdateRunning(id: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: components['schemas']['StudySessionUpdate']) =>
      unwrap(
        api.PATCH('/sessions/{record_id}', { params: { path: { record_id: id } }, body }),
      ),
    // 応答が届く前に計測を止めていた場合は、止めた後の状態を古い内容で上書きしない
    onSuccess: (session) =>
      queryClient.setQueryData<StudySession | null>(CURRENT_KEY, (current) =>
        current?.id === session.id ? session : current,
      ),
    onError: () => queryClient.invalidateQueries({ queryKey: CURRENT_KEY }),
  })
}
