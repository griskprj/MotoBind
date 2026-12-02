<script setup lang="ts">
definePageMeta({ middleware: 'auth' })

const route = useRoute()
const router = useRouter()
const api = useApi()
const mediaUrl = useMediaUrl()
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
  { id: 'components', label: 'Компоненты' },
  { id: 'maintenance', label: 'Обслуживание' },
  { id: 'history', label: 'История' },
  { id: 'diagnostics', label: 'Диагностика' },
  { id: 'notes', label: 'Заметки' },
]

async function onUpdated() {
  await refresh()
}

const heroBackground = computed(() => {
  if (!motorcycle.value?.photo_url) return 'none'
  const url = mediaUrl(motorcycle.value.photo_url)
  return url ? `url(${url})` : 'none'
})

const pendingComponentId = ref<number | null>(null)
function onOpenComponentEvent(componentId: number) {
  pendingComponentId.value = componentId
  activeTab.value = 'maintenance'
}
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
                <i class="fa-solid fa-file-arrow-down"></i> Экспорт PDF
              </NuxtLink>
              <BaseButton variant="secondary" size="sm" @click="isEditModalOpen = true">
                <i class="fa-solid fa-pen"></i> Редактировать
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
          @open-components="activeTab = 'components'"
          @open-history="activeTab = 'maintenance'"
        />

        <!-- Компоненты -->
        <MotorcycleComponentsTab
          v-else-if="activeTab === 'components'"
          :motorcycle="motorcycle"
          @updated="onUpdated"
          @open-event="activeTab = 'maintenance'"
        />

        <!-- Обслуживание -->
        <MotorcycleMaintenanceTab
          v-else-if="activeTab === 'maintenance'"
          :motorcycle="motorcycle"
          :initial-component-id="pendingComponentId"
          @updated="onUpdated"
          @event-saved="pendingComponentId = null"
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
  gap: clamp(1.25rem, 2.4vw, 2rem);
}

/* Editorial motorcycle masthead */
.hero-header {
  position: relative;
  isolation: isolate;
  width: 100%;
  min-height: clamp(250px, 30vw, 390px);
  overflow: hidden;
  display: flex;
  align-items: flex-end;
  background-color: #111116;
  background-size: cover;
  background-position: center 48%;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 3px;
}

.hero-header::before {
  content: '';
  position: absolute;
  inset: 0;
  z-index: -1;
  background:
    linear-gradient(90deg, rgba(7, 7, 10, 0.94) 0%, rgba(7, 7, 10, 0.76) 34%, rgba(7, 7, 10, 0.16) 76%),
    linear-gradient(0deg, rgba(7, 7, 10, 0.82) 0%, transparent 62%);
  backdrop-filter: grayscale(1);
}

.hero-header::after {
  content: '';
  position: absolute;
  z-index: -1;
  left: 0;
  bottom: 0;
  width: clamp(4rem, 10vw, 9rem);
  height: 4px;
  background: var(--color-brand);
}

.hero-overlay {
  padding: clamp(1.25rem, 3vw, 2.5rem);
  width: 100%;
  color: #fff;
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.back-link.light {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  width: fit-content;
  margin-bottom: auto;
  color: rgba(255, 255, 255, 0.68);
  font-size: var(--text-xs);
  letter-spacing: 0.04em;
  text-decoration: none;
  text-transform: uppercase;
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
  max-width: 900px;
  font-size: clamp(2.4rem, 6vw, 5.2rem);
  font-weight: 900;
  font-style: italic;
  line-height: 0.94;
  letter-spacing: -0.055em;
  text-transform: uppercase;
  text-wrap: balance;
  text-shadow: 0 3px 24px rgba(0, 0, 0, 0.34);
}

.hero-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  margin-top: 1rem;
  color: rgba(255, 255, 255, 0.72);
  font-size: var(--text-sm);
  letter-spacing: 0.04em;
}

.hero-meta .dot {
  color: var(--color-brand);
  margin: 0 0.15rem;
}

.hero-meta .plate {
  font-family: var(--font-mono);
  text-transform: uppercase;
}

.hero-actions {
  display: flex;
  gap: var(--space-2);
  flex-wrap: wrap;
}

.export-button {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  min-height: 36px;
  padding: 0 var(--space-3);
  border: 1px solid rgba(255, 255, 255, 0.32);
  border-radius: 2px;
  color: #fff;
  font-size: var(--text-xs);
  letter-spacing: 0.03em;
  text-decoration: none;
  background: rgba(0, 0, 0, 0.24);
  transition: background var(--transition-fast), border-color var(--transition-fast);

  &:hover {
    background: rgba(0, 0, 0, 0.52);
    border-color: rgba(255, 255, 255, 0.64);
  }
}

/* Tabs stay functionally unchanged; styling becomes quieter */
.tabs {
  display: flex;
  gap: clamp(0.35rem, 1.4vw, 1.4rem);
  border-bottom: 1px solid var(--color-border);
  overflow-x: auto;
  overflow-y: hidden;
  scrollbar-width: none;
  -ms-overflow-style: none;

  &::-webkit-scrollbar { display: none; }
}

.tab {
  position: relative;
  padding: 0.8rem 0.65rem 0.95rem;
  margin-bottom: -1px;
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
  font-weight: var(--fw-medium);
  white-space: nowrap;
  background: none;
  border: 0;
  border-bottom: 2px solid transparent;
  cursor: pointer;
  transition: color var(--transition-fast), border-color var(--transition-fast);

  &:hover { color: var(--color-text); }

  &--active {
    color: var(--color-text);
    border-bottom-color: var(--color-brand);
  }
}

.tab-content {
  padding-top: 0;
}

.mb-4 { margin-bottom: var(--space-4); }

.grid-2 {
  display: grid;
  grid-template-columns: 1fr;
  gap: var(--space-4);
  @include md-up { grid-template-columns: 1fr 1fr; }
}

@include md-down {
  .hero-header { min-height: 270px; background-position: 58% center; }
  .hero-header::before {
    background:
      linear-gradient(90deg, rgba(7, 7, 10, 0.9), rgba(7, 7, 10, 0.34)),
      linear-gradient(0deg, rgba(7, 7, 10, 0.88), transparent 85%);
  }
  .hero-overlay { padding: var(--space-4); }
  .hero-content { flex-direction: column; align-items: flex-start; }
  .hero-title { font-size: clamp(2.1rem, 10vw, 3.5rem); }
  .hero-actions { width: 100%; }
}

@media (prefers-reduced-motion: reduce) {
  .tab, .back-link.light, .export-button { transition: none; }
}
</style>