<script setup lang="ts">
import type { Motorcycle } from '~/types'
import type { MaintenanceRecord } from '~/types/maintenance_v2'

definePageMeta({ middleware: 'auth' })

useSeoMeta({
  title: 'Мой гараж',
  description: 'Ваши мотоциклы, обслуживание и история работ.',
  robots: 'noindex',
})

const api = useApi()
const route = useRoute()
const router = useRouter()
const toast = useToast()

const { data: motorcycles, pending, error, refresh } = await useAsyncData(
  'garage-list',
  () => api.motorcycle.list(),
  { default: () => [] },
)

const { data: slotBalance, refresh: refreshSlots } = await useAsyncData(
  'garage-slot-balance',
  async () => {
    try {
      return await api.payments.motorcycleSlots()
    } catch {
      return { motorcycles_count: 0, free_slots: 0, purchased_slots: 0, gifted_slots: 0, legacy_slots: 0, slots_total: 0, slots_available: 0, price: 49 }
    }
  },
  { default: () => ({ motorcycles_count: 0, free_slots: 0, purchased_slots: 0, gifted_slots: 0, legacy_slots: 0, slots_total: 0, slots_available: 0, price: 49 }) },
)

const purchasePending = ref(false)
const paymentError = ref('')
const isSlotModalOpen = ref(false)
const motorcycleView = ref<'grid' | 'list'>('grid')

const { data: maintenanceRecords, pending: maintenancePending, refresh: refreshMaintenance } = await useAsyncData(
  'garage-maintenance-records',
  async () => {
    const results = await Promise.all(
      motorcycles.value.map(async (motorcycle: Motorcycle) => {
        try {
          return await api.maintenanceV2.list(motorcycle.id)
        } catch {
          return []
        }
      }),
    )
    return results.flat()
  },
  { default: () => [], watch: [motorcycles] },
)

const completedWorks = computed(() => maintenanceRecords.value
  .filter(record => record.status === 'completed')
  .flatMap(record => record.works
    .filter(work => work.status === 'completed')
    .map(work => ({
      ...work,
      recordId: record.id,
      motorcycleId: record.motorcycle_id,
      motorcycleName: motorcycles.value.find(moto => moto.id === record.motorcycle_id)?.name || 'Мотоцикл',
      date: work.completed_date || record.completed_date,
      mileage: work.completed_mileage ?? record.completed_mileage,
    })))
  .sort((a, b) => (b.date || '').localeCompare(a.date || ''))
  .slice(0, 3))

const allUpcomingWorks = computed(() => maintenanceRecords.value
  .filter(record => record.status === 'planned' || record.status === 'in_progress')
  .flatMap(record => record.works
    .filter(work => work.status !== 'completed')
    .map(work => ({
      ...work,
      recordId: record.id,
      motorcycleId: record.motorcycle_id,
      motorcycleName: motorcycles.value.find(moto => moto.id === record.motorcycle_id)?.name || 'Мотоцикл',
      recordTitle: record.title,
      date: work.schedule_mode === 'custom' && work.planned_date ? work.planned_date : record.planned_date,
      mileage: work.schedule_mode === 'custom' && work.planned_mileage != null ? work.planned_mileage : record.planned_mileage,
    })))
  .sort((a, b) => {
    if (a.date && b.date) return a.date.localeCompare(b.date)
    if (a.date) return -1
    if (b.date) return 1
    return (a.mileage ?? Number.MAX_SAFE_INTEGER) - (b.mileage ?? Number.MAX_SAFE_INTEGER)
  })
  )

const upcomingWorks = computed(() => allUpcomingWorks.value.slice(0, 3))

const motorcyclesCount = computed(() => motorcycles.value.length)
const totalMileage = computed(() => motorcycles.value.reduce((sum, motorcycle) => sum + (motorcycle.mileage || 0), 0))
const plannedTasksCount = computed(() => allUpcomingWorks.value.length)
const hasFreeSlots = computed(() => (slotBalance.value?.slots_available ?? 0) > 0)

const formatNumber = (value: number) => new Intl.NumberFormat('ru-RU').format(value)
const formatDate = (value?: string | null) => {
  if (!value) return '—'
  const date = new Date(value.length === 10 ? value + 'T00:00:00' : value)
  return Number.isNaN(date.getTime()) ? '—' : date.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short', year: 'numeric' })
}

function addMotorcycle() {
  if (hasFreeSlots.value) {
    router.push('/garage/new')
    return
  }
  isSlotModalOpen.value = true
}

async function buyMotorcycleSlot() {
  purchasePending.value = true
  paymentError.value = ''
  try {
    const order = await api.payments.purchaseMotorcycleSlot()
    window.location.assign(order.payment_url)
  } catch (e: any) {
    paymentError.value = e?.data?.message || e?.message || 'Не удалось перейти к оплате. Попробуйте позже.'
  } finally {
    purchasePending.value = false
  }
}

function maintenanceLink(motorcycleId: number) {
  return `/garage/${motorcycleId}`
}

onMounted(async () => {
  if (route.query.payment === 'fail') {
    toast.error('Платёж не завершён. Место в гараже не добавлено.')
    await router.replace('/garage')
    return
  }

  const invoiceId = route.query.InvId || route.query.InvID
  if (typeof invoiceId !== 'string' || !/^\\d+$/.test(invoiceId)) return

  let paid = false
  try {
    for (let attempt = 0; attempt < 8; attempt += 1) {
      const order = await api.payments.motorcycleSlotPurchaseStatus(invoiceId)
      if (order.status === 'paid') {
        paid = true
        await refreshSlots()
        break
      }
      await new Promise(resolve => setTimeout(resolve, 1000))
    }
    if (paid) {
      toast.success('Оплата подтверждена. Дополнительное место добавлено.')
    } else {
      toast.info('Платёж обрабатывается. Обновите гараж чуть позже.')
    }
  } catch {
    toast.info('Не удалось проверить статус платежа. Обновите гараж чуть позже.')
  } finally {
    await router.replace('/garage')
  }
})

async function onMotorcycleUpdated() {
  await refresh()
  await refreshMaintenance()
  await refreshSlots()
}
</script>

<template>
  <div class="garage-page">
    <header class="page-header">
      <div>
        <span class="eyebrow">Гараж</span>
        <h1 class="page-title">Мой гараж</h1>
        <p class="page-subtitle">Ваши мотоциклы, обслуживание и история работ в одном месте.</p>
      </div>
      <BaseButton variant="primary" size="md" class="add-motorcycle" @click="addMotorcycle">
        <i class="fa-solid fa-plus" />
        Добавить мотоцикл
      </BaseButton>
    </header>

    <div v-if="pending" class="garage-loading">
      <BaseLoadingOverlay label="Загружаем ваш гараж…" />
    </div>

    <div v-else-if="error" class="garage-error">
      <p>Не удалось загрузить гараж.</p>
      <BaseButton variant="secondary" @click="refresh()">Попробовать снова</BaseButton>
    </div>

    <template v-else>
      <section class="garage-stats" aria-label="Статистика гаража">
        <div class="garage-stat">
          <strong>{{ motorcyclesCount }}</strong>
          <span>мотоциклов</span>
        </div>
        <div class="garage-stat">
          <strong>{{ plannedTasksCount }}</strong>
          <span>задач по ТО</span>
        </div>
        <div class="garage-stat">
          <strong>{{ upcomingWorks[0]?.date ? formatDate(upcomingWorks[0].date) : upcomingWorks[0]?.mileage != null ? `${formatNumber(upcomingWorks[0].mileage)} км` : '—' }}</strong>
          <span>ближайшее ТО</span>
        </div>
        <div class="garage-stat">
          <strong>{{ formatNumber(totalMileage) }} км</strong>
          <span>общий пробег</span>
        </div>
      </section>

      <section class="motorcycles-section">
        <div class="section-toolbar">
          <h2>Мотоциклы</h2>
          <div class="view-switch" aria-label="Вид карточек">
            <button type="button" :class="{ active: motorcycleView === 'grid' }" title="Сетка" aria-label="Сетка" @click="motorcycleView = 'grid'">
              <i class="fa-solid fa-grip" />
            </button>
            <button type="button" :class="{ active: motorcycleView === 'list' }" title="Список" aria-label="Список" @click="motorcycleView = 'list'">
              <i class="fa-solid fa-list" />
            </button>
          </div>
        </div>

        <div v-if="motorcycles.length" class="garage-grid" :class="{ 'garage-grid--list': motorcycleView === 'list' }">
          <MotorcycleCard
            v-for="motorcycle in motorcycles"
            :key="motorcycle.id"
            :motorcycle="motorcycle"
            :view="motorcycleView"
            @updated="onMotorcycleUpdated"
          />

          <button v-if="hasFreeSlots" type="button" class="free-slot-card" @click="addMotorcycle">
            <span class="free-slot-icon"><i class="fa-solid fa-plus" /></span>
            <strong>Свободное место</strong>
            <span>Добавьте мотоцикл или<br class="desktop-break"> расширьте гараж.</span>
          </button>
        </div>

        <BaseEmptyState
          v-else
          title="Гараж пуст"
          description="Добавьте свой первый мотоцикл, чтобы отслеживать его обслуживание и историю."
        >
          <template #icon><i class="fa-solid fa-motorcycle" /></template>
          <template #action>
            <BaseButton variant="primary" @click="addMotorcycle">Добавить мотоцикл</BaseButton>
          </template>
        </BaseEmptyState>
      </section>

      <section class="garage-panels">
        <BaseCard padding="none" class="dashboard-panel">
          <header class="panel-header">
            <h2>Последние работы</h2>
            <NuxtLink v-if="motorcycles[0]" :to="maintenanceLink(motorcycles[0].id)" class="panel-link">Все записи <i class="fa-solid fa-arrow-right" /></NuxtLink>
          </header>
          <div v-if="maintenancePending" class="panel-state">Загружаем историю…</div>
          <div v-else-if="!completedWorks.length" class="panel-empty">
            <i class="fa-solid fa-clipboard-list" />
            <span>Здесь появятся выполненные работы по вашим мотоциклам.</span>
          </div>
          <ul v-else class="activity-list">
            <li v-for="work in completedWorks" :key="`${work.recordId}-${work.id}`" class="activity-item">
              <span class="activity-icon"><i class="fa-solid fa-wrench" /></span>
              <div class="activity-main">
                <strong>{{ work.title }}</strong>
                <span>{{ work.motorcycleName }}</span>
              </div>
              <time>{{ formatDate(work.date) }}</time>
            </li>
          </ul>
        </BaseCard>

        <BaseCard padding="none" class="dashboard-panel">
          <header class="panel-header"><h2>Ближайшие задачи</h2></header>
          <div v-if="maintenancePending" class="panel-state">Загружаем задачи…</div>
          <div v-else-if="!upcomingWorks.length" class="upcoming-empty">
            <span class="upcoming-icon"><i class="fa-regular fa-calendar-days" /></span>
            <div class="upcoming-copy">
              <strong>Нет запланированных задач</strong>
              <span>Добавьте ТО или работу, чтобы ничего не пропустить.</span>
            </div>
            <NuxtLink v-if="motorcycles[0]" :to="maintenanceLink(motorcycles[0].id)" class="create-task-link">
              <i class="fa-solid fa-plus" /> Создать задачу
            </NuxtLink>
          </div>
          <ul v-else class="upcoming-list">
            <li v-for="work in upcomingWorks" :key="`${work.recordId}-${work.id}`" class="upcoming-item">
              <div><strong>{{ work.title }}</strong><span>{{ work.motorcycleName }}</span></div>
              <span class="upcoming-due">{{ work.date ? formatDate(work.date) : work.mileage != null ? `${formatNumber(work.mileage)} км` : 'Без срока' }}</span>
            </li>
          </ul>
        </BaseCard>
      </section>
    </template>

    <BaseModal v-if="isSlotModalOpen" title="В гараже нет свободных мест" size="sm" @close="isSlotModalOpen = false">
      <div class="slot-modal-content">
        <span class="slot-modal-icon"><i class="fa-solid fa-warehouse" /></span>
        <p>Чтобы добавить ещё один мотоцикл, необходимо расширить гараж.</p>
        <div class="slot-price"><strong>{{ slotBalance.price }} ₽</strong><span>за одно дополнительное место</span></div>
        <p class="slot-modal-note">Разовый платёж. После оплаты место появится в вашем гараже.</p>
        <p v-if="paymentError" class="slot-modal-error" role="alert">{{ paymentError }}</p>
      </div>
      <template #footer>
        <BaseButton variant="ghost" :disabled="purchasePending" @click="isSlotModalOpen = false">Отмена</BaseButton>
        <BaseButton variant="primary" :loading="purchasePending" :disabled="purchasePending" @click="buyMotorcycleSlot">
          Купить место · {{ slotBalance.price }} ₽
        </BaseButton>
      </template>
    </BaseModal>
  </div>
</template>

<style scoped lang="scss">
@use '~/assets/styles/breakpoints' as *;

.garage-page { display:flex; flex-direction:column; gap:var(--space-6); min-width:0; }
.page-header { display:flex; align-items:flex-end; justify-content:space-between; gap:var(--space-4); }
.eyebrow { display:block; margin-bottom:var(--space-2); color:var(--color-text-secondary); font-size:var(--text-xs); text-transform:uppercase; letter-spacing:.06em; }
.page-title { color:var(--color-text); font-size:clamp(2rem,4vw,2.7rem); font-weight:var(--fw-bold); line-height:1.08; }
.page-subtitle { margin-top:var(--space-2); color:var(--color-text-secondary); font-size:var(--text-sm); }
.add-motorcycle { flex-shrink:0; }

.garage-stats { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); padding:var(--space-2) 0; }
.garage-stat { display:flex; flex-direction:column; gap:var(--space-1); min-width:0; padding:0 var(--space-5); border-right:1px solid var(--color-border); }
.garage-stat:first-child { padding-left:0; }
.garage-stat:last-child { padding-right:0; border-right:0; }
.garage-stat strong { overflow:hidden; color:var(--color-text); font-size:var(--text-2xl); font-weight:var(--fw-semibold); text-overflow:ellipsis; white-space:nowrap; }
.garage-stat span { color:var(--color-text-secondary); font-size:var(--text-sm); }

.motorcycles-section { display:flex; flex-direction:column; gap:var(--space-4); }
.section-toolbar { display:flex; align-items:center; justify-content:space-between; gap:var(--space-3); padding-bottom:var(--space-2); border-bottom:1px solid var(--color-border); }
.section-toolbar h2 { font-size:var(--text-lg); font-weight:var(--fw-semibold); }
.view-switch { display:flex; gap:3px; padding:3px; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface); }
.view-switch button { display:grid; place-items:center; width:36px; height:34px; border:0; border-radius:var(--radius-sm); background:transparent; color:var(--color-text-secondary); cursor:pointer; }
.view-switch button.active { background:var(--color-surface-secondary); color:var(--color-brand); }

.garage-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(300px,424px)); align-items:stretch; gap:var(--space-4); }
.garage-grid--list { grid-template-columns:1fr; }
.free-slot-card { display:flex; min-height:300px; flex-direction:column; align-items:center; justify-content:center; gap:var(--space-3); padding:var(--space-6); border:1px dashed var(--color-border-dark); border-radius:var(--radius-lg); background:transparent; color:var(--color-text-secondary); text-align:center; cursor:pointer; transition:border-color var(--transition-fast),background var(--transition-fast); }
.free-slot-card:hover { border-color:var(--color-brand); background:var(--color-surface-hover); }
.free-slot-icon,.slot-modal-icon { display:grid; place-items:center; width:48px; height:48px; border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-text); font-size:22px; }
.free-slot-card strong { color:var(--color-text); font-size:var(--text-base); }
.free-slot-card>span:last-child { font-size:var(--text-sm); line-height:1.5; }

.garage-panels { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:var(--space-4); }
.dashboard-panel { min-width:0; padding:var(--space-5); }
.panel-header { display:flex; align-items:center; justify-content:space-between; gap:var(--space-3); padding-bottom:var(--space-3); border-bottom:1px solid var(--color-border); }
.panel-header h2 { font-size:var(--text-base); font-weight:var(--fw-semibold); }
.panel-link { display:inline-flex; align-items:center; gap:var(--space-2); color:var(--color-brand); font-size:var(--text-xs); text-decoration:none; white-space:nowrap; }
.activity-list,.upcoming-list { display:flex; flex-direction:column; list-style:none; padding:0; margin:0; }
.activity-item { display:flex; align-items:center; gap:var(--space-3); min-width:0; padding:var(--space-3) 0; border-bottom:1px solid var(--color-border-light); }
.activity-item:last-child,.upcoming-item:last-child { border-bottom:0; }
.activity-icon { display:grid; place-items:center; width:36px; flex:0 0 36px; color:var(--color-text-secondary); font-size:18px; }
.activity-main,.upcoming-item>div { display:flex; min-width:0; flex:1; flex-direction:column; gap:3px; }
.activity-main strong,.upcoming-item strong { overflow:hidden; color:var(--color-text); font-size:var(--text-sm); font-weight:var(--fw-semibold); text-overflow:ellipsis; white-space:nowrap; }
.activity-main span,.upcoming-item>div span { color:var(--color-text-secondary); font-size:var(--text-xs); }
.activity-item time { flex-shrink:0; color:var(--color-text-secondary); font-size:var(--text-xs); white-space:nowrap; }
.panel-state,.panel-empty { padding:var(--space-5) 0; color:var(--color-text-secondary); font-size:var(--text-sm); }
.panel-empty { display:flex; align-items:center; gap:var(--space-3); }
.panel-empty i { font-size:20px; }
.upcoming-empty { display:flex; align-items:center; gap:var(--space-3); padding:var(--space-5) 0; }
.upcoming-icon { display:grid; place-items:center; width:48px; height:48px; flex:0 0 48px; border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-text-secondary); font-size:22px; }
.upcoming-copy { display:flex; min-width:0; flex:1; flex-direction:column; gap:4px; }
.upcoming-copy strong { color:var(--color-text); font-size:var(--text-sm); }
.upcoming-copy span { color:var(--color-text-secondary); font-size:var(--text-xs); line-height:1.45; }
.create-task-link { display:inline-flex; align-items:center; gap:var(--space-2); padding:var(--space-2) var(--space-3); border:1px solid var(--color-border); border-radius:var(--radius-md); color:var(--color-text); font-size:var(--text-xs); text-decoration:none; white-space:nowrap; }
.create-task-link:hover { border-color:var(--color-brand); }
.upcoming-item { display:flex; align-items:center; justify-content:space-between; gap:var(--space-3); padding:var(--space-3) 0; border-bottom:1px solid var(--color-border-light); }
.upcoming-due { flex-shrink:0; color:var(--color-text-secondary); font-size:var(--text-xs); white-space:nowrap; }

.slot-modal-content { display:flex; flex-direction:column; align-items:center; gap:var(--space-3); text-align:center; }
.slot-modal-content>p { color:var(--color-text-secondary); font-size:var(--text-sm); line-height:1.5; }
.slot-price { display:flex; flex-direction:column; gap:3px; padding:var(--space-3) var(--space-5); border-radius:var(--radius-md); background:var(--color-surface-secondary); }
.slot-price strong { color:var(--color-text); font-size:var(--text-2xl); }
.slot-price span,.slot-modal-note { color:var(--color-text-secondary); font-size:var(--text-xs); }
.slot-modal-error { color:var(--color-danger) !important; }

.garage-loading { position:relative; min-height:280px; overflow:hidden; border:1px solid var(--color-border); border-radius:var(--radius-lg); }
.garage-error { display:flex; flex-direction:column; align-items:center; gap:var(--space-3); padding:var(--space-8); color:var(--color-danger); text-align:center; }

@media(max-width:900px) {
  .garage-grid { grid-template-columns:repeat(auto-fill,minmax(280px,1fr)); }
  .garage-panels { grid-template-columns:1fr; }
  .upcoming-empty { flex-wrap:wrap; }
}
@media(max-width:640px) {
  .garage-page { gap:var(--space-5); }
  .page-header { align-items:stretch; flex-direction:column; gap:var(--space-4); }
  .page-title { font-size:var(--text-2xl); }
  .add-motorcycle { width:100%; }
  .garage-stats { grid-template-columns:repeat(4,minmax(0,1fr)); padding:0; }
  .garage-stat { gap:4px; padding:0 var(--space-2); }
  .garage-stat:first-child { padding-left:0; }
  .garage-stat:last-child { padding-right:0; }
  .garage-stat strong { font-size:clamp(.95rem,3.8vw,1.25rem); }
  .garage-stat span { font-size:clamp(.58rem,2.5vw,.72rem); line-height:1.25; }
  .garage-grid,.garage-grid--list { grid-template-columns:1fr; }
  .free-slot-card { min-height:190px; }
  .dashboard-panel { padding:var(--space-4); }
  .upcoming-empty { align-items:flex-start; }
  .create-task-link { margin-left:60px; }
  .activity-item { gap:var(--space-2); }
  .activity-item time { font-size:10px; }
}
</style>
