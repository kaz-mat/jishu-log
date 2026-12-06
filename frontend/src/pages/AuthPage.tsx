import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'

import { errorMessageKey } from '../api/errorMessage.ts'
import { login, register } from '../auth/requests.ts'
import { validateCredentials, type AuthMode, type FieldErrors } from '../auth/validate.ts'
import ErrorMessage from '../components/ErrorMessage.tsx'
import TextField from '../components/TextField.tsx'

/** ログインと登録の画面。入力欄が同じなので、1つの部品にする。 */
export default function AuthPage({ mode }: { mode: AuthMode }) {
  const { t } = useTranslation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  // useMutation は、送信中かどうかと、失敗の内容を管理する
  const submit = useMutation({ mutationFn: mode === 'login' ? login : register })
  const isRegister = mode === 'register'

  function handleSubmit() {
    const errors = validateCredentials(mode, { email, password })
    setFieldErrors(errors)
    submit.reset()
    if (Object.keys(errors).length === 0) submit.mutate({ email, password })
  }

  return (
    <form
      noValidate
      className="flex flex-col gap-4"
      onSubmit={(event) => {
        event.preventDefault()
        handleSubmit()
      }}
    >
      <h1 className="text-xl font-bold">{t(isRegister ? 'auth.registerTitle' : 'auth.login')}</h1>
      {submit.isError && <ErrorMessage>{t(errorMessageKey(submit.error))}</ErrorMessage>}
      <TextField
        label={t('auth.email')}
        type="email"
        autoComplete="email"
        value={email}
        onChange={(event) => setEmail(event.target.value)}
        error={fieldErrors.email && t(fieldErrors.email)}
      />
      <TextField
        label={t('auth.password')}
        type="password"
        autoComplete={isRegister ? 'new-password' : 'current-password'}
        value={password}
        onChange={(event) => setPassword(event.target.value)}
        hint={isRegister ? t('auth.passwordHint') : undefined}
        error={fieldErrors.password && t(fieldErrors.password)}
      />
      <button
        type="submit"
        disabled={submit.isPending}
        className="mt-2 h-12 rounded-xl bg-accent font-bold text-on-accent disabled:opacity-60"
      >
        {submit.isPending ? t('auth.sending') : t(isRegister ? 'auth.register' : 'auth.login')}
      </button>
      <Link to={isRegister ? '/login' : '/register'} className="text-center text-sm text-accent">
        {t(isRegister ? 'auth.toLogin' : 'auth.toRegister')}
      </Link>
    </form>
  )
}
