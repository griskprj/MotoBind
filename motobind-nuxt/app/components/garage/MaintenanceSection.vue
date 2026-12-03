<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import type { Maintenance, MaintenanceEvent, Motorcycle, MotorcycleComponent, MaintenanceHistoryItem, MaintenanceRecordCreate, MaintenanceWorkKind } from '~/types'

const props = defineProps<{ motorcycle: Motorcycle }>()
const emit = defineEmits<{ updated: [] }>()

const api = useApi()
const toast = useToast()

const activeTab = ref<'planned' | 'history'>('history')

const showCompletedRecordForm = ref(false)
const savingCompletedRecord = ref(false)
const today = new Date().toISOString().slice(0, 10)
const completedRecordForm = ref({
  mode: 'completed' as 'planned' | 'completed',
  title: '',
  planned_date: '',
  planned_mileage: null as number | null,
  completed_date: today,
  completed_mileage: null as number | null,
  comment: '',
  works: [{ title: '', component_id: null as number | null, kind: 'other' as MaintenanceWorkKind, cost: 0, note: '' }],
})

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

function openCompletedRecordCreate() {
  completedRecordForm.value = {
    mode: 'completed',
    title: '',
    planned_date: '',
    planned_mileage: null,
    completed_date: today,
    completed_mileage: props.motorcycle.mileage ?? null,
    comment: '',
    works: [{ title: '', component_id: null, kind: 'other', cost: 0, note: '' }],
  }
  showCompletedRecordForm.value = true
}

function addCompletedWork() {
  completedRecordForm.value.works.push({ title: '', component_id: null, kind: 'other', cost: 0, note: '' })
}

function removeCompletedWork(index: number) {
  if (completedRecordForm.value.works.length > 1) completedRecordForm.value.works.splice(index, 1)
}

async function saveCompletedRecord() {
  const form = completedRecordForm.value
  if (!form.title.trim() || form.works.some(work => !work.title.trim())) {
    toast.error('Укажите название обслуживания и названия всех работ')
    return
  }
  if (form.mode === 'completed' && !form.completed_date) {
    toast.error('Укажите фактическую дату выполнения')
    return
  }
  if (form.mode === 'planned' && !form.planned_date && form.planned_mileage == null) {
    toast.error('Для планирования укажите дату или пробег')
    return
  }
  savingCompletedRecord.value = true
  try {
    const payload: MaintenanceRecordCreate = {
      motorcycle_id: props.motorcycle.id,
      title: form.title.trim(),
      status: form.mode,
      planned_date: form.mode === 'planned' ? (form.planned_date || null) : null,
      planned_mileage: form.mode === 'planned' ? form.planned_mileage : null,
      comment: form.comment.trim() || null,
      works: form.works.map(work => ({
        title: work.title.trim(),
        component_id: work.component_id || null,
        kind: work.kind,
        category: work.kind,
        ...(form.mode === 'completed' ? {
          completed_date: form.completed_date,
          completed_mileage: form.completed_mileage,
        } : {}),
        cost: Number(work.cost || 0),
        note: work.note.trim() || null,
      })),
    }
    await api.maintenanceV2.create(payload)
    showCompletedRecordForm.value = false
    await loadHistory()
    emit('updated')
    toast.success(form.mode === 'completed' ? 'Выполненное обслуживание добавлено в историю' : 'Обслуживание запланировано')
  } catch (error: any) {
    toast.error(error?.data?.message || error?.message || 'Не удалось добавить обслуживание')
  } finally {
    savingCompletedRecord.value = false
  }
}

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

const groupedHistory = computed<Record<string, MaintenanceHistoryItem[]>>(() => {
  const groups: Record<string, MaintenanceHistoryItem[]> = {}
  for (const item of combinedHistory.value) {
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
const stats = computed(() => ({
  totalCost: combinedHistory.value.reduce((sum, item) => sum + timelineCost(item), 0),
  totalEvents: combinedHistory.value.length,
  currentMileage: props.motorcycle.mileage || combinedHistory.value.find(item => item.mileage != null)?.mileage || 0,
}))

const costChartData = computed(() => {
  const monthsData: { label: string; value: number }[] = []
  const now = new Date()

  for (let i = 7; i >= 0; i--) {
    const d = new Date(now.getFullYear(), now.getMonth() - i, 1)
    const label = d.toLocaleString('ru-RU', { month: 'short' })
    monthsData.push({ label, value: 0 })
  }

  for (const it of combinedHistory.value) {
    if (!it.date) continue
    const cost = timelineCost(it)
    if (!cost) continue
    const d = new Date(it.date + 'T12:00:00')
    const label = d.toLocaleString('ru-RU', { month: 'short' })
    const monthObj = monthsData.find((m) => m.label === label)
    if (monthObj) monthObj.value += cost
  }

  return monthsData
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
  <div class="m-section">
    <div class="m-header">
      <div class="m-header-title">
        <div class="m-icon-badge"><i class="fa-solid fa-layer-group"></i></div>
        <div>
          <h2 class="m-title">История мотоцикла</h2>
          <p class="m-subtitle">Все события: обслуживание, ремонты, замены</p>
        </div>
      </div>
      <BaseButton variant="primary" @click="openCompletedRecordCreate">
        <template #icon><i class="fa-solid fa-plus"></i></template>
        Добавить обслуживание
      </BaseButton>
    </div>

    <MaintenanceStats
      :maintenances="motorcycle.maintenances || []"
      :events="events"
    />

    <!-- LEGACY МОДАЛКИ -->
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

    <BaseModal v-if="showCompletedRecordForm" :title="completedRecordForm.mode === 'completed' ? 'Добавить обслуживание' : 'Запланировать обслуживание'" @close="showCompletedRecordForm = false">
      <form class="completed-record-form" @submit.prevent="saveCompletedRecord">
        <div class="record-mode-switch" role="group" aria-label="Режим добавления обслуживания">
          <button type="button" :class="{ active: completedRecordForm.mode === 'planned' }" @click="completedRecordForm.mode = 'planned'"><i class="fa-regular fa-calendar"></i> Планировать</button>
          <button type="button" :class="{ active: completedRecordForm.mode === 'completed' }" @click="completedRecordForm.mode = 'completed'"><i class="fa-solid fa-check"></i> В историю</button>
        </div>
        <label>Название обслуживания
          <input v-model="completedRecordForm.title" required maxlength="120" placeholder="Например, Плановое ТО" />
        </label>
        <div class="completed-record-grid">
          <template v-if="completedRecordForm.mode === 'planned'">
            <label>Плановая дата
              <input v-model="completedRecordForm.planned_date" type="date" />
            </label>
            <label>Плановый пробег, км
              <input v-model.number="completedRecordForm.planned_mileage" type="number" min="0" placeholder="Необязательно" />
            </label>
          </template>
          <template v-else>
            <label>Дата выполнения
              <input v-model="completedRecordForm.completed_date" type="date" required />
            </label>
            <label>Фактический пробег, км
              <input v-model.number="completedRecordForm.completed_mileage" type="number" min="0" placeholder="Необязательно" />
            </label>
          </template>
        </div>
        <div class="completed-record-works-head">
          <h4>{{ completedRecordForm.mode === 'planned' ? 'Работы' : 'Выполненные работы' }}</h4>
          <button type="button" class="history-add-work" @click="addCompletedWork"><i class="fa-solid fa-plus"></i> Добавить работу</button>
        </div>
        <div v-for="(work, index) in completedRecordForm.works" :key="index" class="completed-record-work">
          <div class="completed-record-grid">
            <label>Название работы
              <input v-model="work.title" required maxlength="120" placeholder="Например, Замена масла" />
            </label>
            <label>Компонент
              <select v-model.number="work.component_id">
                <option :value="null">Без компонента</option>
                <option v-for="component in components" :key="component.id" :value="component.id">{{ component.name }}</option>
              </select>
            </label>
            <label>Тип работы
              <select v-model="work.kind">
                <option value="replace">Замена</option>
                <option value="inspect">Осмотр</option>
                <option value="adjust">Регулировка</option>
                <option value="repair">Ремонт</option>
                <option value="other">Другое</option>
              </select>
            </label>
            <label>Стоимость, ₽
              <input v-model.number="work.cost" type="number" min="0" />
            </label>
          </div>
          <label>Комментарий к работе
            <input v-model="work.note" maxlength="500" placeholder="Необязательно" />
          </label>
          <button v-if="completedRecordForm.works.length > 1" type="button" class="history-remove-work" title="Удалить работу" aria-label="Удалить работу" @click="removeCompletedWork(index)"><i class="fa-solid fa-trash"></i> Удалить работу</button>
        </div>
        <label>Комментарий к обслуживанию
          <textarea v-model="completedRecordForm.comment" rows="2" placeholder="Необязательно" />
        </label>
        <div class="completed-record-footer">
          <BaseButton variant="ghost" type="button" @click="showCompletedRecordForm = false">Отмена</BaseButton>
          <BaseButton variant="primary" type="submit" :disabled="savingCompletedRecord">{{ savingCompletedRecord ? 'Сохранение…' : completedRecordForm.mode === 'planned' ? 'Запланировать' : 'Добавить в историю' }}</BaseButton>
        </div>
      </form>
    </BaseModal>

    <!-- EVENT МОДАЛКИ -->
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

    <!-- ОСНОВНОЙ КОНТЕНТ -->
    <div class="m-layout">
      <div class="m-main-col">
        <div class="m-tabs">
          <button class="m-tab-btn" :class="{ 'm-tab-btn--active': activeTab === 'planned' }" @click="activeTab = 'planned'">
            Планы <span v-if="planned.length" class="badge">{{ planned.length }}</span>
          </button>
          <button class="m-tab-btn" :class="{ 'm-tab-btn--active': activeTab === 'history' }" @click="activeTab = 'history'">
            История <span v-if="combinedHistory.length" class="badge">{{ combinedHistory.length }}</span>
          </button>
        </div>

        <div v-if="activeTab === 'planned'" class="m-content">
          <div v-if="planned.length === 0" class="m-empty"><p>Нет запланированных работ.</p></div>
          <div v-else class="m-list">
            <MaintenanceItem v-for="m in planned" :key="m.id" :maintenance="m" @click="openDetails(m)" @complete="openComplete(m)" @delete="openDelete(m)" />
          </div>
        </div>

        <div v-else class="m-content">
          <div v-if="historyLoading" class="m-empty"><p>Загрузка истории…</p></div>
          <div v-else-if="combinedHistory.length === 0" class="m-empty"><p>История обслуживания пуста.</p></div>
          <div v-else class="timeline">
            <div v-for="(items, year) in groupedHistory" :key="year" class="timeline-year-group">
              <div class="timeline-year"><span>{{ year }}</span></div>
              <div class="timeline-items">
                <button
                  v-for="entry in items"
                  :key="entry.id"
                  type="button"
                  class="timeline-item timeline-item--button"
                  @click="onTimelineItemClick(entry)"
                >
                  <div class="timeline-marker" :class="{ 'timeline-marker--event': entry.source === 'event' }"></div>
                  <div class="timeline-card">
                    <div class="tc-header">
                      <span class="tc-date">
                        {{ formatDate(entry.date) }}
                        <BaseBadge variant="neutral" size="sm">{{ historySourceLabel(entry.source) }}</BaseBadge>
                      </span>
                      <span class="tc-mileage">
                        {{ entry.mileage != null ? `${entry.mileage.toLocaleString('ru-RU')} км` : '' }}
                      </span>
                    </div>
                    <div class="tc-body">
                      <div class="tc-icon"><i class="fa-solid fa-wrench"></i></div>
                      <div class="tc-info">
                        <h4 class="tc-title">{{ entry.title }}</h4>
                        <p class="tc-desc">{{ historySubtitle(entry) }}</p>
                      </div>
                      <strong class="tc-cost">{{ entry.total_cost.toLocaleString('ru-RU') }} ₽</strong>
                    </div>
                    <div class="tc-works">
                      <span v-for="work in entry.works.slice(0, 3)" :key="work.id">{{ work.title }}</span>
                      <span v-if="entry.works.length > 3">+{{ entry.works.length - 3 }} ещё</span>
                    </div>
                  </div>
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="m-side-col">
        <div class="m-widget">
          <h3 class="widget-title">Сводка</h3>
          <div class="summary-grid">
            <div class="summary-item">
              <i class="fa-solid fa-gauge-high"></i>
              <div class="summary-val">{{ stats.currentMileage.toLocaleString('ru-RU') }} км</div>
              <div class="summary-lbl">Текущий пробег</div>
            </div>
            <div class="summary-item">
              <i class="fa-solid fa-calendar-check"></i>
              <div class="summary-val">{{ stats.totalEvents }}</div>
              <div class="summary-lbl">Событий</div>
            </div>
            <div class="summary-item">
              <i class="fa-solid fa-sack-dollar"></i>
              <div class="summary-val">{{ stats.totalCost.toLocaleString('ru-RU') }} ₽</div>
              <div class="summary-lbl">Затраты</div>
            </div>
          </div>
        </div>
        <div class="m-widget">
          <h3 class="widget-title">Динамика затрат</h3>
          <MaintenanceCostChart :chart-data="costChartData" />
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.m-section { display: flex; flex-direction: column; gap: var(--space-5); }
.m-list { display: flex; flex-direction: column; gap: var(--space-3); }

.m-layout {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-4);
}

.m-main-col {
  flex: 1 1 600px;
  min-width: 0;
}

.m-side-col {
  flex: 0 1 340px;
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.m-header {
  display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: var(--space-4);
  padding: var(--space-4); background: linear-gradient(90deg, rgba(112, 0, 255, 0.1) 0%, rgba(20, 20, 25, 1) 100%);
  border-radius: var(--radius-lg); border: 1px solid rgba(112, 0, 255, 0.2);
}
.m-header-title { display: flex; align-items: center; gap: var(--space-3); }
.m-icon-badge { width: 48px; height: 48px; background: rgba(112, 0, 255, 0.2); border-radius: var(--radius-md); display: flex; align-items: center; justify-content: center; color: #a855f7; font-size: 20px; }
.m-title { font-size: var(--text-xl); font-weight: var(--fw-bold); color: var(--color-text-primary); }
.m-subtitle { font-size: var(--text-sm); color: var(--color-text-secondary); }
.m-tabs { display: flex; border-bottom: 1px solid var(--color-border); gap: var(--space-4); margin-bottom: var(--space-4); }
.m-tab-btn { display: flex; align-items: center; gap: var(--space-2); padding: var(--space-2) 0; font-size: var(--text-base); font-weight: var(--fw-medium); color: var(--color-text-secondary); border-bottom: 2px solid transparent; margin-bottom: -1px; transition: all var(--transition-fast); background: none; border: none; cursor: pointer; }
.m-tab-btn--active { color: var(--color-brand); border-bottom-color: var(--color-brand); }
.badge { background: var(--color-surface-secondary); padding: 2px 8px; border-radius: var(--radius-full); font-size: var(--text-xs); }
.m-empty { padding: var(--space-6); text-align: center; color: var(--color-text-secondary); font-size: var(--text-sm); background: var(--color-surface-secondary); border-radius: var(--radius-md); border: 1px dashed var(--color-border); }
.timeline { display: flex; flex-direction: column; gap: var(--space-4); position: relative; }
.timeline-year-group { display: flex; flex-direction: column; gap: var(--space-3); }
.timeline-year { display: flex; align-items: center; gap: var(--space-2); }
.timeline-year span { font-size: var(--text-xs); font-weight: var(--fw-bold); color: var(--color-brand); background: rgba(112, 0, 255, 0.15); padding: 2px 8px; border-radius: var(--radius-full); }
.timeline-items { display: flex; flex-direction: column; gap: var(--space-3); position: relative; padding-left: var(--space-4); }
.timeline-items::before { content: ''; position: absolute; left: 5px; top: 0; bottom: 0; width: 2px; background: var(--color-border); }
.timeline-item { position: relative; cursor: pointer; }
.timeline-item--button { display:block; width:100%; padding:0; border:0; text-align:left; color:inherit; background:transparent; font:inherit; }
.timeline-marker { position: absolute; left: -19px; top: 20px; width: 12px; height: 12px; border-radius: 50%; background: var(--color-brand); border: 3px solid var(--color-surface); box-shadow: 0 0 0 2px var(--color-border); z-index: 1; }
.timeline-card { background: var(--color-surface); border: 1px solid var(--color-border); border-radius: var(--radius-md); padding: var(--space-3); transition: border-color 0.2s, background 0.2s; }
.timeline-card:hover { border-color: rgba(112, 0, 255, 0.4); background: var(--color-surface-secondary); }
.tc-header { display: flex; justify-content: space-between; font-size: var(--text-xs); color: var(--color-text-tertiary); margin-bottom: var(--space-2); }
.tc-mileage { font-weight: var(--fw-semibold); }
.tc-body { display: flex; align-items: flex-start; gap: var(--space-3); }
.tc-icon { width: 32px; height: 32px; border-radius: var(--radius-md); background: rgba(112, 0, 255, 0.1); color: var(--color-brand); display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.tc-info { flex: 1; min-width: 0; }
.tc-cost { white-space:nowrap; font-size:var(--text-sm); }
.tc-works { display:flex; flex-wrap:wrap; gap:6px; margin:var(--space-3) 0 0 44px; }
.tc-works span { padding:3px 8px; border-radius:var(--radius-full); background:var(--color-surface-secondary); color:var(--color-text-secondary); font-size:var(--text-xs); }
.history-details { display:flex; flex-direction:column; gap:var(--space-3); }
.history-detail-meta { display:flex; flex-wrap:wrap; gap:var(--space-3); color:var(--color-text-secondary); }
.history-detail-meta strong { margin-left:auto; color:var(--color-text); }
.history-detail-work { display:flex; justify-content:space-between; gap:var(--space-3); padding:var(--space-3) 0; border-top:1px solid var(--color-border); }
.history-detail-work small { display:block; margin-top:3px; color:var(--color-text-secondary); }
.history-detail-comment { color:var(--color-text-secondary); }
.completed-record-form { display:flex; flex-direction:column; gap:var(--space-3); min-width:0; }
.record-mode-switch { display:grid; grid-template-columns:1fr 1fr; gap:4px; padding:4px; border-radius:var(--radius-md); background:var(--color-surface-secondary); }
.record-mode-switch button { display:flex; align-items:center; justify-content:center; gap:.5rem; min-height:40px; padding:.55rem .75rem; border:1px solid transparent; border-radius:var(--radius-sm); background:transparent; color:var(--color-text-secondary); font:inherit; font-size:var(--text-sm); cursor:pointer; }
.record-mode-switch button.active { background:var(--color-surface); border-color:var(--color-border); color:var(--color-brand); font-weight:var(--fw-semibold); box-shadow:0 1px 3px rgba(0,0,0,.12); }
.completed-record-form label { display:flex; flex-direction:column; gap:.35rem; color:var(--color-text-secondary); font-size:var(--text-sm); min-width:0; }
.completed-record-form input,.completed-record-form select,.completed-record-form textarea { width:100%; min-width:0; padding:.65rem .75rem; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-background); color:var(--color-text); font:inherit; }
.completed-record-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:var(--space-3); }
.completed-record-works-head,.completed-record-footer { display:flex; align-items:center; justify-content:space-between; gap:var(--space-3); }
.completed-record-works-head h4 { margin:0; }
.completed-record-work { display:flex; flex-direction:column; gap:var(--space-3); padding:var(--space-3); border:1px solid var(--color-border); border-radius:var(--radius-md); }
.history-add-work,.history-remove-work { display:inline-flex; align-items:center; gap:.4rem; border:0; background:none; color:var(--color-brand); cursor:pointer; font:inherit; font-size:var(--text-sm); }
.history-remove-work { color:var(--color-danger); align-self:flex-end; }
@media(max-width:520px) { .completed-record-grid { grid-template-columns:1fr; } .completed-record-footer { flex-wrap:wrap; justify-content:flex-end; } }
.tc-title { font-size: var(--text-sm); font-weight: var(--fw-semibold); margin-bottom: 2px; word-break: break-word; }
.tc-desc { font-size: var(--text-xs); color: var(--color-text-secondary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.m-widget { min-width: 0; background: var(--color-surface); border: 1px solid var(--color-border); border-radius: var(--radius-lg); padding: var(--space-4); }
.widget-title { font-size: var(--text-base); font-weight: var(--fw-semibold); margin-bottom: var(--space-3); }
.summary-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: var(--space-2); text-align: center; }
.summary-item { display: flex; flex-direction: column; align-items: center; gap: var(--space-1); padding: var(--space-2); background: var(--color-surface-secondary); border-radius: var(--radius-md); }
.summary-item i { color: var(--color-brand); font-size: 16px; }
.summary-val { font-size: var(--text-sm); font-weight: var(--fw-bold); }
.summary-lbl { font-size: 10px; color: var(--color-text-tertiary); }
</style>
