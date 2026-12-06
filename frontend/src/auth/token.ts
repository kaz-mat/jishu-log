import { useSyncExternalStore } from 'react'

// ページの再読み込みやブラウザを閉じた後もログインを保つため、localStorage に置く
const STORAGE_KEY = 'jishu.token'
const listeners = new Set<() => void>()

export function getToken(): string | null {
  return localStorage.getItem(STORAGE_KEY)
}

function notify(): void {
  listeners.forEach((listener) => listener())
}

export function setToken(token: string): void {
  localStorage.setItem(STORAGE_KEY, token)
  notify()
}

export function clearToken(): void {
  localStorage.removeItem(STORAGE_KEY)
  notify()
}

export function subscribeToken(listener: () => void): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function useToken(): string | null {
  return useSyncExternalStore(subscribeToken, getToken)
}

// 別のタブでのログインやログアウトにも追従する（key が null なのは、全消去のとき）
window.addEventListener('storage', (event) => {
  if (event.key === STORAGE_KEY || event.key === null) notify()
})
