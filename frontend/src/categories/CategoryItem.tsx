import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { errorMessageKey } from '../api/errorMessage.ts'
import ErrorMessage from '../components/ErrorMessage.tsx'
import CategoryForm from './CategoryForm.tsx'
import { useDeleteCategory, useUpdateCategory, type Category } from './queries.ts'
import type { CategoryValues } from './validate.ts'

const BUTTON = 'h-11 rounded-xl border border-line bg-raised px-4 text-sm font-semibold'

/** 一覧の1件。編集は、その場で入力欄に切り替える。 */
export default function CategoryItem({ category }: { category: Category }) {
  const { t } = useTranslation()
  const [editing, setEditing] = useState(false)
  const update = useUpdateCategory(category.id)
  const remove = useDeleteCategory(category.id)
  const failure = update.isError ? update.error : remove.isError ? remove.error : undefined

  function save(values: CategoryValues) {
    // 変更した項目だけを送る。説明を空にしたら null を送り、消す
    const body: Parameters<typeof update.mutate>[0] = {}
    const name = values.name.trim()
    if (name !== category.name) body.name = name
    if (values.description !== (category.description ?? '')) {
      body.description = values.description === '' ? null : values.description
    }
    if (values.color.toLowerCase() !== category.color.toLowerCase()) body.color = values.color
    if (Object.keys(body).length === 0) return setEditing(false)
    update.mutate(body, { onSuccess: () => setEditing(false) })
  }

  return (
    <li
      className={`rounded-2xl border border-line bg-panel p-5 ${category.is_archived ? 'opacity-70' : ''}`}
    >
      {editing ? (
        <CategoryForm
          initial={{
            name: category.name,
            description: category.description ?? '',
            color: category.color.toLowerCase(),
          }}
          submitLabel={t('categories.save')}
          pending={update.isPending}
          error={update.error}
          hasError={update.isError}
          onSubmit={save}
          onCancel={() => {
            update.reset()
            setEditing(false)
          }}
        />
      ) : (
        <div className="flex flex-wrap items-center gap-3.5">
          <span
            aria-hidden="true"
            className="h-10 w-3.5 flex-none rounded-full"
            style={{ backgroundColor: category.color }}
          />
          <div className="min-w-48 flex-1">
            <p className="flex flex-wrap items-center gap-2 font-bold">
              {category.name}
              {category.is_archived && (
                <span className="rounded-full bg-raised px-2 py-0.5 text-xs font-semibold text-muted">
                  {t('categories.archivedBadge')}
                </span>
              )}
            </p>
            {category.description && (
              <p className="mt-1 whitespace-pre-line text-sm text-muted">{category.description}</p>
            )}
          </div>
          <div className="flex flex-wrap gap-2">
            <button type="button" className={BUTTON} onClick={() => setEditing(true)}>
              {t('categories.edit')}
            </button>
            <button
              type="button"
              className={BUTTON}
              disabled={update.isPending}
              onClick={() => update.mutate({ is_archived: !category.is_archived })}
            >
              {t(category.is_archived ? 'categories.unarchive' : 'categories.archive')}
            </button>
            <button
              type="button"
              className="h-11 rounded-xl bg-danger-bg px-4 text-sm font-bold text-danger-fg"
              disabled={remove.isPending}
              onClick={() => {
                if (window.confirm(t('categories.deleteConfirm', { name: category.name }))) {
                  remove.mutate()
                }
              }}
            >
              {t('categories.delete')}
            </button>
          </div>
          {failure !== undefined && (
            <div className="basis-full">
              <ErrorMessage>{t(errorMessageKey(failure))}</ErrorMessage>
            </div>
          )}
        </div>
      )}
    </li>
  )
}
