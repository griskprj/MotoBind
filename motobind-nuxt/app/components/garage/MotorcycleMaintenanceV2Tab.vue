<script setup lang="ts">
import type { Motorcycle } from '~/types'
import type {
  MaintenanceRecord,
  MaintenanceRecordCreate,
  MaintenanceRecordWork,
  MaintenanceWorkInput,
} from '~/types/maintenance_v2'
import type { MotorcycleComponent } from '~/types/component'

const props = defineProps<{ motorcycle: Motorcycle; initialComponentId?: number | null }>()
const emit = defineEmits<{ updated: []; 'event-saved': [] }>()

const api = useApi()
const toast = useToast()
const records = ref<MaintenanceRecord[]>([])
const components = ref<MotorcycleComponent[]>([])
const loading = ref(true)
const saving = ref(false)
const showCreate = ref(false)
const editingRecord = ref<MaintenanceRecord | null>(null)
const completingWork = ref<{ record: MaintenanceRecord; work: MaintenanceRecordWork } | null>(null)
const today = new Date().toISOString().slice(0, 10)
const editingCompletedWork = ref<{ record: MaintenanceRecord; work: MaintenanceRecordWork } | null>(null)
const completedWorkForm = reactive({
  title: '',
  component_id: null as number | null,
  kind: 'other' as MaintenanceWorkInput['kind'],
  completed_date: today,
  completed_mileage: null as number | null,
  cost: 0,
  note: '',
})
const form = reactive({
  mode: 'planned' as 'planned' | 'completed',
  title: '',
  planned_date: '',
  planned_mileage: null as number | null,
  completed_date: today,
  completed_mileage: null as number | null,
  comment: '',
  works: [{ title: '', component_id: null as number | null, kind: 'other' as MaintenanceWorkInput['kind'], cost: 0, note: '', schedule_mode: 'inherit' as MaintenanceWorkInput['schedule_mode'], planned_date: null as string | null, planned_mileage: null as number | null, repeat_enabled: false, repeat_interval_km: null as number | null, repeat_interval_days: null as number | null }] as MaintenanceWorkInput[],
})
const completion = reactive({ completed_date: today, completed_mileage: null as number | null, cost: 0 })

const activeRecords = computed(() => records.value.filter(r => r.status !== 'cancelled'))
const plannedRecords = computed(() => activeRecords.value.filter(r => r.status !== 'completed'))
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
function addWork() {
  form.works.push({ title: '', component_id: null, kind: 'other', cost: 0, note: '', schedule_mode: 'inherit', planned_date: null, planned_mileage: null, repeat_enabled: false, repeat_interval_km: null, repeat_interval_days: null })
}
function removeWork(index: number) {
  if (form.works.length > 1) form.works.splice(index, 1)
}
function resetForm() {
  form.mode = 'planned'
  form.title = ''
  form.planned_date = ''
  form.planned_mileage = null
  form.completed_date = today
  form.completed_mileage = currentMileage.value
  form.comment = ''
  form.works = [{ title: '', component_id: null, kind: 'other', cost: 0, note: '', schedule_mode: 'inherit', planned_date: null, planned_mileage: null, repeat_enabled: false, repeat_interval_km: null, repeat_interval_days: null }]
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
async function loadComponents() {
  try {
    const result = await api.components.list(props.motorcycle.id)
    components.value = result.components.filter(component => component.is_active)
  } catch (error: any) {
    toast.error(error?.data?.message || error?.message || 'Не удалось загрузить компоненты')
  }
}
function openEdit(record: MaintenanceRecord) {
  editingRecord.value = record
  form.title = record.title
  form.planned_date = record.planned_date || ''
  form.planned_mileage = record.planned_mileage
  form.comment = record.comment || ''
  form.works = record.works.map(work => ({
    id: work.id,
    title: work.title,
    component_id: work.component_id,
    kind: work.kind,
    category: work.category,
    cost: work.cost,
    note: work.note || '',
    schedule_mode: work.schedule_mode,
    planned_date: work.schedule_mode === 'custom' ? work.planned_date : null,
    planned_mileage: work.schedule_mode === 'custom' ? work.planned_mileage : null,
    repeat_enabled: work.repeat_enabled,
    repeat_interval_km: work.repeat_interval_km,
    repeat_interval_days: work.repeat_interval_days,
  }))
  showCreate.value = true
}
function closeEditor() {
  showCreate.value = false
  editingRecord.value = null
  resetForm()
}
function buildWorksPayload() {
  return form.works.map(w => ({
    ...w,
    title: w.title!.trim(),
    schedule_mode: w.schedule_mode || 'inherit',
    planned_date: w.schedule_mode === 'custom' ? (w.planned_date || null) : null,
    planned_mileage: w.schedule_mode === 'custom' ? nullableNumber(w.planned_mileage) : null,
    cost: Number(w.cost || 0),
    component_id: w.component_id || null,
    repeat_interval_km: w.repeat_enabled ? nullableNumber(w.repeat_interval_km) : null,
    repeat_interval_days: w.repeat_enabled ? nullableNumber(w.repeat_interval_days) : null,
  }))
}
async function createRecord() {
  if (!form.title.trim() || form.works.some(w => !w.title?.trim())) {
    toast.error('Укажите название обслуживания и каждой работы')
    return
  }
  saving.value = true
  try {
    if (form.works.some(w => w.repeat_enabled && !w.repeat_interval_km && !w.repeat_interval_days)) {
      toast.error('Для повторяющейся работы укажите интервал по пробегу или времени')
      return
    }
    if (form.mode === 'planned' && form.works.some(w => w.schedule_mode === 'custom' && !w.planned_date && w.planned_mileage == null)) {
      toast.error('Для индивидуального срока укажите дату или пробег')
      return
    }
    if (form.mode === 'completed' && !form.completed_date) {
      toast.error('Укажите фактическую дату выполнения')
      return
    }
    if (editingRecord.value) {
      await api.maintenanceV2.update(editingRecord.value.id, {
        title: form.title.trim(),
        planned_date: form.planned_date || null,
        planned_mileage: nullableNumber(form.planned_mileage),
        comment: form.comment || null,
        works: buildWorksPayload(),
      })
      closeEditor()
      await load()
      emit('updated')
      toast.success('Обслуживание обновлено')
      return
    }
    const payload: MaintenanceRecordCreate = {
      motorcycle_id: props.motorcycle.id,
      title: form.title.trim(),
      status: form.mode,
      planned_date: form.mode === 'planned' ? (form.planned_date || null) : null,
      planned_mileage: form.mode === 'planned' ? nullableNumber(form.planned_mileage) : null,
      comment: form.comment || null,
      works: buildWorksPayload().map(work => form.mode === 'completed' ? ({
        ...work,
        completed_date: form.completed_date,
        completed_mileage: nullableNumber(form.completed_mileage),
        schedule_mode: 'inherit' as const,
        planned_date: null,
        planned_mileage: null,
      }) : work),
    }
    await api.maintenanceV2.create(payload)
    closeEditor()
    await load()
    emit('updated')
    emit('event-saved')
    toast.success('Обслуживание добавлено')
  } catch (error: any) {
    toast.error(error?.data?.message || error?.message || 'Не удалось создать обслуживание')
  } finally {
    saving.value = false
  }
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
  completedWorkForm.component_id = work.component_id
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
        component_id: completedWorkForm.component_id,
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

watch(() => props.initialComponentId, (componentId) => {
  if (componentId == null) return
  resetForm()
  form.title = 'Обслуживание компонента'
  form.works[0].component_id = componentId
  const component = components.value.find(c => c.id === componentId)
  if (component) form.works[0].title = component.name
  showCreate.value = true
}, { immediate: true })

onMounted(() => {
  void load()
  void loadComponents()
})

watch(() => props.motorcycle.id, () => {
  void load()
  void loadComponents()
})
</script>

<template>
  <section class="maintenance-v2">
    <header class="page-head">
      <div>
        <h2>Обслуживание</h2>
        <p>Планы, отдельные работы и история обслуживания мотоцикла.</p>
      </div>
      <BaseButton variant="primary" @click="showCreate = true">
        <i class="fa-solid fa-plus"></i> Новое обслуживание
      </BaseButton>
    </header>

    <MaintenanceTemplatesPanel :motorcycle="motorcycle" :components="components" @applied="load" />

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
        <div class="section-head"><h3>План и текущие работы</h3><span>{{ plannedRecords.length }}</span></div>
        <div v-if="!plannedRecords.length" class="empty-state">Плановых обслуживаний пока нет.</div>
        <article v-for="record in plannedRecords" :key="record.id" class="record-card">
          <div class="record-head">
            <div><h4>{{ record.title }}</h4><span class="status" :class="recordStatusClass(record)">{{ recordStatusLabel(record) }}</span></div>
            <div class="record-actions icon-actions">
              <button type="button" class="icon-action" title="Изменить обслуживание" aria-label="Изменить обслуживание" @click="openEdit(record)"><i class="fa-solid fa-pen"></i></button>
              <button type="button" class="icon-action" title="Отменить обслуживание" aria-label="Отменить обслуживание" @click="cancelRecord(record)"><i class="fa-solid fa-ban"></i></button>
              <button type="button" class="icon-action danger" title="Удалить обслуживание" aria-label="Удалить обслуживание" @click="deleteRecord(record)"><i class="fa-solid fa-trash"></i></button>
            </div>
          </div>
          <div class="record-meta">
            <span v-if="record.planned_date"><i class="fa-regular fa-calendar"></i> {{ formatDate(record.planned_date) }}</span>
            <span v-if="record.planned_mileage != null"><i class="fa-solid fa-gauge"></i> {{ formatMileage(record.planned_mileage) }}</span>
          </div>
          <p v-if="recurrenceSource(record)" class="recurrence-link">
            <i class="fa-solid fa-rotate"></i> Повтор из обслуживания «{{ recurrenceSource(record)!.title }}»
          </p>
          <ul class="work-list">
            <li v-for="work in record.works" :key="work.id" class="work-row">
              <div class="work-info">
                <strong>{{ work.title }}</strong>
                <small v-if="work.component_id">{{ components.find(c => c.id === work.component_id)?.name || 'Компонент' }}</small>
                <small v-if="work.note">{{ work.note }}</small>
                <small v-if="repeatIntervalLabel(work)" class="repeat-info"><i class="fa-solid fa-rotate"></i> Повтор: {{ repeatIntervalLabel(work) }}</small>
              </div>
              <div class="work-side">
                <span v-if="work.status !== 'completed' && dueStatusLabel(record, work)" class="due-status" :class="`due-status--${getDueStatus(record, work)}`">
                  {{ dueStatusLabel(record, work) }}
                </span>
                <span class="work-cost">{{ work.cost.toLocaleString('ru-RU') }} ₽</span>
              </div>
              <BaseButton v-if="work.status !== 'completed'" size="sm" variant="secondary" @click="openCompletion(record, work)">Выполнить</BaseButton>
              <span v-else class="done-label"><i class="fa-solid fa-check"></i> Готово</span>
            </li>
          </ul>
          <p v-if="record.comment" class="record-comment">{{ record.comment }}</p>
        </article>
      </section>

      <section class="records-section">
        <div class="section-head"><h3>История</h3><span>{{ completedRecords.length }}</span></div>
        <div v-if="!completedRecords.length" class="empty-state">Завершённых обслуживаний пока нет.</div>
        <article v-for="record in completedRecords" :key="record.id" class="record-card history-card">
          <div class="record-head"><div><h4>{{ record.title }}</h4><span class="status status--done">Выполнено</span></div><div class="record-actions icon-actions"><strong>{{ record.total_cost.toLocaleString('ru-RU') }} ₽</strong><button type="button" class="icon-action danger" title="Удалить обслуживание" aria-label="Удалить обслуживание" @click="deleteRecord(record)"><i class="fa-solid fa-trash"></i></button></div></div>
          <div class="record-meta">
            <span><i class="fa-regular fa-calendar"></i> {{ formatDate(record.completed_date) }}</span>
            <span v-if="record.completed_mileage != null"><i class="fa-solid fa-gauge"></i> {{ formatMileage(record.completed_mileage) }}</span>
          </div>
          <p v-if="recurrenceSuccessor(record)" class="recurrence-link">
            <i class="fa-solid fa-rotate"></i>
            Следующий план создан: {{ recurrenceSuccessor(record)!.title }}
            <span v-if="recurrenceSuccessor(record)!.planned_date"> · {{ formatDate(recurrenceSuccessor(record)!.planned_date) }}</span>
            <span v-if="recurrenceSuccessor(record)!.planned_mileage != null"> · {{ formatMileage(recurrenceSuccessor(record)!.planned_mileage) }}</span>
          </p>
          <ul class="work-list">
            <li v-for="work in record.works" :key="work.id" class="work-row">
              <div class="work-info">
                <strong>{{ work.title }}</strong>
                <small v-if="work.note">{{ work.note }}</small>
                <small v-if="repeatIntervalLabel(work)" class="repeat-info"><i class="fa-solid fa-rotate"></i> Повтор: {{ repeatIntervalLabel(work) }}</small>
              </div>
              <span class="work-cost">{{ work.cost.toLocaleString('ru-RU') }} ₽</span>
              <div class="record-actions icon-actions">
                <button type="button" class="icon-action" title="Изменить работу" aria-label="Изменить работу" @click="openCompletedWorkEdit(record, work)"><i class="fa-solid fa-pen"></i></button>
                <button type="button" class="icon-action danger" title="Удалить работу" aria-label="Удалить работу" @click="deleteCompletedWork(record, work)"><i class="fa-solid fa-trash"></i></button>
              </div>
            </li>
          </ul>
          <p v-if="record.comment" class="record-comment">{{ record.comment }}</p>
        </article>
      </section>
    </div>

    <div v-if="showCreate" class="modal-backdrop" @click.self="showCreate = false">
      <form class="dialog" @submit.prevent="createRecord">
        <header class="dialog-head"><h3>{{ editingRecord ? 'Редактировать обслуживание' : form.mode === 'planned' ? 'Запланировать обслуживание' : 'Добавить выполненное обслуживание' }}</h3><button type="button" class="icon-close" @click="closeEditor">×</button></header>
        <div v-if="!editingRecord" class="record-mode-switch" role="group" aria-label="Режим добавления обслуживания">
          <button type="button" :class="{ active: form.mode === 'planned' }" @click="form.mode = 'planned'"><i class="fa-regular fa-calendar"></i> Планировать</button>
          <button type="button" :class="{ active: form.mode === 'completed' }" @click="form.mode = 'completed'"><i class="fa-solid fa-check"></i> В историю</button>
        </div>
        <label>Название обслуживания<input v-model="form.title" required maxlength="120" placeholder="Например, Плановое ТО" /></label>
        <div v-if="form.mode === 'planned' || editingRecord" class="form-grid">
          <label>Плановая дата<input v-model="form.planned_date" type="date" /></label>
          <label>Плановый пробег<input v-model.number="form.planned_mileage" type="number" min="0" placeholder="км" /></label>
        </div>
        <div v-else class="form-grid">
          <label>Дата выполнения<input v-model="form.completed_date" type="date" required /></label>
          <label>Фактический пробег<input v-model.number="form.completed_mileage" type="number" min="0" placeholder="км" /></label>
        </div>
        <div class="works-head"><h4>Работы</h4><button type="button" class="text-action" @click="addWork">+ Добавить работу</button></div>
        <div v-for="(work, index) in form.works" :key="index" class="work-editor">
          <div class="form-grid">
            <label>Название работы<input v-model="work.title" required placeholder="Например, Замена масла" /></label>
            <label>Компонент<select v-model.number="work.component_id"><option :value="null">Без компонента</option><option v-for="component in components" :key="component.id" :value="component.id">{{ component.name }}</option></select></label>
          </div>
          <template v-if="form.mode === 'planned' || editingRecord">
          <label class="schedule-toggle"><input v-model="work.schedule_mode" type="checkbox" true-value="custom" false-value="inherit" /> Индивидуальный срок для этой работы</label>
          <div v-if="work.schedule_mode === 'custom'" class="form-grid">
            <label>Срок по дате<input v-model="work.planned_date" type="date" /></label>
            <label>Срок по пробегу<input v-model.number="work.planned_mileage" type="number" min="0" placeholder="км" /></label>
          </div>
          </template>
          <label class="schedule-toggle"><input v-model="work.repeat_enabled" type="checkbox" /> Повторять после выполнения</label>
          <div v-if="work.repeat_enabled" class="form-grid">
            <label>Повтор через, км<input v-model.number="work.repeat_interval_km" type="number" min="1" placeholder="Необязательно" /></label>
            <label>Повтор через, дней<input v-model.number="work.repeat_interval_days" type="number" min="1" placeholder="Необязательно" /></label>
          </div>
          <div class="form-grid">
            <label>Тип работы<select v-model="work.kind"><option value="other">Другое</option><option value="replace">Замена</option><option value="inspect">Осмотр</option><option value="adjust">Регулировка</option><option value="repair">Ремонт</option></select></label>
            <label>Стоимость, ₽<input v-model.number="work.cost" type="number" min="0" /></label>
          </div>
          <button v-if="form.works.length > 1" type="button" class="icon-action danger" title="Удалить работу" aria-label="Удалить работу" @click="removeWork(index)"><i class="fa-solid fa-trash"></i></button>
        </div>
        <label>Комментарий<textarea v-model="form.comment" rows="2" placeholder="Дополнительная информация" /></label>
        <footer class="dialog-actions"><BaseButton variant="secondary" type="button" @click="closeEditor">Отмена</BaseButton><BaseButton variant="primary" type="submit" :disabled="saving">{{ saving ? 'Сохранение…' : editingRecord ? 'Сохранить изменения' : form.mode === 'planned' ? 'Запланировать' : 'Добавить в историю' }}</BaseButton></footer>
      </form>
    </div>

    <div v-if="editingCompletedWork" class="modal-backdrop" @click.self="editingCompletedWork = null">
      <form class="dialog compact-dialog" @submit.prevent="saveCompletedWork">
        <header class="dialog-head"><h3>Редактировать выполненную работу</h3><button type="button" class="icon-close" @click="editingCompletedWork = null">×</button></header>
        <label>Название работы<input v-model="completedWorkForm.title" required maxlength="120" /></label>
        <label>Компонент
          <select v-model.number="completedWorkForm.component_id">
            <option :value="null">Без компонента</option>
            <option v-for="component in components" :key="component.id" :value="component.id">{{ component.name }}</option>
          </select>
        </label>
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
.records-section { min-width:0; }
.section-head { margin-bottom:.8rem; }
.section-head h3 { margin:0; font-size:1.05rem; }
.section-head>span { color:var(--color-text-secondary); font-size:.85rem; }
.record-card { padding:1rem; border:1px solid var(--color-border); border-radius:var(--radius-lg); background:var(--color-surface); margin-bottom:.8rem; }
.record-actions { display:flex; gap:.75rem; align-items:center; }
.record-mode-switch { display:grid; grid-template-columns:1fr 1fr; gap:4px; padding:4px; border-radius:var(--radius-md); background:var(--color-surface-secondary); }
.record-mode-switch button { display:flex; align-items:center; justify-content:center; gap:.5rem; min-height:40px; padding:.55rem .75rem; border:1px solid transparent; border-radius:var(--radius-sm); background:transparent; color:var(--color-text-secondary); font:inherit; font-size:var(--text-sm); cursor:pointer; }
.record-mode-switch button.active { background:var(--color-surface); border-color:var(--color-border); color:var(--color-brand); font-weight:var(--fw-semibold); box-shadow:0 1px 3px rgba(0,0,0,.12); }
.icon-actions { gap:.35rem; }
.icon-action { display:inline-grid; place-items:center; width:2.15rem; height:2.15rem; flex:0 0 auto; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-text-secondary); cursor:pointer; transition:background .15s ease,color .15s ease,border-color .15s ease; }
.icon-action:hover { color:var(--color-brand); border-color:var(--color-brand); }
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
@media(max-width:560px) { .page-head { align-items:flex-start; flex-direction:column; } .form-grid { grid-template-columns:1fr; } .work-row { flex-wrap:wrap; } }
</style>
