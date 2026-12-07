import { Navigate, Outlet } from 'react-router'

import { useToken } from './token.ts'

/** ログインが必要な画面。トークンがなくなると、ログイン画面に移る。 */
export function RequireAuth() {
  return useToken() ? <Outlet /> : <Navigate to="/login" replace />
}

/** ログイン前の画面。ログインすると、計測画面に移る。 */
export function RequireGuest() {
  return useToken() ? <Navigate to="/" replace /> : <Outlet />
}
