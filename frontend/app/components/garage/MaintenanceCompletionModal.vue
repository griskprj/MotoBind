<script setup lang="ts">
import type { Motorcycle } from '~/types'
import type { MaintenanceRecord, MaintenanceRecordWork } from '~/types/maintenance_v2'

const props = defineProps<{ record: MaintenanceRecord; motorcycle: Motorcycle }>()
const emit = defineEmits<{ close: []; completed: [] }>()
const api = useApi()
const toast = useToast()
const saving = ref(false)
const date = ref(localDateString())
const mileage = ref<number | null>(props.motorcycle.mileage ?? null)
const costMode = ref<'total' | 'works'>('total')
const totalCost = ref(props.record.works.filter(work => work.status !== 'completed').reduce((sum, work) => sum + (work.cost || 0), 0))
const workCosts = reactive<Record<number, number>>(
  Object.fromEntries(props.record.works.filter(work => work.status !== 'completed').map(work => [work.id, work.cost || 0])),
)
const pendingWorks = computed(() => props.record.works.filter(work => work.status !== 'completed'))

function localDateString() {
  const now = new Date()
  return [now.getFullYear(), String(now.getMonth() + 1).padStart(2, '0'), String(now.getDate()).padStart(2, '0')].join('-')
}
const calculatedTotal = computed(() => costMode.value === 'total'
  ? Math.max(0, Number(totalCost.value) || 0)
  : pendingWorks.value.reduce((sum, work) => sum + Math.max(0, Number(workCosts[work.id]) || 0), 0))

function distributedCosts(total: number, works: MaintenanceRecordWork[]) {
  const amount = Math.round(total)
  const base = Math.floor(amount / works.length)
  let remainder = amount - base * works.length
  return Object.fromEntries(works.map(work => {
    const value = base + (remainder-- > 0 ? 1 : 0)
    return [work.id, value]
  }))
}

async function submit() {
  if (!date.value) { toast.error('Укажите фактическую дату'); return }
  if (mileage.value != null && (!Number.isFinite(Number(mileage.value)) || Number(mileage.value) < 0)) {
    toast.error('Пробег должен быть неотрицательным числом'); return
  }
  if (costMode.value === 'total' && Number(totalCost.value) < 0) {
    toast.error('Стоимость не может быть отрицательной'); return
  }
  if (pendingWorks.value.some(work => Number(workCosts[work.id]) < 0)) {
    toast.error('Стоимость работы не может быть отрицательной'); return
  }

  const costs = costMode.value === 'total'
    ? distributedCosts(Number(totalCost.value) || 0, pendingWorks.value)
    : workCosts
  saving.value = true
  let completedCount = 0
  try {
    for (const work of pendingWorks.value) {
      await api.maintenanceV2.completeWork(props.record.id, work.id, {
        completed_date: date.value,
        completed_mileage: mileage.value == null ? null : Number(mileage.value),
        cost: Math.round(Number(costs[work.id]) || 0),
      })
      completedCount++
    }
    toast.success('Обслуживание завершено и добавлено в историю')
    emit('completed')
  } catch (error: any) {
    const message = error?.data?.message || error?.message || 'Не удалось завершить обслуживание'
    toast.error(completedCount
      ? `Завершено работ: ${completedCount} из ${pendingWorks.value.length}. ${message}`
      : message)
    if (completedCount) emit('completed')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="completion-backdrop" @click.self="emit('close')">
    <form class="completion-dialog" @submit.prevent="submit">
      <header class="dialog-head">
        <div>
          <span class="eyebrow">Завершение обслуживания</span>
          <h3>{{ record.title }}</h3>
        </div>
        <button type="button" class="icon-close" aria-label="Закрыть" @click="emit('close')">×</button>
      </header>

      <div class="form-grid">
        <label>Фактическая дата
          <input v-model="date" type="date" required>
        </label>
        <label>Фактический пробег, км
          <input v-model.number="mileage" type="number" min="0" placeholder="Не указан">
        </label>
      </div>

      <section class="cost-section">
        <div class="section-heading">
          <div>
            <h4>Стоимость обслуживания</h4>
            <p>Укажи общую сумму или стоимость каждой работы отдельно</p>
          </div>
          <strong>{{ new Intl.NumberFormat('ru-RU').format(calculatedTotal) }} ₽</strong>
        </div>
        <div class="cost-switch">
          <button type="button" :class="{ active: costMode === 'total' }" @click="costMode = 'total'">Общая сумма</button>
          <button type="button" :class="{ active: costMode === 'works' }" @click="costMode = 'works'">По работам</button>
        </div>
        <label v-if="costMode === 'total'" class="total-input">Общая стоимость, ₽
          <input v-model.number="totalCost" type="number" min="0" step="1" placeholder="0">
        </label>
        <details v-else class="works-details" open>
          <summary>Работы и их стоимость <span>{{ pendingWorks.length }}</span></summary>
          <div v-for="work in pendingWorks" :key="work.id" class="work-cost-row">
            <span>{{ work.title }}</span>
            <label>
              <input v-model.number="workCosts[work.id]" type="number" min="0" step="1" aria-label="Стоимость работы">
              <small>₽</small>
            </label>
          </div>
        </details>
      </section>

      <div class="completion-note">
        <i class="fa-solid fa-circle-info"></i>
        <span>Будут завершены {{ pendingWorks.length }} {{ pendingWorks.length === 1 ? 'работа' : 'работ' }}. Дата и пробег применятся ко всем выбранным работам.</span>
      </div>
      <footer class="dialog-actions">
        <BaseButton variant="secondary" type="button" :disabled="saving" @click="emit('close')">Отмена</BaseButton>
        <BaseButton variant="primary" type="submit" :disabled="saving || !pendingWorks.length">{{ saving ? 'Сохраняем…' : 'Завершить обслуживание' }}</BaseButton>
      </footer>
    </form>
  </div>
</template>

<style scoped>
.completion-backdrop{position:fixed;inset:0;z-index:1100;display:grid;place-items:center;padding:1rem;background:rgba(0,0,0,.58);overflow-y:auto}
.completion-dialog{width:min(100%,560px);max-height:calc(100vh - 2rem);overflow-y:auto;display:flex;flex-direction:column;gap:1.15rem;padding:1.35rem;border:1px solid var(--color-border);border-radius:var(--radius-lg);background:var(--color-surface);box-shadow:0 20px 70px rgba(0,0,0,.3)}
.dialog-head,.section-heading,.dialog-actions{display:flex;align-items:center;justify-content:space-between;gap:1rem}
.dialog-head h3,.section-heading h4{margin:.2rem 0 0;font-size:1.1rem}
.eyebrow{color:var(--color-brand);font-size:.72rem;font-weight:700;text-transform:uppercase;letter-spacing:.07em}
.icon-close{border:0;background:none;color:var(--color-text-secondary);font-size:1.6rem;cursor:pointer}
.form-grid{display:grid;grid-template-columns:1fr 1fr;gap:.8rem}
.completion-dialog label{display:flex;flex-direction:column;gap:.4rem;color:var(--color-text-secondary);font-size:.85rem}
.completion-dialog input{width:100%;min-width:0;padding:.7rem .75rem;border:1px solid var(--color-border);border-radius:var(--radius-md);background:var(--color-background);color:var(--color-text);font:inherit}
.cost-section{display:flex;flex-direction:column;gap:.8rem;padding:1rem;border:1px solid var(--color-border);border-radius:var(--radius-md)}
.section-heading p{margin:.25rem 0 0;color:var(--color-text-secondary);font-size:.78rem}
.section-heading>strong{white-space:nowrap;font-size:1.1rem}
.cost-switch{display:grid;grid-template-columns:1fr 1fr;gap:4px;padding:4px;border-radius:var(--radius-md);background:var(--color-surface-secondary)}
.cost-switch button{padding:.6rem;border:1px solid transparent;border-radius:var(--radius-sm);background:transparent;color:var(--color-text-secondary);font:inherit;font-size:.85rem;cursor:pointer}
.cost-switch button.active{border-color:var(--color-border);background:var(--color-surface);color:var(--color-brand);font-weight:600}
.total-input{max-width:280px}.field-hint{color:var(--color-text-secondary);font-size:.72rem;line-height:1.35}
.works-details summary{display:flex;justify-content:space-between;cursor:pointer;color:var(--color-text);font-size:.88rem;font-weight:600}
.works-details summary span{color:var(--color-text-secondary)}
.work-cost-row{display:flex;align-items:center;justify-content:space-between;gap:1rem;padding:.7rem 0;border-bottom:1px solid var(--color-border-light);font-size:.85rem}
.work-cost-row:last-child{border-bottom:0}
.work-cost-row label{position:relative;width:130px;flex-shrink:0}
.work-cost-row input{padding-right:2rem}
.work-cost-row small{position:absolute;right:.7rem;top:50%;transform:translateY(-50%)}
.completion-note{display:flex;gap:.6rem;align-items:flex-start;color:var(--color-text-secondary);font-size:.8rem;line-height:1.45}
.completion-note i{color:var(--color-brand);margin-top:.1rem}
.dialog-actions{justify-content:flex-end;padding-top:.2rem}
@media(max-width:520px){.form-grid{grid-template-columns:1fr}.section-heading{align-items:flex-start;flex-direction:column}}
</style>
