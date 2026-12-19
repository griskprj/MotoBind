<script setup lang="ts">
import type { Motorcycle } from '~/types'

const props = defineProps<{
  motorcycle: Motorcycle
  view?: 'grid' | 'list'
}>()

const emit = defineEmits<{ updated: [] }>()

const api = useApi()
const toast = useToast()
const mediaUrl = useMediaUrl()

const photo = computed(() => mediaUrl(props.motorcycle.photo_url))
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
    return {
      maintenance: withRemaining[0].maintenance,
      remaining: withRemaining[0].remaining,
      isOverdue: false,
    }
  }

  const overdue = withMileage
    .map(m => ({
      maintenance: m,
      remaining: (m.planned_mileage || 0) - currentMileage.value,
    }))
    .sort((a, b) => b.remaining - a.remaining)

  if (overdue.length > 0) {
    return {
      maintenance: overdue[0].maintenance,
      remaining: overdue[0].remaining,
      isOverdue: true,
    }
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

const formatNumber = (val: number) => new Intl.NumberFormat('ru-RU').format(val)

const nextMaintenanceText = computed(() => {
  const data = nextMaintenance.value
  if (!data) return '—'
  if (data.isOverdue) return `просрочено на ${formatNumber(Math.abs(data.remaining))} км`
  return `через ${formatNumber(data.remaining)} км`
})

const lastMaintenanceText = computed(() => {
  const maintenance = lastMaintenance.value
  if (!maintenance) return '—'
  if (maintenance.completed_mileage) return `${formatNumber(maintenance.completed_mileage)} км`
  if (maintenance.completed_date) return new Date(maintenance.completed_date).toLocaleDateString('ru-RU')
  return '—'
})

const isEditModalOpen = ref(false)
const isDeleteConfirmOpen = ref(false)
const deleting = ref(false)

function onEditUpdated() {
  isEditModalOpen.value = false
  emit('updated')
}

async function onDelete() {
  deleting.value = true
  try {
    await api.motorcycle.remove(props.motorcycle.id)
    toast.success('Мотоцикл удалён')
    emit('updated')
  } catch (e) {
    toast.error(e instanceof Error ? e.message : 'Ошибка удаления')
  } finally {
    deleting.value = false
    isDeleteConfirmOpen.value = false
  }
}

const maintenanceLink = computed(() => `/garage/${props.motorcycle.id}`)
</script>

<template>
  <BaseCard as="article" padding="none" class="moto-card" :class="{ 'moto-card--list': view === 'list' }">\n    <NuxtLink :to="maintenanceLink" class="moto-card__link" :aria-label="`Открыть ${motorcycle.name}`">\n      <span class="sr-only">Открыть {{ motorcycle.name }}</span>\n    </NuxtLink>
    <div class="moto-card__layout">
      <div class="moto-card__image-wrap">
        <img
          v-if="photo"
          :src="photo"
          :alt="motorcycle.name"
          class="moto-card__image"
          loading="lazy"
        />
        <div v-else class="moto-card__image-placeholder">
          <i class="fa-solid fa-motorcycle"></i>
        </div>
      </div>

      <div class="moto-card__content">
        <div class="moto-card__header">
          <div class="moto-card__identity">
            <h3 class="moto-card__name">{{ motorcycle.name }}</h3>
            <p class="moto-card__details">
              <span v-if="motorcycle.years">{{ motorcycle.years }}</span>
              <span v-if="motorcycle.years && motorcycle.volume" class="dot">•</span>
              <span v-if="motorcycle.volume">{{ motorcycle.volume }} см³</span>
              <span v-if="motorcycle.license_plate" class="dot">•</span>
              <span v-if="motorcycle.license_plate" class="plate">{{ motorcycle.license_plate }}</span>
            </p>
          </div>
        </div>

        <div class="moto-card__stats">
          <div class="stat">
            <i class="fa-solid fa-gauge-high stat-icon"></i>
            <div>
              <span class="stat-label">Пробег</span>
              <span class="stat-value">{{ formatNumber(currentMileage) }} км</span>
            </div>
          </div>
          <div class="stat">
            <i class="fa-solid fa-calendar stat-icon"></i>
            <div>
              <span class="stat-label">Следующее ТО</span>
              <span class="stat-value">{{ nextMaintenanceText }}</span>
            </div>
          </div>
          <div class="stat">
            <i class="fa-solid fa-wrench stat-icon"></i>
            <div>
              <span class="stat-label">Последнее ТО</span>
              <span class="stat-value">{{ lastMaintenanceText }}</span>
            </div>
          </div>
        </div>

        <div class="moto-card__controls">
          <div class="moto-card__actions">
            <BaseButton variant="ghost" size="sm" icon-only title="Редактировать мотоцикл" aria-label="Редактировать мотоцикл" @click="isEditModalOpen = true">
              <i class="fa-solid fa-pen" />
            </BaseButton>
            <BaseButton variant="ghost" size="sm" icon-only title="Удалить мотоцикл" aria-label="Удалить мотоцикл" @click="isDeleteConfirmOpen = true">
              <i class="fa-solid fa-trash" />
            </BaseButton>
          </div>
        </div>
      </div>
    </div>
  </BaseCard>

  <EditMotorcycleModal v-if="isEditModalOpen" :motorcycle="motorcycle" @close="isEditModalOpen = false" @updated="onEditUpdated" />
  <BaseConfirm
    v-if="isDeleteConfirmOpen"
    title="Удалить мотоцикл?"
    :message="`Вы уверены, что хотите удалить ${motorcycle.name}? Это действие необратимо.`"
    confirm-text="Удалить"
    :loading="deleting"
    @confirm="onDelete"
    @cancel="isDeleteConfirmOpen = false"
  />
</template>

<style scoped lang="scss">
@use '~/assets/styles/breakpoints' as *;

.moto-card {
  height: 100%;
  overflow: hidden;
  transition: border-color var(--transition-fast), box-shadow var(--transition-fast);

  &:hover {
    border-color: var(--color-border-dark);
  }

  &:focus-within {
    border-color: var(--color-brand);
  }
}

.moto-card__link {
  position: absolute;
  z-index: 1;
  inset: 0;
  border-radius: inherit;

  &:focus-visible {
    outline: 2px solid var(--color-brand);
    outline-offset: -3px;
  }
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

.moto-card__layout {
  display: flex;
  flex-direction: column;
  height: 100%;
  padding: var(--space-3);
}

.moto-card__image-wrap {
  position: relative;
  width: 100%;
  aspect-ratio: 16 / 9;
  flex-shrink: 0;
  overflow: hidden;
  border-radius: var(--radius-md);
  background: var(--color-surface-secondary);
}

.moto-card__image {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: inherit;
}

.moto-card__image-placeholder {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--color-text-tertiary);
  font-size: 48px;
}

.moto-card__content {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: var(--space-3);
  min-width: 0;
  padding: var(--space-4) var(--space-2) var(--space-2);
}

.moto-card__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-2);
}

.moto-card__identity { min-width: 0; }

.moto-card__name {
  display: block;
  margin-bottom: var(--space-1);
  color: var(--color-text);
  font-size: var(--text-xl);
  font-weight: var(--fw-bold);
  line-height: var(--leading-tight);
  text-decoration: none;

  &:hover { color: var(--color-brand); }
}

.moto-card__details {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
}

.dot { color: var(--color-text-tertiary); }
.plate { font-family: var(--font-mono); text-transform: uppercase; }

.moto-card__stats {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: var(--space-3) 0;
  border-top: 1px solid var(--color-border-light);
}

.stat {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

.stat-icon {
  width: 24px;
  color: var(--color-brand);
  font-size: 18px;
  text-align: center;
}

.stat-label {
  display: block;
  color: var(--color-text-tertiary);
  font-size: var(--text-xs);
  text-transform: uppercase;
}

.stat-value {
  display: block;
  color: var(--color-text);
  font-size: var(--text-sm);
  font-weight: var(--fw-semibold);
}

.moto-card__controls {
  position: relative;
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  margin-top: auto;
  padding-top: var(--space-2);
  border-top: 1px solid var(--color-border-light);
}

.moto-card__actions {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

/* В режиме списка оставляем горизонтальную компоновку только на широких экранах. */
@include md-up {
  .moto-card--list .moto-card__layout {
    flex-direction: row;
    align-items: stretch;
    gap: var(--space-3);
  }

  .moto-card--list .moto-card__image-wrap {
    width: 220px;
    aspect-ratio: 4 / 3;
  }

  .moto-card--list .moto-card__content {
    padding: var(--space-2) var(--space-3);
  }

  .moto-card--list .moto-card__stats {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    align-items: start;
    gap: var(--space-3);
  }

  .moto-card--list .stat {
    align-items: flex-start;
    min-width: 0;
  }

  .moto-card--list .stat-value {
    overflow-wrap: anywhere;
  }

  .moto-card--list .moto-card__controls {
    margin-top: auto;
  }
}
</style>
