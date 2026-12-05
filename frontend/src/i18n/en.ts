import type { Translation } from './ja.ts'

// 型を Translation にすることで、日本語にある項目の抜けは型チェックで失敗する
export const en: Translation = {
  nav: {
    label: 'Main menu',
    timer: 'Timer',
    dashboard: 'Dashboard',
    dashboardShort: 'Stats',
    records: 'Records',
    categories: 'Categories',
    settings: 'Settings',
  },
  theme: {
    toLight: 'Switch to light mode',
    toDark: 'Switch to dark mode',
  },
  common: {
    comingSoon: 'This screen is not ready yet.',
  },
}
