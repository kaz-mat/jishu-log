import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api, unwrap } from '../api/client.ts'
import type { components } from '../api/schema'

export type Category = components['schemas']['CategoryPublic']
type CategoryCreate = components['schemas']['CategoryCreate']
type CategoryUpdate = components['schemas']['CategoryUpdate']

/** カテゴリの一覧（登録した順）。 */
export function useCategories(includeArchived: boolean) {
  return useQuery({
    queryKey: ['categories', { includeArchived }],
    queryFn: () =>
      unwrap(api.GET('/categories', { params: { query: { include_archived: includeArchived } } })),
  })
}

/** 変更の後に、カテゴリの一覧をすべて取得し直す。失敗した場合も、画面を実際の状態に合わせる。 */
function useRefreshCategories() {
  const queryClient = useQueryClient()
  return () => queryClient.invalidateQueries({ queryKey: ['categories'] })
}

export function useCreateCategory() {
  const refresh = useRefreshCategories()
  return useMutation({
    mutationFn: (body: CategoryCreate) => unwrap(api.POST('/categories', { body })),
    onSettled: refresh,
  })
}

export function useUpdateCategory(id: number) {
  const refresh = useRefreshCategories()
  return useMutation({
    mutationFn: (body: CategoryUpdate) =>
      unwrap(api.PATCH('/categories/{category_id}', { params: { path: { category_id: id } }, body })),
    onSettled: refresh,
  })
}

export function useDeleteCategory(id: number) {
  const refresh = useRefreshCategories()
  return useMutation({
    mutationFn: () =>
      unwrap(api.DELETE('/categories/{category_id}', { params: { path: { category_id: id } } })),
    onSettled: refresh,
  })
}
