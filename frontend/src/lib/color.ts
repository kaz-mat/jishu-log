/** 背景色（#RRGGBB）の上に置く文字の色。白と黒のうち、コントラストが高い方を返す。 */
export function readableTextColor(background: string): string {
  const match = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(background)
  if (!match) return '#000000'
  // WCAG の相対輝度。sRGB の値を、光の強さに直してから重みを付けて足す
  const [r, g, b] = match.slice(1).map((hex) => {
    const value = parseInt(hex, 16) / 255
    return value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4
  }) as [number, number, number]
  const luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
  const contrastWithWhite = 1.05 / (luminance + 0.05)
  const contrastWithBlack = (luminance + 0.05) / 0.05
  return contrastWithBlack >= contrastWithWhite ? '#000000' : '#ffffff'
}
