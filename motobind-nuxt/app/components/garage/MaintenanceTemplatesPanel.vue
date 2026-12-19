<script setup lang="ts">
import type { Motorcycle } from '~/types'
import type { MaintenanceTemplate, MaintenanceTemplateInput, MaintenanceWorkKind } from '~/types/maintenance_v2'

const props = defineProps<{ motorcycle: Motorcycle }>()
const emit = defineEmits<{ applied: [] }>()
const api = useApi()
const toast = useToast()
const templates = ref<MaintenanceTemplate[]>([])
const loading = ref(true)
const saving = ref(false)
const editorOpen = ref(false)
const applying = ref<MaintenanceTemplate | null>(null)
const editing = ref<MaintenanceTemplate | null>(null)
const form = reactive({
  title: '',
  description: '',
  scope: 'motorcycle' as 'motorcycle' | 'account',
  works: [{ title: '', kind: 'other' as MaintenanceWorkKind }],
})
const applyForm = reactive({ planned_date: '', planned_mileage: null as number | null, comment: '' })

async function load() {
  loading.value = true
  try {
    templates.value = await api.maintenanceTemplates.list(props.motorcycle.id)
  } catch (error: any) {
    toast.error(error?.data?.message || error?.message || 'Не удалось загрузить шаблоны')
  } finally {
    loading.value = false
  }
}
function resetForm() {
  form.title = ''
  form.description = ''
  form.scope = 'motorcycle'
  form.works = [{ title: '', kind: 'other' }]
  editing.value = null
}
function openCreate() {
  resetForm()
  editorOpen.value = true
}
function openEdit(template: MaintenanceTemplate) {
  editing.value = template
  form.title = template.title
  form.description = template.description || ''
  form.scope = template.motorcycle_id == null ? 'account' : 'motorcycle'
  form.works = template.works.map(work => ({
    title: work.title,
    kind: work.kind,
  }))
  editorOpen.value = true
}
function addWork() {
  form.works.push({ title: '', kind: 'other' })
}
function removeWork(index: number) {
  if (form.works.length > 1) form.works.splice(index, 1)
}
async function saveTemplate() {
  const isEditing = Boolean(editing.value)
  if (!form.title.trim() || form.works.some(work => !work.title.trim())) {
    toast.error('Укажите название шаблона и всех работ')
    return
  }
  const payload: MaintenanceTemplateInput = {
    motorcycle_id: form.scope === 'motorcycle' ? props.motorcycle.id : null,
    title: form.title.trim(),
    description: form.description.trim() || null,
    works: form.works.map((work, index) => ({
      title: work.title.trim(),
      category: 'other',
      kind: work.kind,
      sort_order: index,
    })),
  }
  saving.value = true
  try {
    if (editing.value) await api.maintenanceTemplates.update(editing.value.id, payload)
    else await api.maintenanceTemplates.create(payload)
    editorOpen.value = false
    resetForm()
    await load()
    toast.success(isEditing ? 'Шаблон обновлён' : 'Шаблон создан')
  } catch (error: any) {
    toast.error(error?.data?.message || error?.message || 'Не удалось сохранить шаблон')
  } finally {
    saving.value = false
  }
}
async function deleteTemplate(template: MaintenanceTemplate) {
  if (!window.confirm(`Удалить шаблон «${template.title}»?`)) return
  try {
    await api.maintenanceTemplates.remove(template.id)
    await load()
    toast.success('Шаблон удалён')
  } catch (error: any) {
    toast.error(error?.data?.message || error?.message || 'Не удалось удалить шаблон')
  }
}
function openApply(template: MaintenanceTemplate) {
  applying.value = template
  applyForm.planned_date = ''
  applyForm.planned_mileage = props.motorcycle.mileage ?? null
  applyForm.comment = ''
}
function nullableNumber(value: number | string | null | undefined): number | null {
  if (value === '' || value == null) return null
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : null
}
async function applyTemplate() {
  if (!applying.value) return
  saving.value = true
  try {
    await api.maintenanceTemplates.apply(applying.value.id, {
      motorcycle_id: props.motorcycle.id,
      planned_date: applyForm.planned_date || null,
      planned_mileage: nullableNumber(applyForm.planned_mileage),
      comment: applyForm.comment.trim() || null,
    })
    applying.value = null
    emit('applied')
    toast.success('Обслуживание создано из шаблона')
  } catch (error: any) {
    toast.error(error?.data?.message || error?.message || 'Не удалось применить шаблон')
  } finally {
    saving.value = false
  }
}
onMounted(load)
</script>

<template>
  <section class="templates-panel">
    <header class="templates-head">
      <div class="templates-heading"><div class="templates-head-icon"><i class="fa-solid fa-layer-group"></i></div><div><h3>Шаблоны обслуживания</h3><p>Сохранённые типовые наборы работ.</p></div></div>
      <button type="button" class="templates-all-link" @click="openCreate">Все шаблоны <i class="fa-solid fa-arrow-right"></i></button>
    </header>
    <div v-if="loading" class="templates-empty">Загружаем шаблоны…</div>
    <div v-else-if="!templates.length" class="templates-empty">Шаблонов пока нет. Создайте свой набор работ для быстрого планирования ТО.</div>
    <div v-else class="template-grid">
      <article v-for="template in templates" :key="template.id" class="template-card">
        <div class="template-card-copy">
          <h4>{{ template.title }}</h4>
          <span>{{ template.works.length }} {{ template.works.length === 1 ? 'работа' : 'работ' }}</span>
        </div>
        <div class="template-actions">
          <button type="button" class="icon-action" title="Изменить шаблон" aria-label="Изменить шаблон" @click="openEdit(template)"><i class="fa-solid fa-pen"></i><span>Изменить</span></button>
          <button type="button" class="icon-action danger" title="Удалить шаблон" aria-label="Удалить шаблон" @click="deleteTemplate(template)"><i class="fa-solid fa-trash"></i><span>Удалить</span></button>
          <button type="button" class="template-apply" @click="openApply(template)"><i class="fa-solid fa-plus"></i> Применить</button>
        </div>
      </article>
      <button type="button" class="template-create-card" @click="openCreate">
        <i class="fa-solid fa-plus"></i>
        <span>Создать шаблон</span>
      </button>
    </div>

    <div v-if="editorOpen" class="modal-backdrop" @click.self="editorOpen = false">
      <form class="template-dialog" @submit.prevent="saveTemplate">
        <header class="dialog-head"><h3>{{ editing ? 'Редактировать шаблон' : 'Новый шаблон' }}</h3><button type="button" class="icon-close" @click="editorOpen = false">×</button></header>
        <label>Название шаблона<input v-model="form.title" required maxlength="120" placeholder="Например, Подготовка к сезону" /></label>
        <label>Описание<textarea v-model="form.description" rows="2" placeholder="Для чего предназначен этот набор работ" /></label>
        <label>Область применения<select v-model="form.scope" :disabled="!!editing" ><option value="motorcycle">Только этот мотоцикл</option><option value="account">Для всех моих мотоциклов</option></select></label>
        <div class="works-title"><strong>Работы в шаблоне</strong><button type="button" class="text-action" @click="addWork">+ Добавить работу</button></div>
        <div v-for="(work, index) in form.works" :key="index" class="template-work">
          <label>Название<input v-model="work.title" required placeholder="Например, Замена моторного масла" /></label>
          <div class="work-fields">
            <label>Тип работы<select v-model="work.kind"><option value="other">Другое</option><option value="replace">Замена</option><option value="inspect">Осмотр</option><option value="adjust">Регулировка</option><option value="repair">Ремонт</option></select></label>
          </div>
          <button v-if="form.works.length > 1" type="button" class="text-action danger" @click="removeWork(index)">Удалить работу</button>
        </div>
        <footer class="dialog-actions"><BaseButton type="button" variant="secondary" @click="editorOpen = false">Отмена</BaseButton><BaseButton type="submit" variant="primary" :disabled="saving">{{ saving ? 'Сохранение…' : 'Сохранить шаблон' }}</BaseButton></footer>
      </form>
    </div>

    <div v-if="applying" class="modal-backdrop" @click.self="applying = null">
      <form class="template-dialog compact-dialog" @submit.prevent="applyTemplate">
        <header class="dialog-head"><h3>Применить шаблон</h3><button type="button" class="icon-close" @click="applying = null">×</button></header>
        <p class="apply-title">{{ applying.title }} · {{ applying.works.length }} работ</p>
        <label>Плановая дата<input v-model="applyForm.planned_date" type="date" /></label>
        <label>Плановый пробег, км<input v-model.number="applyForm.planned_mileage" type="number" min="0" /></label>
        <label>Комментарий<textarea v-model="applyForm.comment" rows="2" placeholder="Необязательно" /></label>
        <footer class="dialog-actions"><BaseButton type="button" variant="secondary" @click="applying = null">Отмена</BaseButton><BaseButton type="submit" variant="primary" :disabled="saving">{{ saving ? 'Создание…' : 'Создать обслуживание' }}</BaseButton></footer>
      </form>
    </div>
  </section>
</template>

<style scoped lang="scss">
.templates-panel { display:flex; flex-direction:column; gap:.9rem; padding:1rem 1.15rem; border:1px solid var(--color-border); border-radius:var(--radius-lg); background:var(--color-surface); }
.templates-head,.template-card-head,.works-title,.dialog-head,.dialog-actions { display:flex; align-items:center; justify-content:space-between; gap:1rem; }
.templates-heading { display:flex; align-items:center; gap:.9rem; min-width:0; }
.templates-head-icon { display:grid; place-items:center; width:2.5rem; height:2.5rem; flex:0 0 2.5rem; border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-brand); font-size:1.3rem; }
.templates-head h3 { margin:0; font-size:1.05rem; }
.templates-head p { margin:.3rem 0 0; color:var(--color-text-secondary); font-size:.85rem; }
.templates-all-link { display:inline-flex; align-items:center; gap:.45rem; border:0; background:none; color:var(--color-brand); font:inherit; font-size:.85rem; font-weight:600; cursor:pointer; white-space:nowrap; }
.template-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.8rem; }
.template-card { display:flex; flex-direction:column; align-items:stretch; justify-content:space-between; gap:.85rem; min-height:104px; }
.template-card-copy { display:flex; flex-direction:column; gap:.3rem; min-width:0; }
.template-card-copy h4 { margin:0; }
.template-card-copy span { color:var(--color-text-secondary); font-size:.8rem; }
.template-create-card { display:flex; flex-direction:column; align-items:center; justify-content:center; gap:.45rem; min-height:76px; padding:1rem; border:1px dashed var(--color-border); border-radius:var(--radius-lg); background:transparent; color:var(--color-text-secondary); font:inherit; cursor:pointer; }
.template-create-card i { font-size:1.3rem; }
.template-create-card:hover { border-color:var(--color-brand); color:var(--color-brand); }
.template-actions { display:flex; align-items:center; justify-content:flex-start; gap:.45rem; flex-wrap:wrap; padding-top:.65rem; border:0; border-top:1px solid var(--color-border); }
.template-actions .icon-action { display:inline-flex; align-items:center; justify-content:center; gap:.4rem; width:auto; min-width:2.1rem; padding:0 .6rem; font-size:.78rem; }
.template-apply { display:inline-flex; align-items:center; justify-content:center; gap:.4rem; min-height:2.15rem; padding:0 .65rem; border:1px solid color-mix(in srgb, var(--color-brand) 35%, var(--color-border)); border-radius:var(--radius-md); background:color-mix(in srgb, var(--color-brand) 8%, transparent); color:var(--color-brand); font:inherit; font-size:.78rem; font-weight:600; cursor:pointer; white-space:nowrap; }
.template-card { min-width:0; padding:.8rem .9rem; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface-secondary); }
.template-card h4 { margin:0 0 .25rem; font-size:.95rem; }
.template-scope,.template-count { color:var(--color-text-secondary); font-size:.75rem; }
.template-description { color:var(--color-text-secondary); font-size:.85rem; }
.template-card ul { margin:.75rem 0; padding-left:1.2rem; font-size:.85rem; }
.template-card li+li { margin-top:.25rem; }

.icon-actions { display:flex; align-items:center; gap:.35rem; }
.icon-action { display:inline-grid; place-items:center; width:2.15rem; height:2.15rem; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-text-secondary); cursor:pointer; transition:background .15s ease,color .15s ease,border-color .15s ease; }
.icon-action:hover { color:var(--color-brand); border-color:var(--color-brand); }
.icon-action.danger:hover { color:var(--color-danger); border-color:var(--color-danger); }
.icon-action:focus-visible { outline:2px solid var(--color-brand); outline-offset:2px; }
.text-action { border:0; background:none; color:var(--color-brand); cursor:pointer; font:inherit; font-size:.85rem; }
.text-action.danger { color:var(--color-danger); }
.templates-empty { padding:1rem; border:1px dashed var(--color-border); border-radius:var(--radius-lg); color:var(--color-text-secondary); text-align:center; font-size:.9rem; }
.modal-backdrop { position:fixed; inset:0; z-index:1100; display:grid; place-items:center; padding:1rem; background:rgba(0,0,0,.55); overflow-y:auto; }
.template-dialog { width:min(100%,620px); max-height:calc(100vh - 2rem); overflow-y:auto; display:flex; flex-direction:column; gap:1rem; padding:1.25rem; border-radius:var(--radius-lg); background:var(--color-surface); box-shadow:0 18px 60px rgba(0,0,0,.25); }
.compact-dialog { width:min(100%,440px); }
.dialog-head h3 { margin:0; }
.icon-close { border:0; background:none; font-size:1.6rem; color:var(--color-text-secondary); cursor:pointer; }
.template-dialog label { display:flex; flex-direction:column; gap:.35rem; font-size:.85rem; color:var(--color-text-secondary); }
.template-dialog input,.template-dialog select,.template-dialog textarea { width:100%; min-width:0; padding:.65rem .75rem; color:var(--color-text); background:var(--color-background); border:1px solid var(--color-border); border-radius:var(--radius-md); font:inherit; }
.template-work { display:flex; flex-direction:column; gap:.65rem; padding:.8rem; border:1px solid var(--color-border); border-radius:var(--radius-md); }
.work-fields { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.7rem; }
.dialog-actions { justify-content:flex-end; }
.apply-title { margin:0; color:var(--color-text-secondary); }
@media(max-width:900px) { .template-grid { grid-template-columns:repeat(2,minmax(0,1fr)); } }
@media(max-width:700px) {
  .templates-panel { padding:.9rem; }
  .templates-head { align-items:center; }
  .template-grid { display:flex; gap:.65rem; overflow-x:auto; padding-bottom:.25rem; scroll-snap-type:x mandatory; scrollbar-width:thin; }
  .template-card { flex:0 0 min(72vw,245px); min-height:132px; align-items:stretch; scroll-snap-align:start; }
  .template-create-card { flex:0 0 108px; min-height:132px; scroll-snap-align:start; }
  .template-actions { gap:.35rem; }
  .template-actions .icon-action { flex:1 1 auto; }
  .template-actions .template-apply { flex:1 1 100%; }
  .work-fields { grid-template-columns:1fr; }
}
@media(max-width:420px) {
  .templates-heading { gap:.65rem; }
  .templates-head-icon { width:2.2rem; height:2.2rem; flex-basis:2.2rem; }
  .templates-head p { font-size:.78rem; }
  .template-card { flex-basis:78vw; }
  .template-actions .icon-action { flex:1 1 calc(50% - .2rem); }
  .template-actions .template-apply { flex:1 1 100%; }
}
</style>
