import { ja } from '../i18n/ja.ts'
import { ApiError, type ErrorKey } from './errors.ts'

function isErrorKey(code: string): code is ErrorKey {
  return Object.hasOwn(ja.errors, code)
}

/** 例外を、翻訳のキーに変える。 */
export function errorMessageKey(error: unknown): `errors.${ErrorKey}` {
  if (error instanceof ApiError) {
    return error.code && isErrorKey(error.code) ? `errors.${error.code}` : 'errors.unknown'
  }
  // fetch は、接続できないときに TypeError を投げる
  return error instanceof TypeError ? 'errors.network' : 'errors.unknown'
}
