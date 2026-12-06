import { QueryClient } from '@tanstack/react-query'

import { getToken, subscribeToken } from '../auth/token.ts'
import { ApiError } from './errors.ts'

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // API がエラーを返した場合は、繰り返しても同じなので再試行しない
      retry: (count, error) => !(error instanceof ApiError) && count < 2,
    },
  },
})

// ログインするユーザーが変わるので、前のユーザーのデータを残さない
subscribeToken(() => {
  if (getToken()) void queryClient.resetQueries()
  else queryClient.clear()
})
