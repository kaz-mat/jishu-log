import { useQuery } from '@tanstack/react-query'

import { api, unwrap } from '../api/client.ts'

/** ログイン中のユーザー（メールアドレス、タイムゾーン）。 */
export function useMe() {
  return useQuery({ queryKey: ['me'], queryFn: () => unwrap(api.GET('/users/me')) })
}
