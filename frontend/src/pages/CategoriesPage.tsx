import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { errorMessageKey } from '../api/errorMessage.ts'
import CategoryForm from '../categories/CategoryForm.tsx'
import CategoryItem from '../categories/CategoryItem.tsx'
import { useCategories, useCreateCategory } from '../categories/queries.ts'
import ErrorMessage from '../components/ErrorMessage.tsx'

// 色を選ばなかった場合に、API が使う色と同じ
const DEFAULT_COLOR = '#94a3b8'

export default function CategoriesPage() {
  const { t } = useTranslation()
  const [includeArchived, setIncludeArchived] = useState(false)
  // 追加できたら、入力欄を空に戻すために作り直す
  const [formKey, setFormKey] = useState(0)
  const categories = useCategories(includeArchived)
  const create = useCreateCategory()

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-5">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="flex-1 text-2xl font-bold">{t('nav.categories')}</h1>
        <label className="flex min-h-11 items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={includeArchived}
            onChange={(event) => setIncludeArchived(event.target.checked)}
            className="size-4 accent-accent"
          />
          {t('categories.showArchived')}
        </label>
      </div>

      <section
        aria-label={t('categories.addTitle')}
        className="rounded-2xl border border-line bg-panel p-5"
      >
        <CategoryForm
          key={formKey}
          initial={{ name: '', description: '', color: DEFAULT_COLOR }}
          submitLabel={t('categories.add')}
          pending={create.isPending}
          error={create.error}
          hasError={create.isError}
          onSubmit={(values) =>
            create.mutate(
              {
                name: values.name.trim(),
                description: values.description === '' ? null : values.description,
                color: values.color,
              },
              { onSuccess: () => setFormKey((key) => key + 1) },
            )
          }
        />
      </section>

      {categories.isPending && <p className="text-muted">{t('categories.loading')}</p>}
      {categories.isError && <ErrorMessage>{t(errorMessageKey(categories.error))}</ErrorMessage>}
      {categories.isSuccess &&
        (categories.data.length === 0 ? (
          <p className="text-muted">{t('categories.empty')}</p>
        ) : (
          <ul className="flex flex-col gap-3">
            {categories.data.map((category) => (
              <CategoryItem key={category.id} category={category} />
            ))}
          </ul>
        ))}
    </div>
  )
}
