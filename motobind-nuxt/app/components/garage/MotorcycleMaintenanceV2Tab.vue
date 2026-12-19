<script setup lang="ts">
import type { Motorcycle } from '~/types'
import type {
  MaintenanceRecord,
  MaintenanceRecordCreate,
  MaintenanceRecordWork,
  MaintenanceWorkInput,
} from '~/types/maintenance_v2'

const props = defineProps<{ motorcycle: Motorcycle }>()
const emit = defineEmits<{ updated: []; 'event-saved': [] }>()

const api = useApi()
const toast = useToast()
const records = ref<MaintenanceRecord[]>([])
const loading = ref(true)
const saving = ref(false)
const showCreate = ref(false)
const editingRecord = ref<MaintenanceRecord | null>(null)
const completingWork = ref<{ record: MaintenanceRecord; work: MaintenanceRecordWork } | null>(null)
const today = new Date().toISOString().slice(0, 10)
const editingCompletedWork = ref<{ record: MaintenanceRecord; work: MaintenanceRecordWork } | null>(null)
const viewingRecord = ref<MaintenanceRecord | null>(null)
const openMenuId = ref<string | number | null>(null)
const completedWorkForm = reactive({
  title: '',
  kind: 'other' as MaintenanceWorkInput['kind'],
  completed_date: today,
  completed_mileage: null as number | null,
  cost: 0,
  note: '',
})
const completion = reactive({ completed_date: today, completed_mileage: null as number | null, cost: 0 })

const activeRecords = computed(() => records.value.filter(r => r.status !== 'cancelled'))
const plannedRecords = computed(() => activeRecords.value.filter(r => r.status !== 'completed'))
const plannedWorkItems = computed(() => plannedRecords.value.flatMap(record =>
  record.works.filter(work => work.status !== 'completed').map(work => ({ record, work })),
))
const completedRecords = computed(() => activeRecords.value.filter(r => r.status === 'completed'))
const currentMileage = computed(() => props.motorcycle.mileage ?? null)

function recurrenceSuccessor(record: MaintenanceRecord) {
  return records.value.find(item => item.source_record_id === record.id && item.status !== 'cancelled') || null
}

function recurrenceSource(record: MaintenanceRecord) {
  return record.source_record_id
    ? records.value.find(item => item.id === record.source_record_id) || null
    : null
}

function repeatIntervalLabel(work: MaintenanceRecordWork) {
  if (!work.repeat_enabled) return null
  const parts: string[] = []
  if (work.repeat_interval_km) parts.push('каждые ' + formatMileage(work.repeat_interval_km))
  if (work.repeat_interval_days) parts.push('каждые ' + work.repeat_interval_days + ' дн.')
  return parts.join(' · ')
}
const dueSummary = computed(() => {
  const statuses = plannedRecords.value.flatMap(record =>
    record.works.filter(work => work.status !== 'completed').map(work => getDueStatus(record, work)),
  )
  return {
    overdue: statuses.filter(status => status === 'overdue').length,
    soon: statuses.filter(status => status === 'soon').length,
  }
})

function localDateString(date = new Date()) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}
function getDueStatus(record: MaintenanceRecord, work: MaintenanceRecordWork): 'overdue' | 'soon' | 'normal' {
  // A custom schedule overrides the record schedule only when its value is set.
  // Empty custom fields must fall back to the maintenance record's shared deadline.
  const plannedDate = work.schedule_mode === 'custom' && work.planned_date
    ? work.planned_date
    : record.planned_date
  const plannedMileage = work.schedule_mode === 'custom' && work.planned_mileage != null
    ? work.planned_mileage
    : record.planned_mileage
  const todayDate = new Date(`${localDateString()}T00:00:00`)
  const dateDue = plannedDate ? new Date(`${plannedDate}T00:00:00`) : null
  const daysUntilDue = dateDue ? Math.ceil((dateDue.getTime() - todayDate.getTime()) / 86400000) : null
  const mileageUntilDue = plannedMileage != null && currentMileage.value != null
    ? plannedMileage - currentMileage.value
    : null

  if ((daysUntilDue != null && daysUntilDue <= 0) || (mileageUntilDue != null && mileageUntilDue <= 0)) {
    return 'overdue'
  }
  if ((daysUntilDue != null && daysUntilDue <= 14) || (mileageUntilDue != null && mileageUntilDue <= 500)) {
    return 'soon'
  }
  return 'normal'
}
function dueStatusLabel(record: MaintenanceRecord, work: MaintenanceRecordWork) {
  const status = getDueStatus(record, work)
  if (status === 'overdue') return 'Пора выполнить'
  if (status === 'soon') return 'Скоро'
  return null
}

function formatDate(value?: string | null) {
  if (!value) return '—'
  return new Date(value + 'T00:00:00').toLocaleDateString('ru-RU', { day: 'numeric', month: 'long', year: 'numeric' })
}
function formatMileage(value?: number | null) {
  return value == null ? '—' : new Intl.NumberFormat('ru-RU').format(value) + ' км'
}
function nullableNumber(value: number | string | null | undefined): number | null {
  if (value === '' || value == null) return null
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : null
}
function statusLabel(status: MaintenanceRecord['status']) {
  return ({ planned: 'Запланировано', in_progress: 'В процессе', completed: 'Выполнено', cancelled: 'Отменено' })[status]
}

function recordStatusLabel(record: MaintenanceRecord) {
  if (record.status !== 'planned') return statusLabel(record.status)

  const dueStatuses = record.works
    .filter(work => work.status !== 'completed')
    .map(work => getDueStatus(record, work))

  if (dueStatuses.includes('overdue')) return 'Пора выполнить'
  if (dueStatuses.includes('soon')) return 'Скоро'
  return 'Запланировано'
}

function recordStatusClass(record: MaintenanceRecord) {
  if (record.status !== 'planned') return record.status === 'in_progress' ? 'status--progress' : 'status--planned'

  const dueStatuses = record.works
    .filter(work => work.status !== 'completed')
    .map(work => getDueStatus(record, work))

  if (dueStatuses.includes('overdue')) return 'status--overdue'
  if (dueStatuses.includes('soon')) return 'status--soon'
  return 'status--planned'
}
async function load() {
  loading.value = true
  try {
    records.value = await api.maintenanceV2.list(props.motorcycle.id)
  } catch (error: any) {
    toast.error(error?.data?.message || error?.message || 'Не удалось загрузить обслуживание')
  } finally {
    loading.value = false
  }
}

function openEdit(record: MaintenanceRecord) {
  editingRecord.value = record
  showCreate.value = true
}
function toggleRecordMenu(record: MaintenanceRecord) {
  openMenuId.value = openMenuId.value === record.id ? null : record.id
}
function workMenuKey(record: MaintenanceRecord, work: MaintenanceRecordWork) {
  return `work-${record.id}-${work.id}`
}
function toggleWorkMenu(record: MaintenanceRecord, work: MaintenanceRecordWork) {
  const key = workMenuKey(record, work)
  openMenuId.value = openMenuId.value === key ? null : key
}
function closeRecordMenu() {
  openMenuId.value = null
}
function editFromDetails(record: MaintenanceRecord) {
  viewingRecord.value = null
  openEdit(record)
}

function closeEditor() {
  showCreate.value = false
  editingRecord.value = null
}
async function completeSelectedWork() {
  if (!completingWork.value) return
  saving.value = true
  try {
    await api.maintenanceV2.completeWork(
      completingWork.value.record.id,
      completingWork.value.work.id,
      {
        completed_date: completion.completed_date,
        completed_mileage: nullableNumber(completion.completed_mileage),
        cost: completion.cost,
      },
    )
    completingWork.value = null
    await load()
    emit('updated')
    toast.success('Работа отмечена выполненной')
  } catch (error: any) {
    toast.error(error?.data?.message || error?.message || 'Не удалось завершить работу')
  } finally {
    saving.value = false
  }
}
function openCompletedWorkEdit(record: MaintenanceRecord, work: MaintenanceRecordWork) {
  editingCompletedWork.value = { record, work }
  completedWorkForm.title = work.title
  completedWorkForm.kind = work.kind
  completedWorkForm.completed_date = work.completed_date || today
  completedWorkForm.completed_mileage = work.completed_mileage
  completedWorkForm.cost = work.cost || 0
  completedWorkForm.note = work.note || ''
}

async function saveCompletedWork() {
  if (!editingCompletedWork.value) return
  saving.value = true
  try {
    await api.maintenanceV2.updateCompletedWork(
      editingCompletedWork.value.record.id,
      editingCompletedWork.value.work.id,
      {
        title: completedWorkForm.title.trim(),
        kind: completedWorkForm.kind,
        completed_date: completedWorkForm.completed_date,
        completed_mileage: nullableNumber(completedWorkForm.completed_mileage),
        cost: Number(completedWorkForm.cost || 0),
        note: completedWorkForm.note || null,
      },
    )
    editingCompletedWork.value = null
    await load()
    emit('updated')
    toast.success('Выполненная работа обновлена')
  } catch (error: any) {
    toast.error(error?.data?.message || error?.message || 'Не удалось обновить работу')
  } finally {
    saving.value = false
  }
}

async function deleteCompletedWork(record: MaintenanceRecord, work: MaintenanceRecordWork) {
  if (!window.confirm(`Удалить выполненную работу «${work.title}»? Связанный автоматически созданный план этой работы также будет удалён.`)) return
  try {
    await api.maintenanceV2.deleteCompletedWork(record.id, work.id)
    await load()
    emit('updated')
    toast.success('Выполненная работа удалена')
  } catch (error: any) {
    toast.error(error?.data?.message || error?.message || 'Не удалось удалить работу')
  }
}

async function deleteRecord(record: MaintenanceRecord) {
  const hasGeneratedPlans = records.value.some(item => item.source_record_id === record.id)
  const warning = hasGeneratedPlans
    ? `Удалить обслуживание «${record.title}» вместе со всеми автоматически созданными на его основе планами?`
    : `Полностью удалить обслуживание «${record.title}» и все его работы?`
  if (!window.confirm(warning)) return
  try {
    await api.maintenanceV2.remove(record.id)
    await load()
    emit('updated')
    toast.success('Обслуживание удалено')
  } catch (error: any) {
    toast.error(error?.data?.message || error?.message || 'Не удалось удалить обслуживание')
  }
}

async function cancelRecord(record: MaintenanceRecord) {
  if (!window.confirm('Отменить это обслуживание?')) return
  try {
    await api.maintenanceV2.cancel(record.id)
    await load()
    emit('updated')
    toast.success('Обслуживание отменено')
  } catch (error: any) {
    toast.error(error?.data?.message || error?.message || 'Не удалось отменить обслуживание')
  }
}
function openCompletion(record: MaintenanceRecord, work: MaintenanceRecordWork) {
  completion.completed_date = today
  completion.completed_mileage = props.motorcycle.mileage ?? null
  completion.cost = work.cost || 0
  completingWork.value = { record, work }
}

onMounted(() => {
  void load()
})

watch(() => props.motorcycle.id, () => {
  void load()
})
</script>

<template>
  <section class="maintenance-v2">
    <header class="page-head">
      <div>
        <h2>Обслуживание</h2>
        <p>Планы, выполненные работы и история обслуживания мотоцикла.</p>
      </div>
      <BaseButton variant="primary" @click="showCreate = true">
        <i class="fa-solid fa-plus"></i> Новое обслуживание
      </BaseButton>
    </header>

    <MaintenanceTemplatesPanel :motorcycle="motorcycle" @applied="load" />

    <div v-if="!loading && (dueSummary.overdue || dueSummary.soon)" class="due-overview">
      <div v-if="dueSummary.overdue" class="due-overview-item due-overview-item--overdue">
        <strong>{{ dueSummary.overdue }}</strong>
        <span>{{ dueSummary.overdue === 1 ? 'работа требует внимания' : 'работ требуют внимания' }}</span>
      </div>
      <div v-if="dueSummary.soon" class="due-overview-item due-overview-item--soon">
        <strong>{{ dueSummary.soon }}</strong>
        <span>{{ dueSummary.soon === 1 ? 'работа скоро' : 'работ скоро' }}</span>
      </div>
    </div>

    <div v-if="loading" class="loading-state">Загружаем обслуживание…</div>
    <div v-else class="records-layout">
      <section class="records-section">
        <div class="section-head">
          <h3><i class="fa-regular fa-calendar"></i> План и текущие работы</h3>
          <span>{{ plannedWorkItems.length }}</span>
        </div>
        <div v-if="!plannedWorkItems.length" class="empty-state">Плановых обслуживаний пока нет.</div>
        <article v-for="{ record, work } in plannedWorkItems" :key="work.id" class="record-card record-card--interactive" tabindex="0" role="button"
          @click="viewingRecord = record" @keydown.enter.prevent="viewingRecord = record" @keydown.space.prevent="viewingRecord = record">
          <div class="record-symbol"><i class="fa-solid fa-wrench"></i></div>
          <div class="record-main">
            <h4>{{ work.title }}</h4>
            <span class="status" :class="recordStatusClass(record)">{{ recordStatusLabel(record) }}</span>
            <div class="record-meta">
              <span v-if="work.schedule_mode === 'custom' && work.planned_date"><i class="fa-regular fa-calendar"></i> {{ formatDate(work.planned_date) }}</span>
              <span v-else-if="record.planned_date"><i class="fa-regular fa-calendar"></i> {{ formatDate(record.planned_date) }}</span>
              <span v-if="work.schedule_mode === 'custom' && work.planned_mileage != null"><i class="fa-solid fa-gauge"></i> {{ formatMileage(work.planned_mileage) }}</span>
              <span v-else-if="record.planned_mileage != null"><i class="fa-solid fa-gauge"></i> {{ formatMileage(record.planned_mileage) }}</span>
            </div>
          </div>
          <div class="record-menu" @click.stop>
            <button type="button" class="icon-action record-more" title="Действия" aria-label="Действия с работой" :aria-expanded="openMenuId === workMenuKey(record, work)" @click="toggleWorkMenu(record, work)"><i class="fa-solid fa-ellipsis"></i></button>
            <div v-if="openMenuId === workMenuKey(record, work)" class="record-menu-popover">
              <button type="button" @click="closeRecordMenu(); openEdit(record)"><i class="fa-solid fa-pen"></i> Редактировать</button>
              <button type="button" @click="closeRecordMenu(); openCompletion(record, work)"><i class="fa-regular fa-circle-check"></i> Отметить выполненной</button>
              <button type="button" @click="closeRecordMenu(); cancelRecord(record)"><i class="fa-solid fa-ban"></i> Отменить обслуживание</button>
              <button type="button" class="danger" @click="closeRecordMenu(); deleteRecord(record)"><i class="fa-solid fa-trash"></i> Удалить обслуживание</button>
            </div>
          </div>
        </article>
      </section>

      <section class="records-section">
        <div class="section-head">
          <h3><i class="fa-solid fa-clock-rotate-left"></i> История обслуживания</h3>
          <span>{{ completedRecords.length }}</span>
        </div>
        <div v-if="!completedRecords.length" class="empty-state">Завершённых обслуживаний пока нет.</div>
        <article v-for="record in completedRecords" :key="record.id" class="record-card history-card record-card--interactive" tabindex="0" role="button"
          @click="viewingRecord = record" @keydown.enter.prevent="viewingRecord = record" @keydown.space.prevent="viewingRecord = record">
          <div class="record-symbol"><i class="fa-solid fa-wrench"></i></div>
          <div class="record-main">
            <h4>{{ record.title }}</h4>
            <span class="status status--done"><i class="fa-solid fa-circle-check"></i> Выполнено</span>
            <div class="record-meta">
              <span><i class="fa-regular fa-calendar"></i> {{ formatDate(record.completed_date) }}</span>
              <span v-if="record.completed_mileage != null"><i class="fa-solid fa-gauge"></i> {{ formatMileage(record.completed_mileage) }}</span>
            </div>
          </div>
          <strong class="record-price">{{ record.total_cost.toLocaleString('ru-RU') }} ₽</strong>
          <div class="record-menu" @click.stop>
            <button type="button" class="icon-action" title="Действия" aria-label="Действия с обслуживанием" :aria-expanded="openMenuId === record.id" @click="toggleRecordMenu(record)"><i class="fa-solid fa-ellipsis"></i></button>
            <div v-if="openMenuId === record.id" class="record-menu-popover">
              <button type="button" @click="closeRecordMenu(); openEdit(record)"><i class="fa-solid fa-pen"></i> Изменить</button>
              <button type="button" class="danger" @click="closeRecordMenu(); deleteRecord(record)"><i class="fa-solid fa-trash"></i> Удалить</button>
            </div>
          </div>
        </article>
      </section>
    </div>

    <div v-if="viewingRecord" class="modal-backdrop" @click.self="viewingRecord = null">
      <section class="dialog details-dialog">
        <header class="dialog-head">
          <div><h3>{{ viewingRecord.title }}</h3><span class="status" :class="recordStatusClass(viewingRecord)">{{ recordStatusLabel(viewingRecord) }}</span></div>
          <button type="button" class="icon-close" aria-label="Закрыть" @click="viewingRecord = null">×</button>
        </header>
        <div class="details-meta">
          <span v-if="viewingRecord.planned_date"><i class="fa-regular fa-calendar"></i> Плановая дата: {{ formatDate(viewingRecord.planned_date) }}</span>
          <span v-if="viewingRecord.planned_mileage != null"><i class="fa-solid fa-gauge"></i> Плановый пробег: {{ formatMileage(viewingRecord.planned_mileage) }}</span>
          <span v-if="viewingRecord.completed_date"><i class="fa-regular fa-calendar-check"></i> Выполнено: {{ formatDate(viewingRecord.completed_date) }}</span>
          <span v-if="viewingRecord.completed_mileage != null"><i class="fa-solid fa-gauge"></i> Пробег: {{ formatMileage(viewingRecord.completed_mileage) }}</span>
          <span v-if="viewingRecord.total_cost"><i class="fa-solid fa-wallet"></i> Стоимость: {{ viewingRecord.total_cost.toLocaleString('ru-RU') }} ₽</span>
        </div>
        <div v-if="viewingRecord.comment" class="details-comment">{{ viewingRecord.comment }}</div>
        <h4 class="details-subtitle">Работы</h4>
        <ul class="details-work-list">
          <li v-for="work in viewingRecord.works" :key="work.id">
            <div><strong>{{ work.title }}</strong><small v-if="work.note">{{ work.note }}</small></div>
            <span>{{ work.cost.toLocaleString('ru-RU') }} ₽</span>
          </li>
        </ul>
        <footer class="dialog-actions">
          <BaseButton variant="secondary" @click="viewingRecord = null">Закрыть</BaseButton>
          <BaseButton variant="primary" @click="editFromDetails(viewingRecord)">Редактировать</BaseButton>
        </footer>
      </section>
    </div>

    <MaintenanceRecordModal
      v-if="showCreate"
      :motorcycle="motorcycle"
      :record="editingRecord"
      @close="closeEditor"
      @saved="closeEditor(); load(); emit('updated'); emit('event-saved')"
    />

    <div v-if="editingCompletedWork" class="modal-backdrop" @click.self="editingCompletedWork = null">
      <form class="dialog compact-dialog" @submit.prevent="saveCompletedWork">
        <header class="dialog-head"><h3>Редактировать выполненную работу</h3><button type="button" class="icon-close" @click="editingCompletedWork = null">×</button></header>
        <label>Название работы<input v-model="completedWorkForm.title" required maxlength="120" /></label>
        <label>Тип работы
          <select v-model="completedWorkForm.kind">
            <option value="other">Другое</option><option value="replace">Замена</option><option value="inspect">Осмотр</option><option value="adjust">Регулировка</option><option value="repair">Ремонт</option>
          </select>
        </label>
        <div class="form-grid">
          <label>Дата выполнения<input v-model="completedWorkForm.completed_date" type="date" required /></label>
          <label>Пробег, км<input v-model.number="completedWorkForm.completed_mileage" type="number" min="0" /></label>
        </div>
        <label>Стоимость, ₽<input v-model.number="completedWorkForm.cost" type="number" min="0" /></label>
        <label>Комментарий<textarea v-model="completedWorkForm.note" rows="2" /></label>
        <footer class="dialog-actions">
          <BaseButton variant="secondary" type="button" @click="editingCompletedWork = null">Отмена</BaseButton>
          <BaseButton variant="primary" type="submit" :disabled="saving">{{ saving ? 'Сохранение…' : 'Сохранить' }}</BaseButton>
        </footer>
      </form>
    </div>

    <div v-if="completingWork" class="modal-backdrop" @click.self="completingWork = null">
      <form class="dialog compact-dialog" @submit.prevent="completeSelectedWork">
        <header class="dialog-head"><h3>Выполнить работу</h3><button type="button" class="icon-close" @click="completingWork = null">×</button></header>
        <p class="dialog-description">{{ completingWork.work.title }}</p>
        <label>Дата выполнения<input v-model="completion.completed_date" type="date" required /></label>
        <label>Пробег, км<input v-model.number="completion.completed_mileage" type="number" min="0" /></label>
        <label>Фактическая стоимость, ₽<input v-model.number="completion.cost" type="number" min="0" /></label>
        <footer class="dialog-actions"><BaseButton variant="secondary" type="button" @click="completingWork = null">Отмена</BaseButton><BaseButton variant="primary" type="submit" :disabled="saving">{{ saving ? 'Сохранение…' : 'Подтвердить' }}</BaseButton></footer>
      </form>
    </div>
  </section>
</template>

<style scoped lang="scss">
.maintenance-v2 { display: flex; flex-direction: column; gap: 1.5rem; }
.page-head,.section-head,.record-head,.dialog-head,.dialog-actions,.works-head { display:flex; align-items:center; justify-content:space-between; gap:1rem; }
.page-head h2 { margin:0; font-size:1.35rem; }
.page-head p,.dialog-description { margin:.35rem 0 0; color:var(--color-text-secondary); }
.records-layout { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:1.25rem; align-items:start; }
.records-section { padding:1rem 1.15rem; border:1px solid var(--color-border); border-radius:var(--radius-lg); background:var(--color-surface); }
.records-section { min-width:0; }
.records-section .section-head { padding-bottom:.75rem; border-bottom:1px solid var(--color-border); }
.records-section .section-head h3 { display:flex; align-items:center; gap:.65rem; }
.records-section > .record-card:last-child { margin-bottom:0; }
.section-head { margin-bottom:.8rem; }
.section-head h3 { margin:0; font-size:1.05rem; }
.section-head>span { color:var(--color-text-secondary); font-size:.85rem; }
.record-card--interactive { cursor:pointer; transition:border-color .15s ease,background .15s ease; }
.record-card--interactive:hover { border-color:var(--color-brand); }
.record-card--interactive:focus-visible { outline:2px solid var(--color-brand); outline-offset:2px; }
.record-menu { position:relative; flex:0 0 auto; }
.record-menu-popover { display:flex; flex-direction:column; }
.record-menu-popover button { white-space:nowrap; }
.record-menu-popover { position:absolute; z-index:20; top:calc(100% + .4rem); right:0; min-width:180px; padding:.35rem; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface); box-shadow:0 10px 28px rgba(0,0,0,.28); }
.record-menu-popover button { display:flex; align-items:center; gap:.65rem; width:100%; padding:.65rem .75rem; border:0; border-radius:var(--radius-sm); background:transparent; color:var(--color-text); text-align:left; font:inherit; font-size:.85rem; cursor:pointer; }
.record-menu-popover button:hover { background:var(--color-surface-secondary); }
.record-menu-popover button.danger { color:var(--color-danger); }
.details-dialog { width:min(100%,560px); }
.details-meta { display:flex; flex-wrap:wrap; gap:.65rem 1rem; color:var(--color-text-secondary); font-size:.85rem; }
.details-meta span { display:inline-flex; align-items:center; gap:.4rem; }
.details-comment { padding:.75rem; border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-text-secondary); white-space:pre-wrap; }
.details-subtitle { margin:0; font-size:1rem; }
.details-work-list { display:flex; flex-direction:column; gap:.5rem; margin:0; padding:0; list-style:none; }
.details-work-list li { display:flex; align-items:flex-start; justify-content:space-between; gap:1rem; padding:.7rem 0; border-bottom:1px solid var(--color-border); }
.details-work-list li div { display:flex; flex-direction:column; gap:.2rem; }
.details-work-list small { color:var(--color-text-secondary); }
.details-work-list li>span { white-space:nowrap; font-size:.85rem; }
.record-card { display:flex; align-items:center; gap:.9rem; min-width:0; min-height:74px; padding:.75rem .25rem; border:0; border-bottom:1px solid var(--color-border); border-radius:0; background:transparent; margin:0; }
.record-card:last-child { border-bottom:0; }
.record-quick-actions { display:flex; align-items:center; gap:.35rem; flex:0 0 auto; }
.record-symbol { display:grid; place-items:center; width:3.25rem; height:3.25rem; flex:0 0 3.25rem; border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-brand); font-size:1.35rem; }
.record-main { flex:1; min-width:0; }
.record-main h4 { margin:0 0 .3rem; font-size:.95rem; }
.record-main .status { padding:0; background:transparent; }
.record-main .record-meta { margin:.45rem 0 0; }
.records-section { padding:1rem; border:1px solid var(--color-border); border-radius:var(--radius-lg); background:var(--color-surface); }
.records-section .section-head { padding-bottom:.75rem; border-bottom:1px solid var(--color-border); }
.records-section .section-head h3 { display:flex; align-items:center; gap:.65rem; }
.record-price { white-space:nowrap; font-size:.95rem; align-self:flex-start; padding-top:.2rem; }
.record-head { display:flex; align-items:center; justify-content:space-between; gap:.75rem; }
.record-head h4 { margin:0 0 .35rem; font-size:.95rem; }
.record-actions { display:flex; gap:.75rem; align-items:center; }
.record-mode-switch { display:grid; grid-template-columns:1fr 1fr; gap:4px; padding:4px; border-radius:var(--radius-md); background:var(--color-surface-secondary); }
.record-mode-switch button { display:flex; align-items:center; justify-content:center; gap:.5rem; min-height:40px; padding:.55rem .75rem; border:1px solid transparent; border-radius:var(--radius-sm); background:transparent; color:var(--color-text-secondary); font:inherit; font-size:var(--text-sm); cursor:pointer; }
.record-mode-switch button.active { background:var(--color-surface); border-color:var(--color-border); color:var(--color-brand); font-weight:var(--fw-semibold); box-shadow:0 1px 3px rgba(0,0,0,.12); }
.icon-actions { gap:.35rem; }
.icon-action { display:inline-grid; place-items:center; width:2.15rem; height:2.15rem; flex:0 0 auto; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-text-secondary); cursor:pointer; transition:background .15s ease,color .15s ease,border-color .15s ease; }
.icon-action:hover { color:var(--color-brand); border-color:var(--color-brand); }
.icon-action.danger { color:var(--color-text-secondary); }
.icon-action.danger:hover { color:var(--color-danger); border-color:var(--color-danger); }
.icon-action:focus-visible { outline:2px solid var(--color-brand); outline-offset:2px; }
.due-overview { display:flex; flex-wrap:wrap; gap:.7rem; }
.due-overview-item { display:flex; align-items:center; gap:.5rem; padding:.65rem .85rem; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface); font-size:.85rem; }
.due-overview-item strong { font-size:1.05rem; }
.due-overview-item--overdue strong,.due-status--overdue { color:var(--color-danger); }
.due-overview-item--soon strong,.due-status--soon { color:var(--color-warning); }
.work-side { display:flex; flex-direction:column; align-items:flex-end; gap:.2rem; }
.due-status { font-size:.72rem; font-weight:600; white-space:nowrap; }
.schedule-toggle { display:flex !important; flex-direction:row !important; align-items:center; gap:.5rem !important; }
.schedule-toggle input { width:auto !important; }
.record-head h4 { margin:0 0 .4rem; font-size:1rem; }
.record-head>strong { white-space:nowrap; }
.status { display:inline-flex; padding:.2rem .5rem; border-radius:99px; font-size:.75rem; }
.status--planned { background:var(--color-surface-secondary); color:var(--color-text-secondary); }
.status--overdue { background:color-mix(in srgb, var(--color-danger) 12%, transparent); color:var(--color-danger); }
.status--soon { background:color-mix(in srgb, var(--color-warning) 12%, transparent); color:var(--color-warning); }
.status--progress { background:color-mix(in srgb, var(--color-brand) 12%, transparent); color:var(--color-brand); }
.status--done,.done-label { color:var(--color-success); }
.status--done { display:inline-flex; align-items:center; justify-content:flex-start; gap:.35rem; line-height:1.2; background:transparent; padding:0; }
.status--done i { display:block; flex:0 0 auto; line-height:1; font-size:.85em; }
.record-meta { display:flex; flex-wrap:wrap; gap:.8rem; margin:.8rem 0; color:var(--color-text-secondary); font-size:.82rem; }
.work-list { list-style:none; padding:0; margin:0; }
.work-row { display:flex; align-items:center; gap:.7rem; padding:.65rem 0; border-top:1px solid var(--color-border); }
.work-info { display:flex; flex:1; min-width:0; flex-direction:column; gap:.15rem; }
.work-info strong { font-size:.9rem; }
.work-info small { color:var(--color-text-secondary); overflow-wrap:anywhere; }
.repeat-info { color:var(--color-brand) !important; }
.recurrence-link { display:flex; flex-wrap:wrap; align-items:center; gap:.35rem; margin:.2rem 0 .8rem; padding:.65rem .75rem; border:1px solid color-mix(in srgb, var(--color-brand) 25%, var(--color-border)); border-radius:var(--radius-md); color:var(--color-brand); font-size:.82rem; }
.work-cost { white-space:nowrap; font-size:.85rem; }
.done-label { font-size:.85rem; white-space:nowrap; }
.record-comment { margin:.7rem 0 0; color:var(--color-text-secondary); font-size:.85rem; white-space:pre-wrap; }
.empty-state,.loading-state { padding:1.5rem; text-align:center; color:var(--color-text-secondary); border:1px dashed var(--color-border); border-radius:var(--radius-lg); }
.text-action { border:0; background:none; color:var(--color-brand); cursor:pointer; font:inherit; font-size:.85rem; }
.text-action.danger { color:var(--color-danger); }
.modal-backdrop { position:fixed; inset:0; z-index:1000; display:grid; place-items:center; padding:1rem; background:rgba(0,0,0,.55); overflow-y:auto; }
.dialog { width:min(100%,680px); max-height:calc(100vh - 2rem); overflow-y:auto; display:flex; flex-direction:column; gap:1rem; padding:1.25rem; border-radius:var(--radius-lg); background:var(--color-surface); box-shadow:0 18px 60px rgba(0,0,0,.25); }
.compact-dialog { width:min(100%,440px); }
.dialog-head h3,.works-head h4 { margin:0; }
.icon-close { border:0; background:none; font-size:1.6rem; color:var(--color-text-secondary); cursor:pointer; }
.dialog label { display:flex; flex-direction:column; gap:.35rem; font-size:.85rem; color:var(--color-text-secondary); }
.dialog input,.dialog select,.dialog textarea { width:100%; min-width:0; padding:.65rem .75rem; color:var(--color-text); background:var(--color-background); border:1px solid var(--color-border); border-radius:var(--radius-md); font:inherit; }
.form-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.8rem; }
.work-editor { display:flex; flex-direction:column; gap:.7rem; padding:.8rem; border:1px solid var(--color-border); border-radius:var(--radius-md); }
.dialog-actions { justify-content:flex-end; padding-top:.3rem; }
@media(max-width:850px) { .records-layout { grid-template-columns:1fr; } }
@media(max-width:700px) {
  .maintenance-v2 { gap:1.1rem; }
  .page-head { align-items:stretch; flex-direction:column; }
  .page-head :deep(.btn) { width:100%; justify-content:center; min-height:48px; }
  .record-card { gap:.7rem; }
  .record-quick-actions { gap:.25rem; }
}
@media(max-width:560px) {
  .record-card { gap:.6rem; padding:.8rem 0; align-items:center; }
  .record-symbol { width:2.8rem; height:2.8rem; flex-basis:2.8rem; font-size:1.15rem; }
  .record-price { font-size:.82rem; align-self:flex-start; }
  .record-main h4 { font-size:.9rem; }
  .record-main .record-meta { gap:.45rem; font-size:.75rem; margin-top:.4rem; }
  .record-quick-actions .icon-action { width:2rem; height:2rem; }
  .record-quick-actions .record-menu { display:none; }
  .records-section { padding:.85rem .9rem; }
  .records-section .section-head h3 { font-size:.98rem; }
  .form-grid { grid-template-columns:1fr; }
  .work-row { flex-wrap:wrap; }
}
@media(max-width:390px) {
  .record-symbol { display:none; }
}
</style>
