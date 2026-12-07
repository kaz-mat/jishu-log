import type { components } from '../api/schema'
import { fromLocalInput, toLocalInput } from '../lib/records.ts'
import type { RecordValues } from './validate.ts'

type RecordUpdate = components['schemas']['StudySessionUpdate']
type FinishedRecord = {
  category_id: number
  started_at: string
  ended_at: string
  note: string | null
}

/**
 * 修正の入力から、API に送る項目を作る。変えた項目だけを返す。
 * 日時は分までの入力なので、元の秒を除いた値と同じなら変更と見なさない。
 * 日時を送ると API が時刻を確認し直すので、変えていないときは送らない。
 */
export function buildRecordUpdate(
  record: FinishedRecord,
  values: RecordValues,
  timezone: string,
): RecordUpdate {
  const body: RecordUpdate = {}
  if (values.categoryId !== null && values.categoryId !== record.category_id) {
    body.category_id = values.categoryId
  }
  if (values.start !== toLocalInput(record.started_at, timezone)) {
    body.started_at = fromLocalInput(values.start, timezone)
  }
  if (values.end !== toLocalInput(record.ended_at, timezone)) {
    body.ended_at = fromLocalInput(values.end, timezone)
  }
  if (values.note !== (record.note ?? '')) body.note = values.note === '' ? null : values.note
  return body
}
