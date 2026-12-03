<script setup lang="ts">
import type { MotorcycleHealth, ComponentHealthItem } from '~/types'

const props = defineProps<{
  health: MotorcycleHealth | null
  loading?: boolean
}>()

const emit = defineEmits<{ 'open-components': [] }>()

const statusMeta: Record<string, { label: string; tone: string }> = {
  ok: { label: 'В норме', tone: 'ok' },
  due_soon: { label: 'Скоро обслуживание', tone: 'soon' },
  overdue: { label: 'Просрочено', tone: 'overdue' },
  unknown: { label: 'Нет данных', tone: 'unknown' },
}

function statusFor(item: ComponentHealthItem) {
  if (item.is_planned) return { label: 'Запланировано', tone: 'planned' }
  if (item.condition_rating === 'bad') return { label: 'Проверить состояние', tone: 'overdue' }
  return statusMeta[item.status] || statusMeta.unknown
}

function planText(item: ComponentHealthItem) {
  const parts: string[] = []
  if (item.planned_date) parts.push(new Date(item.planned_date).toLocaleDateString('ru-RU'))
  if (item.planned_mileage !== null) parts.push(`${item.planned_mileage.toLocaleString('ru-RU')} км`)
  return parts.join(' · ')
}

const sortedItems = computed(() => {
  if (!props.health) return []
  const rank: Record<string, number> = { overdue: 0, due_soon: 1, planned: 2, ok: 3, unknown: 4 }
  return [...props.health.items].sort((a, b) => {
    const sa = statusFor(a).tone
    const sb = statusFor(b).tone
    return (rank[sa] ?? 5) - (rank[sb] ?? 5) || a.name.localeCompare(b.name, 'ru')
  })
})
</script>

<template>
  <BaseCard padding="lg" class="health-card">
    <header class="hc-header">
      <div>
        <h2 class="hc-title">Состояние компонентов</h2>
        <p class="hc-subtitle">Ориентировочная оценка по истории обслуживания</p>
      </div>
      <BaseButton variant="ghost" size="sm" @click="emit('open-components')">
        Все компоненты <i class="fa-solid fa-arrow-right"></i>
      </BaseButton>
    </header>

    <div v-if="loading" class="hc-loading">
      <BaseSkeleton height="88px" rounded />
    </div>
    <div v-else-if="!health || health.counts.total === 0" class="hc-empty">
      Компоненты ещё не добавлены. Их можно настроить на вкладке «Компоненты».
    </div>

    <template v-else>
      <section class="hc-summary">
        <div class="hc-score">
          <span class="hc-score-value">{{ health.overall.percent === null ? '—' : `${health.overall.percent}%` }}</span>
          <span class="hc-score-label">{{ health.overall.label }}</span>
        </div>
        <div class="hc-stats">
          <div><strong>{{ health.counts.ok }}</strong><span>В норме</span></div>
          <div><strong>{{ health.counts.planned }}</strong><span>Запланировано</span></div>
          <div><strong>{{ health.counts.due_soon + health.counts.overdue + health.counts.safety_attention }}</strong><span>Внимание</span></div>
        </div>
      </section>

      <section class="hc-components">
        <div class="hc-list-heading">Компоненты <span>{{ health.counts.total }}</span></div>
        <ul class="hc-list">
          <li v-for="item in sortedItems" :key="item.id" class="hc-item">
            <span class="hc-dot" :class="`hc-dot--${statusFor(item).tone}`"></span>
            <div class="hc-item-main">
              <span class="hc-item-name">{{ item.name }}</span>
              <span v-if="item.is_planned && planText(item)" class="hc-item-detail">В плане: {{ planText(item) }}</span>
              <span v-else-if="!item.is_planned && item.status !== 'unknown'" class="hc-item-detail">
                {{ item.remaining_km !== null ? (item.remaining_km >= 0 ? `Осталось ~${item.remaining_km.toLocaleString('ru-RU')} км` : `Превышение ${Math.abs(item.remaining_km).toLocaleString('ru-RU')} км`) : '' }}
                {{ item.remaining_days !== null ? (item.remaining_days >= 0 ? ` · ~${item.remaining_days} дн.` : ` · превышение ${Math.abs(item.remaining_days)} дн.`) : '' }}
              </span>
            </div>
            <span class="hc-status" :class="`hc-status--${statusFor(item).tone}`">{{ statusFor(item).label }}</span>
          </li>
        </ul>
      </section>
      <p class="hc-disclaimer">Оценка справочная и не заменяет визуальный осмотр и техническую диагностику.</p>
    </template>
  </BaseCard>
</template>

<style scoped lang="scss">
.health-card { display: flex; flex-direction: column; gap: var(--space-4); }
.hc-header { display:flex; justify-content:space-between; align-items:flex-start; gap:var(--space-3); flex-wrap:wrap; }
.hc-title { font-size:var(--text-lg); font-weight:var(--fw-semibold); }
.hc-subtitle,.hc-disclaimer { margin-top:var(--space-1); color:var(--color-text-tertiary); font-size:var(--text-xs); }
.hc-summary { display:grid; grid-template-columns:minmax(130px, .7fr) 2fr; gap:var(--space-4); align-items:center; padding:var(--space-4); border:1px solid var(--color-border-light); border-radius:var(--radius-lg); background:var(--color-surface-secondary); }
.hc-score { display:flex; flex-direction:column; gap:2px; }
.hc-score-value { color:var(--color-brand); font-size:clamp(28px,4vw,36px); line-height:1; font-weight:var(--fw-bold); }
.hc-score-label { color:var(--color-text-secondary); font-size:var(--text-xs); }
.hc-stats { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:var(--space-2); }
.hc-stats div { display:flex; flex-direction:column; gap:2px; padding-left:var(--space-3); border-left:1px solid var(--color-border); }
.hc-stats strong { font-size:var(--text-lg); font-weight:var(--fw-semibold); }
.hc-stats span { color:var(--color-text-tertiary); font-size:var(--text-xs); }
.hc-list-heading { display:flex; justify-content:space-between; color:var(--color-text-secondary); font-size:var(--text-xs); font-weight:var(--fw-semibold); text-transform:uppercase; letter-spacing:.04em; margin-bottom:var(--space-2); }
.hc-list { list-style:none; padding:0; margin:0; }
.hc-item { display:flex; align-items:center; gap:var(--space-3); padding:12px 2px; border-bottom:1px solid var(--color-border-light); }
.hc-item:last-child { border-bottom:0; }
.hc-dot { width:8px; height:8px; border-radius:50%; flex:none; background:var(--color-text-tertiary); }
.hc-dot--ok { background:#35b779; }.hc-dot--soon { background:#d69b36; }.hc-dot--overdue { background:#df626b; }.hc-dot--planned { background:var(--color-brand); }.hc-dot--unknown { background:var(--color-text-tertiary); }
.hc-item-main { display:flex; flex-direction:column; min-width:0; flex:1; gap:2px; }
.hc-item-name { font-size:var(--text-sm); color:var(--color-text); }
.hc-item-detail { color:var(--color-text-tertiary); font-size:var(--text-xs); }
.hc-status { flex:none; font-size:var(--text-xs); white-space:nowrap; color:var(--color-text-secondary); }
.hc-status--ok { color:#35b779; }.hc-status--soon { color:#d69b36; }.hc-status--overdue { color:#df626b; }.hc-status--planned { color:var(--color-brand); }.hc-status--unknown { color:var(--color-text-tertiary); }
.hc-empty { color:var(--color-text-tertiary); font-size:var(--text-sm); }
.hc-disclaimer { margin:0; }
@media(max-width:560px) {
  .hc-summary { grid-template-columns:1fr; }
  .hc-stats div:first-child { padding-left:0; border-left:0; }
  .hc-item { align-items:flex-start; flex-wrap:wrap; }
  .hc-status { margin-left:calc(8px + var(--space-3)); }
}
</style>
