export type CategoryValues = { name: string; description: string; color: string }

export type CategoryFieldErrors = {
  name?: 'validation.nameRequired' | 'validation.nameLength'
  description?: 'validation.descriptionLength'
}

// 文字数は、API と同じく絵文字なども1文字と数える
const count = (text: string) => [...text].length

/** 送る前に分かる誤りを調べる。名前は、前後の空白を除いて数える。 */
export function validateCategory({ name, description }: CategoryValues): CategoryFieldErrors {
  const errors: CategoryFieldErrors = {}
  const length = count(name.trim())
  if (length === 0) errors.name = 'validation.nameRequired'
  else if (length > 50) errors.name = 'validation.nameLength'
  if (count(description) > 1000) errors.description = 'validation.descriptionLength'
  return errors
}
