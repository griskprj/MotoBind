<script setup lang="ts">
withDefaults(defineProps<{ label?: string; compact?: boolean }>(), {
  label: 'Загружаем данные…',
  compact: false,
})
</script>

<template>
  <div class="loading-overlay" :class="{ 'loading-overlay--compact': compact }" role="status" aria-live="polite">
    <BaseSpinner size="lg" />
    <span>{{ label }}</span>
  </div>
</template>

<style scoped lang="scss">
.loading-overlay {
  position:absolute;
  inset:0;
  z-index:5;
  display:flex;
  flex-direction:column;
  align-items:center;
  justify-content:center;
  gap:var(--space-3);
  min-height:180px;
  color:var(--color-text-secondary);
  background:color-mix(in srgb, var(--color-bg) 76%, transparent);
  backdrop-filter:blur(3px);
  border-radius:inherit;
  font-size:var(--text-sm);
}
.loading-overlay--compact { min-height:120px; }
</style>
