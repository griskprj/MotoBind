<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import type { Maintenance, MaintenanceEvent, Motorcycle, MotorcycleComponent, MaintenanceHistoryItem } from '~/types'

const props = defineProps<{ motorcycle: Motorcycle }>()
const emit = defineEmits<{ updated: [] }>()

const api = useApi()
const toast = useToast()

const historyFilter = ref<'all' | 'maintenance' | 'repair' | 'diagnostics'>('all')
const historySort = ref<'newest' | 'oldest'>('newest')

const showCompletedRecordForm = ref(false)
// LEGACY
const editingMaintenance = ref<Maintenance | null>(null)
const selectedMaintenance = ref<Maintenance | null>(null)
const completingMaintenance = ref<Maintenance | null>(null)
const deletingMaintenance = ref<Maintenance | null>(null)

const planned = computed(() =>
  (props.motorcycle.maintenances || [])
    .filter((m) => m.status === 'planned')
    .sort((a, b) => {
      if (a.planned_date && b.planned_date) return a.planned_date.localeCompare(b.planned_date)
      if (a.planned_mileage != null && b.planned_mileage != null) return a.planned_mileage - b.planned_mileage
      return 0
    }),
)

function openEdit(m: Maintenance) { selectedMaintenance.value = null; editingMaintenance.value = m }
function openDetails(m: Maintenance) { selectedMaintenance.value = m }
function openComplete(m: Maintenance) { selectedMaintenance.value = null; completingMaintenance.value = m }
function openDelete(m: Maintenance) { selectedMaintenance.value = null; deletingMaintenance.value = m }
function onFormDone() { editingMaintenance.value = null; loadHistory(); emit('updated') }
function onCompleted() { completingMaintenance.value = null; loadHistory(); emit('updated') }
function onDeleteDone() { deletingMaintenance.value = null; loadHistory(); emit('updated') }

// EVENTS
const events = ref<MaintenanceEvent[]>([])
const eventsLoading = ref(false)
const components = ref<MotorcycleComponent[]>([])
const selectedEvent = ref<MaintenanceEvent | null>(null)
const isEventFormOpen = ref(false)
const editingEvent = ref<MaintenanceEvent | null>(null)
const deletingEvent = ref<MaintenanceEvent | null>(null)

async function loadEvents() {
  eventsLoading.value = true
  try {
    const res = await api.maintenance.events.list(props.motorcycle.id, { per_page: 100 })
    events.value = res.events
  } catch (e) {
    console.error(e)
    events.value = []
  } finally {
    eventsLoading.value = false
  }
}

async function loadComponents() {
  try {
    const res = await api.components.list(props.motorcycle.id)
    components.value = res.components
  } catch {
    components.value = []
  }
}

onMounted(() => {
  loadEvents()
  loadComponents()
  loadHistory()
})

function openCompletedRecordCreate() { showCompletedRecordForm.value = true }

function openEventCreate() { editingEvent.value = null; isEventFormOpen.value = true }
function openEventEdit(e: MaintenanceEvent) { selectedEvent.value = null; editingEvent.value = e; isEventFormOpen.value = true }
function onEventFormDone() { isEventFormOpen.value = false; editingEvent.value = null; loadEvents(); loadHistory(); emit('updated') }
async function confirmDeleteEvent() {
  if (!deletingEvent.value) return
  try {
    await api.maintenance.events.remove(deletingEvent.value.id, props.motorcycle.id)
    toast.success('Событие удалено')
    deletingEvent.value = null
    loadEvents()
    loadHistory()
    emit('updated')
  } catch (e: any) {
    toast.error(e?.message || 'Не удалось удалить событие')
  }
}

// ЕДИНАЯ ИСТОРИЯ: новые записи, старые события и legacy-ТО агрегируются backend.
const historyItems = ref<MaintenanceHistoryItem[]>([])
const historyLoading = ref(false)
const selectedHistoryItem = ref<MaintenanceHistoryItem | null>(null)

async function loadHistory() {
  historyLoading.value = true
  try {
    const response = await api.maintenanceV2.history(props.motorcycle.id)
    historyItems.value = response.items || []
  } catch (error) {
    console.error('Не удалось загрузить историю мотоцикла', error)
    historyItems.value = []
    toast.error('Не удалось загрузить историю мотоцикла')
  } finally {
    historyLoading.value = false
  }
}

// Старые события загружаются отдельно только для совместимости с их редактором.
const combinedHistory = computed(() => historyItems.value)

function historyMatchesFilter(item: MaintenanceHistoryItem) {
  if (historyFilter.value === 'all') return true
  const kinds = item.works.map(work => work.kind)
  if (historyFilter.value === 'repair') return kinds.includes('repair')
  if (historyFilter.value === 'diagnostics') return kinds.includes('inspect') || item.source === 'event'
  return kinds.some(kind => ['replace', 'adjust', 'other'].includes(kind))
}

const filteredHistory = computed(() => {
  const items = combinedHistory.value.filter(historyMatchesFilter)
  return [...items].sort((a, b) => {
    const aDate = a.date ? new Date(a.date + 'T12:00:00').getTime() : 0
    const bDate = b.date ? new Date(b.date + 'T12:00:00').getTime() : 0
    return historySort.value === 'newest' ? bDate - aDate : aDate - bDate
  })
})

const groupedHistory = computed<Record<string, MaintenanceHistoryItem[]>>(() => {
  const groups: Record<string, MaintenanceHistoryItem[]> = {}
  for (const item of filteredHistory.value) {
    const year = item.date ? new Date(item.date + 'T12:00:00').getFullYear().toString() : 'Без даты'
    if (!groups[year]) groups[year] = []
    groups[year].push(item)
  }
  return groups
})

function onTimelineItemClick(entry: MaintenanceHistoryItem) {
  if (entry.source === 'event') {
    selectedEvent.value = events.value.find(event => event.id === entry.source_id) || null
    return
  }
  if (entry.source === 'legacy') {
    const maintenance = (props.motorcycle.maintenances || []).find(item => item.id === entry.source_id)
    if (maintenance) openDetails(maintenance)
    return
  }
  selectedHistoryItem.value = entry
}

function timelineCost(item: MaintenanceHistoryItem): number {
  return item.total_cost || 0
}

function timelineMileage(item: MaintenanceHistoryItem): number | null {
  return item.mileage ?? null
}

// Сводка считается по тому же нормализованному набору, что и лента — без двойного подсчёта.
const currentYear = new Date().getFullYear()
const currentYearItems = computed(() => combinedHistory.value.filter(item =>
  item.date && new Date(item.date + 'T12:00:00').getFullYear() === currentYear,
))
const stats = computed(() => {
  const datedItems = combinedHistory.value
    .filter(item => item.date)
    .map(item => item.date as string)
    .sort()
  const monthYear = (value: string) => new Date(value + 'T12:00:00').toLocaleDateString('ru-RU', { month: 'short', year: 'numeric' })
  return {
    totalCost: combinedHistory.value.reduce((sum, item) => sum + timelineCost(item), 0),
    totalEvents: combinedHistory.value.length,
    currentMileage: props.motorcycle.mileage || combinedHistory.value.find(item => item.mileage != null)?.mileage || 0,
    period: datedItems.length ? `${monthYear(datedItems[0])} — ${monthYear(datedItems[datedItems.length - 1])}` : 'Пока нет данных',
    yearCount: currentYearItems.value.length,
    yearCost: currentYearItems.value.reduce((sum, item) => sum + timelineCost(item), 0),
  }
})

const costChartData = computed(() => {
  const monthsData: { label: string; value: number; key: string }[] = []
  const now = new Date()

  for (let i = 7; i >= 0; i--) {
    const d = new Date(now.getFullYear(), now.getMonth() - i, 1)
    monthsData.push({
      key: `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`,
      label: d.toLocaleString('ru-RU', { month: 'short' }),
      value: 0,
    })
  }

  for (const item of combinedHistory.value) {
    if (!item.date) continue
    const date = new Date(item.date + 'T12:00:00')
    const key = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`
    const month = monthsData.find(entry => entry.key === key)
    if (month) month.value += timelineCost(item)
  }

  return monthsData.map(({ label, value }) => ({ label, value }))
})

function formatDate(dateStr?: string | null) {
  if (!dateStr) return 'Без даты'
  const [year, month, day] = dateStr.slice(0, 10).split('-').map(Number)
  return new Date(year, month - 1, day).toLocaleDateString('ru-RU', { day: 'numeric', month: 'short', year: 'numeric' })
}

function historySubtitle(item: MaintenanceHistoryItem) {
  const works = item.works.length
  const label = works === 1 ? '1 работа' : `${works} работ`
  return item.comment || label
}

function historySourceLabel(source: MaintenanceHistoryItem['source']) {
  return ({ record: 'обслуживание', event: 'событие', legacy: 'старая запись' })[source]
}
</script>

<template>
  <div class="history-page">
    <!-- Модальные окна существующих сценариев -->
    <BaseModal v-if="editingMaintenance" title="Редактировать запись" @close="editingMaintenance = null">
      <MaintenanceForm :motorcycles="[motorcycle]" :default-motorcycle-id="motorcycle.id" :initial-data="editingMaintenance" @updated="onFormDone" @cancel="editingMaintenance = null" />
    </BaseModal>
    <MaintenanceDetailsModal v-if="selectedMaintenance" :maintenance="{ ...selectedMaintenance, motorcycle: motorcycle }" @close="selectedMaintenance = null" @updated="loadHistory(); emit('updated'); selectedMaintenance = null" @edit="openEdit(selectedMaintenance!)" @complete="openComplete(selectedMaintenance!)" @delete="openDelete(selectedMaintenance!)" />
    <CompleteMaintenanceModal v-if="completingMaintenance" :maintenance="completingMaintenance" @close="completingMaintenance = null" @completed="onCompleted" />
    <DeleteMaintenanceModal v-if="deletingMaintenance" :maintenance="deletingMaintenance" @close="deletingMaintenance = null" @deleted="onDeleteDone" />

    <BaseModal v-if="selectedHistoryItem" :title="selectedHistoryItem.title" @close="selectedHistoryItem = null">
      <div class="history-details">
        <div class="history-detail-meta">
          <span>{{ formatDate(selectedHistoryItem.date) }}</span>
          <span v-if="selectedHistoryItem.mileage != null">{{ selectedHistoryItem.mileage.toLocaleString('ru-RU') }} км</span>
          <strong>{{ selectedHistoryItem.total_cost.toLocaleString('ru-RU') }} ₽</strong>
        </div>
        <p v-if="selectedHistoryItem.comment" class="history-detail-comment">{{ selectedHistoryItem.comment }}</p>
        <h4>Выполненные работы</h4>
        <div v-for="work in selectedHistoryItem.works" :key="work.id" class="history-detail-work">
          <div><strong>{{ work.title }}</strong><small v-if="work.note">{{ work.note }}</small></div>
          <span>{{ work.cost.toLocaleString('ru-RU') }} ₽</span>
        </div>
      </div>
    </BaseModal>

    <MaintenanceRecordModal
      v-if="showCompletedRecordForm"
      :motorcycle="motorcycle"
      :components="components"
      @close="showCompletedRecordForm = false"
      @saved="showCompletedRecordForm = false; loadHistory(); emit('updated')"
    />

    <MaintenanceEventDetailsModal v-if="selectedEvent" :event="selectedEvent" @close="selectedEvent = null" @edit="openEventEdit(selectedEvent!)" @delete="deletingEvent = selectedEvent; selectedEvent = null" />
    <BaseModal v-if="isEventFormOpen" :title="editingEvent ? 'Редактировать событие' : 'Новое событие обслуживания'" @close="isEventFormOpen = false">
      <MaintenanceEventForm :motorcycle-id="motorcycle.id" :current-mileage="motorcycle.mileage ?? null" :components="components" :event="editingEvent" @saved="onEventFormDone" @cancel="isEventFormOpen = false" />
    </BaseModal>
    <BaseModal v-if="deletingEvent" title="Удалить событие?" @close="deletingEvent = null">
      <p>Вы уверены, что хотите удалить событие от <strong>{{ new Date(deletingEvent.date).toLocaleDateString('ru-RU') }}</strong>? История работ по компонентам будет пересчитана.</p>
      <template #footer>
        <BaseButton variant="ghost" size="sm" @click="deletingEvent = null">Отмена</BaseButton>
        <BaseButton variant="danger" size="sm" @click="confirmDeleteEvent">Удалить</BaseButton>
      </template>
    </BaseModal>

    <section class="history-overview">
      <div class="overview-stat">
        <span class="overview-icon"><i class="fa-solid fa-wrench"></i></span>
        <div><span class="overview-label">Всего обслуживаний</span><strong>{{ stats.totalEvents }}</strong></div>
      </div>
      <div class="overview-stat">
        <span class="overview-icon"><i class="fa-solid fa-coins"></i></span>
        <div><span class="overview-label">Общие затраты</span><strong>{{ stats.totalCost.toLocaleString('ru-RU') }} ₽</strong></div>
      </div>
      <div class="overview-stat overview-stat--period">
        <span class="overview-icon"><i class="fa-solid fa-gauge-high"></i></span>
        <div><span class="overview-label">Период обслуживания</span><strong>{{ stats.period }}</strong></div>
      </div>
      <BaseButton class="add-history-button" variant="primary" @click="openCompletedRecordCreate">
        <template #icon><i class="fa-solid fa-plus"></i></template>
        Добавить обслуживание
      </BaseButton>
    </section>

    <div class="history-layout">
      <section class="history-feed-panel">
        <div class="history-toolbar">
          <div class="filter-tabs" role="group" aria-label="Фильтр истории">
            <button type="button" :class="{ active: historyFilter === 'all' }" @click="historyFilter = 'all'">Все</button>
            <button type="button" :class="{ active: historyFilter === 'maintenance' }" @click="historyFilter = 'maintenance'">ТО</button>
            <button type="button" :class="{ active: historyFilter === 'repair' }" @click="historyFilter = 'repair'">Ремонт</button>
            <button type="button" :class="{ active: historyFilter === 'diagnostics' }" @click="historyFilter = 'diagnostics'">Диагностика</button>
          </div>
          <label class="sort-control">
            <span class="sr-only">Сортировка истории</span>
            <i class="fa-solid fa-arrow-down-wide-short"></i>
            <select v-model="historySort">
              <option value="newest">Сначала новые</option>
              <option value="oldest">Сначала старые</option>
            </select>
          </label>
        </div>

        <div v-if="historyLoading || eventsLoading" class="history-empty"><i class="fa-solid fa-spinner fa-spin"></i><span>Загружаем историю…</span></div>
        <div v-else-if="!filteredHistory.length" class="history-empty">
          <i class="fa-regular fa-clock"></i>
          <span>{{ combinedHistory.length ? 'По этому фильтру записей нет.' : 'История обслуживания пока пуста.' }}</span>
        </div>
        <div v-else class="timeline">
          <section v-for="(items, year) in groupedHistory" :key="year" class="timeline-year-group">
            <h3 class="timeline-year"><span>{{ year }}</span></h3>
            <div class="timeline-items">
              <button
                v-for="entry in items"
                :key="entry.id"
                type="button"
                class="timeline-entry"
                @click="onTimelineItemClick(entry)"
              >
                <span class="timeline-marker" :class="{ 'timeline-marker--event': entry.source === 'event' }"></span>
                <span class="entry-date">
                  <strong>{{ formatDate(entry.date) }}</strong>
                  <small v-if="timelineMileage(entry) != null">{{ timelineMileage(entry)?.toLocaleString('ru-RU') }} км</small>
                </span>
                <span class="entry-icon"><i class="fa-solid fa-wrench"></i></span>
                <span class="entry-copy">
                  <strong class="entry-title">{{ entry.title }}</strong>
                  <small class="entry-mobile-count">{{ entry.works.length }} {{ entry.works.length === 1 ? 'работа' : 'работ' }}</small>
                  <span class="entry-works">
                    <span v-for="work in entry.works.slice(0, 3)" :key="work.id">{{ work.title }}</span>
                    <span v-if="entry.works.length > 3">+{{ entry.works.length - 3 }} ещё</span>
                  </span>
                </span>
                <strong class="entry-cost">{{ entry.total_cost.toLocaleString('ru-RU') }} ₽</strong>
                <i class="fa-solid fa-chevron-right entry-chevron"></i>
              </button>
            </div>
          </section>
        </div>
      </section>

      <aside class="history-sidebar">
        <section class="history-widget">
          <h3>Сводка</h3>
          <div class="summary-grid">
            <div class="summary-item">
              <i class="fa-solid fa-gauge-high"></i>
              <strong>{{ stats.currentMileage.toLocaleString('ru-RU') }} км</strong>
              <span>Текущий пробег</span>
            </div>
            <div class="summary-item">
              <i class="fa-regular fa-calendar-check"></i>
              <strong>{{ stats.yearCount }}</strong>
              <span>Обслуживания за год</span>
            </div>
            <div class="summary-item">
              <i class="fa-solid fa-coins"></i>
              <strong>{{ stats.yearCost.toLocaleString('ru-RU') }} ₽</strong>
              <span>Затраты за год</span>
            </div>
          </div>
        </section>
        <section class="history-widget">
          <h3>Динамика затрат</h3>
          <MaintenanceCostChart :chart-data="costChartData" />
        </section>
      </aside>
    </div>
  </div>
</template>

<style scoped>
.history-page { display:flex; flex-direction:column; gap:1.35rem; min-width:0; }
.history-overview { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)) minmax(210px,1.1fr); gap:1rem; align-items:center; }
.overview-stat { display:flex; align-items:center; gap:.85rem; min-width:0; min-height:82px; padding:.9rem 1rem; border:1px solid var(--color-border); border-radius:var(--radius-lg); background:var(--color-surface); }
.overview-icon { display:grid; place-items:center; width:3rem; height:3rem; flex:0 0 3rem; border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-brand); font-size:1.45rem; }
.overview-stat > div { display:flex; flex-direction:column; gap:.25rem; min-width:0; }
.overview-label { color:var(--color-text-secondary); font-size:.82rem; }
.overview-stat strong { font-size:1.25rem; line-height:1.2; overflow-wrap:anywhere; }
.overview-stat--period strong { font-size:1rem; }
.add-history-button { min-height:48px; width:100%; justify-content:center; }
.history-layout { display:grid; grid-template-columns:minmax(0,1.85fr) minmax(300px,.95fr); gap:1.2rem; align-items:start; }
.history-feed-panel,.history-widget { min-width:0; padding:1rem; border:1px solid var(--color-border); border-radius:var(--radius-lg); background:var(--color-surface); }
.history-toolbar { display:flex; align-items:center; justify-content:space-between; gap:.8rem; margin-bottom:1rem; }
.filter-tabs { display:flex; align-items:center; gap:.2rem; padding:.2rem; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface-secondary); }
.filter-tabs button { min-height:2rem; padding:.4rem .8rem; border:0; border-radius:var(--radius-sm); background:transparent; color:var(--color-text-secondary); font:inherit; font-size:.82rem; cursor:pointer; white-space:nowrap; }
.filter-tabs button.active { background:var(--color-brand); color:#fff; }
.sort-control { display:flex; align-items:center; gap:.5rem; min-height:2.2rem; padding:0 .7rem; border:1px solid var(--color-border); border-radius:var(--radius-md); color:var(--color-text-secondary); }
.sort-control select { max-width:9.5rem; border:0; outline:0; background:transparent; color:var(--color-text); font:inherit; font-size:.82rem; cursor:pointer; }
.timeline { display:flex; flex-direction:column; gap:1rem; }
.timeline-year-group { display:flex; flex-direction:column; gap:.55rem; }
.timeline-year { margin:0; }
.timeline-year span { display:inline-flex; padding:.3rem .85rem; border-radius:99px; background:color-mix(in srgb,var(--color-brand) 18%,transparent); color:var(--color-brand); font-size:.85rem; font-weight:700; }
.timeline-items { position:relative; display:flex; flex-direction:column; gap:.55rem; padding-left:1.25rem; }
.timeline-items::before { content:''; position:absolute; left:.32rem; top:.2rem; bottom:.2rem; width:2px; background:var(--color-border); }
.timeline-entry { position:relative; display:grid; grid-template-columns:6.5rem 3rem minmax(0,1fr) auto 1rem; align-items:center; gap:.75rem; width:100%; min-width:0; padding:.6rem .75rem; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-text); text-align:left; font:inherit; cursor:pointer; transition:border-color .15s,background .15s; }
.timeline-entry:hover { border-color:var(--color-brand); background:var(--color-surface); }
.timeline-marker { position:absolute; left:-1.35rem; top:50%; width:.7rem; height:.7rem; transform:translateY(-50%); border:3px solid var(--color-surface); border-radius:50%; background:var(--color-brand); box-shadow:0 0 0 1px var(--color-border); }
.timeline-marker--event { background:var(--color-warning); }
.entry-date { display:flex; flex-direction:column; gap:.2rem; color:var(--color-text-secondary); font-size:.78rem; white-space:nowrap; }
.entry-date strong { color:var(--color-text); font-weight:500; }
.entry-date small { font-size:.75rem; }
.entry-icon { display:grid; place-items:center; width:2.7rem; height:2.7rem; border-radius:var(--radius-md); background:var(--color-surface); color:var(--color-brand); font-size:1.35rem; }
.entry-copy { display:flex; flex-direction:column; gap:.25rem; min-width:0; }
.entry-title { overflow:hidden; font-size:.9rem; text-overflow:ellipsis; white-space:nowrap; }
.entry-works { display:flex; flex-wrap:wrap; gap:.25rem .55rem; min-width:0; color:var(--color-text-secondary); font-size:.75rem; }
.entry-works > span:not(:last-child)::after { content:'·'; margin-left:.55rem; }
.entry-mobile-count { display:none; color:var(--color-text-secondary); font-size:.78rem; }
.entry-cost { font-size:.9rem; white-space:nowrap; }
.entry-chevron { color:var(--color-text-secondary); font-size:.8rem; }
.history-sidebar { display:flex; flex-direction:column; gap:1rem; min-width:0; }
.history-widget h3 { margin:0 0 .85rem; font-size:1rem; }
.summary-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.55rem; }
.summary-item { display:flex; flex-direction:column; align-items:center; justify-content:center; gap:.35rem; min-width:0; min-height:104px; padding:.6rem .35rem; border-radius:var(--radius-md); background:var(--color-surface-secondary); text-align:center; }
.summary-item i { color:var(--color-brand); font-size:1.35rem; }
.summary-item strong { font-size:.95rem; overflow-wrap:anywhere; }
.summary-item span { color:var(--color-text-secondary); font-size:.72rem; line-height:1.25; }
.history-empty { display:flex; align-items:center; justify-content:center; gap:.6rem; min-height:220px; padding:1.5rem; color:var(--color-text-secondary); text-align:center; }
.history-empty i { color:var(--color-brand); }
.history-details { display:flex; flex-direction:column; gap:var(--space-3); }
.history-detail-meta { display:flex; flex-wrap:wrap; gap:var(--space-3); color:var(--color-text-secondary); }
.history-detail-meta strong { margin-left:auto; color:var(--color-text); }
.history-detail-work { display:flex; justify-content:space-between; gap:var(--space-3); padding:var(--space-3) 0; border-top:1px solid var(--color-border); }
.history-detail-work small { display:block; margin-top:3px; color:var(--color-text-secondary); }
.history-detail-comment { color:var(--color-text-secondary); }
.sr-only { position:absolute; width:1px; height:1px; padding:0; margin:-1px; overflow:hidden; clip:rect(0,0,0,0); white-space:nowrap; border:0; }
@media(max-width:1100px) {
  .history-overview { grid-template-columns:repeat(3,minmax(0,1fr)); }
  .add-history-button { grid-column:1/-1; }
  .history-layout { grid-template-columns:minmax(0,1fr) minmax(260px,.8fr); }
  .timeline-entry { grid-template-columns:5.8rem 2.7rem minmax(0,1fr) auto 1rem; gap:.55rem; }
}
@media(max-width:850px) {
  .history-layout { grid-template-columns:1fr; }
  .history-sidebar { display:grid; grid-template-columns:1fr 1fr; }
}
@media(max-width:600px) {
  .history-page { gap:1rem; }
  .history-overview { grid-template-columns:repeat(3,minmax(0,1fr)); gap:.55rem; }
  .overview-stat { min-height:112px; padding:.7rem .6rem; flex-direction:column; align-items:flex-start; gap:.35rem; }
  .overview-icon { width:2rem; height:2rem; flex-basis:2rem; font-size:1.05rem; }
  .overview-label { font-size:.7rem; line-height:1.2; }
  .overview-stat strong { font-size:1rem; }
  .overview-stat--period strong { font-size:.78rem; }
  .add-history-button { grid-column:1/-1; }
  .history-layout { gap:1rem; }
  .history-feed-panel,.history-widget { padding:.75rem; }
  .history-toolbar { align-items:center; gap:.45rem; }
  .filter-tabs { flex:1; min-width:0; overflow-x:auto; }
  .filter-tabs button { padding:.4rem .62rem; font-size:.75rem; }
  .sort-control { width:2.6rem; flex:0 0 2.6rem; justify-content:center; padding:0; }
  .sort-control select { position:absolute; width:2.6rem; height:2.2rem; opacity:0; }
  .timeline-items { padding-left:1rem; gap:.45rem; }
  .timeline-items::before { left:.25rem; }
  .timeline-entry { grid-template-columns:5.6rem 2.6rem minmax(0,1fr) auto; gap:.5rem; padding:.55rem .5rem; }
  .timeline-marker { left:-1.1rem; }
  .entry-date { font-size:.72rem; white-space:normal; }
  .entry-icon { width:2.4rem; height:2.4rem; font-size:1.15rem; }
  .entry-title { display:-webkit-box; white-space:normal; -webkit-line-clamp:2; -webkit-box-orient:vertical; }
  .entry-works { display:none; }
  .entry-mobile-count { display:block; }
  .entry-cost { font-size:.82rem; }
  .entry-chevron { display:none; }
  .history-sidebar { display:flex; }
  .summary-item { min-height:100px; }
  .history-widget .maintenance-cost-chart { min-height:200px; }
}
@media(max-width:390px) {
  .overview-stat { padding:.6rem .45rem; }
  .overview-label { font-size:.66rem; }
  .overview-stat strong { font-size:.9rem; }
  .timeline-entry { grid-template-columns:4.7rem 2.25rem minmax(0,1fr) auto; gap:.4rem; }
  .entry-icon { width:2.15rem; height:2.15rem; }
  .entry-date { font-size:.68rem; }
  .entry-cost { font-size:.75rem; }
  .summary-grid { gap:.35rem; }
  .summary-item { padding:.5rem .2rem; }
  .summary-item strong { font-size:.82rem; }
  .summary-item span { font-size:.66rem; }
}
</style>