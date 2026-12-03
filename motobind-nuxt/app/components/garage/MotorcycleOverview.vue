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
const plannedRecords = computed(() => activeRecords.value
  .filter(record => record.status !== 'completed')
  .sort((a, b) => {
    const aDate = a.planned_date ? new Date(a.planned_date).getTime() : Number.MAX_SAFE_INTEGER
    const bDate = b.planned_date ? new Date(b.planned_date).getTime() : Number.MAX_SAFE_INTEGER
    const aMileage = a.planned_mileage ?? Number.MAX_SAFE_INTEGER
    const bMileage = b.planned_mileage ?? Number.MAX_SAFE_INTEGER
    return aDate - bDate || aMileage - bMileage
  }))
const completedRecords = computed(() => activeRecords.value
  .filter(record => record.status === 'completed')
  .sort((a, b) => (b.completed_date || '').localeCompare(a.completed_date || '')))
const today = computed(() => {
  const d = new Date()
  d.setHours(0, 0, 0, 0)
  return d
})
function effectiveDue(record: MaintenanceRecord, work: MaintenanceRecord['works'][number]) {
  const date = work.schedule_mode === 'custom' && work.planned_date ? work.planned_date : record.planned_date
  const mileage = work.schedule_mode === 'custom' && work.planned_mileage != null ? work.planned_mileage : record.planned_mileage
  return { date, mileage }
}
const plannedWorkItems = computed(() => plannedRecords.value.flatMap(record =>
  record.works.filter(work => work.status !== 'completed').map(work => ({ record, work, due: effectiveDue(record, work) })),
))
const overdueCount = computed(() => plannedWorkItems.value.filter(({ due }) =>
  (due.date && new Date(due.date + 'T00:00:00') < today.value)
  || (due.mileage != null && due.mileage < currentMileage.value),
).length)
const upcomingCount = computed(() => plannedWorkItems.value.filter(({ due }) => {
  const days = due.date ? Math.ceil((new Date(due.date + 'T00:00:00').getTime() - today.value.getTime()) / 86400000) : null
  const km = due.mileage != null ? due.mileage - currentMileage.value : null
  return (days != null && days >= 0 && days <= 14) || (km != null && km >= 0 && km <= 500)
}).length)
const yearSpend = computed(() => {
  const year = new Date().getFullYear()
  return completedRecords.value
    .filter(record => (record.completed_date || '').startsWith(String(year)))
    .reduce((sum, record) => sum + (record.total_cost || 0), 0)
})
const lastMaintenance = computed(() => completedRecords.value[0] || null)
const nextMaintenance = computed(() => plannedWorkItems.value
  .map(item => {
    const dateTime = item.due.date ? new Date(item.due.date + 'T00:00:00').getTime() : Number.MAX_SAFE_INTEGER
    const mileageLeft = item.due.mileage != null ? item.due.mileage - currentMileage.value : Number.MAX_SAFE_INTEGER
    return { ...item, dateTime, mileageLeft }
  })
  .sort((a, b) => Math.min(a.dateTime, a.mileageLeft) - Math.min(b.dateTime, b.mileageLeft))[0] || null)
const formatNumber = (value: number) => new Intl.NumberFormat('ru-RU').format(value)
const formatDate = (value?: string | null) => value ? new Date(value + 'T00:00:00').toLocaleDateString('ru-RU') : '—'
const nextMaintenanceText = computed(() => {
  const item = nextMaintenance.value
  if (!item) return 'Нет планов'
  if (item.due.date && new Date(item.due.date + 'T00:00:00') < today.value) return 'Срок прошёл'
  if (item.due.mileage != null && item.mileageLeft < 0) return `Просрочено на ${formatNumber(Math.abs(item.mileageLeft))} км`
  if (item.due.date) return formatDate(item.due.date)
  if (item.due.mileage != null) return `Через ${formatNumber(Math.max(0, item.mileageLeft))} км`
  return item.work.title
})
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