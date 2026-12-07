import { useEffect, useState } from 'react'

/**
 * 現在時刻（ミリ秒）。active の間、intervalMs ごと（既定は1秒）に更新して、描き直させる。
 * 使い始めの値は、この部品を作った時点の時刻。
 */
export function useNow(active: boolean, intervalMs = 1000): number {
  const [now, setNow] = useState(() => Date.now())

  useEffect(() => {
    if (!active) return
    const timer = setInterval(() => setNow(Date.now()), intervalMs)
    return () => clearInterval(timer)
  }, [active, intervalMs])

  return now
}
