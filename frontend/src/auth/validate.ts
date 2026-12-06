import type { Credentials } from './requests.ts'

export type AuthMode = 'login' | 'register'

export type FieldErrors = {
  email?: 'validation.emailRequired' | 'validation.emailFormat'
  password?: 'validation.passwordRequired' | 'validation.passwordLength'
}

/** 送る前に分かる誤りを調べる。最終的な確認は API が行う。 */
export function validateCredentials(mode: AuthMode, { email, password }: Credentials): FieldErrors {
  const errors: FieldErrors = {}
  // 絵文字なども、API と同じく1文字と数える
  const length = [...password].length

  if (!email) errors.email = 'validation.emailRequired'
  else if (mode === 'register' && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    errors.email = 'validation.emailFormat'
  }

  if (!password) errors.password = 'validation.passwordRequired'
  else if (mode === 'register' && (length < 8 || length > 128)) {
    errors.password = 'validation.passwordLength'
  }

  return errors
}
