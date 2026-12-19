<script setup lang="ts">
import type { Motorcycle } from '~/types'
import type { MaintenanceRecord, MaintenanceRecordWork } from '~/types/maintenance_v2'

definePageMeta({ middleware: 'auth' })
useSeoMeta({ title: 'Центр обслуживания', robots: 'noindex' })

const api = useApi()
const toast = useToast()
const { data: motorcycles, pending, error, refresh } = await useAsyncData(
  'maintenance-center',
  () => api.motorcycle.list(),
  { default: () => [] },
)

const records = ref<MaintenanceRecord[]>([])
const recordsLoading = ref(false)
const activeTab = ref<'planned' | 'history'>('planned')
const searchQuery = ref('')
const filterMotorcycleId = ref<string>('all')
const sortAsc = ref(true)
const editorMotorcycle = ref<Motorcycle | null>(null)
const editingRecord = ref<MaintenanceRecord | null>(null)
const completionRecord = ref<MaintenanceRecord | null>(null)
const planView = ref<'list' | 'calendar'>('list')
const mobileSearchOpen = ref(false)
const expandedRecordIds = ref<Set<number>>(new Set())
const calendarMonth = ref(new Date())
const plannedCost = computed(() => allPlannedWorks.value.reduce((sum, { work }) => sum + (work.cost || 0), 0))
const completedWorksCount = computed(() => records.value
  .filter(record => record.status === 'completed' && record.completed_date && record.completed_date >= twelveMonthsAgo.value)
  .reduce((sum, record) => sum + record.works.filter(work => work.status === 'completed').length, 0))
const allWorksCount = computed(() => records.value.reduce((sum, record) => sum + record.works.length, 0))
const progressPercent = computed(() => allWorksCount.value ? Math.round(completedWorksCount.value / allWorksCount.value * 100) : 0)
const completedRecords = computed(() => historyRecords.value)
const historyWorkCount = computed(() => completedRecords.value.reduce((sum, record) => sum + record.works.filter(work => work.status === 'completed').length, 0))
function recordCost(record: MaintenanceRecord) {
  return record.total_cost || record.works.reduce((sum, work) => sum + (work.status === 'completed' ? work.cost || 0 : 0), 0)
}
const historyTotalCost = computed(() => completedRecords.value.reduce((sum, record) => sum + recordCost(record), 0))
const historyAverageCost = computed(() => completedRecords.value.length ? Math.round(historyTotalCost.value / completedRecords.value.length) : 0)
const historyPeriodLabel = computed(() => {
  const dates = completedRecords.value.map(record => record.completed_date).filter((date): date is string => !!date).sort()
  if (!dates.length) return 'Нет данных'
  const first = new Date(dates[0] + 'T00:00:00')
  const last = new Date(dates[dates.length - 1] + 'T00:00:00')
  const monthYear = (date: Date) => date.toLocaleDateString('ru-RU', { month: 'short', year: 'numeric' })
  return first.getMonth() === last.getMonth() && first.getFullYear() === last.getFullYear()
    ? monthYear(first)
    : `${monthYear(first)} — ${monthYear(last)}`
})
const historyGroups = computed(() => {
  const groups = new Map<string, MaintenanceRecord[]>()
  for (const record of historyRecords.value) {
    const year = record.completed_date?.slice(0, 4) || 'Без даты'
    const list = groups.get(year) || []
    list.push(record)
    groups.set(year, list)
  }
  return [...groups.entries()].sort(([a], [b]) => b.localeCompare(a)).map(([year, items]) => ({ year, items }))
})
const historyMonthlyExpenses = computed(() => {
  const months = Array.from({ length: 8 }, (_, index) => {
    const date = new Date()
    date.setDate(1)
    date.setMonth(date.getMonth() - (7 - index))
    const key = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`
    return { key, label: date.toLocaleDateString('ru-RU', { month: 'short' }).replace('.', ''), value: 0 }
  })
  for (const record of completedRecords.value) {
    if (!record.completed_date) continue
    const month = months.find(item => item.key === record.completed_date!.slice(0, 7))
    if (month) month.value += recordCost(record)
  }
  return months
})
const historyChartMax = computed(() => Math.max(1, ...historyMonthlyExpenses.value.map(item => item.value)))

const plannedGroups = computed(() => {
  const groups = new Map<number | null, MaintenanceRecord[]>()
  for (const record of plannedRecords.value) {
    const mileage = record.planned_mileage ?? record.works
      .map(work => work.schedule_mode === 'custom' ? work.planned_mileage : null)
      .filter((value): value is number => value != null)
      .sort((a, b) => a - b)[0] ?? null
    const list = groups.get(mileage) || []
    list.push(record)
    groups.set(mileage, list)
  }
  return [...groups.entries()]
    .sort(([a], [b]) => (a ?? Number.MAX_SAFE_INTEGER) - (b ?? Number.MAX_SAFE_INTEGER))
    .map(([mileage, items]) => ({ mileage, items }))
})
const calendarTitle = computed(() => calendarMonth.value.toLocaleDateString('ru-RU', { month: 'long', year: 'numeric' }))
const calendarDays = computed(() => {
  const year = calendarMonth.value.getFullYear()
  const month = calendarMonth.value.getMonth()
  const firstDay = new Date(year, month, 1)
  const offset = (firstDay.getDay() + 6) % 7
  const daysInMonth = new Date(year, month + 1, 0).getDate()
  return [...Array(offset).fill(''), ...Array.from({ length: daysInMonth }, (_, index) =>
    [year, String(month + 1).padStart(2, '0'), String(index + 1).padStart(2, '0')].join('-'))]
})
const calendarRecords = computed(() => activeTab.value === 'history'
  ? historyRecords.value.filter(record => record.completed_date)
  : plannedRecords.value.filter(record => record.planned_date || record.works.some(work => work.planned_date)))
function recordsForCalendarDay(day: string) {
  return activeTab.value === 'history'
    ? calendarRecords.value.filter(record => record.completed_date === day)
    : calendarRecords.value.filter(record => record.planned_date === day || record.works.some(work => work.planned_date === day))
}
function changeCalendarMonth(offset: number) {
  calendarMonth.value = new Date(calendarMonth.value.getFullYear(), calendarMonth.value.getMonth() + offset, 1)
}
function toggleRecord(recordId: number) {
  const next = new Set(expandedRecordIds.value)
  if (next.has(recordId)) next.delete(recordId)
  else next.add(recordId)
  expandedRecordIds.value = next
}
function workScheduleLabel(record: MaintenanceRecord, work: MaintenanceRecordWork) {
  if (work.repeat_enabled) {
    const parts = [
      work.repeat_interval_km ? `Каждые ${formatMileage(work.repeat_interval_km)}` : '',
      work.repeat_interval_days ? `Каждые ${work.repeat_interval_days} дн.` : '',
    ].filter(Boolean)
    return parts.join(' · ')
  }
  if (work.schedule_mode === 'custom') {
    return work.planned_mileage != null ? formatMileage(work.planned_mileage) : formatDate(work.planned_date)
  }
  if (record.planned_mileage != null) return '—'
  return record.planned_date ? formatDate(record.planned_date) : '—'
}
async function duplicateRecord(record: MaintenanceRecord) {
  try {
    await api.maintenanceV2.repeat(record.id, {
      title: record.title,
      planned_date: record.planned_date,
      planned_mileage: record.planned_mileage,
      comment: record.comment,
      work_ids: (record.status === 'completed' ? record.works : record.works.filter(work => work.status !== 'completed')).map(work => work.id),
    })
    toast.success('Копия обслуживания создана')
    await loadRecords()
    await refresh()
  } catch (duplicateError: any) {
    toast.error(duplicateError?.data?.message || duplicateError?.message || 'Не удалось создать копию обслуживания')
  }
}


const motoOptions = computed(() => [
  { value: 'all', label: 'Все мотоциклы' },
  ...(motorcycles.value || []).map(moto => ({ value: String(moto.id), label: moto.name })),
])
const motorcycleById = computed(() => new Map((motorcycles.value || []).map(moto => [moto.id, moto])))
const visibleRecords = computed(() => {
  const query = searchQuery.value.trim().toLocaleLowerCase('ru-RU').replace(/\\s+/g, ' ')
  const selectedMotorcycleId = filterMotorcycleId.value === 'all'
    ? null
    : Number(filterMotorcycleId.value)

  return records.value.filter(record => {
    if (selectedMotorcycleId !== null && record.motorcycle_id !== selectedMotorcycleId) return false
    if (!query) return true

    const motorcycleName = motorcycleById.value.get(record.motorcycle_id)?.name || ''
    const searchableText = [
      record.title,
      record.comment || '',
      motorcycleName,
      ...record.works.flatMap(work => [work.title, work.note || '', work.category || '', work.kind || '']),
    ].join(' ').toLocaleLowerCase('ru-RU').replace(/\\s+/g, ' ')

    return searchableText.includes(query)
  })
})
const plannedRecords = computed(() => visibleRecords.value
  .filter(record => record.status === 'planned' || record.status === 'in_progress')
  .sort((a, b) => {
    const dateA = a.planned_date || '9999-12-31'
    const dateB = b.planned_date || '9999-12-31'
    const result = dateA.localeCompare(dateB) || (a.planned_mileage ?? Number.MAX_SAFE_INTEGER) - (b.planned_mileage ?? Number.MAX_SAFE_INTEGER)
    return sortAsc.value ? result : -result
  }))
const historyRecords = computed(() => visibleRecords.value
  .filter(record => record.status === 'completed')
  .sort((a, b) => (b.completed_date || '').localeCompare(a.completed_date || '') || b.id - a.id))
const activeRecords = computed(() => records.value.filter(record => record.status !== 'cancelled'))
const allPlannedWorks = computed(() => activeRecords.value
  .filter(record => record.status !== 'completed')
  .flatMap(record => record.works.filter(work => work.status !== 'completed').map(work => ({ record, work }))))
const overdueCount = computed(() => allPlannedWorks.value.filter(({ record, work }) => dueStatus(record, work) === 'overdue').length)
const completedLast12m = computed(() => records.value.filter(record =>
  record.status === 'completed' && record.completed_date && record.completed_date >= twelveMonthsAgo.value,
).length)
const totalCost = computed(() => records.value
  .filter(record => record.status === 'completed')
  .reduce((sum, record) => sum + (record.total_cost || record.works.reduce((workSum, work) => workSum + (work.status === 'completed' ? work.cost || 0 : 0), 0)), 0))
const costLast12m = computed(() => records.value
  .filter(record => record.status === 'completed' && record.completed_date && record.completed_date >= twelveMonthsAgo.value)
  .reduce((sum, record) => sum + (record.total_cost || record.works.reduce((workSum, work) => workSum + (work.status === 'completed' ? work.cost || 0 : 0), 0)), 0))
const twelveMonthsAgo = computed(() => {
  const date = new Date()
  date.setFullYear(date.getFullYear() - 1)
  return localDateString(date)
})
const upcoming = computed(() => [...allPlannedWorks.value]
  .sort((a, b) => {
    const dateA = a.work.planned_date || a.record.planned_date || '9999-12-31'
    const dateB = b.work.planned_date || b.record.planned_date || '9999-12-31'
    return dateA.localeCompare(dateB)
      || ((a.work.planned_mileage ?? a.record.planned_mileage ?? Number.MAX_SAFE_INTEGER)
        - (b.work.planned_mileage ?? b.record.planned_mileage ?? Number.MAX_SAFE_INTEGER))
  })
  .slice(0, 3))

function localDateString(date = new Date()) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}
function formatDate(value?: string | null) {
  if (!value) return '—'
  return new Date(`${value}T00:00:00`).toLocaleDateString('ru-RU', { day: 'numeric', month: 'short', year: 'numeric' })
}
function formatMileage(value?: number | null) {
  return value == null ? '' : new Intl.NumberFormat('ru-RU').format(value) + ' км'
}
function formatCost(value?: number | null) {
  return new Intl.NumberFormat('ru-RU', { style: 'currency', currency: 'RUB', maximumFractionDigits: 0 }).format(value || 0)
}
function dueStatus(record: MaintenanceRecord, work: MaintenanceRecordWork): 'overdue' | 'soon' | 'normal' {
  const date = work.schedule_mode === 'custom' && work.planned_date ? work.planned_date : record.planned_date
  const mileage = work.schedule_mode === 'custom' && work.planned_mileage != null ? work.planned_mileage : record.planned_mileage
  const today = localDateString()
  const motoMileage = motorcycleById.value.get(record.motorcycle_id)?.mileage ?? null
  const dateOverdue = !!date && date <= today
  const mileageOverdue = mileage != null && motoMileage != null && mileage <= motoMileage
  if (dateOverdue || mileageOverdue) return 'overdue'
  const daysLeft = date ? Math.ceil((new Date(`${date}T00:00:00`).getTime() - new Date(`${today}T00:00:00`).getTime()) / 86400000) : null
  const kmLeft = mileage != null && motoMileage != null ? mileage - motoMileage : null
  if ((daysLeft != null && daysLeft <= 14) || (kmLeft != null && kmLeft <= 500)) return 'soon'
  return 'normal'
}
function dueLabel(record: MaintenanceRecord, work: MaintenanceRecordWork) {
  const status = dueStatus(record, work)
  return status === 'overdue' ? 'Просрочено' : status === 'soon' ? 'Скоро' : ''
}
async function loadRecords() {
  if (!motorcycles.value?.length) { records.value = []; return }
  recordsLoading.value = true
  try {
    const responses = await Promise.all(motorcycles.value.map(moto => api.maintenanceV2.list(moto.id)))
    records.value = responses.flat().filter(record => record.status !== 'cancelled')
  } catch (loadError: any) {
    toast.error(loadError?.data?.message || loadError?.message || 'Не удалось загрузить обслуживание')
  } finally {
    recordsLoading.value = false
  }
}
function openCreate() {
  const moto = filterMotorcycleId.value === 'all'
    ? motorcycles.value?.[0]
    : motorcycles.value?.find(item => item.id === Number(filterMotorcycleId.value))
  if (!moto) return
  editorMotorcycle.value = moto
  editingRecord.value = null
}
function openEdit(record: MaintenanceRecord) {
  if (record.status !== 'planned' && record.status !== 'completed') return
  editorMotorcycle.value = motorcycleById.value.get(record.motorcycle_id) || null
  editingRecord.value = record
}
function closeEditor() { editorMotorcycle.value = null; editingRecord.value = null }
async function onSaved() {
  closeEditor()
  await loadRecords()
  await refresh()
}
function openCompletion(record: MaintenanceRecord) {
  if (record.status === 'completed' || !record.works.some(work => work.status !== 'completed')) return
  completionRecord.value = record
}
function closeCompletion() { completionRecord.value = null }
async function onCompleted() {
  closeCompletion()
  await loadRecords()
  await refresh()
}
async function cancelRecord(record: MaintenanceRecord) {
  if (!window.confirm(`Отменить обслуживание «${record.title}»?`)) return
  try {
    await api.maintenanceV2.cancel(record.id)
    toast.success('Обслуживание отменено')
    await loadRecords()
  } catch (cancelError: any) {
    toast.error(cancelError?.data?.message || cancelError?.message || 'Не удалось отменить обслуживание')
  }
}
async function deleteRecord(record: MaintenanceRecord) {
  if (!window.confirm(`Окончательно удалить обслуживание «${record.title}» и все его работы?`)) return
  try {
    await api.maintenanceV2.remove(record.id)
    toast.success('Обслуживание удалено')
    await loadRecords()
  } catch (deleteError: any) {
    toast.error(deleteError?.data?.message || deleteError?.message || 'Не удалось удалить обслуживание')
  }
}
watch(motorcycles, () => { void loadRecords() }, { immediate: true })
watch(plannedRecords, (items) => {
  if (!expandedRecordIds.value.size && items.length) expandedRecordIds.value = new Set([items[0].id])
}, { immediate: true })
</script>

<template>
  <div class="center-page maintenance-center">
    <header class="page-header">
      <div>
        <h1 class="page-title">Центр обслуживания</h1>
        <p class="page-subtitle">Планируйте обслуживание и ведите единую историю работ</p>
      </div>
      <BaseButton v-if="motorcycles?.length" variant="primary" class="new-maintenance" @click="openCreate">
        <template #icon><i class="fa-solid fa-layer-group"></i></template>
        Новое обслуживание
      </BaseButton>
    </header>

    <MaintenanceRecordModal v-if="editorMotorcycle" :motorcycle="editorMotorcycle" :record="editingRecord" @close="closeEditor" @saved="onSaved" />
    <MaintenanceCompletionModal v-if="completionRecord" :record="completionRecord" :motorcycle="motorcycleById.get(completionRecord.motorcycle_id)!" @close="closeCompletion" @completed="onCompleted" />

    <div v-if="pending || recordsLoading" class="loading">
      <BaseSkeleton height="80px" rounded />
      <BaseSkeleton height="200px" rounded />
    </div>
    <div v-else-if="error" class="error">
      <p>Не удалось загрузить гараж.</p>
      <BaseButton @click="refresh()">Повторить</BaseButton>
    </div>
    <template v-else-if="!motorcycles?.length">
      <BaseEmptyState title="Гараж пуст" description="Добавьте мотоцикл, чтобы вести историю его обслуживания.">
        <template #action><BaseButton to="/garage/new" variant="primary">Добавить мотоцикл</BaseButton></template>
      </BaseEmptyState>
    </template>
    <template v-else>
      <div class="stats-grid">
        <template v-if="activeTab === 'planned'">
          <BaseCard padding="md" class="stat-card"><div class="stat-icon"><i class="fa-regular fa-calendar"></i></div><div class="stat-info"><span class="stat-label">В плане</span><span class="stat-value">{{ allPlannedWorks.length }}</span></div></BaseCard>
          <BaseCard padding="md" class="stat-card stat-card--danger"><div class="stat-icon"><i class="fa-solid fa-triangle-exclamation"></i></div><div class="stat-info"><span class="stat-label">Просрочено</span><span class="stat-value text-danger">{{ overdueCount }}</span></div></BaseCard>
          <BaseCard padding="md" class="stat-card"><div class="stat-icon"><i class="fa-regular fa-circle-check"></i></div><div class="stat-info"><span class="stat-label">Выполнено за 12 мес.</span><span class="stat-value">{{ completedLast12m }}</span></div></BaseCard>
          <BaseCard padding="md" class="stat-card"><div class="stat-icon"><i class="fa-solid fa-coins"></i></div><div class="stat-info"><span class="stat-label">Расходы (план)</span><span class="stat-value">{{ formatCost(plannedCost) }}</span></div></BaseCard>
        </template>
        <template v-else>
          <BaseCard padding="md" class="stat-card"><div class="stat-icon"><i class="fa-regular fa-calendar-check"></i></div><div class="stat-info"><span class="stat-label">Всего обслуживаний</span><span class="stat-value">{{ completedRecords.length }}</span></div></BaseCard>
          <BaseCard padding="md" class="stat-card"><div class="stat-icon"><i class="fa-solid fa-coins"></i></div><div class="stat-info"><span class="stat-label">Общие расходы</span><span class="stat-value">{{ formatCost(historyTotalCost) }}</span></div></BaseCard>
          <BaseCard padding="md" class="stat-card"><div class="stat-icon"><i class="fa-solid fa-list-check"></i></div><div class="stat-info"><span class="stat-label">Выполнено работ</span><span class="stat-value">{{ historyWorkCount }}</span></div></BaseCard>
          <BaseCard padding="md" class="stat-card"><div class="stat-icon"><i class="fa-regular fa-clock"></i></div><div class="stat-info"><span class="stat-label">Период</span><span class="stat-value history-period">{{ historyPeriodLabel }}</span></div></BaseCard>
        </template>
      </div>

      <div class="tabs">
        <button class="tab-btn" :class="{ 'tab-btn--active': activeTab === 'planned' }" @click="activeTab = 'planned'">
          План <span class="badge">{{ plannedRecords.length }}</span>
        </button>
        <button class="tab-btn" :class="{ 'tab-btn--active': activeTab === 'history' }" @click="activeTab = 'history'">
          История <span class="badge">{{ historyRecords.length }}</span>
        </button>
      </div>

      <div v-if="activeTab === 'planned'" class="main-layout plan-layout">
        <div class="main-col">
          <div class="filters-bar">
            <BaseSelect v-model="filterMotorcycleId" :options="motoOptions" class="filter-select" />
            <div class="search-box" :class="{ 'search-box--mobile-open': mobileSearchOpen }">
              <i class="fa-solid fa-magnifying-glass"></i>
              <input v-model="searchQuery" type="text" placeholder="Поиск по обслуживанию..." class="search-input" />
              <button v-if="searchQuery" type="button" class="clear-search" aria-label="Очистить поиск" @click="searchQuery = ''">×</button>
            </div>
            <div class="view-switch">
              <button type="button" class="search-toggle" aria-label="Поиск" @click="mobileSearchOpen = !mobileSearchOpen"><i class="fa-solid fa-magnifying-glass"></i></button>
              <button type="button" :class="{ active: planView === 'list' }" aria-label="Список" @click="planView = 'list'"><i class="fa-solid fa-list"></i></button>
              <button type="button" :class="{ active: planView === 'calendar' }" aria-label="Календарь" @click="planView = 'calendar'"><i class="fa-regular fa-calendar"></i></button>
            </div>
          </div>

          <div v-if="planView === 'list'" class="plan-groups">
            <div v-if="!plannedGroups.length" class="empty-list">Запланированных обслуживаний пока нет.</div>
            <section v-for="group in plannedGroups" :key="group.mileage ?? 'no-mileage'" class="mileage-group">
              <header class="mileage-heading">
                <span class="mileage-pill">{{ group.mileage == null ? 'Без пробега' : formatMileage(group.mileage) }}</span>
                <span v-if="group.mileage != null && motorcycleById.get(group.items[0].motorcycle_id)?.mileage != null" class="mileage-separator">•</span>
                <span v-if="group.mileage != null && motorcycleById.get(group.items[0].motorcycle_id)?.mileage != null" class="mileage-next">Ближайшее</span>
              </header>

              <article v-for="record in group.items" :key="record.id" class="plan-record" :class="{ expanded: expandedRecordIds.has(record.id) }">
                <div class="plan-record-main">
                  <button type="button" class="record-expand" :aria-label="expandedRecordIds.has(record.id) ? 'Свернуть работы' : 'Развернуть работы'" @click="toggleRecord(record.id)">
                    <i class="fa-solid fa-chevron-down"></i>
                  </button>
                  <div class="record-symbol"><i class="fa-solid fa-wrench"></i></div>
                  <button type="button" class="record-summary" @click="toggleRecord(record.id)">
                    <strong>{{ record.title }}</strong>
                    <span class="record-meta">
                      <span><i class="fa-solid fa-motorcycle"></i> {{ motorcycleById.get(record.motorcycle_id)?.name || 'Мотоцикл' }}</span>
                      <span><i class="fa-solid fa-gauge-high"></i> {{ formatMileage(record.planned_mileage ?? group.mileage) || 'Пробег не указан' }}</span>
                      <span class="status-pill status-planned">{{ record.status === 'in_progress' ? 'В процессе' : 'В плане' }}</span>
                    </span>
                  </button>
                  <span class="work-count">{{ record.works.filter(work => work.status !== 'completed').length }} {{ record.works.length === 1 ? 'работа' : 'работы' }}</span>
                  <div class="record-actions">
                    <button type="button" class="action-btn" title="Редактировать" aria-label="Редактировать" @click="openEdit(record)"><i class="fa-solid fa-pen"></i></button>
                    <button type="button" class="action-btn" title="Создать повтор" aria-label="Создать повтор" @click="duplicateRecord(record)"><i class="fa-regular fa-clone"></i></button>
                    <button type="button" class="action-btn" title="Отменить" aria-label="Отменить обслуживание" @click="cancelRecord(record)"><i class="fa-solid fa-ban"></i></button>
                    <button type="button" class="action-btn danger" title="Удалить" aria-label="Удалить" @click="deleteRecord(record)"><i class="fa-solid fa-trash"></i></button>
                  </div>
                </div>

                <div v-if="expandedRecordIds.has(record.id)" class="record-works">
                  <div v-for="work in record.works" :key="work.id" class="plan-work">
                    <span class="work-check"><i class="fa-regular fa-circle-check"></i></span>
                    <span class="work-title">{{ work.title }}</span>
                    <span class="work-schedule">{{ workScheduleLabel(record, work) }}</span>
                    <strong class="work-cost">{{ formatCost(work.cost) }}</strong>
                  </div>
                  <div class="record-footer">
                    <span v-if="record.comment" class="record-comment">{{ record.comment }}</span>
                  </div>
                  <div class="record-mobile-actions">
                    <div class="mobile-actions-group">
                      <button type="button" class="action-btn" title="Редактировать" aria-label="Редактировать" @click="openEdit(record)"><i class="fa-solid fa-pen"></i></button>
                      <button type="button" class="action-btn" title="Создать повтор" aria-label="Создать повтор" @click="duplicateRecord(record)"><i class="fa-regular fa-clone"></i></button>
                      <button type="button" class="action-btn" title="Отменить" aria-label="Отменить обслуживание" @click="cancelRecord(record)"><i class="fa-solid fa-ban"></i></button>
                      <button type="button" class="action-btn danger" title="Удалить" aria-label="Удалить" @click="deleteRecord(record)"><i class="fa-solid fa-trash"></i></button>
                    </div>
                    <div v-if="record.works.some(work => work.status !== 'completed')" class="complete-maintenance-wrap">
                      <button type="button" class="complete-maintenance-btn" @click="openCompletion(record)">
                        <i class="fa-solid fa-check"></i>
                        <span>Завершить обслуживание</span>
                      </button>
                    </div>
                  </div>
                </div>
              </article>
            </section>
          </div>

          <div v-else class="calendar-panel">
            <header class="calendar-header">
              <button type="button" class="action-btn" aria-label="Предыдущий месяц" @click="changeCalendarMonth(-1)"><i class="fa-solid fa-chevron-left"></i></button>
              <h3>{{ calendarTitle }}</h3>
              <button type="button" class="action-btn" aria-label="Следующий месяц" @click="changeCalendarMonth(1)"><i class="fa-solid fa-chevron-right"></i></button>
            </header>
            <div class="calendar-grid">
              <span v-for="weekday in ['Пн','Вт','Ср','Чт','Пт','Сб','Вс']" :key="weekday" class="calendar-weekday">{{ weekday }}</span>
              <div v-for="(day, index) in calendarDays" :key="day || 'blank-' + index" class="calendar-day" :class="{ 'calendar-day--empty': !day, 'calendar-day--today': day === localDateString(), 'calendar-day--has-events': day && recordsForCalendarDay(day).length }">
                <template v-if="day">
                  <span>{{ Number(day.slice(-2)) }}</span>
                  <div v-for="record in recordsForCalendarDay(day)" :key="record.id" class="calendar-event" :title="record.title">{{ record.title }}</div>
                </template>
              </div>
            </div>
            <p v-if="!calendarRecords.length" class="calendar-empty">В календаре пока нет работ с плановой датой. Обслуживания, запланированные по пробегу, доступны в режиме списка.</p>
            <p v-else class="calendar-hint">Обслуживания, запланированные только по пробегу, доступны в режиме списка.</p>
          </div>
        </div>

        <aside class="side-col">
          <section class="side-card upcoming-card">
            <h3 class="widget-title"><i class="fa-regular fa-calendar"></i> Ближайшее обслуживание</h3>
            <div v-if="!upcoming.length" class="widget-empty">Нет запланированных работ.</div>
            <button v-for="item in upcoming" :key="item.record.id + '-' + item.work.id" type="button" class="upcoming-item" @click="toggleRecord(item.record.id)">
              <strong>{{ item.work.title }}</strong>
              <span class="wi-moto">{{ motorcycleById.get(item.record.motorcycle_id)?.name || 'Мотоцикл' }}</span>
              <span class="upcoming-meta"><span><i class="fa-solid fa-gauge-high"></i> {{ formatMileage(item.work.planned_mileage ?? item.record.planned_mileage) || 'Пробег не указан' }}</span><span><i class="fa-regular fa-clock"></i> {{ item.work.planned_date || item.record.planned_date ? formatDate(item.work.planned_date || item.record.planned_date) : 'По пробегу' }}</span></span>
            </button>
          </section>

          <section class="side-card">
            <h3 class="widget-title">Сводка плана</h3>
            <div class="summary-row"><span><i class="fa-solid fa-layer-group"></i> Запланировано работ</span><strong>{{ allPlannedWorks.length }}</strong></div>
            <div class="summary-row"><span><i class="fa-solid fa-layer-group"></i> Всего работ</span><strong>{{ allWorksCount }}</strong></div>
            <div class="summary-row"><span><i class="fa-solid fa-ruble-sign"></i> Плановые расходы</span><strong>{{ formatCost(plannedCost) }}</strong></div>
          </section>

          <section class="side-card progress-card">
            <h3 class="widget-title">Прогресс обслуживания</h3>
            <div class="progress-content">
              <div class="progress-ring" :style="{ '--progress': progressPercent + '%' }"><strong>{{ progressPercent }}%</strong></div>
              <div class="progress-info">
                <span>Выполнено за 12 мес.</span>
                <strong>{{ completedWorksCount }} из {{ allWorksCount }} работ</strong>
                <div class="progress-track"><span :style="{ width: progressPercent + '%' }"></span></div>
              </div>
            </div>
          </section>
        </aside>
      </div>

      <div v-else class="history-layout">
        <div class="history-main">
          <div class="filters-bar history-filters">
            <BaseSelect v-model="filterMotorcycleId" :options="motoOptions" class="filter-select" />
            <div class="search-box"><i class="fa-solid fa-magnifying-glass"></i><input v-model="searchQuery" type="text" placeholder="Поиск по обслуживанию..." class="search-input" /><button v-if="searchQuery" type="button" class="clear-search" aria-label="Очистить поиск" @click="searchQuery = ''">×</button></div>
            <div class="view-switch">
              <button type="button" :class="{ active: planView === 'list' }" aria-label="Список" @click="planView = 'list'"><i class="fa-solid fa-list"></i></button>
              <button type="button" :class="{ active: planView === 'calendar' }" aria-label="Календарь" @click="planView = 'calendar'"><i class="fa-regular fa-calendar"></i></button>
            </div>
          </div>
          <div v-if="planView === 'calendar'" class="calendar-panel">
            <header class="calendar-header">
              <button type="button" class="action-btn" aria-label="Предыдущий месяц" @click="changeCalendarMonth(-1)"><i class="fa-solid fa-chevron-left"></i></button>
              <h3>{{ calendarTitle }}</h3>
              <button type="button" class="action-btn" aria-label="Следующий месяц" @click="changeCalendarMonth(1)"><i class="fa-solid fa-chevron-right"></i></button>
            </header>
            <div class="calendar-grid">
              <span v-for="weekday in ['Пн','Вт','Ср','Чт','Пт','Сб','Вс']" :key="weekday" class="calendar-weekday">{{ weekday }}</span>
              <div v-for="(day, index) in calendarDays" :key="day || 'blank-' + index" class="calendar-day" :class="{ 'calendar-day--empty': !day, 'calendar-day--today': day === localDateString(), 'calendar-day--has-events': day && recordsForCalendarDay(day).length }">
                <template v-if="day">
                  <span>{{ Number(day.slice(-2)) }}</span>
                  <button v-for="record in recordsForCalendarDay(day)" :key="record.id" type="button" class="calendar-event" :title="record.title" @click="toggleRecord(record.id)">{{ record.title }}</button>
                </template>
              </div>
            </div>
            <p v-if="!calendarRecords.length" class="calendar-empty">В этом месяце пока нет завершённых обслуживаний.</p>
            <p v-else class="calendar-hint">В календаре отображаются даты завершения обслуживания.</p>
          </div>
          <div v-else class="history-timeline">
            <div v-if="!historyGroups.length" class="empty-list">История обслуживания пока пуста.</div>
            <section v-for="group in historyGroups" :key="group.year" class="history-year-group">
              <header class="mileage-heading"><span class="mileage-pill">{{ group.year }}</span></header>
              <div class="history-year-records">
                <article v-for="record in group.items" :key="record.id" class="plan-record history-record" :class="{ expanded: expandedRecordIds.has(record.id) }">
                  <div class="plan-record-main">
                    <button type="button" class="record-expand" :aria-label="expandedRecordIds.has(record.id) ? 'Свернуть работы' : 'Показать работы'" @click="toggleRecord(record.id)"><i class="fa-solid fa-chevron-down"></i></button>
                    <div class="record-symbol"><i class="fa-solid fa-wrench"></i></div>
                    <button type="button" class="record-summary" @click="toggleRecord(record.id)">
                      <strong>{{ record.title }}</strong>
                      <span class="record-meta">
                        <span><i class="fa-solid fa-motorcycle"></i> {{ motorcycleById.get(record.motorcycle_id)?.name || 'Мотоцикл' }}</span>
                        <span><i class="fa-regular fa-calendar"></i> {{ formatDate(record.completed_date) }}</span>
                        <span><i class="fa-solid fa-gauge-high"></i> {{ formatMileage(record.completed_mileage) || 'Пробег не указан' }}</span>
                        <span class="status-pill status-completed">Выполнено</span>
                      </span>
                    </button>
                    <span class="work-count">{{ record.works.length }} {{ record.works.length === 1 ? 'работа' : 'работы' }}</span>
                    <div class="record-actions history-actions">
                      <button type="button" class="action-btn" title="Просмотр работ" aria-label="Просмотр работ" @click="toggleRecord(record.id)"><i class="fa-regular fa-eye"></i></button>
                      <button type="button" class="action-btn" title="Редактировать" aria-label="Редактировать" @click="openEdit(record)"><i class="fa-solid fa-pen"></i></button>
                      <button type="button" class="action-btn" title="Создать повтор" aria-label="Создать повтор" @click="duplicateRecord(record)"><i class="fa-regular fa-clone"></i></button>
                      <button type="button" class="action-btn danger" title="Удалить обслуживание" aria-label="Удалить обслуживание" @click="deleteRecord(record)"><i class="fa-solid fa-trash"></i></button>
                    </div>
                    <strong class="history-record-total">{{ formatCost(recordCost(record)) }}</strong>
                  </div>
                  <div v-if="expandedRecordIds.has(record.id)" class="record-works">
                    <div v-for="work in record.works" :key="work.id" class="plan-work">
                      <span class="work-check work-check--completed"><i class="fa-solid fa-circle-check"></i></span>
                      <span class="work-title">{{ work.title }}</span>
                      <span class="work-schedule">{{ formatDate(work.completed_date) }}</span>
                      <strong class="work-cost">{{ formatCost(work.cost) }}</strong>
                    </div>
                    <div v-if="record.comment" class="record-footer"><span class="record-comment">{{ record.comment }}</span></div>
                    <div class="record-mobile-actions history-mobile-actions">
                      <button type="button" class="action-btn" title="Просмотр работ" aria-label="Просмотр работ" @click="toggleRecord(record.id)"><i class="fa-regular fa-eye"></i></button>
                      <button type="button" class="action-btn" title="Редактировать" aria-label="Редактировать" @click="openEdit(record)"><i class="fa-solid fa-pen"></i></button>
                      <button type="button" class="action-btn" title="Создать повтор" aria-label="Создать повтор" @click="duplicateRecord(record)"><i class="fa-regular fa-clone"></i></button>
                      <button type="button" class="action-btn danger" title="Удалить обслуживание" aria-label="Удалить обслуживание" @click="deleteRecord(record)"><i class="fa-solid fa-trash"></i></button>
                    </div>
                  </div>
                </article>
              </div>
            </section>
          </div>
        </div>
        <aside class="side-col history-side">
          <section class="side-card">
            <h3 class="widget-title"><i class="fa-solid fa-chart-simple"></i> Сводка истории</h3>
            <div class="summary-row"><span><i class="fa-solid fa-wrench"></i> Обслуживаний</span><strong>{{ completedRecords.length }}</strong></div>
            <div class="summary-row"><span><i class="fa-solid fa-coins"></i> Общие расходы</span><strong>{{ formatCost(historyTotalCost) }}</strong></div>
            <div class="summary-row"><span><i class="fa-solid fa-list-check"></i> Выполнено работ</span><strong>{{ historyWorkCount }}</strong></div>
            <div class="summary-row"><span><i class="fa-solid fa-calculator"></i> Средняя стоимость</span><strong>{{ formatCost(historyAverageCost) }}</strong></div>
          </section>
          <section class="side-card expense-chart-card">
            <h3 class="widget-title">Динамика расходов</h3>
            <div v-if="historyTotalCost === 0" class="widget-empty">Нет данных о расходах за выбранный период.</div>
            <div v-else class="expense-chart">
              <div class="expense-chart-scale"><span>{{ formatCost(historyChartMax) }}</span><span>{{ formatCost(historyChartMax * .66) }}</span><span>{{ formatCost(historyChartMax * .33) }}</span><span>0 ₽</span></div>
              <div class="expense-chart-bars">
                <div v-for="month in historyMonthlyExpenses" :key="month.key" class="expense-month">
                  <div class="expense-bar-track"><span class="expense-bar" :style="{ height: (month.value / historyChartMax * 100) + '%' }" :title="month.label + ': ' + formatCost(month.value)"></span></div>
                  <span class="expense-month-label">{{ month.label }}</span>
                </div>
              </div>
            </div>
          </section>
        </aside>
      </div>
    </template>
  </div>
</template>

<style scoped lang="scss">
.center-page { display:flex; flex-direction:column; gap:var(--space-4); min-width:0; }
.page-header { display:flex; align-items:center; justify-content:space-between; gap:var(--space-4); }
.page-title { font-size:var(--text-2xl); font-weight:var(--fw-bold); line-height:1.2; }
.page-subtitle { margin-top:.25rem; color:var(--color-text-secondary); }
.new-maintenance { flex-shrink:0; }
.stats-grid { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:var(--space-3); }
.stat-card { display:flex; align-items:center; gap:var(--space-3); min-width:0; }
.stat-icon { display:grid; place-items:center; width:3rem; height:3rem; flex:0 0 3rem; border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-brand); font-size:1.35rem; }
.stat-card--danger .stat-icon { color:var(--color-danger); }
.stat-info { display:flex; min-width:0; flex:1; flex-direction:column; gap:.15rem; }
.stat-label { color:var(--color-text-secondary); font-size:var(--text-xs); }
.stat-value { font-size:var(--text-xl); font-weight:var(--fw-bold); overflow-wrap:anywhere; }
.text-danger { color:var(--color-danger); }
.tabs { display:flex; gap:var(--space-4); border-bottom:1px solid var(--color-border); }
.tab-btn { display:flex; align-items:center; gap:.5rem; padding:.55rem .8rem; margin-bottom:-1px; border:0; border-bottom:2px solid transparent; background:none; color:var(--color-text-secondary); cursor:pointer; }
.tab-btn--active { color:var(--color-brand); border-bottom-color:var(--color-brand); font-weight:var(--fw-semibold); }
.badge { display:grid; place-items:center; min-width:1.45rem; height:1.45rem; padding:0 .35rem; border-radius:999px; background:var(--color-surface-secondary); color:var(--color-text-primary); font-size:var(--text-xs); }
.main-layout { display:grid; grid-template-columns:minmax(0,1fr) 320px; gap:var(--space-4); align-items:start; }
.main-col,.side-col { display:flex; min-width:0; flex-direction:column; gap:var(--space-4); }
.filters-bar { display:flex; align-items:center; gap:.65rem; min-width:0; }
.filter-select { width:220px; flex:0 0 220px; }
.search-box { position:relative; flex:1; min-width:0; }
.search-box>i { position:absolute; left:.8rem; top:50%; transform:translateY(-50%); color:var(--color-text-tertiary); }
.search-input { width:100%; min-height:2.55rem; padding:.55rem 2.2rem .55rem 2.4rem; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface); color:var(--color-text-primary); font:inherit; font-size:var(--text-sm); }
.clear-search { position:absolute; right:.5rem; top:50%; transform:translateY(-50%); border:0; background:none; color:var(--color-text-secondary); font-size:1.2rem; cursor:pointer; }
.view-switch { display:flex; gap:.25rem; padding:.2rem; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface); }
.view-switch button { display:grid; place-items:center; width:2.35rem; height:2.15rem; border:0; border-radius:var(--radius-sm); background:transparent; color:var(--color-text-secondary); cursor:pointer; }
.view-switch button.active { background:var(--color-brand); color:white; }
.search-toggle { display:none !important; }
.plan-groups,.history-list { display:flex; flex-direction:column; gap:.8rem; }
.mileage-group { display:flex; flex-direction:column; gap:.35rem; }
.mileage-heading { display:flex; align-items:center; gap:.65rem; padding:0 .55rem; }
.mileage-pill { padding:.28rem .8rem; border-radius:999px; background:var(--color-brand-soft); color:var(--color-brand); font-size:var(--text-sm); font-weight:var(--fw-semibold); }
.mileage-separator,.mileage-next { color:var(--color-brand); font-size:var(--text-xs); font-weight:var(--fw-semibold); }
.plan-record,.history-record { overflow:hidden; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface); }
.plan-record-main { display:flex; align-items:center; gap:.65rem; min-width:0; padding:.6rem .7rem; }
.record-expand { display:grid; place-items:center; width:1.55rem; height:1.55rem; flex:0 0 1.55rem; border:0; background:transparent; color:var(--color-text-secondary); cursor:pointer; }
.record-expand i { transition:transform .18s ease; }
.plan-record.expanded .record-expand i { transform:rotate(180deg); }
.record-symbol { display:grid; place-items:center; width:2.65rem; height:2.65rem; flex:0 0 2.65rem; border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-brand); font-size:1.25rem; }
.record-summary { display:flex; flex:1; min-width:0; flex-direction:column; gap:.3rem; padding:0; border:0; background:none; color:var(--color-text-primary); text-align:left; cursor:pointer; }
.record-summary>strong { overflow:hidden; font-size:var(--text-sm); font-weight:var(--fw-semibold); text-overflow:ellipsis; white-space:nowrap; }
.record-meta { display:flex; align-items:center; flex-wrap:wrap; gap:.65rem; color:var(--color-text-secondary); font-size:var(--text-xs); }
.record-meta>span { display:inline-flex; align-items:center; gap:.25rem; }
.status-pill { padding:.2rem .5rem; border-radius:999px; background:rgba(234,179,8,.14); color:#d5a92c; font-size:var(--text-xs); white-space:nowrap; }
.work-count { flex:0 0 auto; color:var(--color-text-secondary); font-size:var(--text-xs); white-space:nowrap; }
.record-actions { display:flex; align-items:center; gap:.25rem; }
.record-mobile-actions { display:none; align-items:center; justify-content:center; gap:.4rem; width:100%; padding-top:.65rem; border-top:1px solid var(--color-border-light); }
.mobile-actions-group {display: flex; flex-direction: row;}
.action-btn { display:grid; place-items:center; width:2.1rem; height:2.1rem; flex:0 0 2.1rem; border:1px solid var(--color-border); border-radius:var(--radius-sm); background:var(--color-surface-secondary); color:var(--color-text-secondary); cursor:pointer; }
.action-btn:hover { border-color:var(--color-brand); color:var(--color-brand); }
.action-btn.danger { color:var(--color-danger); }
.record-works { padding:0 .8rem .55rem 4.1rem; }
.plan-work { display:grid; grid-template-columns:1.5rem minmax(0,1fr) minmax(7rem,auto) auto; align-items:center; gap:.55rem; min-height:2.35rem; padding:.35rem 0; border-top:1px solid var(--color-border-light); font-size:var(--text-xs); }
.work-check { display:grid; place-items:center; color:var(--color-text-secondary); font-size:1.1rem; }
.work-title { min-width:0; color:var(--color-text-primary); }
.work-schedule { color:var(--color-text-secondary); }
.work-cost { color:var(--color-text-primary); white-space:nowrap; }
.record-footer { display:flex; align-items:center; justify-content:space-between; gap:.75rem; padding-top:.55rem; }
.complete-maintenance-wrap { display:flex; flex:1; justify-content:center; }
.complete-maintenance-btn { display:inline-flex; align-items:center; justify-content:center; gap:.5rem; min-height:2.35rem; padding:.45rem 1rem; border:1px solid color-mix(in srgb,var(--color-brand) 55%,var(--color-border)); border-radius:var(--radius-md); background:var(--color-brand-soft); color:var(--color-brand); font:inherit; font-size:var(--text-sm); font-weight:var(--fw-semibold); cursor:pointer; transition:background .15s ease,border-color .15s ease,transform .15s ease; }
.complete-maintenance-btn:hover { border-color:var(--color-brand); background:color-mix(in srgb,var(--color-brand) 16%,var(--color-surface)); }
.complete-maintenance-btn:active { transform:translateY(1px); }
.record-comment { color:var(--color-text-secondary); font-size:var(--text-xs); }
.side-card { display:flex; flex-direction:column; gap:.7rem; padding:var(--space-4); border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface); }
.widget-title { display:flex; align-items:center; gap:.6rem; margin:0; font-size:var(--text-base); font-weight:var(--fw-semibold); }
.widget-title i { color:var(--color-text-secondary); }
.widget-empty,.calendar-empty,.calendar-hint { color:var(--color-text-secondary); font-size:var(--text-sm); line-height:1.45; }
.upcoming-item { display:flex; flex-direction:column; gap:.35rem; width:100%; padding:.75rem; border:1px solid var(--color-border-light); border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-text-primary); text-align:left; cursor:pointer; }
.upcoming-item>strong { font-size:var(--text-sm); }
.wi-moto { color:var(--color-text-secondary); font-size:var(--text-xs); }
.upcoming-meta { display:flex; flex-wrap:wrap; gap:.8rem; color:var(--color-text-secondary); font-size:var(--text-xs); }
.upcoming-meta span { display:inline-flex; align-items:center; gap:.3rem; }
.summary-row { display:flex; align-items:center; justify-content:space-between; gap:.7rem; padding:.55rem 0; border-bottom:1px solid var(--color-border-light); font-size:var(--text-sm); }
.summary-row:last-child { padding-bottom:0; border-bottom:0; }
.summary-row>span { display:flex; align-items:center; gap:.6rem; color:var(--color-text-secondary); }
.summary-row>span i { color:var(--color-text-tertiary); }
.summary-row>strong { white-space:nowrap; }
.progress-content { display:flex; align-items:center; gap:1rem; }
.progress-ring { display:grid; place-items:center; width:7.25rem; height:7.25rem; flex:0 0 7.25rem; border-radius:50%; background:conic-gradient(var(--color-brand) var(--progress),var(--color-border) 0); position:relative; }
.progress-ring::before { content:""; position:absolute; inset:.55rem; border-radius:50%; background:var(--color-surface); }
.progress-ring strong { position:relative; z-index:1; font-size:var(--text-xl); }
.progress-info { display:flex; min-width:0; flex:1; flex-direction:column; gap:.4rem; font-size:var(--text-sm); }
.progress-info>span { color:var(--color-text-secondary); }
.progress-track { height:.55rem; overflow:hidden; border-radius:999px; background:var(--color-border); }
.progress-track span { display:block; height:100%; border-radius:inherit; background:var(--color-brand); }
.calendar-panel { padding:var(--space-4); border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface); }
.calendar-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:var(--space-3); }
.calendar-header h3 { margin:0; text-transform:capitalize; }
.calendar-grid { display:grid; grid-template-columns:repeat(7,minmax(0,1fr)); gap:.35rem; }
.calendar-weekday { padding:.45rem 0; color:var(--color-text-secondary); text-align:center; font-size:var(--text-xs); }
.calendar-day { display:flex; min-height:5.2rem; flex-direction:column; gap:.25rem; padding:.4rem; border:1px solid var(--color-border-light); border-radius:var(--radius-sm); font-size:var(--text-xs); }
.calendar-day--empty { border-color:transparent; }
.calendar-day--today { border-color:var(--color-brand); }
.calendar-day--has-events>span { color:var(--color-brand); font-weight:var(--fw-bold); }
.calendar-event { overflow:hidden; padding:.2rem .25rem; border-radius:3px; background:var(--color-brand-soft); color:var(--color-brand); text-overflow:ellipsis; white-space:nowrap; }
.calendar-hint { margin-top:.7rem; }.calendar-empty { margin-top:.7rem; }
.history-layout { display:flex; flex-direction:column; gap:var(--space-3); }
.history-period { font-size:var(--text-sm); white-space:normal; overflow-wrap:anywhere; line-height:1.35; }
.history-layout { display:grid; grid-template-columns:minmax(0,1fr) 320px; gap:var(--space-4); align-items:start; }
.history-main { display:flex; min-width:0; flex-direction:column; gap:var(--space-4); }
.history-side { position:sticky; top:var(--space-4); }
.history-timeline { display:flex; flex-direction:column; gap:.9rem; }
.history-year-group { display:flex; flex-direction:column; gap:.4rem; }
.history-year-records { display:flex; flex-direction:column; gap:.45rem; padding-left:.75rem; border-left:2px solid var(--color-border); }
.history-year-records .plan-record { position:relative; overflow:visible; }
.history-year-records .plan-record::before { content:""; position:absolute; left:-1.17rem; top:1.55rem; width:.55rem; height:.55rem; border:2px solid var(--color-surface); border-radius:50%; background:var(--color-brand); }
.history-record .plan-record-main { padding:.65rem .7rem; }
.status-completed { background:rgba(34,197,94,.14); color:#35bd78; }
.work-check--completed { color:#35bd78; }
.history-record-total { flex:0 0 auto; white-space:nowrap; font-size:var(--text-sm); }
.history-actions { margin-left:.2rem; justify-content:center; }
.expense-chart { display:grid; grid-template-columns:auto minmax(0,1fr); gap:.65rem; min-height:175px; padding-top:.35rem; }
.expense-chart-scale { display:flex; flex-direction:column; justify-content:space-between; padding-bottom:1.4rem; color:var(--color-text-secondary); font-size:.65rem; white-space:nowrap; }
.expense-chart-bars { display:grid; grid-template-columns:repeat(8,minmax(0,1fr)); gap:.4rem; align-items:stretch; }
.expense-month { display:flex; min-width:0; flex-direction:column; align-items:center; gap:.4rem; }
.expense-bar-track { display:flex; width:100%; height:145px; align-items:flex-end; overflow:hidden; border-bottom:1px solid var(--color-border); background:repeating-linear-gradient(to top,transparent 0,transparent calc(33.33% - 1px),var(--color-border-light) calc(33.33% - 1px),var(--color-border-light) 33.33%); }
.expense-bar { display:block; width:100%; border-radius:5px 5px 0 0; background:var(--color-brand); transition:height .2s ease; }
.expense-month-label { color:var(--color-text-secondary); font-size:.65rem; text-transform:capitalize; }

.history-filters .search-box { max-width:none; }
.history-record { padding:0; }
.history-record .record-works { padding-left:4.1rem; }
.history-record .plan-work { grid-template-columns:1.5rem minmax(0,1fr) minmax(6rem,auto) auto; }
.empty-list { padding:var(--space-6); border:1px dashed var(--color-border); border-radius:var(--radius-md); color:var(--color-text-secondary); text-align:center; }
.loading { display:flex; flex-direction:column; gap:var(--space-3); }
@media(max-width:1100px) {
  .main-layout { grid-template-columns:minmax(0,1fr) 290px; }
  .stats-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .plan-record-main { flex-wrap:wrap; }
}
@media(max-width:760px) {
  .main-layout { grid-template-columns:1fr; }
  .side-col { order:2; }
  .page-header { align-items:stretch; flex-direction:column; }
  .new-maintenance { width:100%; }
  .stats-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .stat-card { padding:.75rem; }
  .stat-icon { width:2.5rem; height:2.5rem; flex-basis:2.5rem; }
  .filter-select { width:auto; flex:1; max-width:none; }
  .search-box { display:none; }
  .search-box--mobile-open { display:block; position:absolute; z-index:5; left:0; right:0; top:calc(100% + .4rem); }
  .filters-bar { position:relative; }
  .search-toggle { display:grid !important; }
  .record-actions { margin-left:auto; }
  .work-count { margin-left:auto; }
  .history-layout { grid-template-columns:1fr; }
  .history-side { position:static; }
  .history-actions { display:flex; order:4; flex-basis:100%; margin-left:3.1rem; }
  .history-filters { flex-wrap:wrap; }
  .history-filters .view-switch { margin-left:auto; }
  .history-filters .search-box { display:block; flex-basis:100%; }
  .plan-record-main { gap:.45rem; padding:.65rem; }
  .record-summary { flex-basis:calc(100% - 5rem); }
  .record-expand { order:0; }
  .record-symbol { width:2.4rem; height:2.4rem; flex-basis:2.4rem; }
  .record-works { padding:0 .7rem .6rem 3.2rem; }
  .record-actions { display:none; }
  .record-mobile-actions { display:flex; flex-direction: column; justify-content:center; }
  .action-btn { width:2.45rem; height:2.45rem; flex-basis:2.45rem; }
  .plan-work { grid-template-columns:1.25rem minmax(0,1fr) auto; }
  .work-schedule { grid-column:2; grid-row:2; }
  .work-cost { grid-column:3; grid-row:1 / span 2; }
  .record-footer { align-items:flex-start; flex-direction:column; }
  .progress-content { justify-content:center; }
  .calendar-day { min-height:4rem; padding:.25rem; }
}
@media(max-width:480px) {
  .page-title { font-size:1.45rem; }
  .page-subtitle { font-size:var(--text-sm); }
  .stats-grid { gap:.5rem; }
  .stat-card { gap:.55rem; }
  .stat-label { font-size:.68rem; }
  .stat-value { font-size:1.05rem; }
  .tabs { gap:1.2rem; }
  .tab-btn { padding:.55rem .35rem; }
  .view-switch button { width:2.1rem; }
  .plan-record-main { align-items:flex-start; }
  .record-meta { gap:.4rem; }
  .record-meta .status-pill { display:none; }
  .record-summary>strong { white-space:normal; }
  .work-schedule { font-size:.68rem; }
  .history-period { font-size:.78rem; }
  .history-record-total { margin-left:auto; }
  .history-actions { display:none; }
  .history-mobile-actions { display:flex; flex-direction: row }
  .expense-chart-bars { gap:.2rem; }
  .expense-chart-scale { font-size:.58rem; }
  .calendar-day { min-height:3.5rem; }
  .calendar-event { display:none; }
}
</style>
