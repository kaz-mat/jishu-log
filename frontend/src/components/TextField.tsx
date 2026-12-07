import { useId, type ComponentProps } from 'react'

type Props = Omit<ComponentProps<'input'>, 'id' | 'className'> & {
  label: string
  hint?: string
  error?: string
}

/** ラベル、入力欄、その欄の誤りをまとめた部品。 */
export default function TextField({ label, hint, error, ...input }: Props) {
  // useId は、画面の中で重ならない id を作る
  const id = useId()
  const messageId = `${id}-message`
  const message = error ?? hint

  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={id} className="text-xs font-semibold text-muted">
        {label}
      </label>
      <input
        {...input}
        id={id}
        aria-invalid={error ? true : undefined}
        aria-describedby={message ? messageId : undefined}
        className="h-11 rounded-xl border border-line bg-bg px-3 text-base aria-invalid:border-danger-fg"
      />
      {message && (
        <p id={messageId} className={`text-xs ${error ? 'text-danger-fg' : 'text-muted'}`}>
          {message}
        </p>
      )}
    </div>
  )
}
