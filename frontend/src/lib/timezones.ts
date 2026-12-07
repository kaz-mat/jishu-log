/** 候補にする IANA のタイムゾーン名。ブラウザの一覧に UTC と現在の値を足し、重複をなくして名前順にする。 */
export function timezoneOptions(supported: string[], current: string): string[] {
  return [...new Set([...supported, 'UTC', current])].sort()
}

/** ブラウザが知っているタイムゾーン名。古いブラウザで関数がない場合は空。 */
export function browserTimezones(): string[] {
  return typeof Intl.supportedValuesOf === 'function' ? Intl.supportedValuesOf('timeZone') : []
}
