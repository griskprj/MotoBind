<script setup lang="ts">
import type { Motorcycle, Maintenance } from '~/types'

const props = defineProps<{ motorcycles: Motorcycle[] }>()
const motorcyclesCount = computed(() => props.motorcycles.length)

const plannedMaintenances = computed(() => {
  const list: Array<Maintenance & { motorcycle: Motorcycle }> = []
  for (const moto of props.motorcycles) {
    for (const maintenance of moto.maintenances || []) {
      if (maintenance.status === 'planned') list.push({ ...maintenance, motorcycle: moto })
    }
  }
  return list
})

const nearestMaintenance = computed(() => {
  const items = plannedMaintenances.value
    .map(item => {
      if (item.planned_mileage == null || item.motorcycle.mileage == null) return null
      const remaining = item.planned_mileage - item.motorcycle.mileage
      return { remaining, isOverdue: remaining <= 0 }
    })
    .filter((item): item is { remaining: number; isOverdue: boolean } => item !== null)
  items.sort((a, b) => {
    if (a.isOverdue !== b.isOverdue) return a.isOverdue ? 1 : -1
    return a.isOverdue ? b.remaining - a.remaining : a.remaining - b.remaining
  })
  return items[0] || null
})

const totalMileage = computed(() => props.motorcycles.reduce((sum, moto) => sum + (moto.mileage || 0), 0))
const formatNumber = (value: number) => new Intl.NumberFormat('ru-RU').format(value)
const nearestText = computed(() => {
  const item = nearestMaintenance.value
  if (!item) return '—'
  return item.isOverdue
    ? `просрочено на ${formatNumber(Math.abs(item.remaining))} км`
    : `через ${formatNumber(item.remaining)} км`
})
</script>

<template>
  <div class="cards-grid">
    <BaseCard class="stat-card">
      <span class="icon"><i class="fa fa-motorcycle" /></span>
      <div><p class="value">{{ motorcyclesCount }}</p><p class="description">мотоциклов</p></div>
    </BaseCard>
    <BaseCard class="stat-card">
      <span class="icon warning"><i class="fa fa-wrench" /></span>
      <div><p class="value">{{ plannedMaintenances.length }}</p><p class="description">задачи по ТО</p></div>
    </BaseCard>
    <BaseCard class="stat-card">
      <span class="icon"><i class="fa fa-calendar" /></span>
      <div><p class="value value--text">{{ nearestText }}</p><p class="description">ближайшее ТО</p></div>
    </BaseCard>
    <BaseCard class="stat-card">
      <span class="icon brand"><i class="fa fa-tachometer" /></span>
      <div><p class="value">{{ formatNumber(totalMileage) }}</p><p class="description">общий пробег · км</p></div>
    </BaseCard>
  </div>
</template>

<style scoped lang="scss">
.cards-grid { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:var(--space-3); margin-bottom:var(--space-4); }
.stat-card { display:flex; align-items:center; gap:var(--space-3); padding:var(--space-3); min-width:0; }
.icon { width:36px;height:36px;flex:0 0 36px;display:grid;place-items:center;border-radius:var(--radius-md);background:var(--color-bg-secondary);color:var(--color-text-secondary);font-size:16px; }
.icon.warning { color:var(--color-warning);background:var(--color-warning-soft); }
.icon.brand { color:var(--color-brand);background:var(--color-brand-soft); }
.value { font-size:var(--text-xl);font-weight:var(--fw-semibold);line-height:1.2; }
.value--text { font-size:var(--text-sm); }
.description { margin-top:2px;font-size:var(--text-xs);color:var(--color-text-secondary); }
@media(max-width:1100px){.cards-grid{grid-template-columns:repeat(2,minmax(0,1fr));}}
@media(max-width:520px){.cards-grid{grid-template-columns:1fr 1fr;gap:var(--space-2)}.stat-card{padding:var(--space-2);gap:var(--space-2)}.icon{width:30px;height:30px;flex-basis:30px}.value{font-size:var(--text-lg)}}
</style>
