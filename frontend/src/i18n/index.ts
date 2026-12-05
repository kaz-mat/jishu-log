import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'

import { en } from './en.ts'
import { ja } from './ja.ts'

export type Language = 'ja' | 'en'

const STORAGE_KEY = 'jishu.language'

/** 保存した選択があればそれを使い、なければブラウザの言語に合わせる（日本語以外は英語）。 */
function initialLanguage(): Language {
  const saved = localStorage.getItem(STORAGE_KEY)
  if (saved === 'ja' || saved === 'en') return saved
  return navigator.language.startsWith('ja') ? 'ja' : 'en'
}

export function setLanguage(language: Language): void {
  localStorage.setItem(STORAGE_KEY, language)
  void i18n.changeLanguage(language)
}

// 読み上げやフォントの選択が正しくなるように、<html lang> も合わせる
i18n.on('languageChanged', (language) => {
  document.documentElement.lang = language
})

void i18n.use(initReactI18next).init({
  resources: { ja: { translation: ja }, en: { translation: en } },
  lng: initialLanguage(),
  fallbackLng: 'ja',
  // React が文字列をエスケープするので、i18next では重ねて行わない
  interpolation: { escapeValue: false },
})
