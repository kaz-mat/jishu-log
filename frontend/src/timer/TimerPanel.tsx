import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'

import { errorMessageKey } from '../api/errorMessage.ts'
import type { components } from '../api/schema'
import type { Category } from '../categories/queries.ts'
import ErrorMessage from '../components/ErrorMessage.tsx'
import { elapsedSeconds, formatClock, formatMinutes, localTime, runningMinutesToday } from '../lib/time.ts'
import type { StudySession, useStartTimer, useStopTimer, useUpdateRunning } from './queries.ts'
import { useNow } from './useNow.ts'

type Summary = components['schemas']['SummaryStats']

type Props = {
  categories: Category[]
  running: StudySession | null
  summary: Summary | undefined
  timezone: string
  // 状態は親が持つ。計測の開始と停止で、この部品が作り直されても、エラーが消えないようにするため
  start: ReturnType<typeof useStartTimer>
  stop: ReturnType<typeof useStopTimer>
  update: ReturnType<typeof useUpdateRunning>
}

const MAX_NOTE_LENGTH = 1000

/** 計測の開始と停止。計測中かどうかは、API が返す計測中の記録で決まる。 */
export default function TimerPanel({
  categories,
  running,
  summary,
  timezone,
  start,
  stop,
  update,
}: Props) {
  const { t } = useTranslation()
  const now = useNow(running !== null)
  const [pickedId, setPickedId] = useState<number | null>(null)
  const [note, setNote] = useState(running?.note ?? '')
  const [noteTooLong, setNoteTooLong] = useState(false)

  // 選べるのは、アーカイブしていないカテゴリ。計測中のカテゴリは、アーカイブ済みでも表示する
  const choices = categories.filter((c) => !c.is_archived || c.id === running?.category_id)
  const idleId = choices.some((c) => c.id === pickedId) ? pickedId : (choices[0]?.id ?? null)
  const selectedId = running ? running.category_id : idleId

  if (choices.length === 0) {
    return (
      <div className="flex flex-col items-center gap-4">
        <p className="text-muted">{t('timer.noCategories')}</p>
        <Link
          to="/categories"
          className="flex h-12 items-center rounded-xl bg-accent px-6 font-bold text-on-accent"
        >
          {t('timer.addCategory')}
        </Link>
      </div>
    )
  }

  // 空のメモは、API には null（なし）として送る
  const noteValue = note === '' ? null : note

  function checkNote(): boolean {
    const tooLong = [...note].length > MAX_NOTE_LENGTH
    setNoteTooLong(tooLong)
    return !tooLong
  }

  // 新しい操作の前に、前の操作のエラーを消す
  function clearErrors() {
    start.reset()
    stop.reset()
    update.reset()
  }

  function pick(id: number) {
    if (!running) return setPickedId(id)
    if (id !== running.category_id) {
      clearErrors()
      update.mutate({ category_id: id })
    }
  }

  // 入力欄を離れたときに、計測中の記録のメモを保存する
  function saveNote() {
    if (!running || !checkNote() || noteValue === running.note) return
    clearErrors()
    update.mutate({ note: noteValue })
  }

  function toggle() {
    if (!checkNote()) return
    clearErrors()
    if (running) {
      stop.mutate({ note: noteValue }, { onSuccess: () => setNote('') })
    } else if (selectedId !== null) {
      start.mutate({ category_id: selectedId, note: noteValue })
    }
  }

  const failure = [start, stop, update].find((mutation) => mutation.isError)
  const seconds = running ? elapsedSeconds(running.started_at, now) : 0
  const todayMinutes =
    summary &&
    summary.today_minutes +
      (running ? runningMinutesToday(running.started_at, now, summary.range.to, timezone) : 0)

  return (
    <>
      <p className="text-sm text-muted">
        {running
          ? t('timer.running', { time: localTime(running.started_at, timezone) })
          : t('timer.idle')}
      </p>

      <div role="group" className="flex flex-wrap justify-center gap-2.5">
        {choices.map((category) => (
          <button
            key={category.id}
            type="button"
            aria-pressed={category.id === selectedId}
            disabled={update.isPending || start.isPending}
            onClick={() => pick(category.id)}
            className={`flex h-11 items-center gap-2 rounded-xl border-2 bg-raised px-4 text-sm font-semibold ${
              category.id === selectedId ? 'border-accent' : 'border-transparent'
            }`}
          >
            <span
              aria-hidden="true"
              className="size-2.5 rounded-full"
              style={{ backgroundColor: category.color }}
            />
            {category.name}
          </button>
        ))}
      </div>

      <p
        role="timer"
        className="text-6xl leading-none font-extrabold tracking-tight md:text-9xl"
      >
        {formatClock(seconds)}
      </p>

      <div className="flex w-full max-w-md flex-col gap-1.5">
        <label htmlFor="note" className="text-center text-xs font-semibold text-muted">
          {t('timer.memo')}
        </label>
        <input
          id="note"
          value={note}
          onChange={(event) => setNote(event.target.value)}
          onBlur={saveNote}
          aria-invalid={noteTooLong ? true : undefined}
          className="h-12 rounded-xl border border-line bg-bg px-3 text-center aria-invalid:border-danger-fg"
        />
        {noteTooLong && (
          <p className="text-center text-xs text-danger-fg">{t('validation.noteLength')}</p>
        )}
      </div>

      <button
        type="button"
        onClick={toggle}
        disabled={start.isPending || stop.isPending}
        className={`h-14 w-full max-w-md rounded-xl text-base font-bold disabled:opacity-60 ${
          running ? 'bg-danger-bg text-danger-fg' : 'bg-accent text-on-accent'
        }`}
      >
        {running ? t('timer.stop') : t('timer.start')}
      </button>

      {failure && (
        <div className="w-full max-w-md">
          <ErrorMessage>{t(errorMessageKey(failure.error))}</ErrorMessage>
        </div>
      )}

      <dl className="mt-2 flex gap-10 text-center md:gap-14">
        <div>
          <dt className="text-sm text-muted">{t('timer.todayTotal')}</dt>
          <dd className="mt-1 text-2xl font-bold">
            {todayMinutes === undefined ? '–' : formatMinutes(todayMinutes)}
          </dd>
        </div>
        <div>
          <dt className="text-sm text-muted">{t('timer.streak')}</dt>
          <dd className="mt-1 text-2xl font-bold">
            {summary ? t('timer.streakDays', { count: summary.streak_days }) : '–'}
          </dd>
        </div>
      </dl>
    </>
  )
}
