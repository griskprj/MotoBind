<script setup lang="ts">
import type { Motorcycle } from '~/types'
import type { MaintenanceRecord, MaintenanceRecordCreate, MaintenanceRecordWork, MaintenanceWorkInput } from '~/types/maintenance_v2'

const props = defineProps<{
  motorcycle: Motorcycle
  record?: MaintenanceRecord | null
}>()
const emit = defineEmits<{ close: []; saved: [] }>()
const api = useApi()
const toast = useToast()
const saving = ref(false)
const deletingWorkId = ref<number | null>(null)
const today = new Date().toISOString().slice(0, 10)
type Mode = 'planned' | 'completed'
type EditorWork = MaintenanceWorkInput & { title: string; schedule_mode: 'inherit' | 'custom'; repeat_enabled: boolean; repeat_interval_km: number | null; repeat_interval_days: number | null }
const form = reactive({
  mode: (props.record?.status === 'completed' ? 'completed' : 'planned') as Mode,
  title: '',
  planned_date: '',
  planned_mileage: null as number | null,
  completed_date: today,
  completed_mileage: props.motorcycle.mileage ?? null as number | null,
  comment: '',
  works: [] as EditorWork[],
})
function emptyWork(): EditorWork {
  return { title: '', kind: 'other', cost: 0, note: '', schedule_mode: 'inherit', planned_date: null, planned_mileage: null, repeat_enabled: false, repeat_interval_km: null, repeat_interval_days: null }
}
function hydrate() {
  const record = props.record
  form.mode = record?.status === 'completed' ? 'completed' : 'planned'
  form.title = record?.title || ''
  form.planned_date = record?.planned_date || ''
  form.planned_mileage = record?.planned_mileage ?? null
  form.completed_date = today
  form.completed_mileage = props.motorcycle.mileage ?? null
  form.comment = record?.comment || ''
  form.works = record ? record.works.map((work: MaintenanceRecordWork) => ({
    id: work.id, component_id: work.component_id, title: work.title, kind: work.kind, category: work.category,
    cost: work.cost, note: work.note || '', schedule_mode: work.schedule_mode,
    planned_date: work.schedule_mode === 'custom' ? work.planned_date : null,
    planned_mileage: work.schedule_mode === 'custom' ? work.planned_mileage : null,
    completed_date: work.completed_date || today, completed_mileage: work.completed_mileage,
    repeat_enabled: work.repeat_enabled, repeat_interval_km: work.repeat_interval_km, repeat_interval_days: work.repeat_interval_days,
  })) : [emptyWork()]
}
function addWork() { form.works.push(emptyWork()) }
function removeWork(index: number) {
  if (form.works.length > 1) form.works.splice(index, 1)
}
async function deleteWork(work: EditorWork, index: number) {
  if (!props.record || !work.id) {
    removeWork(index)
    return
  }

  if (form.mode === 'planned') {
    if (form.works.length <= 1) {
      toast.error('В обслуживании должна остаться хотя бы одна работа. Для удаления всего ТО используйте удаление обслуживания.')
      return
    }
    if (!window.confirm(`Удалить работу «${work.title}» из обслуживания?`)) return
    removeWork(index)
    return
  }

  const isLastWork = form.works.length === 1
  const prompt = isLastWork
    ? `Это последняя работа в обслуживании «${form.title}». Удаление работы также удалит всю запись ТО. Продолжить?`
    : `Удалить выполненную работу «${work.title}» из истории? Связанная повторная работа также будет удалена.`
  if (!window.confirm(prompt)) return

  deletingWorkId.value = work.id
  try {
    const result = await api.maintenanceV2.deleteCompletedWork(props.record.id, work.id)
    if (isLastWork || ('record_deleted' in result && result.record_deleted)) {
      toast.success('Работа и запись обслуживания удалены')
    } else {
      toast.success('Работа удалена')
    }
    emit('saved')
  } catch (error: any) {
    toast.error(error?.data?.message || error?.message || 'Не удалось удалить работу')
  } finally {
    deletingWorkId.value = null
  }
}
function nullableNumber(value: number | null | undefined) {
  if (value == null || (value as unknown) === '') return null
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : null
}
function worksPayload() {
  return form.works.map(work => ({
    ...work, title: work.title.trim(), schedule_mode: work.schedule_mode || 'inherit',
    planned_date: work.schedule_mode === 'custom' ? work.planned_date || null : null,
    planned_mileage: work.schedule_mode === 'custom' ? nullableNumber(work.planned_mileage) : null,
    cost: Number(work.cost || 0),
    repeat_interval_km: work.repeat_enabled ? nullableNumber(work.repeat_interval_km) : null,
    repeat_interval_days: work.repeat_enabled ? nullableNumber(work.repeat_interval_days) : null,
    completed_date: form.mode === 'completed' ? work.completed_date : undefined,
    completed_mileage: form.mode === 'completed' ? nullableNumber(work.completed_mileage) : undefined,
  }))
}
async function submit() {
  if (!form.title.trim() || form.works.some(work => !work.title.trim())) {
    toast.error('Укажите название обслуживания и каждой работы'); return
  }
  if (form.mode === 'completed' && !form.completed_date) { toast.error('Укажите дату выполнения'); return }
  if (form.works.some(work => work.repeat_enabled && !work.repeat_interval_km && !work.repeat_interval_days)) {
    toast.error('Для повторяющейся работы укажите интервал по пробегу или времени'); return
  }
  if (form.mode === 'planned' && form.works.some(work => work.schedule_mode === 'custom' && !work.planned_date && work.planned_mileage == null)) {
    toast.error('Для индивидуального срока укажите дату или пробег'); return
  }
  saving.value = true
  try {
    if (props.record) {
      const payload = {
        title: form.title.trim(), comment: form.comment || null,
        ...(form.mode === 'completed' ? {
          works: worksPayload().map(({ planned_date, planned_mileage, schedule_mode, ...work }) => work),
        } : {
          planned_date: form.planned_date || null,
          planned_mileage: nullableNumber(form.planned_mileage),
          works: worksPayload(),
        }),
      }
      await api.maintenanceV2.update(props.record.id, payload)
    } else {
      const payload: MaintenanceRecordCreate = {
        motorcycle_id: props.motorcycle.id, title: form.title.trim(), status: form.mode,
        planned_date: form.mode === 'planned' ? form.planned_date || null : null,
        planned_mileage: form.mode === 'planned' ? nullableNumber(form.planned_mileage) : null,
        comment: form.comment || null,
        works: worksPayload().map(work => form.mode === 'completed' ? ({
          ...work, completed_date: form.completed_date, completed_mileage: nullableNumber(form.completed_mileage),
          schedule_mode: 'inherit' as const, planned_date: null, planned_mileage: null,
        }) : work),
      }
      await api.maintenanceV2.create(payload)
    }
    toast.success(props.record ? 'Обслуживание обновлено' : form.mode === 'planned' ? 'Обслуживание запланировано' : 'Обслуживание добавлено в историю')
    emit('saved')
  } catch (error: any) {
    toast.error(error?.data?.message || error?.message || 'Не удалось сохранить обслуживание')
  } finally { saving.value = false }
}
watch(() => [props.record, props.motorcycle.id], hydrate, { immediate: true })
</script>

<template>
  <div class="modal-backdrop" @click.self="emit('close')">
    <form class="dialog" @submit.prevent="submit">
      <header class="dialog-head">
        <h3>{{ record ? (form.mode === 'completed' ? 'Редактировать историю обслуживания' : 'Редактировать план обслуживания') : form.mode === 'planned' ? 'Новое обслуживание' : 'Добавить выполненное обслуживание' }}</h3>
        <button type="button" class="icon-close" @click="emit('close')">×</button>
      </header>
      <div v-if="!record" class="record-mode-switch" role="group" aria-label="Режим добавления обслуживания">
        <button type="button" :class="{ active: form.mode === 'planned' }" @click="form.mode = 'planned'"><i class="fa-regular fa-calendar"></i> Планировать</button>
        <button type="button" :class="{ active: form.mode === 'completed' }" @click="form.mode = 'completed'"><i class="fa-solid fa-check"></i> В историю</button>
      </div>
      <label>Название обслуживания<input v-model="form.title" required maxlength="120" placeholder="Например, Плановое ТО" /></label>
      <div v-if="form.mode === 'planned'" class="form-grid">
        <label>Плановая дата<input v-model="form.planned_date" type="date" /></label>
        <label>Плановый пробег<input v-model.number="form.planned_mileage" type="number" min="0" placeholder="км" /></label>
      </div>
      <div v-else class="form-grid">
        <label>Дата выполнения<input v-model="form.completed_date" type="date" required /></label>
        <label>Фактический пробег<input v-model.number="form.completed_mileage" type="number" min="0" placeholder="км" /></label>
      </div>
      <div class="works-head"><h4>{{ form.mode === 'completed' ? 'Выполненные работы' : 'Работы' }}</h4><button v-if="!record" type="button" class="text-action" @click="addWork">+ Добавить работу</button></div>
      <div v-for="(work, index) in form.works" :key="index" class="work-editor">
        <div class="form-grid">
          <label>Название работы<input v-model="work.title" required placeholder="Например, Замена масла" /></label>
        </div>
        <template v-if="form.mode === 'completed' && record">
          <div class="form-grid">
            <label>Дата выполнения<input v-model="work.completed_date" type="date" required /></label>
            <label>Фактический пробег, км<input v-model.number="work.completed_mileage" type="number" min="0" placeholder="Необязательно" /></label>
          </div>
        </template>
        <template v-else-if="form.mode === 'planned' || record">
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
        <label>Комментарий к работе<input v-model="work.note" maxlength="500" placeholder="Необязательно" /></label>
        <button v-if="form.works.length > 1 || (record && form.mode === 'completed')" type="button" class="icon-action danger" :title="deletingWorkId === work.id ? 'Удаление…' : 'Удалить работу'" aria-label="Удалить работу" :disabled="saving || deletingWorkId !== null" @click="deleteWork(work, index)"><i class="fa-solid fa-trash"></i></button>
      </div>
      <label>Комментарий<textarea v-model="form.comment" rows="2" placeholder="Дополнительная информация" /></label>
      <footer class="dialog-actions"><BaseButton variant="secondary" type="button" @click="emit('close')">Отмена</BaseButton><BaseButton variant="primary" type="submit" :disabled="saving">{{ saving ? 'Сохранение…' : record ? 'Сохранить изменения' : form.mode === 'planned' ? 'Запланировать' : 'Добавить в историю' }}</BaseButton></footer>
    </form>
  </div>
</template>

<style scoped>
.modal-backdrop { position:fixed; inset:0; z-index:1000; display:grid; place-items:center; padding:1rem; background:rgba(0,0,0,.55); overflow-y:auto; }
.dialog { width:min(100%,680px); max-height:calc(100vh - 2rem); overflow-y:auto; display:flex; flex-direction:column; gap:1rem; padding:1.25rem; border-radius:var(--radius-lg); background:var(--color-surface); box-shadow:0 18px 60px rgba(0,0,0,.25); }
.dialog-head { display:flex; align-items:center; justify-content:space-between; gap:1rem; }
.dialog-head h3,.works-head h4 { margin:0; }
.icon-close { border:0; background:none; font-size:1.6rem; color:var(--color-text-secondary); cursor:pointer; }
.dialog label { display:flex; flex-direction:column; gap:.35rem; font-size:.85rem; color:var(--color-text-secondary); }
.dialog input,.dialog select,.dialog textarea { width:100%; min-width:0; padding:.65rem .75rem; color:var(--color-text); background:var(--color-background); border:1px solid var(--color-border); border-radius:var(--radius-md); font:inherit; }
.form-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.8rem; }
.work-editor { display:flex; flex-direction:column; gap:.7rem; padding:.8rem; border:1px solid var(--color-border); border-radius:var(--radius-md); }
.works-head { display:flex; align-items:center; justify-content:space-between; gap:.8rem; }
.dialog-actions { display:flex; justify-content:flex-end; gap:.6rem; padding-top:.3rem; }
.text-action { border:0; background:none; color:var(--color-brand); cursor:pointer; font:inherit; font-size:.85rem; }
.icon-action { display:inline-grid; place-items:center; width:2.15rem; height:2.15rem; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-text-secondary); cursor:pointer; }
.icon-action.danger { color:var(--color-danger); }
.icon-action:disabled { opacity:.5; cursor:not-allowed; }
@media(max-width:560px) { .form-grid { grid-template-columns:1fr; } }
.record-mode-switch{display:grid;grid-template-columns:1fr 1fr;gap:4px;padding:4px;border-radius:var(--radius-md);background:var(--color-surface-secondary)}
.record-mode-switch button{display:flex;align-items:center;justify-content:center;gap:.5rem;min-height:40px;padding:.55rem .75rem;border:1px solid transparent;border-radius:var(--radius-sm);background:transparent;color:var(--color-text-secondary);font:inherit;font-size:var(--text-sm);cursor:pointer}
.record-mode-switch button.active{background:var(--color-surface);border-color:var(--color-border);color:var(--color-brand);font-weight:var(--fw-semibold);box-shadow:0 1px 3px rgba(0,0,0,.12)}
</style>
