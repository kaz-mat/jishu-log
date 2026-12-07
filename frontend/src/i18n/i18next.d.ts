import 'i18next'

import type { Translation } from './ja.ts'

// t('nav.timer') のキーを型で確認し、存在しないキーは型チェックで失敗させる
declare module 'i18next' {
  interface CustomTypeOptions {
    defaultNS: 'translation'
    resources: { translation: Translation }
  }
}
