<script setup lang="ts">
import type { Motorcycle } from '~/types'
import type { MaintenanceRecord } from '~/types/maintenance_v2'

const props = defineProps<{ motorcycle: Motorcycle }>()
const emit = defineEmits<{ updated: []; 'open-history': [] }>()
const api = useApi()
const records = ref<MaintenanceRecord[]>([])
const loadingMaintenance = ref(true)
const currentMileage = computed(() => props.motorcycle.mileage || 0)
const activeRecords = computed(() => records.value.filter(record => record.status !== 'cancelled'))
const plannedRecords = computed(() => activeRecords.value.filter(record => record.status !== 'completed'))
const completedRecords = computed(() => activeRecords.value.filter(record => record.status === 'completed').sort((a,b) => (b.completed_date || '').localeCompare(a.completed_date || '')))
// Snapshot the server's calendar date into Nuxt payload so the first
// client render uses exactly the same day as SSR.
const todayKey = useState('garage-overview:today', () => {
  const now = new Date()
  const year = now.getFullYear()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
})
const today = computed(() => Date.parse(`${todayKey.value}T00:00:00Z`))
const currentYear = computed(() => todayKey.value.slice(0, 4))
function effectiveDue(record: MaintenanceRecord, work: MaintenanceRecord['works'][number]) {
  return {
    date: work.schedule_mode === 'custom' && work.planned_date ? work.planned_date : record.planned_date,
    mileage: work.schedule_mode === 'custom' && work.planned_mileage != null ? work.planned_mileage : record.planned_mileage,
  }
}
const plannedWorkItems = computed(() => plannedRecords.value.flatMap(record => record.works.filter(work => work.status !== 'completed').map(work => ({ record, work, due: effectiveDue(record, work) }))))
const overdueCount = computed(() => plannedWorkItems.value.filter(({due}) => (due.date && Date.parse(due.date + 'T00:00:00Z') <= today.value) || (due.mileage != null && due.mileage < currentMileage.value)).length)
const upcomingCount = computed(() => plannedWorkItems.value.filter(({due}) => {
  const days = due.date ? Math.ceil((Date.parse(due.date + 'T00:00:00Z') - today.value) / 86400000) : null
  const km = due.mileage != null ? due.mileage - currentMileage.value : null
  return (days != null && days > 0 && days <= 14) || (km != null && km > 0 && km <= 500)
}).length)
const yearSpend = computed(() => completedRecords.value.filter(record => (record.completed_date || '').startsWith(currentYear.value)).reduce((sum, record) => sum + (record.total_cost || 0), 0))
const nextMaintenance = computed(() => plannedWorkItems.value.map(item => ({...item, dateTime: item.due.date ? Date.parse(item.due.date + 'T00:00:00Z') : Number.MAX_SAFE_INTEGER, mileageLeft: item.due.mileage != null ? item.due.mileage - currentMileage.value : Number.MAX_SAFE_INTEGER})).sort((a,b) => a.dateTime - b.dateTime || a.mileageLeft - b.mileageLeft)[0] || null)
const formatNumber = (value: number) => new Intl.NumberFormat('ru-RU').format(value)
const formatDate = (value?: string | null) => {
  if (!value) return '—'
  const [year, month, day] = value.slice(0, 10).split('-').map(Number)
  if (!year || !month || !day) return '—'
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(new Date(Date.UTC(year, month - 1, day)))
}
const nextMaintenanceText = computed(() => {
  const item = nextMaintenance.value
  if (!item) return 'Нет планов'
  if (item.due.date && Date.parse(item.due.date + 'T00:00:00Z') <= today.value) return 'Срок прошёл'
  if (item.due.mileage != null && item.mileageLeft < 0) return `Просрочено на ${formatNumber(Math.abs(item.mileageLeft))} км`
  if (item.due.date) return formatDate(item.due.date)
  if (item.due.mileage != null) return `Через ${formatNumber(Math.max(0,item.mileageLeft))} км`
  return item.work.title
})
async function loadMaintenance() {
  loadingMaintenance.value = true
  try { records.value = await api.maintenanceV2.list(props.motorcycle.id) }
  catch { records.value = [] }
  finally { loadingMaintenance.value = false }
}
onMounted(loadMaintenance)
watch(() => props.motorcycle.id, loadMaintenance)
</script>

<template>
  <div class="overview">
    <div class="dashboard-top">
      <div class="stats-grid">
        <BaseCard padding="md" class="stat-card"><i class="fa-solid fa-calendar-check stat-icon"></i><div><span class="stat-label">Ближайшая работа</span><span class="stat-value">{{ loadingMaintenance ? '…' : nextMaintenanceText }}</span></div></BaseCard>
        <BaseCard padding="md" class="stat-card"><i class="fa-solid fa-triangle-exclamation stat-icon"></i><div><span class="stat-label">Просрочено</span><span class="stat-value">{{ loadingMaintenance ? '…' : overdueCount }}</span><span class="stat-hint">работ</span></div></BaseCard>
        <BaseCard padding="md" class="stat-card"><i class="fa-solid fa-clock stat-icon"></i><div><span class="stat-label">Скоро предстоит</span><span class="stat-value">{{ loadingMaintenance ? '…' : upcomingCount }}</span><span class="stat-hint">за 14 дней или 500 км</span></div></BaseCard>
        <BaseCard padding="md" class="stat-card"><i class="fa-solid fa-wallet stat-icon"></i><div><span class="stat-label">Расходы за год</span><span class="stat-value">{{ loadingMaintenance ? '…' : `${formatNumber(yearSpend)} ₽` }}</span></div></BaseCard>
      </div>
      <MileageWidget :motorcycle-id="motorcycle.id" :current-mileage="currentMileage" :last-updated="motorcycle.mileage_updated_at" @updated="emit('updated')" />
    </div>

    <!-- Ближайшие работы -->
    <BaseCard padding="lg">
      <div class="section-header">
        <h2 class="section-title">Ближайшие работы</h2>
        <BaseButton
          variant="ghost"
          @click="emit('open-history')"
        >
          Все задачи →
        </BaseButton>
      </div>
      <div v-if="!plannedRecords.length" class="empty">Нет запланированных работ.</div>
      <ul v-else class="work-list">
        <li v-for="record in plannedRecords" :key="record.id" class="work-item">
          <span class="work-title">{{ record.title }}</span>
          <div class="work-meta">
            <p v-if="record.planned_date" class="work-date">{{ formatDate(record.planned_date) }}</p>
            <p v-if="record.planned_mileage != null" class="work-mileage">{{ formatNumber(record.planned_mileage) }} км</p>
          </div>
        </li>
      </ul>
    </BaseCard>

    <!-- О мотоцикле -->
    <BaseCard padding="lg">
      <h2 class="section-title">О мотоцикле</h2>
      <div class="specs-list">
        <div class="spec-row"><span>Модель:</span> <strong>{{ motorcycle.name }}</strong></div>
        <div class="spec-row"><span>Год выпуска:</span> <strong>{{ motorcycle.years || '—' }}</strong></div>
        <div class="spec-row"><span>Объём двигателя:</span> <strong>{{ motorcycle.volume ? `${motorcycle.volume} см³` : '—' }}</strong></div>
        <div class="spec-row"><span>Госномер:</span> <strong>{{ motorcycle.license_plate || '—' }}</strong></div>
        <div class="spec-row"><span>VIN:</span> <strong>{{ motorcycle.vin || '—' }}</strong></div>
        <div class="spec-row"><span>Цвет:</span> <div :style="`background-color: ${motorcycle.color};`" class="spec-row-color"></div></div>
      </div>
    </BaseCard>

    <!-- Последние работы -->
    <BaseCard padding="lg">
      <div class="section-header">
        <h2 class="section-title">Последние работы</h2>
        <BaseButton
          variant="ghost"
          @click="emit('open-history')"
        >
          Все задачи →
        </BaseButton>
      </div>
      <div v-if="!completedRecords.length" class="empty">
        Нет выполненных работ.
      </div>
      <ul v-else class="history-list">
        <li v-for="m in completedRecords.slice(0, 3)" :key="m.id" class="history-item">
          <div class="history-title">{{ m.title }}</div>
          <div class="history-meta">
            <span>{{ formatDate(m.completed_date) }}</span>
            <span v-if="m.completed_mileage">{{ formatNumber(m.completed_mileage) }} км</span>
          </div>
        </li>
      </ul>
    </BaseCard>

    <!-- Удаленеи модалка -->
    <MotorcycleDelete :motorcycle="motorcycle" />
  </div>
</template>

<style scoped lang="scss">
@use '~/assets/styles/breakpoints' as *;

.overview {
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
}

/* Статистика */
.dashboard-top {
  display: grid;
  grid-template-columns: 1fr;
  gap: var(--space-4);

  @include lg-up {
    grid-template-columns: 2fr 1fr;
  }
}

.stats-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: var(--space-3);
  align-content: start;

  @include sm-up {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

.stat-card {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

.stat-icon {
  font-size: 24px;
  color: var(--color-brand);
}

.stat-label {
  display: block;
  font-size: var(--text-xs);
  color: var(--color-text-tertiary);
  text-transform: uppercase;
}

.stat-hint { display:block; margin-top:2px; color:var(--color-text-tertiary); font-size:var(--text-xs); }

.stat-value {
  display: block;
  font-size: var(--text-lg);
  font-weight: var(--fw-semibold);
  color: var(--color-text);
}

.progress-wrap {
  flex: 1;
}

.progress-bar {
  margin-top: var(--space-2);
  height: 6px;
  background: var(--color-surface-secondary);
  border-radius: var(--radius-full);
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: var(--color-brand);
  border-radius: var(--radius-full);
}

/* Ближайшие работы */
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-3);
}

.section-title {
  font-size: var(--text-lg);
  font-weight: var(--fw-semibold);
}

.link {
  font-size: var(--text-sm);
  color: var(--color-brand);
  text-decoration: none;
  &:hover { text-decoration: underline; }
}

.work-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.work-item {
  display: flex;
  justify-content: space-between;
  padding: var(--space-2) 0;
  border-bottom: 1px solid var(--color-border-light);
  font-size: var(--text-sm);

  &:last-child { border-bottom: none; }
}

.work-title {
  color: var(--color-text);
}

.work-meta {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  flex-shrink: 0;
}

.work-date,
.work-mileage {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 24px;
  padding: 0 var(--space-2);
  background-color: var(--color-surface-secondary);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-sm);
  color: var(--color-text-secondary);
  font-size: var(--text-xs);
  font-family: var(--font-mono);
  line-height: 1;
  white-space: nowrap;
}

.work-mileage {
  color: var(--color-brand);
}

@media (max-width: 420px) {
  .work-item {
    flex-direction: column;
    gap: var(--space-2);
  }

  .work-meta {
    width: 100%;
  }

  .work-mileage {
    width: 100%;
  }

  .work-date {
    width: 100%;
  }
}

/* О мотоцикле */
.specs-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.spec-row {
  display: flex;
  justify-content: space-between;
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  padding: var(--space-1) 0;
  border-bottom: 1px solid var(--color-border-light);

  &:last-child { border-bottom: none; }
  strong { color: var(--color-text); }
}

.spec-row-color {
  width: 64px;
  height: 32px;
  border-radius: var(--radius-md);
}

/* История */
.history-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.history-item {
  padding: var(--space-2) 0;
  border-bottom: 1px solid var(--color-border-light);

  &:last-child { border-bottom: none; }
}

.history-title {
  font-weight: var(--fw-medium);
}

.history-meta {
  display: flex;
  gap: var(--space-3);
  font-size: var(--text-xs);
  color: var(--color-text-tertiary);
  margin-top: var(--space-1);
}

.empty {
  padding: var(--space-4);
  text-align: center;
  color: var(--color-text-tertiary);
  background: var(--color-surface-secondary);
  border-radius: var(--radius-md);
}
</style>
