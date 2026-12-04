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
</script>

<template>
  <div class="center-page">
    <header class="page-header">
      <div>
        <h1 class="page-title">Центр обслуживания</h1>
        <p class="page-subtitle">Планируйте обслуживание и ведите единую историю работ</p>
      </div>
      <BaseButton v-if="motorcycles?.length" variant="primary" @click="openCreate">
        <template #icon><i class="fa-solid fa-layer-group"></i></template>
        Новое обслуживание
      </BaseButton>
    </header>

    <MaintenanceRecordModal
      v-if="editorMotorcycle"
      :motorcycle="editorMotorcycle"
      :record="editingRecord"
      @close="closeEditor"
      @saved="onSaved"
    />

    <MaintenanceCompletionModal
      v-if="completionRecord"
      :record="completionRecord"
      :motorcycle="motorcycleById.get(completionRecord.motorcycle_id)!"
      @close="closeCompletion"
      @completed="onCompleted"
    />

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
        <BaseCard padding="md" class="stat-card">
          <div class="stat-icon"><i class="fa-regular fa-calendar"></i></div>
          <div class="stat-info"><span class="stat-label">В плане</span><span class="stat-value">{{ allPlannedWorks.length }}</span></div>
        </BaseCard>
        <BaseCard padding="md" class="stat-card stat-card--danger">
          <div class="stat-icon"><i class="fa-solid fa-triangle-exclamation"></i></div>
          <div class="stat-info"><span class="stat-label">Просрочено</span><span class="stat-value text-danger">{{ overdueCount }}</span></div>
        </BaseCard>
        <BaseCard padding="md" class="stat-card">
          <div class="stat-icon"><i class="fa-regular fa-circle-check"></i></div>
          <div class="stat-info"><span class="stat-label">Выполнено за 12 мес.</span><span class="stat-value">{{ completedLast12m }}</span></div>
        </BaseCard>
        <BaseCard padding="md" class="stat-card">
          <div class="stat-icon"><i class="fa-solid fa-coins"></i></div>
          <div class="stat-info"><span class="stat-label">Расходы</span><span class="stat-value text-success">{{ formatCost(totalCost) }}</span></div>
        </BaseCard>
      </div>

      <div class="main-layout">
        <div class="main-col">
          <div class="filters-bar">
            <BaseSelect v-model="filterMotorcycleId" :options="motoOptions" class="filter-select" />
            <div class="search-box">
              <i class="fa-solid fa-magnifying-glass"></i>
              <input v-model="searchQuery" type="text" placeholder="Поиск по обслуживанию и работам..." class="search-input" />
            </div>
            <button v-if="activeTab === 'planned'" class="btn-sort" @click="sortAsc = !sortAsc">
              <i class="fa-solid fa-arrow-down-up-across-line"></i> {{ sortAsc ? 'По возрастанию' : 'По убыванию' }}
            </button>
          </div>

          <div class="tabs">
            <button class="tab-btn" :class="{ 'tab-btn--active': activeTab === 'planned' }" @click="activeTab = 'planned'">
              План <span v-if="plannedRecords.length" class="badge">{{ plannedRecords.length }}</span>
            </button>
            <button class="tab-btn" :class="{ 'tab-btn--active': activeTab === 'history' }" @click="activeTab = 'history'">
              История <span v-if="historyRecords.length" class="badge">{{ historyRecords.length }}</span>
            </button>
          </div>

          <div class="list-container">
            <div v-if="activeTab === 'planned' && !plannedRecords.length" class="empty-list">Запланированных обслуживаний пока нет.</div>
            <div v-if="activeTab === 'history' && !historyRecords.length" class="empty-list">История обслуживания пока пуста.</div>

            <template v-if="activeTab === 'planned'">
              <article v-for="record in plannedRecords" :key="record.id" class="record-row">
                <div class="record-main">
                  <div class="record-heading">
                    <span class="moto-badge">{{ motorcycleById.get(record.motorcycle_id)?.name || 'Мотоцикл' }}</span>
                    <h3>{{ record.title }}</h3>
                    <span class="status-pill status-planned">{{ record.status === 'in_progress' ? 'В процессе' : 'В плане' }}</span>
                  </div>
                  <div class="record-meta">
                    <span v-if="record.planned_date"><i class="fa-regular fa-calendar"></i> {{ formatDate(record.planned_date) }}</span>
                    <span v-if="record.planned_mileage != null"><i class="fa-solid fa-gauge-high"></i> {{ formatMileage(record.planned_mileage) }}</span>
                    <span>{{ record.works.length }} {{ record.works.length === 1 ? 'работа' : 'работ' }}</span>
                  </div>
                  <ul class="work-list">
                    <li v-for="work in record.works" :key="work.id" class="work-row">
                      <div class="work-info">
                        <strong>{{ work.title }}</strong>
                        <small v-if="work.note">{{ work.note }}</small>
                        <small v-if="work.status !== 'completed' && dueLabel(record, work)" :class="'due-' + dueStatus(record, work)">{{ dueLabel(record, work) }}</small>
                        <small v-if="work.repeat_enabled" class="repeat-info">Повтор: {{ [work.repeat_interval_km ? 'каждые ' + formatMileage(work.repeat_interval_km) : '', work.repeat_interval_days ? 'каждые ' + work.repeat_interval_days + ' дн.' : ''].filter(Boolean).join(' · ') }}</small>
                      </div>
                      <strong class="work-cost">{{ formatCost(work.cost) }}</strong>
                      <span v-if="work.status === 'completed'" class="done-label"><i class="fa-solid fa-check"></i> Готово</span>
                    </li>
                  </ul>
                  <p v-if="record.comment" class="record-comment">{{ record.comment }}</p>
                  <BaseButton
                    v-if="record.status !== 'completed' && record.works.some(work => work.status !== 'completed')"
                    size="sm" variant="primary"
                    @click="openCompletion(record)"
                  >Завершить обслуживание</BaseButton>
                </div>
                <div class="record-actions">
                  <button class="action-btn" title="Редактировать" @click="openEdit(record)"><i class="fa-solid fa-pen"></i></button>
                  <button class="action-btn" title="Отменить" @click="cancelRecord(record)"><i class="fa-solid fa-ban"></i></button>
                  <button class="action-btn danger" title="Удалить" @click="deleteRecord(record)"><i class="fa-solid fa-trash"></i></button>
                </div>
              </article>
            </template>

            <template v-else>
              <article v-for="record in historyRecords" :key="record.id" class="record-row">
                <div class="record-main">
                  <div class="record-heading">
                    <span class="moto-badge">{{ motorcycleById.get(record.motorcycle_id)?.name || 'Мотоцикл' }}</span>
                    <h3>{{ record.title }}</h3>
                    <span class="status-pill status-completed">Выполнено</span>
                  </div>
                  <div class="record-meta">
                    <span><i class="fa-regular fa-calendar-check"></i> {{ formatDate(record.completed_date) }}</span>
                    <span v-if="record.completed_mileage != null"><i class="fa-solid fa-gauge-high"></i> {{ formatMileage(record.completed_mileage) }}</span>
                    <strong>{{ formatCost(record.total_cost) }}</strong>
                  </div>
                  <ul class="work-list">
                    <li v-for="work in record.works" :key="work.id" class="work-row">
                      <div class="work-info">
                        <strong>{{ work.title }}</strong>
                        <small v-if="work.note">{{ work.note }}</small>
                        <small v-if="work.completed_mileage != null">{{ formatMileage(work.completed_mileage) }} · {{ formatDate(work.completed_date) }}</small>
                      </div>
                      <strong class="work-cost">{{ formatCost(work.cost) }}</strong>
                    </li>
                  </ul>
                  <p v-if="record.comment" class="record-comment">{{ record.comment }}</p>
                  <p v-if="record.source_record_id" class="repeat-info">Повторное обслуживание</p>
                </div>
                <div class="record-actions">
                  <button class="action-btn" title="Редактировать" @click="openEdit(record)"><i class="fa-solid fa-pen"></i></button>
                  <button class="action-btn danger" title="Удалить" @click="deleteRecord(record)"><i class="fa-solid fa-trash"></i></button>
                </div>
              </article>
            </template>
          </div>
        </div>

        <aside class="side-col">
          <BaseCard padding="md" class="widget-card">
            <h3 class="widget-title"><i class="fa-regular fa-calendar-days"></i> Ближайшее обслуживание</h3>
            <div v-if="!upcoming.length" class="widget-empty">Нет запланированных работ.</div>
            <div v-for="item in upcoming" :key="item.record.id + '-' + item.work.id" class="widget-item">
              <strong>{{ item.work.title }}</strong>
              <span class="wi-moto">{{ motorcycleById.get(item.record.motorcycle_id)?.name || 'Мотоцикл' }}</span>
              <span class="wi-date">{{ item.work.planned_date || item.record.planned_date ? formatDate(item.work.planned_date || item.record.planned_date) : formatMileage(item.work.planned_mileage ?? item.record.planned_mileage) }}</span>
            </div>
          </BaseCard>
          <BaseCard padding="md" class="widget-card">
            <h3 class="widget-title"><i class="fa-solid fa-sack-dollar"></i> Расходы на обслуживание</h3>
            <div class="expense-item"><span>За 12 месяцев</span><strong>{{ formatCost(costLast12m) }}</strong></div>
            <div class="expense-item"><span>За всё время</span><strong>{{ formatCost(totalCost) }}</strong></div>
          </BaseCard>
        </aside>
      </div>
    </template>
  </div>
</template>

<style scoped lang="scss">
@use '~/assets/styles/breakpoints' as *;
.center-page { display:flex; flex-direction:column; gap:var(--space-5); }
.page-header { display:flex; flex-direction:column; gap:var(--space-4); @include sm-up { flex-direction:row; align-items:center; justify-content:space-between; } }
.page-title { font-size:var(--text-2xl); font-weight:var(--fw-bold); }
.page-subtitle { margin-top:var(--space-1); color:var(--color-text-secondary); }
.stats-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:var(--space-3); }
.stat-card { display:flex; align-items:center; gap:var(--space-3); }
.stat-icon { width:40px; height:40px; flex-shrink:0; display:grid; place-items:center; border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-brand); font-size:18px; }
.stat-card--danger .stat-icon { color:var(--color-danger); }
.stat-info { display:flex; flex-direction:column; }
.stat-label { color:var(--color-text-tertiary); font-size:var(--text-xs); text-transform:uppercase; }
.stat-value { font-size:var(--text-xl); font-weight:var(--fw-bold); }
.text-danger { color:var(--color-danger); } .text-success { color:var(--color-success); }
.main-layout { display:grid; grid-template-columns:1fr; gap:var(--space-5); @include lg-up { grid-template-columns:minmax(0,1fr) 320px; } }
.main-col,.side-col { display:flex; min-width:0; flex-direction:column; gap:var(--space-4); }
.filters-bar { display:flex; flex-wrap:wrap; align-items:center; gap:var(--space-3); }
.filter-select { width:100%; max-width:250px; }
.search-box { position:relative; flex:1; min-width:200px; }
.search-box i { position:absolute; left:12px; top:50%; transform:translateY(-50%); color:var(--color-text-tertiary); }
.search-input { width:100%; padding:var(--space-2) var(--space-3) var(--space-2) 36px; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface); color:var(--color-text); font-size:var(--text-sm); }
.btn-sort,.action-btn { display:flex; align-items:center; justify-content:center; gap:var(--space-2); padding:var(--space-2) var(--space-3); border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface); color:var(--color-text-secondary); cursor:pointer; }
.tabs { display:flex; gap:var(--space-4); border-bottom:1px solid var(--color-border); }
.tab-btn { display:flex; align-items:center; gap:var(--space-2); padding:var(--space-2) 0; border:0; border-bottom:2px solid transparent; margin-bottom:-1px; background:none; color:var(--color-text-secondary); cursor:pointer; }
.tab-btn--active { color:var(--color-brand); border-bottom-color:var(--color-brand); }
.badge { padding:2px 8px; border-radius:var(--radius-full); background:var(--color-surface-secondary); font-size:var(--text-xs); }
.list-container { display:flex; flex-direction:column; overflow:hidden; border:1px solid var(--color-border); border-radius:var(--radius-md); }
.empty-list { padding:var(--space-6); text-align:center; color:var(--color-text-secondary); }
.record-row { display:flex; gap:var(--space-3); justify-content:space-between; padding:var(--space-4); border-bottom:1px solid var(--color-border-light); background:var(--color-surface); }
.record-row:last-child { border-bottom:0; }
.record-main { flex:1; min-width:0; }
.record-heading { display:flex; flex-wrap:wrap; align-items:center; gap:var(--space-2); }
.record-heading h3 { margin:0; font-size:var(--text-base); font-weight:var(--fw-semibold); }
.moto-badge { padding:4px 10px; border-radius:var(--radius-full); background:var(--color-brand-soft); color:var(--color-brand); font-size:var(--text-xs); font-weight:var(--fw-semibold); }
.status-pill { padding:2px 8px; border-radius:var(--radius-full); font-size:11px; }
.status-planned { background:rgba(245,158,11,.15); color:var(--color-warning); }
.status-completed { background:rgba(34,197,94,.15); color:var(--color-success); }
.record-meta { display:flex; flex-wrap:wrap; gap:var(--space-3); margin:var(--space-2) 0; color:var(--color-text-secondary); font-size:var(--text-xs); }
.work-list { list-style:none; margin:0; padding:0; }
.work-row { display:flex; flex-wrap:wrap; align-items:center; gap:var(--space-3); padding:var(--space-2) 0; border-top:1px solid var(--color-border-light); }
.work-info { display:flex; flex:1; min-width:140px; flex-direction:column; gap:3px; }
.work-info strong { font-size:var(--text-sm); }
.work-info small { color:var(--color-text-secondary); }
.work-info .due-overdue { color:var(--color-danger); } .work-info .due-soon { color:var(--color-warning); }
.repeat-info { color:var(--color-brand); font-size:var(--text-xs); }
.work-cost { white-space:nowrap; font-size:var(--text-sm); }
.done-label { color:var(--color-success); font-size:var(--text-sm); }
.record-comment { margin:var(--space-2) 0 0; color:var(--color-text-secondary); font-size:var(--text-sm); white-space:pre-wrap; }
.record-actions { display:flex; align-items:flex-start; gap:4px; }
.action-btn { width:32px; height:32px; padding:0; }
.action-btn.danger { color:var(--color-danger); }
.side-col { align-self:start; }
.widget-card { display:flex; flex-direction:column; gap:var(--space-3); }
.widget-title { margin:0; font-size:var(--text-base); font-weight:var(--fw-semibold); }
.widget-title i { margin-right:var(--space-2); color:var(--color-brand); }
.widget-empty { color:var(--color-text-tertiary); font-size:var(--text-sm); }
.widget-item { display:flex; flex-direction:column; gap:3px; padding-bottom:var(--space-3); border-bottom:1px solid var(--color-border-light); }
.widget-item:last-child { padding-bottom:0; border-bottom:0; }
.wi-moto,.wi-date { color:var(--color-text-secondary); font-size:var(--text-xs); }
.expense-item { display:flex; justify-content:space-between; gap:var(--space-3); font-size:var(--text-sm); }
.expense-item span { color:var(--color-text-secondary); }
@media(max-width:600px) { .record-row { flex-direction:column; } .record-actions { justify-content:flex-end; } }
</style>
