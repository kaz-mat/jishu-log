import createClient, { type Middleware } from 'openapi-fetch'

import { clearToken, getToken } from '../auth/token.ts'
import { ApiError } from './errors.ts'
import type { paths } from './schema'

const auth: Middleware = {
  onRequest({ request }) {
    const token = getToken()
    if (token) request.headers.set('Authorization', `Bearer ${token}`)
    return request
  },
  onResponse({ request, response }) {
    const token = getToken()
    // 今のトークンで送ったリクエストが401なら、トークンを消す（ログイン画面に戻る）。
    // ログインし直した後に、古いリクエストの応答が届いても消さない
    if (response.status === 401 && token) {
      if (request.headers.get('Authorization') === `Bearer ${token}`) clearToken()
    }
    return undefined
  },
}

export const api = createClient<paths>({
  baseUrl: import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000',
})
api.use(auth)

/** 成功なら本文を返し、失敗なら ApiError を投げる。TanStack Query は、例外で失敗を知る。 */
export async function unwrap<T>(
  request: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  const { data, error, response } = await request
  if (response.ok) return data as T
  const code =
    typeof error === 'object' && error !== null && 'code' in error ? error.code : undefined
  throw new ApiError(response.status, typeof code === 'string' ? code : undefined)
}
