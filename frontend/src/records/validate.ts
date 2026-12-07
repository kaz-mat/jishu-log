import { fromLocalInput } from '../lib/records.ts'

export type RecordValues = {
  categoryId: number | null
  /** 入力欄の値（ユーザーのタイムゾーンの時刻） */
  start: string
  end: string
  note: string
}

export type RecordFieldErrors = {
  category?: 'validation.categoryRequired'
  start?: 'validation.startRequired'
  end?:
    | 'validation.endRequired'
    | 'validation.endNotAfterStart'
    | 'validation.tooLong'
    | 'validation.future'
  note?: 'validation.noteLength'
}

const DAY_MS = 24 * 3600 * 1000

// 文字数は、API と同じく絵文字なども1文字と数える
const count = (text: string) => [...text].length

/** 送る前に分かる誤りを調べる。API も同じ確認をするので、ここは早く知らせるためのもの。 */
export function validateRecord(
  { categoryId, start, end, note }: RecordValues,
  timezone: string,
  nowMs: number,
): RecordFieldErrors {
  const errors: RecordFieldErrors = {}
  if (categoryId === null) errors.category = 'validation.categoryRequired'
  const startIso = fromLocalInput(start, timezone)
  const endIso = fromLocalInput(end, timezone)
  if (startIso === null) errors.start = 'validation.startRequired'
  if (endIso === null) {
    errors.end = 'validation.endRequired'
  } else if (startIso !== null) {
    const length = Date.parse(endIso) - Date.parse(startIso)
    if (length <= 0) errors.end = 'validation.endNotAfterStart'
    else if (length > DAY_MS) errors.end = 'validation.tooLong'
    else if (Date.parse(endIso) > nowMs) errors.end = 'validation.future'
  }
  if (count(note) > 1000) errors.note = 'validation.noteLength'
  return errors
}
