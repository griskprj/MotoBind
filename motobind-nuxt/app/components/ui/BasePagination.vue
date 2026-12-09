<script setup lang="ts">
const props = withDefaults(defineProps<{
  modelValue: number
  totalPages: number
  totalItems?: number
  disabled?: boolean
}>(), {
  totalItems: undefined,
  disabled: false,
})

const emit = defineEmits<{
  'update:modelValue': [page: number]
}>()

const pageItems = computed(() => {
  const total = Math.max(0, props.totalPages)
  const current = Math.min(Math.max(1, props.modelValue), total)

  if (total <= 7) {
    return Array.from({ length: total }, (_, index) => index + 1) as Array<number | string>
  }

  const items: Array<number | string> = [1]
  const start = Math.max(2, current - 2)
  const end = Math.min(total - 1, current + 2)

  if (start > 2) items.push('left-ellipsis')
  for (let page = start; page <= end; page++) items.push(page)
  if (end < total - 1) items.push('right-ellipsis')
  items.push(total)

  return items
})

function selectPage(page: number) {
  if (props.disabled || page < 1 || page > props.totalPages || page === props.modelValue) return
  emit('update:modelValue', page)
}
</script>

<template>
  <nav v-if="totalPages > 1" class="base-pagination" aria-label="Пагинация">
    <button
      type="button"
      class="pagination-control pagination-arrow"
      :disabled="disabled || modelValue <= 1"
      aria-label="Предыдущая страница"
      @click="selectPage(modelValue - 1)"
    >
      <i class="fa-solid fa-chevron-left" aria-hidden="true" />
      <span class="pagination-arrow-label">Назад</span>
    </button>

    <div class="pagination-pages">
      <template v-for="item in pageItems" :key="item">
        <span v-if="typeof item === 'string'" class="pagination-ellipsis" aria-hidden="true">…</span>
        <button
          v-else
          type="button"
          class="pagination-control pagination-page"
          :class="{ 'is-current': item === modelValue }"
          :disabled="disabled"
          :aria-current="item === modelValue ? 'page' : undefined"
          :aria-label="`Страница ${item}`"
          @click="selectPage(item)"
        >
          {{ item }}
        </button>
      </template>
    </div>

    <button
      type="button"
      class="pagination-control pagination-arrow"
      :disabled="disabled || modelValue >= totalPages"
      aria-label="Следующая страница"
      @click="selectPage(modelValue + 1)"
    >
      <span class="pagination-arrow-label">Вперёд</span>
      <i class="fa-solid fa-chevron-right" aria-hidden="true" />
    </button>

    <span class="pagination-summary">
      Страница {{ modelValue }} из {{ totalPages }}
      <template v-if="totalItems !== undefined"> · {{ totalItems }} записей</template>
    </span>
  </nav>
</template>

<style scoped lang="scss">
.base-pagination {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
  gap: var(--space-2);
  width: 100%;
  padding: var(--space-2) 0;
}

.pagination-pages {
  display: flex;
  align-items: center;
  gap: var(--space-1);
}

.pagination-control {
  min-width: 38px;
  height: 38px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  padding: 0 var(--space-3);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  color: var(--color-text-secondary);
  font: inherit;
  font-size: var(--text-sm);
  cursor: pointer;
  transition: background var(--transition-fast), color var(--transition-fast), border-color var(--transition-fast);

  &:hover:not(:disabled) {
    border-color: var(--color-brand);
    color: var(--color-brand);
  }

  &:disabled {
    opacity: 0.4;
    cursor: not-allowed;
  }
}

.pagination-page.is-current {
  background: var(--color-brand);
  border-color: var(--color-brand);
  color: #fff;
  font-weight: var(--fw-semibold);
}

.pagination-ellipsis {
  min-width: 20px;
  text-align: center;
  color: var(--color-text-tertiary);
}

.pagination-summary {
  flex-basis: 100%;
  text-align: center;
  color: var(--color-text-tertiary);
  font-size: var(--text-xs);
}

@media (max-width: 480px) {
  .base-pagination { gap: var(--space-1); }
  .pagination-arrow { padding: 0 var(--space-2); }
  .pagination-arrow-label { display: none; }
}
</style>
