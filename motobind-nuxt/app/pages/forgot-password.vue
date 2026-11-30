<script setup lang="ts">
import type { ApiError } from '~/types'

definePageMeta({
  layout: 'auth',
  middleware: 'guest',
})

useSeoMeta({
  title: 'Восстановление пароля',
  description: 'Восстановите доступ к аккаунту MotoBind.',
  robots: 'noindex',
})

const api = useApi()
const toast = useToast()
const email = ref('')
const submitting = ref(false)
const submitted = ref(false)

async function onSubmit() {
  submitting.value = true
  try {
    await api.auth.forgotPassword(email.value.trim())
    submitted.value = true
  } catch (error) {
    const err = error as ApiError
    toast.error(err.message || 'Не удалось отправить письмо. Попробуйте позже.')
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <BaseCard padding="lg" class="auth-card">
      <header class="auth-header">
        <h1 class="auth-title">Восстановление пароля</h1>
        <p class="auth-subtitle">
          Укажите email, который использовали при регистрации.
        </p>
      </header>

      <div v-if="submitted" class="auth-success" role="status" aria-live="polite">
        <div class="auth-success__icon">
          <i class="fa-solid fa-envelope-circle-check" aria-hidden="true"></i>
        </div>
        <p>
          Если аккаунт с таким адресом существует, на него отправлено письмо со ссылкой
          для сброса пароля. Проверьте также папку «Спам».
        </p>
        <BaseButton to="/login" variant="primary" size="lg" block>
          Вернуться ко входу
        </BaseButton>
      </div>

      <form v-else class="auth-form" novalidate @submit.prevent="onSubmit">
        <BaseInput
          v-model="email"
          type="email"
          label="Email"
          placeholder="you@example.com"
          autocomplete="email"
          required
        />

        <BaseButton
          type="submit"
          variant="primary"
          size="lg"
          block
          :loading="submitting"
          :disabled="!email.trim()"
        >
          Отправить ссылку
        </BaseButton>
      </form>

      <p v-if="!submitted" class="auth-footer">
        Вспомнили пароль?
        <NuxtLink to="/login" class="auth-link">Вернуться ко входу</NuxtLink>
      </p>
    </BaseCard>
  </div>
</template>

<style scoped lang="scss">
.auth-page {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100dvh;
  padding: var(--space-4);
  background: var(--color-bg);
}

.auth-card {
  width: 100%;
  max-width: 420px;
}

.auth-header {
  margin-bottom: var(--space-5);
  text-align: center;
}

.auth-title {
  font-size: var(--text-2xl);
  font-weight: var(--fw-bold);
  color: var(--color-text);
}

.auth-subtitle {
  margin-top: var(--space-2);
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
}

.auth-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.auth-success {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-4);
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
  line-height: var(--leading-relaxed);
  text-align: center;
}

.auth-success__icon {
  display: grid;
  place-items: center;
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: var(--color-brand-soft);
  color: var(--color-brand);
  font-size: 22px;
}

.auth-footer {
  margin-top: var(--space-5);
  text-align: center;
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
}

.auth-link {
  color: var(--color-brand);
  font-weight: var(--fw-medium);

  &:hover {
    color: var(--color-brand-hover);
    text-decoration: underline;
  }
}
</style>
