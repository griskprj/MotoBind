<script setup lang="ts">
definePageMeta({ middleware: 'auth' })

const route = useRoute()
const router = useRouter()
const api = useApi()
const isEditModalOpen = ref(false)

const id = computed(() => route.params.id as string)

const { data: motorcycle, pending, error, refresh } = await useAsyncData(
  `moto-${id.value}`,
  () => api.motorcycle.get(id.value)
)

useSeoMeta({
  title: () => motorcycle.value ? `${motorcycle.value.name} — Гараж` : 'Мотоцикл — Гараж',
  robots: 'noindex',
})

const activeTab = ref('overview')
const tabs = [
  { id: 'overview', label: 'Обзор' },
  { id: 'maintenance', label: 'Обслуживание' },
  { id: 'history', label: 'История' },
  { id: 'diagnostics', label: 'Диагностика' },
  { id: 'notes', label: 'Заметки' },
]

async function onUpdated() {
  await refresh()
}

const heroBackground = computed(() => "url('/hero-moto.webp')")

</script>

<template>
  <div class="moto-page">
    <!-- Загрузка -->
    <div v-if="pending" class="moto-skeleton">
      <BaseSkeleton height="300px" rounded class="mb-4" />
      <div class="grid-2">
        <BaseSkeleton height="200px" rounded />
        <BaseSkeleton height="200px" rounded />
      </div>
    </div>

    <!-- Ошибка -->
    <BaseEmptyState
      v-else-if="error || !motorcycle"
      title="Мотоцикл не найден"
      description="Возможно, он был удалён или у вас нет доступа."
    >
      <template #action>
        <BaseButton to="/garage" variant="primary">Вернуться в гараж</BaseButton>
      </template>
    </BaseEmptyState>

    <!-- Контент -->
    <template v-else>
      <!-- Шапка-баннер с фото -->
      <div class="hero-header" :style="{ backgroundImage: heroBackground }">
        <div class="hero-overlay">
          <NuxtLink to="/garage" class="back-link light">
            <i class="fa-solid fa-arrow-left"></i>
            Назад в гараж
          </NuxtLink>

          <div class="hero-content">
            <div>
              <h1 class="hero-title">{{ motorcycle.name }}</h1>
              <p class="hero-meta">
                <span v-if="motorcycle.years">{{ motorcycle.years }}</span>
                <span v-if="motorcycle.years && motorcycle.volume" class="dot">•</span>
                <span v-if="motorcycle.volume">{{ motorcycle.volume }} см³</span>
                <span v-if="motorcycle.license_plate" class="dot">•</span>
                <span v-if="motorcycle.license_plate" class="plate">{{ motorcycle.license_plate }}</span>
              </p>
            </div>
            <div class="hero-actions">
              <NuxtLink :to="`/garage/${id}/export`" class="export-button">
                <i class="fa-solid fa-file-arrow-down"></i><span>Экспорт PDF</span>
              </NuxtLink>
              <BaseButton variant="secondary" size="sm" @click="isEditModalOpen = true">
                <i class="fa-solid fa-pen"></i><span>Редактировать</span>
              </BaseButton>
            </div>
          </div>
        </div>
      </div>

      <!-- Вкладки -->
      <div class="tabs">
        <button
          v-for="tab in tabs"
          :key="tab.id"
          class="tab"
          :class="{ 'tab--active': activeTab === tab.id }"
          @click="activeTab = tab.id"
        >
          {{ tab.label }}
        </button>
      </div>

      <!-- Контент вкладок -->
      <div class="tab-content">
        <!-- Обзор -->
        <MotorcycleOverview
          v-if="activeTab === 'overview'"
          :motorcycle="motorcycle"
          @updated="onUpdated"
          @open-history="activeTab = 'maintenance'"
        />

        <!-- Обслуживание -->
        <MotorcycleMaintenanceV2Tab
          v-else-if="activeTab === 'maintenance'"
          :motorcycle="motorcycle"
          @updated="onUpdated"
        />

        <!-- История -->
        <MaintenanceSection
          v-else-if="activeTab === 'history'"
          :motorcycle="motorcycle"
          @updated="onUpdated"
        />

        <!-- Диагностика -->
        <MotorcycleDiagnosticsTab
          v-else-if="activeTab === 'diagnostics'"
          :motorcycle="motorcycle"
        />

        <!-- В шаблоне -->
        <MotorcycleNotesTab
          v-if="activeTab === 'notes'"
          :motorcycle="motorcycle"
          @updated="onUpdated"
        />

        <!-- Редактирование модалка -->
        <EditMotorcycleModal
          v-if="isEditModalOpen"
          :motorcycle="motorcycle"
          @close="isEditModalOpen = false"
          @updated="onUpdated"
        />
      </div>
    </template>
  </div>
</template>

<style scoped lang="scss">
@use '~/assets/styles/breakpoints' as *;

.moto-page {
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
}

/* ============================================================
   Шапка-баннер
   ============================================================ */
.hero-header {
  position: relative;
  width: 100%;
  background-size: cover;
  background-position: center;
  border-radius: var(--radius-lg);
  overflow: hidden;
  display: flex;
  align-items: flex-end;
  min-height: 178px;
  background-color: var(--color-surface-secondary);
  background-image: linear-gradient(90deg, rgba(10, 10, 15, 0.94) 0%, rgba(10, 10, 15, 0.76) 42%, rgba(40, 20, 72, 0.34) 100%), linear-gradient(0deg, rgba(8, 8, 12, 0.5), transparent 70%);
}

.hero-overlay {
  padding: var(--space-6);
  width: 100%;
  color: #fff;
  display: flex;
  min-height: 178px;
  flex-direction: column;
  justify-content: space-between;
  gap: var(--space-2);
  background: linear-gradient(90deg, rgba(10, 10, 15, 0.18), rgba(58, 25, 100, 0.18));
}

.back-link.light {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  font-size: var(--text-sm);
  color: rgba(255, 255, 255, 0.8);
  text-decoration: none;
  width: fit-content;
  margin-bottom: var(--space-2);
  transition: color var(--transition-fast);

  &:hover { color: #fff; }
}

.hero-content {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: var(--space-4);
  flex-wrap: wrap;
}

.hero-title {
  font-size: var(--text-3xl);
  font-weight: var(--fw-bold);
  line-height: var(--leading-tight);
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.5);
}

.hero-meta {
  font-size: var(--text-base);
  opacity: 0.9;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.5);
  margin-top: var(--space-1);
}

.hero-meta .dot {
  margin: 0 var(--space-1);
  opacity: 0.6;
}

.hero-meta .plate {
  font-family: var(--font-mono);
  text-transform: uppercase;
}

.hero-actions {
  display: flex;
  gap: var(--space-2);
}

.export-button {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  padding: 0 var(--space-3);
  border: 1px solid rgba(255, 255, 255, 0.55);
  border-radius: var(--radius-md);
  color: #fff;
  font-size: var(--text-sm);
  text-decoration: none;
  background: rgba(0, 0, 0, 0.18);

  &:hover { background: rgba(0, 0, 0, 0.32); }
}

/* ============================================================
   Вкладки
   ============================================================ */
.tabs {
  display: flex;
  gap: var(--space-2);
  border-bottom: 1px solid var(--color-border);
  overflow-x: auto;
  overflow-y: hidden;
  scrollbar-width: none;
  -ms-overflow-style: none;

  &::-webkit-scrollbar { display: none; }
}

.tab {
  padding: var(--space-2) var(--space-4);
  font-size: var(--text-base);
  font-weight: var(--fw-medium);
  color: var(--color-text-secondary);
  border-bottom: 2px solid transparent;
  margin-bottom: -1px;
  white-space: nowrap;
  background: none;
  border: none;
  cursor: pointer;
  transition: all var(--transition-fast);

  &:hover { color: var(--color-text); }
  &--active {
    color: var(--color-brand);
    border-bottom-color: var(--color-brand);
  }
}

.tab-content {
  padding-top: var(--space-4);
}

/* ============================================================
   Загрузка и сетка
   ============================================================ */
.mb-4 { margin-bottom: var(--space-4); }

.grid-2 {
  display: grid;
  grid-template-columns: 1fr;
  gap: var(--space-4);
  @include md-up { grid-template-columns: 1fr 1fr; }
}

/* Адаптив для шапки */
@include md-down {
  .hero-header { min-height: 190px; background-position: 62% center; }
  .hero-overlay { min-height: 190px; padding: var(--space-4); }
  .hero-title { font-size: var(--text-2xl); }
  .hero-content { flex-direction:row; align-items:center; justify-content:space-between; }
  .hero-actions { gap:var(--space-2); }
  .hero-actions :deep(.btn), .export-button { width:42px; min-width:42px; height:42px; justify-content:center; padding:0; }
  .hero-actions :deep(.btn__content > span) { display:none; }
  .hero-actions .export-button span { display:none; }
  .export-button { font-size:0; }
}
</style>
