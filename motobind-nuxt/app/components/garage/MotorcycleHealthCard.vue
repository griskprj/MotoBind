<script setup lang="ts">
import type { MotorcycleHealth, ComponentHealthItem } from '~/types'

const props = defineProps<{
  health: MotorcycleHealth | null
  loading?: boolean
}>()

const emit = defineEmits<{ 'open-components': [] }>()

const statusLabel: Record<string, string> = {
  ok: 'В норме',
  due_soon: 'Скоро',
  overdue: 'Просрочено',
  unknown: 'Нет данных',
}

function remainingText(item: ComponentHealthItem): string {
  const parts: string[] = []
  if (item.remaining_km !== null) {
    const v = item.remaining_km
    parts.push(v >= 0 ? `~${v.toLocaleString('ru-RU')} км` : `просрочено на ${Math.abs(v).toLocaleString('ru-RU')} км`)
  }
  if (item.remaining_days !== null) {
    const d = item.remaining_days
    parts.push(d >= 0 ? `~${d} дн.` : `просрочено на ${Math.abs(d)} дн.`)
  }
  return parts.length ? parts.join(' / ') : '—'
}
</script>

<template>
  <BaseCard padding="lg" class="health-card">
    <div class="hc-header">
      <div>
        <h2 class="hc-title">Состояние компонентов</h2>
        <p class="hc-subtitle">
          Ориентировочная оценка. Не подтверждает техническую исправность.
        </p>
      </div>
      <BaseButton variant="ghost" size="sm" @click="emit('open-components')">
        Все компоненты <i class="fa-solid fa-arrow-right"></i>
      </BaseButton>
    </div>

    <div v-if="loading" class="hc-skeleton">
      <BaseSkeleton height="80px" rounded />
    </div>

    <div v-else-if="!health || health.counts.total === 0" class="hc-empty">
      Компоненты не добавлены. Создайте базовый набор на вкладке «Компоненты».
    </div>

    <template v-else>
      <!-- Общая оценка -->
      <div class="hc-overall">
        <div class="hc-percent">
          <template v-if="health.overall.percent !== null">
            <span class="hc-percent-value">{{ health.overall.percent }}%</span>
            <span class="hc-percent-label">{{ health.overall.label }}</span>
          </template>
          <template v-else>
            <span class="hc-percent-value hc-percent-value--muted">—</span>
            <span class="hc-percent-label">недостаточно данных</span>
          </template>
        </div>
      </div>

      <!-- Безопасность -->
      <div v-if="health.safety_attention.length > 0" class="hc-safety">
        <div class="hc-safety-title">
          <i class="fa-solid fa-stop-circle"></i>
          Требует внимания: безопасность
        </div>
        <ul class="hc-list">
          <li v-for="i in health.safety_attention" :key="i.id" class="hc-list-item">
            <span class="hc-item-name">{{ i.name }}</span>
            <BaseBadge :variant="i.status === 'overdue' ? 'danger' : 'warning'" size="sm">
              {{ statusLabel[i.status] }}
            </BaseBadge>
          </li>
        </ul>
      </div>

      <!-- Прочее внимание -->
      <div v-if="health.attention.length > 0" class="hc-attention">
        <div class="hc-attention-title">
          <i class="fa fa-solid fa-warning"></i>
          Требует внимания
        </div>
        <ul class="hc-list">
          <li v-for="i in health.attention.slice(0, 5)" :key="i.id" class="hc-list-item">
            <span class="hc-item-name">{{ i.name }}</span>
            <BaseBadge :variant="i.status === 'overdue' ? 'danger' : 'warning'" size="sm">
              {{ statusLabel[i.status] }}
            </BaseBadge>
          </li>
        </ul>
      </div>

      <!-- Без данных -->
      <div v-if="health.no_data.length > 0" class="hc-nodata">
        <span class="hc-nodata-title">Без данных для оценки:</span>
        <span class="hc-nodata-list">
          {{ health.no_data.map((i) => i.name).join(', ') }}
        </span>
      </div>
    </template>
  </BaseCard>
</template>

<style scoped lang="scss">
@use '~/assets/styles/breakpoints' as *;

.health-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  height: 100%;
  padding: clamp(1rem, 2vw, 1.5rem) !important;
  border: 1px solid var(--color-border) !important;
  border-radius: 3px !important;
  background: transparent !important;
  box-shadow: none !important;
}

.hc-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: var(--space-3);
  flex-wrap: wrap;
}

.hc-title {
  font-size: clamp(1.05rem, 1.5vw, 1.3rem);
  font-weight: var(--fw-semibold);
  letter-spacing: -0.025em;
}

.hc-subtitle {
  margin-top: var(--space-1);
  color: var(--color-text-tertiary);
  font-size: var(--text-xs);
  line-height: 1.5;
}

.hc-skeleton, .hc-empty {
  color: var(--color-text-tertiary);
  font-size: var(--text-sm);
}

.hc-overall { display: flex; }

.hc-percent {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  min-width: 120px;
  padding: 0;
  background: transparent;
  border: 0;
  border-radius: 0;
}

.hc-percent-value {
  color: var(--color-brand);
  font-size: clamp(1.8rem, 3vw, 2.4rem);
  font-weight: var(--fw-bold);
  font-style: italic;
  line-height: 1;
  letter-spacing: -0.04em;
}

.hc-percent-value--muted { color: var(--color-text-tertiary); }

.hc-percent-label {
  margin-top: 0.35rem;
  color: var(--color-text-secondary);
  font-size: var(--text-xs);
}

.hc-section-title, .hc-safety-title, .hc-attention-title {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  margin-bottom: var(--space-2);
  font-size: var(--text-xs);
  font-weight: var(--fw-semibold);
  letter-spacing: 0.055em;
  text-transform: uppercase;
}

.hc-attention, .hc-safety {
  padding: 0.85rem 1rem;
  border: 1px solid;
  border-radius: 2px;
}

.hc-attention {
  border-color: rgba(245, 158, 11, 0.42);
  background: rgba(245, 158, 11, 0.075);
}

.hc-attention-title { color: var(--color-warning); }

.hc-safety {
  border-color: rgba(239, 68, 68, 0.48);
  background: rgba(239, 68, 68, 0.085);
}

.hc-safety-title { color: var(--color-danger); }

.hc-list {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  padding: 0;
  margin: 0;
  list-style: none;
}

.hc-list-item {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  font-size: var(--text-sm);
}

.hc-item-name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.hc-nodata {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1);
  color: var(--color-text-tertiary);
  font-size: var(--text-xs);
  line-height: 1.5;
}

.hc-nodata-title { font-weight: var(--fw-semibold); }

@media (max-width: 520px) {
  .health-card { padding: 1rem !important; }
  .hc-header { align-items: flex-start; }
}
</style>