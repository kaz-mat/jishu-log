import { XIcon } from 'lucide-react'
import { useEffect, useId, useRef, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

type Props = { title: string; onClose: () => void; children: ReactNode }

/**
 * 画面の中央に開くダイアログ。ブラウザ標準の <dialog> を、モーダルとして開く。
 * モーダルにすると、ダイアログの外は操作できず、Tab の移動がダイアログの中に収まり、
 * Esc で閉じられる。表示している間だけ、この部品を置く。
 */
export default function Dialog({ title, onClose, children }: Props) {
  const { t } = useTranslation()
  const ref = useRef<HTMLDialogElement>(null)
  const titleId = useId()

  useEffect(() => {
    const dialog = ref.current
    if (dialog && !dialog.open) dialog.showModal()
  }, [])

  return (
    <dialog
      ref={ref}
      aria-labelledby={titleId}
      // Esc で閉じるときも、画面の状態（表示するかどうか）を onClose で更新する
      onCancel={(event) => {
        event.preventDefault()
        onClose()
      }}
      // 外側（背景）を押したときも閉じる。ダイアログの中の押下は、閉じない
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}
      className="m-auto max-h-[calc(100dvh-2rem)] w-[min(34rem,calc(100vw-2rem))] overflow-y-auto rounded-2xl border border-line bg-panel p-0 text-fg backdrop:bg-black/60"
    >
      <div className="flex flex-col gap-4 p-5">
        <div className="flex items-center gap-3">
          <h2 id={titleId} className="flex-1 text-lg font-bold">
            {title}
          </h2>
          <button
            type="button"
            aria-label={t('records.close')}
            title={t('records.close')}
            onClick={onClose}
            className="inline-flex size-11 items-center justify-center rounded-xl border border-line bg-raised"
          >
            <XIcon size={18} aria-hidden="true" />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  )
}
