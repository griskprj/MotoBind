<script setup lang="ts">
import type { ApiError } from '~/types'

definePageMeta({
  layout: 'auth',
  middleware: 'guest',
})

useSeoMeta({
  title: 'Новый пароль',
  description: 'Установите новый пароль для аккаунта MotoBind.',
  robots: 'noindex',
})

const route = useRoute()
const api = useApi()
const toast = useToast()

const token = computed(() => typeof route.params.token === 'string' ? route.params.token : '')
const checkingToken = ref(true)
const tokenValid = ref(false)
const email = ref('')
const submitting = ref(false)

const form = reactive({
  password: '',
  confirmPassword: '',
})

onMounted(async () => {
  try {
    const result = await api.auth.checkResetToken(token.value)
    tokenValid.value = result.valid
    email.value = result.email || ''
  } catch {
    tokenValid.value = false
  } finally {
    checkingToken.value = false
  }
})

async function onSubmit() {
  if (form.password.length < 6) {
    toast.error('Пароль должен содержать не менее 6 символов')
    return
  }

  if (form.password !== form.confirmPassword) {
    toast.error('Пароли не совпадают')
    return
  }

  submitting.value = true
  try {
    await api.auth.resetPassword({
      token: token.value,
      new_password: form.password,
    })
    toast.success('Пароль успешно изменён. Теперь можно войти.')
    await navigateTo('/login')
  } catch (error) {
    const err = error as ApiError
    toast.error(err.message || 'Не удалось изменить пароль')
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <BaseCard padding="lg" class="auth-card">
      <header class="auth-header">
        <h1 class="auth-title">Новый пароль</h1>
        <p class="auth-subtitle">
          <template v-if="email">Аккаунт: {{ email }}</template>
          <template v-else>Придумайте новый пароль для своего аккаунта.</template>
        </p>
      </header>

      <div v-if="checkingToken" class="auth-message" role="status">
        Проверяем ссылку…
      </div>

      <div v-else-if="!tokenValid" class="auth-invalid" role="alert">
        <p>Ссылка для сброса пароля недействительна или срок её действия истёк.</p>
        <BaseButton to="/forgot-password" variant="primary" size="lg" block>
          Запросить новую ссылку
        </BaseButton>
        <NuxtLink to="/login" class="auth-link">Вернуться ко входу</NuxtLink>
      </div>

      <form v-else class="auth-form" novalidate @submit.prevent="onSubmit">
        <BaseInput
          v-model="form.password"
          type="password"
          :show-password-toggle="true"
          label="Новый пароль"
          placeholder="Не менее 6 символов"
          autocomplete="new-password"
          required
        />

        <BaseInput
          v-model="form.confirmPassword"
          type="password"
          :show-password-toggle="true"
          label="Повторите пароль"
          placeholder="••••••••"
          autocomplete="new-password"
          required
        />

        <BaseButton
          type="submit"
          variant="primary"
          size="lg"
          block
          :loading="submitting"
        >
          Сохранить новый пароль
        </BaseButton>
      </form>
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
  overflow-wrap: anywhere;
}

.auth-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.auth-message,
.auth-invalid {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-4);
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
  line-height: var(--leading-relaxed);
  text-align: center;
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
