<script setup lang="ts">
import type { Manual } from '~/types'

definePageMeta({ middleware: ['auth', 'admin'] })
useSeoMeta({ title: 'Мануалы — Админка', robots: 'noindex' })

type ManualTab = 'all' | 'moderate' | 'approved' | 'rejected'
type SortOrder = 'asc' | 'desc'

interface AdminManualsResponse {
  manuals: Manual[]
  total: number
  pages: number
  current_page: number
  per_page: number
  has_prev: boolean
  has_next: boolean
  stats?: { moderate: number; approved: number; rejected: number; total: number }
}

const api = useApi()
const toast = useToast()

const activeTab = ref<ManualTab>('moderate')
const searchQuery = ref('')
const debouncedSearch = useDebounce(searchQuery, 350)
const sortOrder = ref<SortOrder>('desc')
const page = ref(1)
const perPage = ref(20)
const selectedMotorcycle = ref('')
const motorcycles = ref<Array<{ motorcycle: string; manuals_count: number }>>([])
const data = ref<AdminManualsResponse | null>(null)
const pending = ref(false)
const processingManualId = ref<number | null>(null)

const tabs: { value: ManualTab; label: string }[] = [
  { value: 'all', label: 'Все' },
  { value: 'moderate', label: 'На модерации' },
  { value: 'approved', label: 'Одобренные' },
  { value: 'rejected', label: 'Отклонённые' },
]

const tabCounts = computed(() => ({
  all: data.value?.stats?.total ?? (activeTab.value === 'all' ? data.value?.total ?? 0 : 0),
  moderate: data.value?.stats?.moderate ?? (activeTab.value === 'moderate' ? data.value?.total ?? 0 : 0),
  approved: data.value?.stats?.approved ?? (activeTab.value === 'approved' ? data.value?.total ?? 0 : 0),
  rejected: data.value?.stats?.rejected ?? (activeTab.value === 'rejected' ? data.value?.total ?? 0 : 0),
}))

let loadSequence = 0

async function loadManuals() {
  const sequence = ++loadSequence
  pending.value = true

  try {
    const result = await api.admin.getManualsForModeration({
      status: activeTab.value,
      page: page.value,
      per_page: perPage.value,
      search: debouncedSearch.value.trim() || undefined,
      motorcycle: selectedMotorcycle.value || undefined,
      sort_order: sortOrder.value,
    })

    if (sequence !== loadSequence) return
    data.value = result

    if (result.pages > 0 && page.value > result.pages) {
      page.value = result.pages
    }
  } catch (error: any) {
    if (sequence === loadSequence) {
      toast.error(error?.message || 'Не удалось загрузить мануалы')
    }
  } finally {
    if (sequence === loadSequence) pending.value = false
  }
}

async function loadMotorcycles() {
  try {
    const result = await api.admin.getManualMotorcycles()
    motorcycles.value = result.motorcycles
  } catch (error: any) {
    toast.error(error?.message || 'Не удалось загрузить список мотоциклов')
  }
}

onMounted(() => {
  loadManuals()
  loadMotorcycles()
})

watch([debouncedSearch, activeTab, perPage, sortOrder, selectedMotorcycle], () => {
  if (page.value !== 1) page.value = 1
  else loadManuals()
})
watch(page, loadManuals)

const formatDate = (iso?: string | null) => {
  if (!iso) return '—'
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return '—'
  return date.toLocaleString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

const statusLabels: Record<Manual['status'], string> = {
  moderate: 'На модерации',
  approved: 'Одобрен',
  rejected: 'Отклонён',
}

function toggleSort() {
  sortOrder.value = sortOrder.value === 'desc' ? 'asc' : 'desc'
}

function clearSearch() {
  searchQuery.value = ''
}

async function approveManual(manual: Manual) {
  if (processingManualId.value !== null) return
  processingManualId.value = manual.id
  try {
    await api.admin.approveManual(manual.id)
    toast.success(`Мануал «${manual.title}» одобрен`)
    await loadManuals()
  } catch (error: any) {
    toast.error(error?.message || 'Не удалось одобрить мануал')
  } finally {
    processingManualId.value = null
  }
}

const rejectingManual = ref<Manual | null>(null)
const rejectionReason = ref('')
const isRejecting = ref(false)

function openReject(manual: Manual) {
  rejectingManual.value = manual
  rejectionReason.value = ''
}

async function submitReject() {
  if (!rejectingManual.value || !rejectionReason.value.trim()) {
    toast.error('Укажите причину отклонения')
    return
  }
  if (processingManualId.value !== null) return

  const manual = rejectingManual.value
  isRejecting.value = true
  processingManualId.value = manual.id
  try {
    await api.admin.rejectManual(manual.id, rejectionReason.value.trim())
    toast.success('Мануал отклонён')
    rejectingManual.value = null
    await loadManuals()
  } catch (error: any) {
    toast.error(error?.message || 'Не удалось отклонить мануал')
  } finally {
    isRejecting.value = false
    processingManualId.value = null
  }
}

async function reconsiderManual(manual: Manual) {
  if (processingManualId.value !== null) return
  if (!confirm(`Отправить мануал «${manual.title}» на повторную модерацию?`)) return

  processingManualId.value = manual.id
  try {
    await api.admin.reconsiderManual(manual.id)
    toast.success('Мануал отправлен на повторную модерацию')
    await loadManuals()
  } catch (error: any) {
    toast.error(error?.message || 'Не удалось отправить мануал на модерацию')
  } finally {
    processingManualId.value = null
  }
}

async function deleteManual(manual: Manual) {
  if (processingManualId.value !== null) return
  if (!confirm(`Удалить мануал «${manual.title}»? Это действие нельзя отменить.`)) return

  processingManualId.value = manual.id
  try {
    await api.admin.deleteManual(manual.id)
    toast.success('Мануал удалён')
    if (data.value?.manuals.length === 1 && page.value > 1) page.value -= 1
    else await loadManuals()
  } catch (error: any) {
    toast.error(error?.message || 'Не удалось удалить мануал')
  } finally {
    processingManualId.value = null
  }
}
</script>

<template>
  <div class="admin-manuals-page">
    <header class="page-header">
      <div>
        <h1 class="page-title">Мануалы</h1>
        <p class="page-subtitle">Модерация, редактирование и управление пользовательскими инструкциями.</p>
      </div>
      <div v-if="data" class="total-summary">
        <span class="total-summary__value">{{ data.stats?.total ?? data.total }}</span>
        <span class="total-summary__label">всего мануалов</span>
      </div>
    </header>

    <section class="toolbar" aria-label="Поиск и настройки списка">
      <label class="search-field">
        <i class="fa-solid fa-magnifying-glass" aria-hidden="true"></i>
        <input
          v-model="searchQuery"
          type="search"
          placeholder="Поиск по названию мануала..."
          aria-label="Поиск по названию мануала"
        />
        <button
          v-if="searchQuery"
          type="button"
          class="search-clear"
          aria-label="Очистить поиск"
          @click="clearSearch"
        >
          <i class="fa-solid fa-xmark" aria-hidden="true"></i>
        </button>
      </label>

      <label class="motorcycle-filter">
        <span>Мотоцикл</span>
        <select v-model="selectedMotorcycle" aria-label="Фильтр по мотоциклу">
          <option value="">Все мотоциклы</option>
          <option
            v-for="item in motorcycles"
            :key="item.motorcycle"
            :value="item.motorcycle"
          >
            {{ item.motorcycle }} ({{ item.manuals_count }})
          </option>
        </select>
      </label>

      <label class="page-size">
        <span>На странице</span>
        <select v-model.number="perPage" aria-label="Количество мануалов на странице">
          <option :value="10">10</option>
          <option :value="20">20</option>
          <option :value="50">50</option>
        </select>
      </label>
    </section>

    <nav class="tabs" aria-label="Фильтр по статусу мануалов">
      <button
        v-for="tab in tabs"
        :key="tab.value"
        type="button"
        class="tab"
        :class="{ 'tab--active': activeTab === tab.value }"
        :aria-current="activeTab === tab.value ? 'page' : undefined"
        @click="activeTab = tab.value"
      >
        <span>{{ tab.label }}</span>
        <span class="tab-count">{{ tabCounts[tab.value] }}</span>
      </button>
    </nav>

    <BaseCard padding="none" class="table-card">
      <div v-if="pending" class="loading" aria-live="polite">
        <BaseSkeleton v-for="i in 6" :key="i" height="58px" />
      </div>

      <div v-else-if="!data?.manuals.length" class="empty">
        <i class="fa-regular fa-folder-open empty__icon" aria-hidden="true"></i>
        <strong>{{ searchQuery ? 'Ничего не найдено' : 'Здесь пока пусто' }}</strong>
        <span>
          {{ searchQuery || selectedMotorcycle ? 'Измените параметры фильтрации или сбросьте их.' : 'В этой категории пока нет мануалов.' }}
        </span>
        <BaseButton
          v-if="searchQuery || selectedMotorcycle"
          variant="secondary"
          size="sm"
          @click="() => { clearSearch(); selectedMotorcycle = '' }"
        >
          Сбросить фильтры
        </BaseButton>
      </div>

      <div v-else class="table-wrap">
        <table class="manuals-table">
          <thead>
            <tr>
              <th class="id-column">ID</th>
              <th>Название</th>
              <th>Автор</th>
              <th>Мотоцикл</th>
              <th>
                <button
                  type="button"
                  class="sort-button"
                  :aria-label="sortOrder === 'desc' ? 'Сначала новые' : 'Сначала старые'"
                  @click="toggleSort"
                >
                  Дата создания
                  <i
                    class="fa-solid"
                    :class="sortOrder === 'desc' ? 'fa-arrow-down-wide-short' : 'fa-arrow-up-short-wide'"
                    aria-hidden="true"
                  ></i>
                </button>
              </th>
              <th>Статус</th>
              <th class="actions-column">Действия</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="manual in data.manuals" :key="manual.id">
              <td class="text-mono">{{ manual.id }}</td>
              <td class="title-cell">
                <NuxtLink :to="`/manuals/${manual.id}`" class="manual-link" target="_blank">
                  {{ manual.title }}
                </NuxtLink>
              </td>
              <td>{{ manual.author_username || '—' }}</td>
              <td>{{ manual.motorcycle || '—' }}</td>
              <td class="date-cell">{{ formatDate(manual.created_at) }}</td>
              <td>
                <span class="status-badge" :class="`status-badge--${manual.status}`">
                  <span class="status-badge__dot"></span>
                  {{ statusLabels[manual.status] || manual.status }}
                </span>
              </td>
              <td>
                <div class="actions">
                  <BaseButton
                    v-if="manual.status === 'moderate'"
                    variant="primary"
                    size="sm"
                    icon-only
                    title="Одобрить"
                    aria-label="Одобрить мануал"
                    :disabled="processingManualId !== null"
                    @click="approveManual(manual)"
                  >
                    <i class="fa-solid fa-check" aria-hidden="true"></i>
                  </BaseButton>
                  <BaseButton
                    v-if="manual.status === 'moderate'"
                    variant="danger"
                    size="sm"
                    icon-only
                    title="Отклонить"
                    aria-label="Отклонить мануал"
                    :disabled="processingManualId !== null"
                    @click="openReject(manual)"
                  >
                    <i class="fa-solid fa-xmark" aria-hidden="true"></i>
                  </BaseButton>
                  <BaseButton
                    :to="`/manuals/edit/${manual.id}?from=admin`"
                    variant="secondary"
                    size="sm"
                    icon-only
                    title="Редактировать"
                    aria-label="Редактировать мануал"
                  >
                    <i class="fa-solid fa-pen" aria-hidden="true"></i>
                  </BaseButton>
                  <BaseButton
                    v-if="manual.status !== 'moderate'"
                    variant="ghost"
                    size="sm"
                    icon-only
                    title="Отправить на повторную модерацию"
                    aria-label="Отправить на повторную модерацию"
                    :disabled="processingManualId !== null"
                    @click="reconsiderManual(manual)"
                  >
                    <i class="fa-solid fa-rotate-right" aria-hidden="true"></i>
                  </BaseButton>
                  <BaseButton
                    variant="danger"
                    size="sm"
                    icon-only
                    title="Удалить"
                    aria-label="Удалить мануал"
                    :disabled="processingManualId !== null"
                    @click="deleteManual(manual)"
                  >
                    <i class="fa-solid fa-trash" aria-hidden="true"></i>
                  </BaseButton>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </BaseCard>

    <BasePagination
      v-if="data"
      v-model="page"
      :total-pages="data.pages"
      :total-items="data.total"
      :disabled="pending"
    />

    <BaseModal v-if="rejectingManual" title="Отклонить мануал" @close="rejectingManual = null">
      <div class="reject-form">
        <p>Вы отклоняете мануал <strong>«{{ rejectingManual.title }}»</strong>.</p>
        <BaseTextarea
          v-model="rejectionReason"
          label="Причина отклонения"
          placeholder="Например: недостаточно информации, нарушает правила..."
          required
        />
      </div>
      <template #footer>
        <BaseButton variant="ghost" size="sm" :disabled="isRejecting" @click="rejectingManual = null">
          Отмена
        </BaseButton>
        <BaseButton variant="danger" size="sm" :loading="isRejecting" @click="submitReject">
          Отклонить
        </BaseButton>
      </template>
    </BaseModal>
  </div>
</template>

<style scoped lang="scss">
@use '~/assets/styles/breakpoints' as *;

.admin-manuals-page { display: flex; flex-direction: column; gap: var(--space-5); }
.page-header { display: flex; align-items: flex-start; justify-content: space-between; gap: var(--space-4); }
.page-title { font-size: var(--text-2xl); font-weight: var(--fw-bold); }
.page-subtitle { color: var(--color-text-secondary); margin-top: var(--space-1); }
.total-summary { display: flex; flex-direction: column; align-items: flex-end; white-space: nowrap; }
.total-summary__value { font-size: var(--text-xl); font-weight: var(--fw-bold); font-variant-numeric: tabular-nums; }
.total-summary__label { color: var(--color-text-tertiary); font-size: var(--text-xs); }

.toolbar {
  display: flex; align-items: center; gap: var(--space-3); flex-wrap: wrap;
  padding: var(--space-3); border: 1px solid var(--color-border);
  border-radius: var(--radius-md); background: var(--color-surface);
}
.search-field {
  position: relative; display: flex; align-items: center; flex: 1 1 280px; min-width: 220px;
  color: var(--color-text-tertiary);
  > i { position: absolute; left: var(--space-3); pointer-events: none; }
  input {
    width: 100%; min-height: 40px; padding: 0 42px 0 38px;
    border: 1px solid var(--color-border); border-radius: var(--radius-md);
    background: var(--color-surface); color: var(--color-text); font: inherit; font-size: var(--text-sm);
    &:focus { outline: none; border-color: var(--color-brand); box-shadow: var(--shadow-focus); }
    &::placeholder { color: var(--color-text-tertiary); }
  }
}
.search-clear {
  position: absolute; right: var(--space-2); width: 28px; height: 28px;
  display: grid; place-items: center; border-radius: var(--radius-sm);
  color: var(--color-text-tertiary);
  &:hover { background: var(--color-surface-hover); color: var(--color-text); }
}
.motorcycle-filter, .page-size {
  display: inline-flex; align-items: center; gap: var(--space-2);
  color: var(--color-text-secondary); font-size: var(--text-sm); white-space: nowrap;
}
.motorcycle-filter select, .page-size select {
  min-height: 40px; max-width: 320px; padding: 0 var(--space-3);
  border: 1px solid var(--color-border); border-radius: var(--radius-md);
  background: var(--color-surface); color: var(--color-text);
}

.tabs { display: flex; gap: var(--space-2); border-bottom: 1px solid var(--color-border); overflow-x: auto; }
.tab {
  display: inline-flex; align-items: center; gap: var(--space-2); padding: var(--space-3) var(--space-2);
  margin-bottom: -1px; color: var(--color-text-secondary); border-bottom: 2px solid transparent;
  white-space: nowrap; font-size: var(--text-sm); font-weight: var(--fw-medium);
  transition: color 0.15s, border-color 0.15s;
  &:hover { color: var(--color-text); }
}
.tab--active { color: var(--color-brand); border-bottom-color: var(--color-brand); }
.tab-count {
  min-width: 22px; padding: 2px 6px; border-radius: var(--radius-full);
  background: var(--color-surface-secondary); color: var(--color-text-secondary);
  text-align: center; font-size: var(--text-xs); font-variant-numeric: tabular-nums;
}
.tab--active .tab-count { background: var(--color-brand-soft); color: var(--color-brand); }

.table-card { overflow: hidden; }
.table-wrap { overflow-x: auto; }
.manuals-table {
  width: 100%; border-collapse: collapse; font-size: var(--text-sm);
  th {
    text-align: left; padding: var(--space-3); font-weight: var(--fw-semibold);
    color: var(--color-text-tertiary); border-bottom: 1px solid var(--color-border); white-space: nowrap;
  }
  td { padding: var(--space-3); border-bottom: 1px solid var(--color-border-light); vertical-align: middle; }
  tr:last-child td { border-bottom: none; }
  tbody tr:hover td { background: var(--color-surface-hover); }
}
.id-column { width: 64px; }
.actions-column { width: 1%; }
.title-cell { min-width: 220px; max-width: 380px; }
.manual-link {
  color: var(--color-text); font-weight: var(--fw-medium); text-decoration: none;
  &:hover { color: var(--color-brand); text-decoration: underline; }
}
.text-mono { font-family: var(--font-mono); font-size: var(--text-xs); }
.date-cell { white-space: nowrap; color: var(--color-text-secondary); font-size: var(--text-xs); }
.sort-button {
  display: inline-flex; align-items: center; gap: var(--space-2); color: inherit;
  font: inherit; font-weight: inherit; white-space: nowrap;
  &:hover { color: var(--color-brand); }
}
.status-badge {
  display: inline-flex; align-items: center; gap: 7px; padding: 4px 9px;
  border-radius: var(--radius-full); font-size: var(--text-xs); font-weight: var(--fw-medium); white-space: nowrap;
}
.status-badge__dot { width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
.status-badge--moderate { background: var(--color-warning-soft); color: var(--color-warning-strong); }
.status-badge--approved { background: var(--color-success-soft); color: var(--color-success-strong); }
.status-badge--rejected { background: var(--color-danger-soft); color: var(--color-danger-strong); }
.actions { display: flex; align-items: center; justify-content: flex-end; gap: var(--space-1); min-width: 152px; }
.loading { display: flex; flex-direction: column; gap: var(--space-2); padding: var(--space-4); }
.empty {
  min-height: 220px; display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: var(--space-2); padding: var(--space-8); text-align: center; color: var(--color-text-secondary);
  strong { color: var(--color-text); font-weight: var(--fw-semibold); }
  span { font-size: var(--text-sm); }
}
.empty__icon { margin-bottom: var(--space-2); font-size: 28px; color: var(--color-text-tertiary); }
.reject-form { display: flex; flex-direction: column; gap: var(--space-4); }

@include sm-down {
  .page-header { flex-direction: column; }
  .total-summary { align-items: flex-start; }
  .toolbar { align-items: stretch; }
  .search-field { flex-basis: 100%; }
  .page-size, .motorcycle-filter { justify-content: space-between; }
  .motorcycle-filter select { flex: 1; max-width: none; }
  .actions { min-width: 0; }
}
</style>
