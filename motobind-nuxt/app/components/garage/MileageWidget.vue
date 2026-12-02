<script setup lang="ts">
import type { ApiError } from '~/types'

const props = defineProps<{
  motorcycleId: number | string
  currentMileage: number
  lastUpdated?: string | null
}>()

const emit = defineEmits<{
  updated: []
}>()

const api = useApi()
const toast = useToast()

const isEditing = ref(false)
const inputValue = ref<number | string>(props.currentMileage)
const submitting = ref(false)
const rollbackConfirm = ref(false)
const pendingRollbackMileage = ref<number | null>(null)

const quickSteps = [50, 100, 500, 1000]

watch(() => props.currentMileage, (val) => {
  inputValue.value = val
})

async function updateMileage(newVal: number, confirmDeletion = false) {
  if (newVal === props.currentMileage) {
    isEditing.value = false
    return
  }

  submitting.value = true
  try {
    await api.motorcycle.update(props.motorcycleId, {
      mileage: newVal,
      ...(confirmDeletion ? { confirm_maintenance_deletion: true } : {}),
    })
    toast.success(confirmDeletion ? 'Пробег обновлён, выполненные ТО удалены' : 'Пробег обновлён')
    emit('updated')
    isEditing.value = false
    rollbackConfirm.value = false
    pendingRollbackMileage.value = null
  } catch (e) {
    const error = e as ApiError
    if (error.status === 409 && newVal < props.currentMileage && !confirmDeletion) {
      pendingRollbackMileage.value = newVal
      rollbackConfirm.value = true
      return
    }
    toast.error(error.message || 'Ошибка обновления')
  } finally {
    submitting.value = false
  }
}

function confirmMileageRollback() {
  const mileage = pendingRollbackMileage.value
  if (mileage !== null) updateMileage(mileage, true)
}

function cancelMileageRollback() {
  rollbackConfirm.value = false
  pendingRollbackMileage.value = null
}

function addToMileage(amount: number) {
  const current = Number(inputValue.value || 0)
  updateMileage(current + amount)
}

function onSaveExact() {
  const val = Number(inputValue.value)
  if (!Number.isInteger(val) || val < 0) {
    toast.error('Введите целое неотрицательное значение пробега')
    return
  }
  updateMileage(val)
}

function startEdit() {
  inputValue.value = props.currentMileage
  isEditing.value = true
}

function cancelEdit() {
  inputValue.value = props.currentMileage
  isEditing.value = false
}

const formatMileage = (val: number) => new Intl.NumberFormat('ru-RU').format(val)

const formattedDate = computed(() => {
  if (!props.lastUpdated) return null
  return new Date(props.lastUpdated).toLocaleDateString('ru-RU', {
    day: 'numeric',
    month: 'short',
    year: 'numeric'
  })
})
</script>

<template>
  <BaseCard padding="md" class="mileage-widget">
    <div class="mw-topline">
      <div class="mw-heading">
        <span class="mw-icon"><i class="fa-solid fa-gauge-high"></i></span>
        <span class="mw-title">Пробег</span>
      </div>
      <span class="mw-current-label">ТЕКУЩИЙ</span>
    </div>

    <div class="mw-reading">
      <template v-if="!isEditing">
        <div class="mw-value">
          <span class="mw-number">{{ formatMileage(currentMileage) }}</span>
          <span class="mw-unit">км</span>
        </div>
        <div v-if="formattedDate" class="mw-date">
          <i class="fa-regular fa-clock"></i>
          <span>Обновлён {{ formattedDate }}</span>
        </div>
        <div v-else class="mw-date mw-date-muted">Дата обновления не указана</div>
      </template>

      <template v-else>
        <label class="mw-input-label" for="mileage-exact-input">Новое значение, км</label>
        <div class="mw-edit-row">
          <BaseInput
            id="mileage-exact-input"
            v-model="inputValue"
            type="number"
            min="0"
            step="1"
            placeholder="Например, 24 500"
            class="mw-input"
            autofocus
            @keyup.enter="onSaveExact"
          />
          <BaseButton variant="primary" size="sm" :loading="submitting" :disabled="submitting" @click="onSaveExact">
            <i class="fa-solid fa-check"></i>
          </BaseButton>
          <BaseButton variant="ghost" size="sm" :disabled="submitting" @click="cancelEdit">
            <i class="fa-solid fa-xmark"></i>
          </BaseButton>
        </div>
      </template>
    </div>

    <div class="mw-divider" />

    <div class="mw-actions">
      <div class="mw-actions-heading">
        <span class="mw-hint">Быстро добавить</span>
        <span class="mw-hint-note">к текущему значению</span>
      </div>
      <div class="mw-quick-btns">
        <BaseButton
          v-for="step in quickSteps"
          :key="step"
          variant="secondary"
          size="sm"
          :disabled="submitting || isEditing"
          @click="addToMileage(step)"
        >
          +{{ formatMileage(step) }}
        </BaseButton>
      </div>

      <button
        v-if="!isEditing"
        type="button"
        class="mw-exact-btn"
        @click="startEdit"
      >
        <i class="fa-solid fa-pen"></i>
        <span>Ввести точное значение</span>
        <i class="fa-solid fa-arrow-right mw-exact-arrow"></i>
      </button>
    </div>
  </BaseCard>

  <BaseConfirm
    v-if="rollbackConfirm"
    title="Уменьшить пробег?"
    :message="`Все выполненные ТО с пробегом выше ${pendingRollbackMileage?.toLocaleString('ru-RU')} км будут удалены. Запланированные ТО останутся.`"
    confirm-text="Удалить ТО и сохранить"
    :loading="submitting"
    @confirm="confirmMileageRollback"
    @cancel="cancelMileageRollback"
  />
</template>

<style scoped lang="scss">
.mileage-widget {
  display: flex;
  flex-direction: column;
  gap: 0;
  min-width: 0;
  background: var(--color-surface);
}

.mw-topline,
.mw-heading,
.mw-actions-heading {
  display: flex;
  align-items: center;
}

.mw-topline {
  justify-content: space-between;
  gap: var(--space-2);
}

.mw-heading { gap: var(--space-2); }

.mw-icon {
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  border-radius: 6px;
  color: var(--color-brand);
  background: color-mix(in srgb, var(--color-brand) 12%, transparent);
  font-size: 13px;
}

.mw-title {
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
  font-weight: var(--fw-medium);
}

.mw-current-label {
  color: var(--color-text-tertiary);
  font-size: 9px;
  font-weight: var(--fw-semibold);
  letter-spacing: 0.12em;
}

.mw-reading {
  display: flex;
  flex-direction: column;
  justify-content: center;
  min-height: 104px;
  padding: var(--space-4) 0;
}

.mw-value {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 8px;
  color: var(--color-text);
  line-height: 1;
}

.mw-number {
  font-size: clamp(2rem, 3vw, 2.65rem);
  font-weight: var(--fw-bold);
  letter-spacing: -0.055em;
  font-variant-numeric: tabular-nums;
}

.mw-unit {
  color: var(--color-text-secondary);
  font-size: var(--text-base);
  font-weight: var(--fw-semibold);
}

.mw-date {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 10px;
  color: var(--color-text-tertiary);
  font-size: 11px;
}

.mw-date i { font-size: 10px; }
.mw-date-muted { opacity: 0.7; }

.mw-input-label {
  margin-bottom: var(--space-2);
  color: var(--color-text-secondary);
  font-size: var(--text-xs);
}

.mw-edit-row {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.mw-input { flex: 1; min-width: 0; }

.mw-divider {
  height: 1px;
  background: var(--color-border);
}

.mw-actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding-top: var(--space-3);
}

.mw-actions-heading {
  justify-content: space-between;
  gap: var(--space-2);
}

.mw-hint {
  color: var(--color-text-secondary);
  font-size: 10px;
  font-weight: var(--fw-semibold);
  letter-spacing: 0.07em;
  text-transform: uppercase;
}

.mw-hint-note {
  color: var(--color-text-tertiary);
  font-size: 10px;
}

.mw-quick-btns {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 6px;

  :deep(.base-button) {
    min-width: 0;
    padding-inline: 4px;
    font-size: 11px;
    font-variant-numeric: tabular-nums;
  }
}

.mw-exact-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 9px;
  width: 100%;
  min-height: 38px;
  margin-top: 2px;
  padding: 8px 12px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: transparent;
  color: var(--color-text-secondary);
  font: inherit;
  font-size: var(--text-xs);
  font-weight: var(--fw-semibold);
  cursor: pointer;
  transition: border-color 160ms ease, color 160ms ease, background 160ms ease;

  &:hover {
    border-color: var(--color-brand);
    color: var(--color-text);
    background: color-mix(in srgb, var(--color-brand) 6%, transparent);
  }
}

.mw-exact-arrow {
  margin-left: auto;
  color: var(--color-text-tertiary);
  font-size: 10px;
}

@media (max-width: 520px) {
  .mw-hint-note { display: none; }
  .mw-quick-btns { gap: 5px; }
}
</style>
