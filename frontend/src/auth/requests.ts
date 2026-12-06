import { api, unwrap } from '../api/client.ts'
import { setToken } from './token.ts'

export type Credentials = { email: string; password: string }

export async function login({ email, password }: Credentials): Promise<void> {
  const { access_token } = await unwrap(
    api.POST('/auth/login', {
      // ログインだけは OAuth2 のフォーム形式。この指定で openapi-fetch が変換する
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: { username: email, password, scope: '' },
    }),
  )
  setToken(access_token)
}

/** 登録の応答にはトークンがないので、続けてログインする。 */
export async function register(credentials: Credentials): Promise<void> {
  // ブラウザに設定されているタイムゾーンを送る（後から設定画面で変更できる）
  const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone
  await unwrap(api.POST('/auth/register', { body: { ...credentials, timezone } }))
  await login(credentials)
}
