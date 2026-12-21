<script setup lang="ts">
interface Props {
  modelValue?: string | number
  type?: 'text' | 'email' | 'password' | 'number' | 'tel' | 'url' | 'date' | 'time' | 'search'
  label?: string
  hint?: string
  error?: string
  placeholder?: string
  disabled?: boolean
  readonly?: boolean
  required?: boolean
  autocomplete?: string
  name?: string
  id?: string
  inputmode?: 'text' | 'numeric' | 'decimal' | 'tel' | 'email' | 'url' | 'search'
  autofocus?: boolean
  showPasswordToggle?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  modelValue: '',
  type: 'text',
  disabled: false,
  readonly: false,
  required: false,
  showPasswordToggle: false,
})

const emit = defineEmits<{
  'update:modelValue': [value: string | number]
  blur: [event: FocusEvent]
  focus: [event: FocusEvent]
}>()

const inputId = useId()
const id = computed(() => props.id ?? inputId)
const passwordVisible = ref(false)
const inputType = computed(() =>
  props.showPasswordToggle && props.type === 'password' && passwordVisible.value
    ? 'text'
    : props.type,
)

function onInput(event: Event) {
  const target = event.target as HTMLInputElement
  const value = props.type === 'number' && target.value !== ''
    ? Number(target.value)
    : target.value
  emit('update:modelValue', value)
}
</script>

<template>
  <div
    class="field"
    :class="{
      'field--error': !!error,
      'field--disabled': disabled,
    }"
  >
    <label v-if="label" :for="id" class="field__label">
      {{ label }}
      <span v-if="required" class="field__required" aria-hidden="true">*</span>
    </label>

    <div class="field__control">
      <input
        :id="id"
        :type="inputType"
        :name="name"
        :value="modelValue"
        :placeholder="placeholder"
        :disabled="disabled"
        :readonly="readonly"
        :required="required"
        :autocomplete="autocomplete"
        :inputmode="inputmode"
        :autofocus="autofocus"
        class="field__input"
        :class="{
          'field__input--error': !!error,
          'field__input--with-toggle': showPasswordToggle && type === 'password',
        }"
        :aria-invalid="!!error || undefined"
        :aria-describedby="
          [error ? `${id}-error` : null, hint ? `${id}-hint` : null]
            .filter(Boolean)
            .join(' ') || undefined
        "
        @input="onInput"
        @blur="emit('blur', $event)"
        @focus="emit('focus', $event)"
      />
      <button
        v-if="showPasswordToggle && type === 'password'"
        type="button"
        class="field__password-toggle"
        :disabled="disabled"
        :aria-label="passwordVisible ? 'Скрыть пароль' : 'Показать пароль'"
        :aria-pressed="passwordVisible"
        @click="passwordVisible = !passwordVisible"
      >
        <i :class="passwordVisible ? 'fa-solid fa-eye-slash' : 'fa-solid fa-eye'" aria-hidden="true"></i>
      </button>
    </div>

    <p v-if="error && typeof error === 'string'" :id="`${id}-error`" class="field__error" role="alert">
      {{ error }}
    </p>
    <p v-else-if="hint" :id="`${id}-hint`" class="field__hint">
      {{ hint }}
    </p>
  </div>
</template>

<style scoped lang="scss">
@use '~/assets/styles/breakpoints' as *;

.field {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  width: 100%;
}

.field__label {
  font-size: var(--text-sm);
  font-weight: var(--fw-medium);
  color: var(--color-text);
}

.field__required {
  color: var(--color-danger);
  margin-left: 2px;
}

.field__control {
  position: relative;
  width: 100%;
}

.field__input {
  width: 100%;
  min-height: 40px;
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  color: var(--color-text);
  font-size: var(--text-base);
  line-height: var(--leading-base);
  transition:
    border-color var(--transition-fast),
    box-shadow var(--transition-fast),
    background-color var(--transition-fast);

  &::placeholder {
    color: var(--color-text-tertiary);
  }

  &:hover:not(:disabled):not(:read-only) {
    border-color: var(--color-border-dark);
  }

  &:focus {
    outline: none;
    border-color: var(--color-brand);
    box-shadow: var(--shadow-focus);
  }

  &:disabled {
    cursor: not-allowed;
    background: var(--color-surface-secondary);
    color: var(--color-text-disabled);
  }

  &:read-only {
    background: var(--color-surface-secondary);
  }

  // Убираем стрелки у number
  &[type='number'] {
    -moz-appearance: textfield;
    appearance: textfield;

    &::-webkit-outer-spin-button,
    &::-webkit-inner-spin-button {
      -webkit-appearance: none;
      margin: 0;
    }
  }

  // Иконка календаря/часов в тёмной теме
  &::-webkit-calendar-picker-indicator {
    cursor: pointer;
    opacity: 0.6;

    &:hover { opacity: 1; }
  }

  @include md-up {
    min-height: 44px;
  }
}

.field__input--with-toggle {
  padding-right: 44px;
}

.field__password-toggle {
  position: absolute;
  top: 50%;
  right: var(--space-3);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  padding: 0;
  border: 0;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--color-text-tertiary);
  cursor: pointer;
  transform: translateY(-50%);
  transition: color var(--transition-fast), background-color var(--transition-fast);

  &:hover:not(:disabled) {
    color: var(--color-text);
    background: var(--color-surface-secondary);
  }

  &:focus-visible {
    outline: 2px solid var(--color-brand);
    outline-offset: 2px;
  }

  &:disabled {
    cursor: not-allowed;
    opacity: 0.5;
  }
}

.field__input--error {
  border-color: var(--color-danger);

  &:focus {
    border-color: var(--color-danger);
    box-shadow: 0 0 0 3px var(--color-danger-soft);
  }
}

.field__error {
  font-size: var(--text-sm);
  color: var(--color-danger);
}

.field__hint {
  font-size: var(--text-sm);
  color: var(--color-text-tertiary);
}

.field--disabled .field__label {
  color: var(--color-text-disabled);
}
</style>
