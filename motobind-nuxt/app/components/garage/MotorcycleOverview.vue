<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import type { Motorcycle, MotorcycleHealth } from '~/types'

const props = defineProps<{
  motorcycle: Motorcycle
}>()

const emit = defineEmits<{ 
  updated: []; 'open-components': []
  'open-history': []
}>()

const api = useApi()
const mediaUrl = useMediaUrl()

const health = ref<MotorcycleHealth | null>(null)
const healthLoading = ref(false)

async function loadHealth() {
  if (!props.motorcycle?.id) return
  healthLoading.value = true
  try {
    health.value = await api.motorcycle.health(props.motorcycle.id)
  } catch {
    health.value = null
  } finally {
    healthLoading.value = false
  }
}

onMounted(loadHealth)

const currentMileage = computed(() => props.motorcycle.mileage || 0)

const plannedMaintenances = computed(() => {
  return (props.motorcycle.maintenances || [])
    .filter(m => m.status === 'planned')
    .sort((a, b) => {
      if (a.planned_mileage && b.planned_mileage) return a.planned_mileage - b.planned_mileage
      return 0
    })
})

const nextMaintenance = computed(() => {
  const withMileage = plannedMaintenances.value.filter(m => m.planned_mileage != null)
  if (withMileage.length === 0) return null

  const withRemaining = withMileage
    .map(m => ({
      maintenance: m,
      remaining: (m.planned_mileage || 0) - currentMileage.value,
    }))
    .filter(item => item.remaining > 0)
    .sort((a, b) => a.remaining - b.remaining)

  if (withRemaining.length > 0) {
    return { maintenance: withRemaining[0].maintenance, remaining: withRemaining[0].remaining }
  }

  const overdue = withMileage
    .map(m => ({
      maintenance: m,
      remaining: (m.planned_mileage || 0) - currentMileage.value,
    }))
    .sort((a, b) => b.remaining - a.remaining)

  if (overdue.length > 0) {
    return { maintenance: overdue[0].maintenance, remaining: overdue[0].remaining, isOverdue: true }
  }

  return null
})

const lastMaintenance = computed(() => {
  const completed = (props.motorcycle.maintenances || [])
    .filter(m => m.status === 'completed')
    .sort((a, b) => {
      if (a.completed_mileage && b.completed_mileage) return b.completed_mileage - a.completed_mileage
      return 0
    })
  return completed.length > 0 ? completed[0] : null
})

const maintenanceStats = computed(() => {
  const all = props.motorcycle.maintenances || []
  const completed = all.filter(m => m.status === 'completed').length
  const total = all.length
  const percent = total > 0 ? Math.round((completed / total) * 100) : 0
  return { completed, total, percent }
})

const formatNumber = (val: number) => {
  return new Intl.NumberFormat('ru-RU').format(val)
}

const nextMaintenanceText = computed(() => {
  const data = nextMaintenance.value
  if (!data) return '—'
  if (data.isOverdue) {
    return `просрочено на ${formatNumber(Math.abs(data.remaining))} км`
  }
  return `через ${formatNumber(data.remaining)} км`
})

const lastMaintenanceText = computed(() => {
  const m = lastMaintenance.value
  if (!m) return '—'
  if (m.completed_mileage) return `${formatNumber(m.completed_mileage)} км`
  if (m.completed_date) return new Date(m.completed_date).toLocaleDateString('ru-RU')
  return '—'
})
</script>

<template>
  <div class="overview">
    <!-- Сводка: состояние слева, показатели справа -->
    <div class="overview-lead">
      <MotorcycleHealthCard
        :health="health"
        :loading="healthLoading"
        @open-components="emit('open-components')"
      />

      <div class="dashboard-top">
        <div class="stats-grid">
        <BaseCard padding="md" class="stat-card">
          <i class="fa-solid fa-calendar stat-icon"></i>
          <div>
            <span class="stat-label">Следующее ТО</span>
            <span class="stat-value">{{ nextMaintenanceText }}</span>
          </div>
        </BaseCard>
        <BaseCard padding="md" class="stat-card">
          <i class="fa-solid fa-wrench stat-icon"></i>
          <div>
            <span class="stat-label">Последнее ТО</span>
            <span class="stat-value">{{ lastMaintenanceText }}</span>
          </div>
        </BaseCard>
        <BaseCard padding="md" class="stat-card">
          <div class="progress-wrap">
            <span class="stat-label">Состояние обслуживания</span>
            <span class="stat-value">{{ maintenanceStats.completed }} из {{ maintenanceStats.total }} задач</span>
            <div class="progress-bar">
              <div class="progress-fill" :style="{ width: `${maintenanceStats.percent}%` }" />
            </div>
          </div>
        </BaseCard>
      </div>

      <!-- Новый блок пробега -->
        <MileageWidget
          :motorcycle-id="motorcycle.id"
          :current-mileage="currentMileage"
          :last-updated="motorcycle.mileage_updated_at"
          @updated="emit('updated'); loadHealth()"
        />
      </div>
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
      <div v-if="plannedMaintenances.length === 0" class="empty">Нет запланированных работ.</div>
      <ul v-else class="work-list">
        <li v-for="m in plannedMaintenances" :key="m.id" class="work-item">
          <span class="work-title">{{ m.title }}</span>
          <div class="work-meta">
            <p v-if="m.planned_date" class="work-date">{{ m.planned_date ? new Date(m.planned_date).toLocaleDateString('ru-RU') : '' }}</p>
            <p v-if="m.planned_mileage" class="work-mileage">{{ m.planned_mileage ? `${formatNumber(m.planned_mileage)} км` : '' }}</p>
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
      <div v-if="!motorcycle.maintenances || motorcycle.maintenances.filter(m => m.status === 'completed').length === 0" class="empty">
        Нет выполненных работ.
      </div>
      <ul v-else class="history-list">
        <li v-for="m in (motorcycle.maintenances || []).filter(m => m.status === 'completed').slice(0, 3)" :key="m.id" class="history-item">
          <div class="history-title">{{ m.title }}</div>
          <div class="history-meta">
            <span>{{ m.completed_date ? new Date(m.completed_date).toLocaleDateString('ru-RU') : '' }}</span>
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
  gap: clamp(1.5rem, 2.5vw, 2.25rem);
}

.overview-lead {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(280px, 0.8fr);
  gap: clamp(1.25rem, 2vw, 2rem);
  align-items: stretch;
}

.dashboard-top {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: var(--space-4);
  min-width: 0;
}

.stats-grid {
  display: flex;
  flex-direction: column;
  gap: 0;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-height: 72px;
  padding: var(--space-3) 0 !important;
  border: 0 !important;
  border-bottom: 1px solid var(--color-border) !important;
  border-radius: 0 !important;
  background: transparent !important;
  box-shadow: none !important;

  &:last-child { border-bottom: 0 !important; }
}

.stat-icon {
  flex: 0 0 22px;
  color: var(--color-brand);
  font-size: 18px;
}

.stat-label {
  display: block;
  margin-bottom: 0.25rem;
  color: var(--color-text-tertiary);
  font-size: 0.68rem;
  font-weight: var(--fw-medium);
  letter-spacing: 0.09em;
  text-transform: uppercase;
}

.stat-value {
  display: block;
  color: var(--color-text);
  font-size: clamp(1rem, 1.5vw, 1.25rem);
  font-weight: var(--fw-semibold);
  line-height: 1.2;
}

.progress-wrap { flex: 1; min-width: 0; }

.progress-bar {
  height: 3px;
  margin-top: var(--space-2);
  overflow: hidden;
  background: var(--color-surface-secondary);
  border-radius: 0;
}

.progress-fill {
  height: 100%;
  background: var(--color-brand);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-3);
  margin-bottom: var(--space-3);
}

.section-title {
  font-size: clamp(1.05rem, 1.5vw, 1.3rem);
  font-weight: var(--fw-semibold);
  letter-spacing: -0.025em;
}

.link {
  color: var(--color-brand);
  font-size: var(--text-sm);
  text-decoration: none;
  &:hover { text-decoration: underline; }
}

.work-list, .history-list {
  display: flex;
  flex-direction: column;
  gap: 0;
  padding: 0;
  margin: 0;
  list-style: none;
}

.work-item, .history-item {
  display: flex;
  justify-content: space-between;
  gap: var(--space-3);
  padding: var(--space-3) 0;
  border-bottom: 1px solid var(--color-border);

  &:last-child { border-bottom: 0; }
}

.work-title, .history-title {
  color: var(--color-text);
  font-weight: var(--fw-medium);
}

.work-meta, .history-meta {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  flex-shrink: 0;
  color: var(--color-text-tertiary);
  font-size: var(--text-xs);
}

.work-date, .work-mileage {
  color: var(--color-text-secondary);
  font-size: var(--text-xs);
  white-space: nowrap;
}

.work-mileage { color: var(--color-brand); }

.specs-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  column-gap: var(--space-5);
}

.spec-row {
  display: flex;
  justify-content: space-between;
  gap: var(--space-2);
  padding: var(--space-3) 0;
  border-bottom: 1px solid var(--color-border);
  color: var(--color-text-secondary);
  font-size: var(--text-sm);

  strong { color: var(--color-text); font-weight: var(--fw-medium); text-align: right; }
  &:last-child { border-bottom: 0; }
}

.spec-row-color {
  width: 44px;
  height: 22px;
  border: 1px solid var(--color-border);
  border-radius: 2px;
}

.empty {
  padding: var(--space-4) 0;
  color: var(--color-text-tertiary);
  font-size: var(--text-sm);
}

:deep(.overview > .base-card),
:deep(.overview-lead > .base-card) {
  border-radius: 3px;
}

@include md-down {
  .overview-lead { grid-template-columns: 1fr; }
  .dashboard-top { display: grid; grid-template-columns: 1fr; }
  .specs-list { grid-template-columns: 1fr; }
}

@media (max-width: 520px) {
  .work-item, .history-item { flex-direction: column; }
  .work-meta, .history-meta { flex-wrap: wrap; }
}
</style>