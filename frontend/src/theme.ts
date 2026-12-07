import { useSyncExternalStore } from 'react'

export type Theme = 'light' | 'dark'

const STORAGE_KEY = 'jishu.theme'
const systemDark = window.matchMedia('(prefers-color-scheme: dark)')
const listeners = new Set<() => void>()

/** 保存した選択があればそれを使い、なければ端末（OS）の設定に合わせる。 */
function currentTheme(): Theme {
  const saved = localStorage.getItem(STORAGE_KEY)
  if (saved === 'light' || saved === 'dark') return saved
  return systemDark.matches ? 'dark' : 'light'
}

function applyTheme(): void {
  document.documentElement.dataset.theme = currentTheme()
  listeners.forEach((listener) => listener())
}

export function setTheme(theme: Theme): void {
  localStorage.setItem(STORAGE_KEY, theme)
  applyTheme()
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

/** 現在のテーマ。切り替えると、使っている部品が描き直される。 */
export function useTheme(): Theme {
  return useSyncExternalStore(subscribe, currentTheme)
}

// 端末の設定の変更と、別のタブでの切り替えにも追従する
systemDark.addEventListener('change', applyTheme)
window.addEventListener('storage', applyTheme)
applyTheme()
