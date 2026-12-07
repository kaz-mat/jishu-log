import type { components } from './schema'

export type ErrorCode = components['schemas']['ErrorCode']
/** 画面に出すエラーの文章のキー。API の code に、API の外で起きるものを足す。 */
export type ErrorKey = ErrorCode | 'network' | 'unknown'

// detail は持たない。入力の誤り（422）の detail には、パスワードを含む入力値が入るため
export class ApiError extends Error {
  readonly status: number
  readonly code: string | undefined

  constructor(status: number, code: string | undefined) {
    super(`API error ${status} ${code ?? ''}`)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}
