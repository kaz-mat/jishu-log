import type { ReactNode } from 'react'

/** 送信の失敗などを知らせる枠。role="alert" で、表示されると読み上げられる。 */
export default function ErrorMessage({ children }: { children: ReactNode }) {
  return (
    <p role="alert" className="rounded-xl bg-danger-bg px-4 py-3 text-sm text-danger-fg">
      {children}
    </p>
  )
}
