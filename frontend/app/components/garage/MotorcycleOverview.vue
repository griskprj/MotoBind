<script setup lang="ts">
import type { Motorcycle } from '~/types'
import type { MaintenanceRecord } from '~/types/maintenance_v2'

const props = defineProps<{ motorcycle: Motorcycle }>()
const emit = defineEmits<{ updated: []; 'open-history': [] }>()

const api = useApi()
const mediaUrl = useMediaUrl()
const records = ref<MaintenanceRecord[]>([])
const loadingMaintenance = ref(true)

const currentMileage = computed(() => props.motorcycle.mileage || 0)
const motorcyclePhoto = computed(() => mediaUrl(props.motorcycle.photo_url) || '/hero-moto.webp')
const activeRecords = computed(() => records.value.filter(record => record.status !== 'cancelled'))
const plannedRecords = computed(() => activeRecords.value.filter(record => record.status !== 'completed'))
const completedRecords = computed(() => activeRecords.value
  .filter(record => record.status === 'completed')
  .sort((a, b) => (b.completed_date || '').localeCompare(a.completed_date || '')))

const today = computed(() => {
  const date = new Date()
  date.setHours(0, 0, 0, 0)
  return date
})

function effectiveDue(record: MaintenanceRecord, work: MaintenanceRecord['works'][number]) {
  return {
    date: work.schedule_mode === 'custom' && work.planned_date ? work.planned_date : record.planned_date,
    mileage: work.schedule_mode === 'custom' && work.planned_mileage != null ? work.planned_mileage : record.planned_mileage,
  }
}

const plannedWorkItems = computed(() => plannedRecords.value.flatMap(record =>
  record.works
    .filter(work => work.status !== 'completed')
    .map(work => ({ record, work, due: effectiveDue(record, work) })),
))

const overdueCount = computed(() => plannedWorkItems.value.filter(({ due }) =>
  (due.date && new Date(due.date + 'T00:00:00') <= today.value)
  || (due.mileage != null && due.mileage < currentMileage.value),
).length)

const yearSpend = computed(() => completedRecords.value
  .filter(record => (record.completed_date || '').startsWith(String(new Date().getFullYear())))
  .reduce((sum, record) => sum + (record.total_cost || 0), 0))

const nextMaintenance = computed(() => plannedWorkItems.value
  .map(item => ({
    ...item,
    dateTime: item.due.date ? new Date(item.due.date + 'T00:00:00').getTime() : Number.MAX_SAFE_INTEGER,
    mileageLeft: item.due.mileage != null ? item.due.mileage - currentMileage.value : Number.MAX_SAFE_INTEGER,
  }))
  .sort((a, b) => a.dateTime - b.dateTime || a.mileageLeft - b.mileageLeft)[0] || null)

const upcomingWorks = computed(() => plannedWorkItems.value
  .map(item => ({
    ...item,
    mileageLeft: item.due.mileage != null ? item.due.mileage - currentMileage.value : null,
  }))
  .sort((a, b) => {
    const aDate = a.due.date ? new Date(a.due.date + 'T00:00:00').getTime() : Number.MAX_SAFE_INTEGER
    const bDate = b.due.date ? new Date(b.due.date + 'T00:00:00').getTime() : Number.MAX_SAFE_INTEGER
    return aDate - bDate || (a.mileageLeft ?? Number.MAX_SAFE_INTEGER) - (b.mileageLeft ?? Number.MAX_SAFE_INTEGER)
  })
  .slice(0, 3))

const latestWorks = computed(() => completedRecords.value.slice(0, 3))
const formatNumber = (value: number) => new Intl.NumberFormat('ru-RU').format(value)
const formatDate = (value?: string | null) => value
  ? new Date(value + 'T00:00:00').toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric' })
  : '—'

const nextMaintenanceText = computed(() => {
  const item = nextMaintenance.value
  if (!item) return 'Нет запланированных работ'
  if (item.due.date && new Date(item.due.date + 'T00:00:00') <= today.value) return 'Срок прошёл'
  if (item.due.mileage != null) {
    const remaining = item.due.mileage - currentMileage.value
    if (remaining < 0) return `Просрочено на ${formatNumber(Math.abs(remaining))} км`
    return `Через ${formatNumber(remaining)} км`
  }
  return item.due.date ? formatDate(item.due.date) : item.work.title
})

const driveTypeLabels: Record<string, string> = {
  chain: 'Цепной',
  belt: 'Ременной',
  shaft: 'Карданный',
}
const driveTypeLabel = computed(() => driveTypeLabels[props.motorcycle.drive_type || ''] || '—')

async function loadMaintenance() {
  loadingMaintenance.value = true
  try {
    records.value = await api.maintenanceV2.list(props.motorcycle.id)
  } catch {
    records.value = []
  } finally {
    loadingMaintenance.value = false
  }
}

onMounted(loadMaintenance)
watch(() => props.motorcycle.id, loadMaintenance)
</script>

<template>
  <div class="overview">
    <div class="overview-top">
      <div class="motorcycle-photo">
        <img :src="motorcyclePhoto" :alt="motorcycle.name" loading="lazy">
      </div>

      <div class="stats-grid">
        <div class="stat-card">
          <span class="stat-icon"><i class="fa-solid fa-gauge-high" /></span>
          <div class="stat-copy">
            <strong>{{ formatNumber(currentMileage) }} км</strong>
            <span>Общий пробег</span>
          </div>
        </div>
        <div class="stat-card">
          <span class="stat-icon"><i class="fa-regular fa-calendar-days" /></span>
          <div class="stat-copy">
            <strong>{{ loadingMaintenance ? '…' : nextMaintenanceText }}</strong>
            <span>Ближайшая работа</span>
          </div>
        </div>
        <div class="stat-card">
          <span class="stat-icon"><i class="fa-solid fa-wrench" /></span>
          <div class="stat-copy">
            <strong>{{ loadingMaintenance ? '…' : overdueCount }}</strong>
            <span>Просроченных работ</span>
          </div>
        </div>
        <div class="stat-card">
          <span class="stat-icon"><i class="fa-solid fa-wallet" /></span>
          <div class="stat-copy">
            <strong>{{ loadingMaintenance ? '…' : `${formatNumber(yearSpend)} ₽` }}</strong>
            <span>Расходы за год</span>
          </div>
        </div>
      </div>
    </div>

    <MileageWidget
      :motorcycle-id="motorcycle.id"
      :current-mileage="currentMileage"
      :last-updated="motorcycle.mileage_updated_at"
      compact
      @updated="emit('updated')"
    />

    <div class="overview-bottom">
      <section class="info-panel">
        <h2 class="panel-title">О мотоцикле</h2>
        <dl class="specs-list">
          <div class="spec-row"><dt>Модель</dt><dd>{{ motorcycle.name }}</dd></div>
          <div class="spec-row"><dt>Год выпуска</dt><dd>{{ motorcycle.years || '—' }}</dd></div>
          <div class="spec-row"><dt>Объём двигателя</dt><dd>{{ motorcycle.volume ? `${motorcycle.volume} см³` : '—' }}</dd></div>
          <div class="spec-row"><dt>Тип привода</dt><dd>{{ driveTypeLabel }}</dd></div>
          <div class="spec-row"><dt>VIN</dt><dd>{{ motorcycle.vin || '—' }}</dd></div>
          <div class="spec-row"><dt>Госномер</dt><dd>{{ motorcycle.license_plate || '—' }}</dd></div>
          <div class="spec-row spec-row--color">
            <dt>Цвет</dt>
            <dd><span class="color-swatch" :style="{ backgroundColor: motorcycle.color || 'transparent' }" :aria-label="motorcycle.color ? 'Цвет мотоцикла' : 'Цвет не указан'" /></dd>
          </div>
        </dl>
      </div>

      <div class="overview-activity">
        <section class="activity-panel">
          <header class="panel-header">
            <div class="panel-heading"><i class="fa-regular fa-calendar-days" /><h2 class="panel-title">Ближайшие работы</h2></div>
            <button type="button" class="panel-link" @click="emit('open-history')">Все задачи <i class="fa-solid fa-arrow-right" /></button>
          </header>
          <div v-if="loadingMaintenance" class="panel-empty">Загружаем задачи…</div>
          <div v-else-if="!upcomingWorks.length" class="panel-empty">Нет запланированных работ.</div>
          <ul v-else class="activity-list">
            <li v-for="item in upcomingWorks" :key="`${item.record.id}-${item.work.id}`" class="activity-item" @click="emit('open-history')">
              <span class="activity-icon"><i class="fa-solid fa-oil-can" /></span>
              <div class="activity-copy">
                <strong>{{ item.work.title }}</strong>
                <span>
                  <template v-if="item.mileageLeft != null">Через {{ formatNumber(Math.max(0, item.mileageLeft)) }} км</template>
                  <template v-if="item.mileageLeft != null && item.due.mileage != null"> <span class="meta-dot">•</span> </template>
                  <template v-if="item.due.mileage != null">→ {{ formatNumber(item.due.mileage) }} км</template>
                  <template v-else-if="item.due.date">{{ formatDate(item.due.date) }}</template>
                </span>
              </div>
              <i class="fa-solid fa-chevron-right activity-chevron" />
            </li>
          </ul>
        </div>

        <BaseCard padding="lg" class="activity-panel">
          <header class="panel-header">
            <div class="panel-heading"><i class="fa-regular fa-clock" /><h2 class="panel-title">Последние работы</h2></div>
            <button type="button" class="panel-link" @click="emit('open-history')">Вся история <i class="fa-solid fa-arrow-right" /></button>
          </header>
          <div v-if="loadingMaintenance" class="panel-empty">Загружаем историю…</div>
          <div v-else-if="!latestWorks.length" class="panel-empty">Нет выполненных работ.</div>
          <ul v-else class="activity-list">
            <li v-for="record in latestWorks" :key="record.id" class="activity-item" @click="emit('open-history')">
              <span class="activity-icon activity-icon--muted"><i class="fa-regular fa-circle-check" /></span>
              <div class="activity-copy">
                <strong>{{ record.title }}</strong>
                <span>{{ formatDate(record.completed_date) }}<template v-if="record.completed_mileage"> <span class="meta-dot">•</span> {{ formatNumber(record.completed_mileage) }} км</template></span>
              </div>
              <i class="fa-solid fa-chevron-right activity-chevron" />
            </li>
          </ul>
        </div>
      </div>
    </div>

    <MotorcycleDelete :motorcycle="motorcycle" />
  </div>
</template>

<style scoped lang="scss">
@use '~/assets/styles/breakpoints' as *;

.overview { display:flex; flex-direction:column; gap:var(--space-5); min-width:0; }
.overview-top { display:grid; grid-template-columns:minmax(0, .95fr) minmax(0, 1.45fr); gap:var(--space-4); align-items:stretch; }
.motorcycle-photo { position:relative; min-width:0; min-height:220px; overflow:hidden; border:1px solid var(--color-border); border-radius:var(--radius-lg); background:var(--color-surface-secondary); }
.motorcycle-photo img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; object-position:center; }
.stats-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:0; align-content:center; border-top:1px solid var(--color-border); border-bottom:1px solid var(--color-border); }
.stat-card { display:flex; align-items:center; gap:var(--space-3); min-width:0; padding:var(--space-4) var(--space-4); border-bottom:1px solid var(--color-border-light); }
.stat-card:nth-child(odd) { border-right:1px solid var(--color-border-light); }
.stat-card:nth-last-child(-n+2) { border-bottom:0; }
.stat-card:nth-child(odd) { padding-left:0; }
.stat-card:nth-child(even) { padding-right:0; }
.stat-icon { display:grid; place-items:center; width:44px; height:44px; flex:0 0 44px; border-radius:var(--radius-sm); background:var(--color-surface-secondary); color:var(--color-text-secondary); font-size:19px; }
.stat-copy { display:flex; min-width:0; flex-direction:column; gap:4px; }
.stat-copy strong { overflow-wrap:anywhere; color:var(--color-text); font-size:var(--text-lg); font-weight:var(--fw-bold); line-height:1.2; }
.stat-copy>span { color:var(--color-text-secondary); font-size:var(--text-sm); }

.overview-bottom { display:grid; grid-template-columns:minmax(0,.95fr) minmax(0,1.8fr); gap:var(--space-4); align-items:stretch; }
.info-panel,.activity-panel { min-width:0; padding:0; background:transparent; border:0; border-radius:0; box-shadow:none; }
.info-panel .panel-title { padding-bottom:var(--space-3); border-bottom:1px solid var(--color-border-light); }
.panel-title { margin:0; color:var(--color-text); font-size:var(--text-lg); font-weight:var(--fw-semibold); }
.specs-list { display:flex; flex-direction:column; margin:var(--space-3) 0 0; }
.spec-row { display:flex; align-items:center; justify-content:space-between; gap:var(--space-3); min-height:38px; padding:var(--space-2) 0; border-bottom:1px solid var(--color-border-light); font-size:var(--text-sm); }
.spec-row:last-child { border-bottom:0; }
.spec-row dt { color:var(--color-text-secondary); }
.spec-row dd { margin:0; color:var(--color-text); font-weight:var(--fw-medium); text-align:right; }
.color-swatch { display:block; width:34px; height:26px; border:1px solid var(--color-border); border-radius:6px; }

.overview-activity { display:flex; min-width:0; flex-direction:column; gap:var(--space-4); }
.panel-header { display:flex; align-items:center; justify-content:space-between; gap:var(--space-3); padding-bottom:var(--space-3); border-bottom:1px solid var(--color-border-light); }
.panel-heading { display:flex; align-items:center; gap:var(--space-3); min-width:0; }
.panel-heading>i { color:var(--color-text-secondary); font-size:21px; }
.panel-heading .panel-title { font-size:var(--text-base); }
.panel-link { display:inline-flex; align-items:center; gap:var(--space-2); padding:0; border:0; background:transparent; color:var(--color-brand); font:inherit; font-size:var(--text-xs); white-space:nowrap; cursor:pointer; }
.panel-link:hover { color:var(--color-brand-hover); }
.activity-list { display:flex; flex-direction:column; margin:0; padding:0; list-style:none; }
.activity-item { display:flex; align-items:center; gap:var(--space-3); min-width:0; padding:var(--space-3) 0; border-bottom:1px solid var(--color-border-light); cursor:pointer; }
.activity-item:last-child { padding-bottom:0; border-bottom:0; }
.activity-icon { display:grid; place-items:center; width:48px; height:48px; flex:0 0 48px; border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-brand); font-size:20px; }
.activity-icon--muted { color:var(--color-text-secondary); }
.activity-copy { display:flex; min-width:0; flex:1; flex-direction:column; gap:4px; }
.activity-copy strong { overflow:hidden; color:var(--color-text); font-size:var(--text-sm); font-weight:var(--fw-semibold); text-overflow:ellipsis; white-space:nowrap; }
.activity-copy>span { color:var(--color-text-secondary); font-size:var(--text-xs); }
.meta-dot { margin:0 5px; }
.activity-chevron { display:none; color:var(--color-text-tertiary); }
.panel-empty { padding:var(--space-4) 0; color:var(--color-text-secondary); font-size:var(--text-sm); }

@media(max-width:900px) {
  .overview-top { grid-template-columns:1fr; }
  .motorcycle-photo { min-height:260px; aspect-ratio:16/7; }
  .overview-bottom { grid-template-columns:1fr; }
}
@media(max-width:640px) {
  .overview { gap:var(--space-4); }
  .motorcycle-photo { min-height:0; aspect-ratio:1.65/1; }
  .stats-grid { gap:var(--space-2); }
  .stat-card { gap:var(--space-2); padding:var(--space-3); }
  .stat-icon { width:40px; height:40px; flex-basis:40px; font-size:18px; }
  .stat-card { padding:var(--space-3) var(--space-2); }
  .stat-card:nth-child(odd) { padding-left:0; }
  .stat-card:nth-child(even) { padding-right:0; }
  .stat-copy strong { font-size:var(--text-base); }
  .stat-copy>span { font-size:var(--text-xs); }
  .info-panel,.activity-panel { padding:var(--space-4); }
  .activity-item { gap:var(--space-2); }
  .activity-icon { width:44px; height:44px; flex-basis:44px; }
  .activity-chevron { display:block; }
  .panel-header { align-items:center; }
  .panel-heading { gap:var(--space-2); }
  .panel-heading .panel-title { font-size:var(--text-sm); }
  .panel-link { font-size:11px; }
}
</style>
