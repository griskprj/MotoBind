<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'

const { render } = useMarkdown()
const route = useRoute()
const api = useApi()
const auth = useAuthStore()
const toast = useToast()
const { resolvedTheme, toggleTheme } = useTheme()

const { data: manual, pending, error } = await useAsyncData(
  `manual-${route.params.id}`,
  () => api.manuals.get(route.params.id as string)
)

if (error.value || !manual.value) {
  throw createError({ statusCode: 404, statusMessage: 'Мануал не найден' })
}

const config = useRuntimeConfig()
const canonicalUrl = `${config.public.siteUrl}/manuals/${manual.value.id}`

useSeoMeta({
  title: `${manual.value.title} — MotoBind`,
  description: manual.value.description?.slice(0, 160) || 'Инструкция по ремонту мотоцикла',
  ogTitle: manual.value.title,
  ogDescription: manual.value.description?.slice(0, 200),
  ogImage: `${config.public.siteUrl}/icons/icon-512x512.png`,
  ogType: 'article',
  twitterCard: 'summary_large_image',
  articlePublishedTime: manual.value.created_at,
  robots: 'index, follow',
})

useHead({
  link: [{ rel: 'canonical', href: canonicalUrl }]
})

useHead({
  script: [
    {
      type: 'application/ld+json',
      innerHTML: JSON.stringify({
        '@context': 'https://schema.org',
        '@type': 'HowTo',
        name: manual.value.title,
        description: manual.value.description,
        totalTime: manual.value.time_estimate ? `PT${manual.value.time_estimate.replace(' мин', 'M')}` : undefined,
        tool: manual.value.instruments ? [{ '@type': 'HowToTool', name: manual.value.instruments }] : undefined,
        step: manual.value.steps.map((s, i) => ({
          '@type': 'HowToStep',
          position: i + 1,
          name: s.title,
          text: s.text || '',
        })),
      }),
    },
  ],
})

// --- СОСТОЯНИЕ ВЫПОЛНЕНИЯ ---
const isExecuting = ref(false)
const currentStepIndex = ref(0)
const completedSteps = ref<Set<number>>(new Set())

// Загрузка прогресса из localStorage
onMounted(() => {
  const saved = localStorage.getItem(`manual_progress_${manual.value?.id}`)
  if (saved) {
    try {
      const parsed = JSON.parse(saved)
      completedSteps.value = new Set(parsed.completed || [])
      currentStepIndex.value = parsed.current || 0
      // Если прогресс есть, но не все шаги пройдены, можно предложить продолжить
      if (completedSteps.value.size > 0 && completedSteps.value.size < manual.value.steps.length) {
        // Опционально: показать уведомление "Продолжить?"
      }
    } catch (e) {}
  }
})

// Сохранение прогресса
watch([completedSteps, currentStepIndex], () => {
  if (!manual.value) return
  localStorage.setItem(`manual_progress_${manual.value.id}`, JSON.stringify({
    completed: Array.from(completedSteps.value),
    current: currentStepIndex.value
  }))
}, { deep: true })

// Вычисления прогресса
const totalSteps = computed(() => manual.value?.steps.length || 0)
const progressPercent = computed(() => {
  if (totalSteps.value === 0) return 0
  return Math.round(((currentStepIndex.value + 1) / totalSteps.value) * 100)
})
const isImageExpanded = ref(false)

function previousStep() {
  if (currentStepIndex.value > 0) currentStepIndex.value -= 1
}

function nextStep() {
  const next = new Set(completedSteps.value)
  next.add(currentStepIndex.value)
  completedSteps.value = next
  if (currentStepIndex.value < totalSteps.value - 1) currentStepIndex.value += 1
  else finishManual()
}

const currentStep = computed(() => {
  if (!manual.value || !manual.value.steps[currentStepIndex.value]) return null
  return manual.value.steps[currentStepIndex.value]
})

// --- ДЕЙСТВИЯ ---
function startExecution() {
  isExecuting.value = true
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function toggleStepCompletion(index: number) {
  const newSet = new Set(completedSteps.value)
  if (newSet.has(index)) {
    newSet.delete(index)
  } else {
    newSet.add(index)
    // Автоматически переключаем на следующий шаг, если текущий выполнен
    if (index === currentStepIndex.value && index < totalSteps.value - 1) {
      currentStepIndex.value = index + 1
    }
  }
  completedSteps.value = newSet
}

function goToStep(index: number) {
  currentStepIndex.value = index
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function finishManual() {
  if (completedSteps.value.size === totalSteps.value) {
    toast.success('Поздравляем! Мануал успешно выполнен!')
  } else {
    toast.info('Вы завершили прохождение, но не все шаги отмечены.')
  }
  isExecuting.value = false
  localStorage.removeItem(`manual_progress_${manual.value?.id}`)
  completedSteps.value = new Set()
  currentStepIndex.value = 0
}

function exitExecution() {
  isExecuting.value = false
}

// Форматирование
const formatDate = (iso?: string) => {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('ru-RU', { day: 'numeric', month: 'short', year: 'numeric' })
}
</script>

<template>
  <div v-if="manual" class="page-manual" :class="{ 'is-executing': isExecuting }">

    <!-- ========================================== -->
    <!-- РЕЖИМ ПРОХОЖДЕНИЯ (Выполнение)             -->
    <!-- ========================================== -->
    <template v-if="isExecuting">
      <section class="execution-screen" aria-label="Выполнение мануала">
        <header class="execution-topbar">
          <button class="execution-link" type="button" @click="exitExecution">
            <i class="fa-solid fa-arrow-left"></i><span>К мануалу</span>
          </button>
          <button class="execution-link execution-theme" type="button"
            :aria-label="resolvedTheme === 'dark' ? 'Включить светлую тему' : 'Включить тёмную тему'"
            :title="resolvedTheme === 'dark' ? 'Светлая тема' : 'Тёмная тема'"
            @click="toggleTheme">
            <i :class="resolvedTheme === 'dark' ? 'fa-solid fa-sun' : 'fa-solid fa-moon'"></i>
          </button>
          <button class="execution-link execution-exit" type="button" @click="exitExecution">
            <i class="fa-solid fa-arrow-right-from-bracket"></i><span>Выйти</span>
          </button>
        </header>

        <div class="execution-context">
          <div class="execution-context__title">
            <span>{{ manual.motorcycle }}</span><span class="execution-dot">•</span><span>{{ manual.title }}</span>
          </div>
          <div class="execution-counter">Шаг <strong>{{ currentStepIndex + 1 }}</strong> из {{ totalSteps }}</div>
        </div>

        <div class="execution-progress" role="progressbar"
          :aria-valuenow="currentStepIndex + 1" :aria-valuemin="1" :aria-valuemax="totalSteps">
          <div class="execution-progress__track">
            <div class="execution-progress__fill" :style="{ width: progressPercent + '%' }"></div>
          </div>
          <strong>{{ progressPercent }}%</strong>
        </div>

        <main v-if="currentStep" class="execution-step">
          <div class="execution-step__heading">
            <span class="execution-step__eyebrow">ШАГ {{ currentStepIndex + 1 }}</span>
            <h1>{{ currentStep.title }}</h1>
          </div>
          <div v-if="currentStep.text" class="execution-step__description markdown-body"
            v-html="render(currentStep.text)" />

          <div v-if="currentStep.image" class="execution-image-wrap">
            <button class="execution-image" type="button" :aria-label="'Увеличить изображение: ' + currentStep.title"
              @click="isImageExpanded = true">
              <img :src="useMediaUrl()(currentStep.image)!" :alt="currentStep.title" />
              <span class="execution-image__expand"><i class="fa-solid fa-expand"></i></span>
            </button>
          </div>

          <div v-if="currentStep.warning || currentStep.tip" class="execution-notes">
            <div v-if="currentStep.warning" class="execution-note execution-note--warning">
              <i class="fa-solid fa-triangle-exclamation"></i>
              <div><strong>Важно</strong><p>{{ currentStep.warning }}</p></div>
            </div>
            <div v-if="currentStep.tip" class="execution-note execution-note--tip">
              <i class="fa-regular fa-lightbulb"></i>
              <div><strong>Совет</strong><p>{{ currentStep.tip }}</p></div>
            </div>
          </div>

          <footer class="execution-controls">
            <button class="execution-control execution-control--back" type="button"
              :disabled="currentStepIndex === 0" @click="previousStep">
              <i class="fa-solid fa-arrow-left"></i><span>Назад</span>
            </button>
            <button class="execution-control execution-control--next" type="button" @click="nextStep">
              <span>{{ currentStepIndex === totalSteps - 1 ? 'Завершить' : 'Далее' }}</span>
              <i :class="currentStepIndex === totalSteps - 1 ? 'fa-solid fa-check' : 'fa-solid fa-arrow-right'"></i>
            </button>
          </footer>
        </main>

        <div v-if="isImageExpanded && currentStep?.image" class="execution-image-viewer"
          role="dialog" aria-modal="true" aria-label="Просмотр изображения" @click.self="isImageExpanded = false">
          <button type="button" class="execution-image-viewer__close" aria-label="Закрыть изображение"
            @click="isImageExpanded = false"><i class="fa-solid fa-xmark"></i></button>
          <img :src="useMediaUrl()(currentStep.image)!" :alt="currentStep.title" />
        </div>
      </section>
    </template>

    <!-- РЕЖИМ ЧТЕНИЯ (Просмотр)                    -->
    <!-- ========================================== -->
    <template v-else>
      <div class="manual-topline">
        <NuxtLink to="/manuals" class="back-link">
          <i class="fa-solid fa-arrow-left" aria-hidden="true" />
          Все мануалы
        </NuxtLink>
        <BaseButton
          v-if="manual.author_id === auth.user?.id || auth.isAdmin"
          :to="`/manuals/edit/${manual.id}`"
          variant="secondary"
          size="sm"
        >
          <template #icon><i class="fa-solid fa-pen" aria-hidden="true" /></template>
          Редактировать
        </BaseButton>
      </div>

<div class="read-layout">
  <main class="read-main">
    <header class="manual-hero">
      <div class="manual-meta">
        <BaseBadge variant="brand" size="sm">{{ manual.category }}</BaseBadge>
        <BaseBadge
          v-if="manual.difficult"
          :variant="manual.difficult === 'easy' ? 'success' : manual.difficult === 'medium' ? 'warning' : 'danger'"
          size="sm"
        >
          <i class="fa-solid fa-signal" aria-hidden="true" />
          {{ manual.difficult === 'easy' ? 'Лёгкая сложность' : manual.difficult === 'medium' ? 'Средняя сложность' : 'Высокая сложность' }}
        </BaseBadge>
        <span v-if="manual.time_estimate" class="hero-meta-item">
          <i class="fa-regular fa-clock" aria-hidden="true" /> {{ manual.time_estimate }}
        </span>
        <span v-if="manual.motorcycle" class="hero-meta-item">
          <i class="fa-solid fa-motorcycle" aria-hidden="true" /> {{ manual.motorcycle }}
        </span>
      </div>
      <h1 class="manual-title">{{ manual.title }}</h1>
      <div v-if="manual.description" class="manual-desc markdown-body" v-html="render(manual.description)" />
      <BaseButton class="manual-start-btn" size="lg" @click="startExecution">
        <template #icon><i class="fa-solid fa-play" aria-hidden="true" /></template>
        Начать выполнение
      </BaseButton>
    </header>

    <section v-if="manual.instruments || manual.parts" id="equipment" class="content-section">
      <div class="section-heading">
        <span class="section-heading__icon"><i class="fa-solid fa-toolbox" aria-hidden="true" /></span>
        <div>
          <h2 class="section-title">Что понадобится</h2>
          <p class="section-caption">Подготовь инструменты и необходимые материалы заранее</p>
        </div>
      </div>
      <div class="tools-grid">
        <article v-if="manual.instruments" class="resource-card">
          <div class="resource-card__title"><i class="fa-solid fa-screwdriver-wrench" aria-hidden="true" />Инструменты</div>
          <p>{{ manual.instruments }}</p>
        </article>
        <article v-if="manual.parts" class="resource-card">
          <div class="resource-card__title"><i class="fa-solid fa-cube" aria-hidden="true" />Материалы и запчасти</div>
          <p>{{ manual.parts }}</p>
        </article>
      </div>
    </section>

    <section
      v-if="manual.safety_tip || manual.warnings || manual.conditions"
      id="preparation"
      class="content-section"
    >
      <div class="section-heading">
        <span class="section-heading__icon section-heading__icon--warning"><i class="fa-solid fa-circle-info" aria-hidden="true" /></span>
        <div>
          <h2 class="section-title">Перед началом</h2>
          <p class="section-caption">Проверь условия и важные предупреждения перед работой</p>
        </div>
      </div>
      <div class="safety-list">
        <div v-if="manual.warnings" class="safety-item safety-item--danger">
          <i class="fa-solid fa-triangle-exclamation" aria-hidden="true" />
          <div><span class="safety-label">Важно</span><p>{{ manual.warnings }}</p></div>
        </div>
        <div v-if="manual.safety_tip" class="safety-item safety-item--info">
          <i class="fa-solid fa-lightbulb" aria-hidden="true" />
          <div><span class="safety-label">Совет по безопасности</span><p>{{ manual.safety_tip }}</p></div>
        </div>
        <div v-if="manual.conditions" class="safety-item safety-item--success">
          <i class="fa-solid fa-circle-check" aria-hidden="true" />
          <div><span class="safety-label">Условия выполнения</span><p>{{ manual.conditions }}</p></div>
        </div>
      </div>
    </section>

    <section v-if="manual.interval || manual.tip" class="content-section">
      <div class="section-heading">
        <span class="section-heading__icon"><i class="fa-solid fa-circle-info" aria-hidden="true" /></span>
        <div>
          <h2 class="section-title">Дополнительная информация</h2>
          <p class="section-caption">Полезные сведения перед выполнением процедуры</p>
        </div>
      </div>
      <div class="details-grid">
        <div v-if="manual.interval" class="detail-tile">
          <span class="detail-tile__label">Периодичность</span><strong>{{ manual.interval }}</strong>
        </div>
        <div v-if="manual.tip" class="detail-tile detail-tile--tip">
          <i class="fa-solid fa-lightbulb" aria-hidden="true" /><p>{{ manual.tip }}</p>
        </div>
      </div>
    </section>

    <section id="steps" class="content-section">
      <div class="section-heading section-heading--between">
        <div class="section-heading__main">
          <span class="section-heading__icon"><i class="fa-solid fa-list-ol" aria-hidden="true" /></span>
          <div>
            <h2 class="section-title">Пошаговая инструкция</h2>
            <p class="section-caption">Выполняй действия последовательно и не пропускай предупреждения</p>
          </div>
        </div>
        <BaseBadge variant="neutral">{{ manual.steps.length }} этапов</BaseBadge>
      </div>
      <div class="steps-list">
        <article v-for="step in manual.steps" :key="step.id" class="step-card">
          <div class="step-card__rail">
            <span class="step-number">{{ step.order }}</span><span class="step-rail-line" />
          </div>
          <div class="step-content">
            <h3 class="step-title">{{ step.title }}</h3>
            <div v-if="step.text" class="step-text markdown-body" v-html="render(step.text)" />
            <img
              v-if="step.image"
              :src="useMediaUrl()(step.image)!"
              :alt="`Иллюстрация: ${step.title}`"
              class="step-image"
              loading="lazy"
            />
            <div v-if="step.result" class="step-result">
              <i class="fa-solid fa-check-circle" aria-hidden="true" />
              <div><strong>Результат этапа</strong><p>{{ step.result }}</p></div>
            </div>
            <div v-if="step.tip" class="step-alert tip"><i class="fa-solid fa-lightbulb" aria-hidden="true" /><span>{{ step.tip }}</span></div>
            <div v-if="step.warning" class="step-alert warning"><i class="fa-solid fa-triangle-exclamation" aria-hidden="true" /><span>{{ step.warning }}</span></div>
          </div>
        </article>
      </div>
    </section>

    <section v-if="manual.specs && Object.keys(manual.specs).length" id="specs" class="content-section">
      <div class="section-heading">
        <span class="section-heading__icon"><i class="fa-solid fa-gauge-high" aria-hidden="true" /></span>
        <div><h2 class="section-title">Технические параметры</h2><p class="section-caption">Значения и спецификации, указанные в руководстве</p></div>
      </div>
      <div class="specs-table">
        <div v-for="([key, value], index) in Object.entries(manual.specs)" :key="key" class="spec-row">
          <span>{{ key }}</span><strong>{{ typeof value === 'object' ? JSON.stringify(value) : value }}</strong>
        </div>
      </div>
    </section>

    <section v-if="manual.aftercare" id="aftercare" class="content-section">
      <div class="section-heading">
        <span class="section-heading__icon section-heading__icon--success"><i class="fa-solid fa-flag-checkered" aria-hidden="true" /></span>
        <div><h2 class="section-title">После завершения</h2><p class="section-caption">Что проверить и сделать после выполнения работ</p></div>
      </div>
      <div class="aftercare-card markdown-body" v-html="render(manual.aftercare)" />
    </section>

    <section v-if="manual.docs_links?.length" id="sources" class="content-section">
      <div class="section-heading">
        <span class="section-heading__icon"><i class="fa-solid fa-book-bookmark" aria-hidden="true" /></span>
        <div><h2 class="section-title">Источники и документация</h2><p class="section-caption">Материалы, использованные при подготовке мануала</p></div>
      </div>
      <ul class="source-list">
        <li v-for="(url, index) in manual.docs_links" :key="url">
          <i class="fa-solid fa-arrow-up-right-from-square" aria-hidden="true" />
          <a :href="url" target="_blank" rel="noopener noreferrer">Источник {{ index + 1 }}</a>
        </li>
      </ul>
    </section>
  </main>

  <aside class="read-sidebar">
    <div class="sidebar-card sidebar-card--sticky">
      <h3 class="sidebar-title"><i class="fa-regular fa-circle-question" aria-hidden="true" />О мануале</h3>
      <div class="info-list">
        <div class="info-row"><span class="info-label"><i class="fa-solid fa-motorcycle" aria-hidden="true" />Мотоцикл</span><span class="info-val">{{ manual.motorcycle || 'Не указан' }}</span></div>
        <div class="info-row">
          <span class="info-label"><i class="fa-solid fa-signal" aria-hidden="true" />Сложность</span>
          <span class="info-val">
            <BaseBadge v-if="manual.difficult" :variant="manual.difficult === 'easy' ? 'success' : manual.difficult === 'medium' ? 'warning' : 'danger'" size="sm">{{ manual.difficult === 'easy' ? 'Лёгкая' : manual.difficult === 'medium' ? 'Средняя' : 'Высокая' }}</BaseBadge>
            <template v-else>—</template>
          </span>
        </div>
        <div class="info-row"><span class="info-label"><i class="fa-regular fa-clock" aria-hidden="true" />Время</span><span class="info-val">{{ manual.time_estimate || '—' }}</span></div>
        <div class="info-row"><span class="info-label"><i class="fa-solid fa-list-ol" aria-hidden="true" />Этапы</span><span class="info-val">{{ manual.steps.length }}</span></div>
        <div class="info-row"><span class="info-label"><i class="fa-regular fa-calendar" aria-hidden="true" />Добавлен</span><span class="info-val">{{ formatDate(manual.created_at) || '—' }}</span></div>
      </div>
      <div class="sidebar-divider" />
      <h3 class="sidebar-title"><i class="fa-solid fa-list-ul" aria-hidden="true" />Содержание</h3>
      <nav class="toc-list" aria-label="Содержание мануала">
        <a v-if="manual.instruments || manual.parts" href="#equipment"><i class="fa-solid fa-list" aria-hidden="true" />Что понадобится</a>
        <a v-if="manual.safety_tip || manual.warnings || manual.conditions" href="#preparation"><i class="fa-solid fa-list" aria-hidden="true" />Перед началом</a>
        <a href="#steps"><i class="fa-solid fa-list" aria-hidden="true" />Пошаговая инструкция</a>
        <a v-if="manual.specs && Object.keys(manual.specs).length" href="#specs"><i class="fa-solid fa-list" aria-hidden="true" />Технические параметры</a>
        <a v-if="manual.aftercare" href="#aftercare"><i class="fa-solid fa-list" aria-hidden="true" />После завершения</a>
        <a v-if="manual.docs_links?.length" href="#sources"><i class="fa-solid fa-arrow-up-right-from-square" aria-hidden="true" />Источники и документация</a>
      </nav>
      <BaseButton block size="lg" @click="startExecution">
        <template #icon><i class="fa-solid fa-play" aria-hidden="true" /></template>
        Начать выполнение
      </BaseButton>
    </div>
  </aside>
</div>
    </template>
  </div>
</template>

<style scoped lang="scss">
@use '~/assets/styles/breakpoints' as *;

.page-manual {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
  padding-bottom: var(--space-10);
}

/* ========================================== */
/* РЕЖИМ ВЫПОЛНЕНИЯ — полноэкранный, без отвлекающих элементов */
.page-manual.is-executing {
  position: fixed; inset: 0; z-index: 9999; width: 100%; max-width: none; height: 100dvh;
  margin: 0; padding: 0; overflow-y: auto; overscroll-behavior: contain; background: #0d0e12; color: #f5f5f7; gap: 0;
}
.execution-screen { width: min(100%, 1120px); min-height: 100%; margin: 0 auto; padding: clamp(20px, 4vw, 44px); display: flex; flex-direction: column; gap: clamp(22px, 3vw, 34px); }
.execution-topbar, .execution-context, .execution-progress, .execution-controls { display: flex; align-items: center; justify-content: space-between; }
.execution-topbar { min-height: 36px; }
.execution-link { min-height: 48px; padding: 0 12px; display: inline-flex; align-items: center; gap: 12px; border: 0; border-radius: 12px; background: transparent; color: #f5f5f7; font: inherit; font-size: clamp(16px, 2vw, 20px); font-weight: 650; cursor: pointer; }
.execution-link i { font-size: 20px; }
.execution-link:focus-visible, .execution-control:focus-visible, .execution-image:focus-visible { outline: 3px solid #a477ff; outline-offset: 3px; }
.execution-context { gap: 18px; color: #d6d6df; font-size: clamp(15px, 2vw, 21px); }
.execution-context__title { display: flex; flex-wrap: wrap; align-items: center; gap: 14px; min-width: 0; }
.execution-context__title span:last-child { color: #f4f3f8; }
.execution-dot { color: #8d8d9b; }
.execution-counter { flex: 0 0 auto; color: #d4d0df; white-space: nowrap; }
.execution-counter strong { color: #a77aff; }
.execution-progress { gap: 24px; }
.execution-progress__track { height: 12px; flex: 1; overflow: hidden; border-radius: 999px; background: #292832; }
.execution-progress__fill { height: 100%; border-radius: inherit; background: #9862f5; transition: width .22s ease; }
.execution-progress > strong { min-width: 48px; color: #f4f3f8; font-size: 18px; text-align: right; }
.execution-step { display: flex; flex-direction: column; gap: 22px; }
.execution-step__heading { display: flex; flex-direction: column; gap: 8px; }
.execution-step__eyebrow { color: #a77aff; font-size: 12px; font-weight: 800; letter-spacing: .12em; }
.execution-step h1 { margin: 0; color: #faf9fc; font-size: clamp(30px, 5vw, 56px); font-weight: 800; line-height: 1.08; letter-spacing: -.035em; }
.execution-step__description { color: #e0dfe6; font-size: clamp(17px, 2.2vw, 25px); line-height: 1.55; }
.execution-step__description :deep(p) { margin: 0 0 10px; }
.execution-image-wrap { width: 100%; }
.execution-image { position: relative; display: block; width: 100%; padding: 0; overflow: hidden; border: 0; border-radius: 20px; background: #17181e; cursor: zoom-in; }
.execution-image img { display: block; width: 100%; max-height: min(62vh, 620px); object-fit: cover; }
.execution-image__expand { position: absolute; right: 16px; bottom: 16px; width: 56px; height: 56px; display: grid; place-items: center; border-radius: 14px; background: rgba(8,9,12,.82); color: white; font-size: 22px; }
.execution-notes { display: flex; flex-direction: column; gap: 12px; }
.execution-note { display: flex; align-items: flex-start; gap: 18px; padding: 20px 24px; border: 1px solid #41414d; border-radius: 16px; background: #1b1c23; }
.execution-note > i { flex: 0 0 auto; margin-top: 3px; color: #a77aff; font-size: 28px; }
.execution-note--warning > i { color: #f0bd58; }
.execution-note strong { display: block; margin-bottom: 5px; font-size: 19px; }
.execution-note p { margin: 0; color: #d2d1da; font-size: 18px; line-height: 1.45; }
.execution-controls { gap: 18px; margin-top: 14px; }
.execution-control { min-width: 0; min-height: 88px; flex: 1; display: inline-flex; align-items: center; justify-content: center; gap: 22px; padding: 18px 24px; border: 1px solid #454550; border-radius: 18px; background: #202127; color: #f5f4fa; font: inherit; font-size: clamp(18px, 2.2vw, 26px); font-weight: 750; cursor: pointer; touch-action: manipulation; transition: background .15s ease, transform .15s ease; }
.execution-control i { font-size: 24px; }
.execution-control:active { transform: scale(.985); }
.execution-control:disabled { opacity: .35; cursor: not-allowed; }
.execution-control--next { border-color: transparent; background: #9862f5; color: #120d1c; }
.execution-control--next:hover { background: #a77aff; }
.execution-image-viewer { position: fixed; inset: 0; z-index: 10001; display: grid; place-items: center; padding: 28px; background: rgba(0,0,0,.94); }
.execution-image-viewer img { max-width: 100%; max-height: 100%; object-fit: contain; }
.execution-image-viewer__close { position: absolute; top: 20px; right: 20px; width: 56px; height: 56px; border: 0; border-radius: 14px; background: #292832; color: white; font-size: 26px; cursor: pointer; }
@media (max-width: 640px) {
  .execution-screen { gap: 22px; padding: 16px 16px calc(22px + env(safe-area-inset-bottom)); }
  .execution-topbar { margin: 0 -8px; }
  .execution-link { min-height: 52px; padding: 0 8px; gap: 9px; font-size: 16px; }
  .execution-link i { font-size: 19px; }
  .execution-context { align-items: flex-start; flex-direction: column; gap: 8px; font-size: 15px; }
  .execution-context__title { gap: 8px; line-height: 1.4; }
  .execution-counter { font-size: 15px; }
  .execution-progress { gap: 12px; }
  .execution-progress__track { height: 10px; }
  .execution-progress > strong { min-width: 38px; font-size: 16px; }
  .execution-step { gap: 17px; }
  .execution-step h1 { font-size: clamp(30px, 8vw, 42px); }
  .execution-step__description { font-size: 18px; line-height: 1.5; }
  .execution-image { border-radius: 14px; }
  .execution-image img { max-height: 42vh; object-fit: cover; }
  .execution-image__expand { right: 10px; bottom: 10px; width: 48px; height: 48px; border-radius: 12px; font-size: 19px; }
  .execution-note { gap: 13px; padding: 16px; border-radius: 14px; }
  .execution-note > i { font-size: 24px; }
  .execution-note strong { font-size: 17px; }
  .execution-note p { font-size: 16px; }
  .execution-controls { position: sticky; bottom: 0; gap: 10px; margin: auto -16px -22px; padding: 14px 16px calc(14px + env(safe-area-inset-bottom)); background: linear-gradient(180deg, rgba(13,14,18,0), #0d0e12 18%); }
  .execution-control { min-height: 68px; gap: 10px; padding: 14px 10px; border-radius: 14px; font-size: 18px; }
  .execution-control i { font-size: 19px; }
  .execution-image-viewer { padding: 12px; }
  .execution-image-viewer__close { top: 12px; right: 12px; }
}

/* Светлая тема режима выполнения наследует выбор темы приложения */
:global(html[data-theme='light']) .page-manual.is-executing {
  background: #f6f6f8;
  color: #191a1f;
}
:global(html[data-theme='light']) .page-manual.is-executing .execution-link { color: #252630; }
:global(html[data-theme='light']) .page-manual.is-executing .execution-context { color: #626875; }
:global(html[data-theme='light']) .page-manual.is-executing .execution-context__title span:last-child { color: #191a1f; }
:global(html[data-theme='light']) .page-manual.is-executing .execution-dot { color: #858b97; }
:global(html[data-theme='light']) .page-manual.is-executing .execution-counter { color: #626875; }
:global(html[data-theme='light']) .page-manual.is-executing .execution-progress__track { background: #e4e3eb; }
:global(html[data-theme='light']) .page-manual.is-executing .execution-progress > strong { color: #191a1f; }
:global(html[data-theme='light']) .page-manual.is-executing .execution-step h1 { color: #191a1f; }
:global(html[data-theme='light']) .page-manual.is-executing .execution-step__description { color: #424651; }
:global(html[data-theme='light']) .page-manual.is-executing .execution-image { background: #e8e9ee; }
:global(html[data-theme='light']) .page-manual.is-executing .execution-note {
  border-color: #e0e1e7;
  background: #fff;
}
:global(html[data-theme='light']) .page-manual.is-executing .execution-note strong { color: #191a1f; }
:global(html[data-theme='light']) .page-manual.is-executing .execution-note p { color: #626875; }
:global(html[data-theme='light']) .page-manual.is-executing .execution-control--back {
  border-color: #d7d9e0;
  background: #fff;
  color: #252630;
}
:global(html[data-theme='light']) .page-manual.is-executing .execution-control--next {
  border-color: transparent;
  background: #9862f5;
  color: #120d1c;
}
:global(html[data-theme='light']) .page-manual.is-executing .execution-control--next:hover { background: #a77aff; }
@media (max-width: 640px) {
  :global(html[data-theme='light']) .page-manual.is-executing .execution-controls {
    background: linear-gradient(180deg, rgba(246,246,248,0), #f6f6f8 18%);
  }
}

@media (prefers-reduced-motion: reduce) { .execution-progress__fill, .execution-control { transition: none; } }

/* РЕЖИМ ЧТЕНИЯ                               */
/* ========================================== */
.manual-header {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.header-actions {
  display: flex;
  justify-content: space-between;
  gap: 8px;
}

.back-link {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  text-decoration: none;

  &:hover { color: var(--color-brand); }
}

.meta {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
  font-size: var(--text-sm);
  font-weight: var(--fw-medium);
  color: var(--color-brand);
}

.manual-title {
  font-size: var(--text-3xl);
  font-weight: var(--fw-bold);
  line-height: var(--leading-tight);
}

.manual-desc {
  font-size: var(--text-lg);
  color: var(--color-text-secondary);
}

.start-execution-btn {
  margin-top: var(--space-2);
}

.read-layout {
  display: grid;
  grid-template-columns: 1fr;
  gap: var(--space-6);

  @include lg-up {
    grid-template-columns: 1fr 300px;
  }
}

.read-main {
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
}

.section-title {
  font-size: var(--text-xl);
  font-weight: var(--fw-semibold);
  display: flex;
  align-items: center;
  gap: var(--space-2);
  margin-bottom: var(--space-4);

  i { color: var(--color-brand); }
}

/* Безопасность */
.safety-block {
  display: flex;
  background: var(--color-surface-secondary);
  border-radius: var(--radius-md);
  overflow: hidden;
}

.safety-accent {
  width: 4px;
  background: var(--color-brand);
  flex-shrink: 0;
}

.safety-content {
  padding: var(--space-4);
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  flex: 1;
}

.safety-row {
  display: flex;
  gap: var(--space-3);
  align-items: flex-start;

  > i {
    font-size: 16px;
    margin-top: 2px;
    flex-shrink: 0;
  }

  .text-info { color: var(--color-brand); }
  .text-danger { color: var(--color-danger); }
  .text-success { color: var(--color-success); }
}

.safety-label {
  display: block;
  font-size: var(--text-xs);
  font-weight: var(--fw-semibold);
  text-transform: uppercase;
  color: var(--color-text-tertiary);
  margin-bottom: 4px;
}

.safety-text {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  line-height: 1.5;
}

/* Инструменты */
.tools-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: var(--space-4);

  @include sm-up { grid-template-columns: 1fr 1fr; }
}
.tool-block {
  background: var(--color-surface-secondary);
  padding: var(--space-4);
  border-radius: var(--radius-md);

  h3 {
    font-size: var(--text-sm);
    font-weight: var(--fw-bold);
    margin-bottom: var(--space-2);
    color: var(--color-text-secondary);
    display: flex;
    align-items: center;
    gap: var(--space-2);
  }
  p { font-size: var(--text-base); }
}

/* Шаги (Чтение) */
.steps-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}
.step-card {
  display: flex;
  gap: var(--space-4);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  padding: var(--space-4);
}
.step-number {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: rgba(112, 0, 255, 0.15);
  color: var(--color-brand);
  font-weight: var(--fw-bold);
  flex-shrink: 0;
}
.step-content {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}
.step-title {
  font-size: var(--text-base);
  font-weight: var(--fw-semibold);
}
.step-image {
  max-width: 100%;
  border-radius: var(--radius-md);
  margin: var(--space-3) 0;
}
.step-alert {
  display: flex;
  align-items: flex-start;
  gap: var(--space-2);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  margin-top: var(--space-2);

  &.tip { background: var(--color-info-soft); color: var(--color-info-strong); }
  &.warning { background: var(--color-danger-soft); color: var(--color-danger-strong); }
}

/* Сайдбар (Чтение) */
.read-sidebar {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}
.sidebar-card {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  padding: var(--space-4);
}
.toc-list {
  list-style: none;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);

  li {
    display: flex;
    gap: var(--space-3);
    font-size: var(--text-sm);
    color: var(--color-text-secondary);
  }
}
.toc-num {
  color: var(--color-brand);
  font-weight: var(--fw-bold);
}
.info-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}
.info-row {
  display: flex;
  justify-content: space-between;
  font-size: var(--text-sm);
}
.info-label {
  color: var(--color-text-secondary);
  display: flex;
  align-items: center;
  gap: var(--space-2);

  i { width: 16px; text-align: center; }
}
.info-val {
  font-weight: var(--fw-medium);
}

/* Таймлайн Содержания */
.timeline-list {
  display: flex;
  flex-direction: column;
  position: relative;
  padding-left: 8px; /* Отступ для линии */
}

.timeline-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) 0;
  position: relative;
  z-index: 1;
}

.timeline-marker {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  border: 2px solid var(--color-text-tertiary);
  background: var(--color-surface);
  flex-shrink: 0;
  margin-left: 4px;
  transition: all 0.2s;
}

.timeline-text {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  line-height: 1.4;
}

/* Активный (первый) шаг */
.timeline-item.is-current {
  .timeline-marker {
    background: var(--color-brand);
    border-color: var(--color-brand);
    box-shadow: 0 0 0 3px rgba(112, 0, 255, 0.2);
    width: 10px;
    height: 10px;
    margin-left: 3px;
  }

  .timeline-text {
    color: var(--color-text);
    font-weight: var(--fw-medium);
  }
}

/* Общие стили Markdown */
.markdown-body {
  line-height: var(--leading-relaxed);
  :deep(p) { margin: 0 0 var(--space-2); &:last-child { margin-bottom: 0; } }
  :deep(ul), :deep(ol) { padding-left: var(--space-5); margin-bottom: var(--space-2); }
  :deep(code) { padding: 2px 6px; border-radius: var(--radius-sm); background: var(--color-surface-secondary); font-family: var(--font-mono); font-size: 0.9em; }
  :deep(pre) { padding: var(--space-3); border-radius: var(--radius-md); background: var(--color-surface-secondary); overflow-x: auto; margin-bottom: var(--space-3); code { padding: 0; background: none; } }
}

/* Обновлённый режим чтения */
.manual-topline {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
}
.manual-hero {
  position: relative;
  display: flex;
  align-items: center;
  min-height: 290px;
  padding: clamp(24px, 4vw, 48px);
  overflow: hidden;
  isolation: isolate;
  border: 1px solid color-mix(in srgb, var(--color-brand) 28%, var(--color-border));
  border-radius: var(--radius-xl);
  background: var(--color-surface);
}
.manual-hero__content { position: relative; z-index: 2; width: min(760px, 72%); }
.manual-meta { display: flex; align-items: center; flex-wrap: wrap; gap: var(--space-2); margin-bottom: var(--space-4); }
.hero-meta-item { display: inline-flex; align-items: center; gap: 7px; color: var(--color-text-secondary); font-size: var(--text-sm); }
.manual-title { max-width: 780px; margin: 0; color: var(--color-text); font-size: clamp(28px, 4vw, 42px); font-weight: var(--fw-bold); line-height: 1.12; letter-spacing: -.025em; }
.manual-desc { max-width: 700px; margin-top: var(--space-4); color: var(--color-text-secondary); font-size: var(--text-base); line-height: var(--leading-relaxed); }
.hero-hint { display: inline-flex; align-items: center; gap: var(--space-2); color: var(--color-text-tertiary); font-size: var(--text-sm); }
.read-layout { display: grid; grid-template-columns: minmax(0, 1fr) 300px; align-items: start; gap: var(--space-5); }
.read-main { display: flex; min-width: 0; flex-direction: column; gap: var(--space-6); }
.content-section { scroll-margin-top: 24px; }
.section-heading { display: flex; align-items: center; gap: var(--space-3); margin-bottom: var(--space-4); }
.section-heading--between { justify-content: space-between; }
.section-heading__main { display: flex; align-items: center; gap: var(--space-3); }
.section-heading__icon { display: grid; flex: 0 0 40px; width: 40px; height: 40px; place-items: center; border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface); color: var(--color-brand); }
.section-heading__icon--warning { color: var(--color-warning-strong); background: var(--color-warning-soft); border-color: transparent; }
.section-heading__icon--success { color: var(--color-success-strong); background: var(--color-success-soft); border-color: transparent; }
.section-title { margin: 0; color: var(--color-text); font-size: var(--text-lg); font-weight: var(--fw-bold); }
.section-caption { margin: 3px 0 0; color: var(--color-text-tertiary); font-size: var(--text-xs); line-height: var(--leading-base); }
.safety-list { display: flex; flex-direction: column; gap: var(--space-2); }
.safety-item { display: flex; align-items: flex-start; gap: var(--space-3); padding: var(--space-4); border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface); }
.safety-item > i { margin-top: 2px; }
.safety-item--info > i { color: var(--color-info); }
.safety-item--danger > i { color: var(--color-danger); }
.safety-item--success > i { color: var(--color-success); }
.safety-label { display: block; margin-bottom: 4px; color: var(--color-text); font-size: var(--text-sm); font-weight: var(--fw-semibold); }
.safety-item p, .resource-card p { margin: 0; color: var(--color-text-secondary); font-size: var(--text-sm); line-height: var(--leading-relaxed); }
.tools-grid, .details-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--space-3); }
.resource-card, .detail-tile { min-width: 0; padding: var(--space-4); border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface); }
.resource-card__title { display: flex; align-items: center; gap: var(--space-2); margin-bottom: var(--space-2); color: var(--color-text); font-size: var(--text-sm); font-weight: var(--fw-semibold); }
.resource-card__title i { color: var(--color-brand); }
.detail-tile { display: flex; flex-direction: column; gap: var(--space-2); }
.detail-tile__label { color: var(--color-text-tertiary); font-size: var(--text-xs); }
.detail-tile strong { color: var(--color-text); font-size: var(--text-base); }
.detail-tile--tip { flex-direction: row; align-items: flex-start; grid-column: 1 / -1; background: var(--color-info-soft); border-color: transparent; }
.detail-tile--tip i { color: var(--color-info-strong); margin-top: 3px; }
.detail-tile--tip p { margin: 0; color: var(--color-info-strong); font-size: var(--text-sm); line-height: var(--leading-relaxed); }
.steps-list { display: flex; flex-direction: column; gap: var(--space-3); }
.step-card { display: flex; gap: var(--space-3); padding: var(--space-4); border: 1px solid var(--color-border); border-radius: var(--radius-lg); background: var(--color-surface); }
.step-card__rail { display: flex; flex: 0 0 34px; flex-direction: column; align-items: center; }
.step-number { display: grid; width: 32px; height: 32px; place-items: center; border: 1px solid color-mix(in srgb, var(--color-brand) 25%, var(--color-border)); border-radius: 50%; background: var(--color-brand-soft); color: var(--color-brand); font-size: var(--text-sm); font-weight: var(--fw-bold); }
.step-rail-line { width: 1px; flex: 1; min-height: 18px; margin-top: 8px; background: var(--color-border); }
.step-card:last-child .step-rail-line { display: none; }
.step-content { display: flex; min-width: 0; flex: 1; flex-direction: column; gap: var(--space-2); padding-top: 5px; }
.step-title { margin: 0; color: var(--color-text); font-size: var(--text-base); font-weight: var(--fw-semibold); }
.step-text { color: var(--color-text-secondary); font-size: var(--text-sm); line-height: var(--leading-relaxed); }
.step-image { display: block; max-width: min(100%, 680px); max-height: 440px; object-fit: contain; border: 1px solid var(--color-border); border-radius: var(--radius-md); margin-top: var(--space-2); }
.step-alert, .step-result { display: flex; align-items: flex-start; gap: var(--space-2); padding: var(--space-3); border-radius: var(--radius-md); font-size: var(--text-sm); line-height: var(--leading-relaxed); }
.step-alert.tip { background: var(--color-info-soft); color: var(--color-info-strong); }
.step-alert.warning { background: var(--color-danger-soft); color: var(--color-danger-strong); }
.step-result { background: var(--color-success-soft); color: var(--color-success-strong); }
.step-result > i { margin-top: 3px; }
.step-result p { margin: 3px 0 0; }
.specs-table { overflow: hidden; border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface); }
.spec-row { display: flex; justify-content: space-between; gap: var(--space-4); padding: var(--space-3) var(--space-4); border-bottom: 1px solid var(--color-border-light); font-size: var(--text-sm); }
.spec-row:last-child { border-bottom: 0; }
.spec-row span { color: var(--color-text-secondary); }
.spec-row strong { color: var(--color-text); text-align: right; overflow-wrap: anywhere; }
.aftercare-card { padding: var(--space-4); border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface); color: var(--color-text-secondary); }
.source-list { display: flex; flex-direction: column; gap: var(--space-2); margin: 0; padding: 0; list-style: none; }
.source-list li { display: flex; align-items: center; gap: var(--space-2); padding: var(--space-3); border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface); font-size: var(--text-sm); }
.source-list i { color: var(--color-brand); }
.source-list a { color: var(--color-text); text-decoration: none; }
.source-list a:hover { color: var(--color-brand); }
.read-sidebar { min-width: 0; }
.sidebar-card { padding: var(--space-4); border: 1px solid var(--color-border); border-radius: var(--radius-lg); background: var(--color-surface); }
.sidebar-card--sticky { position: sticky; top: 24px; }
.sidebar-title { margin: 0 0 var(--space-3); color: var(--color-text); font-size: var(--text-base); font-weight: var(--fw-bold); }
.info-list { display: flex; flex-direction: column; gap: var(--space-3); }
.info-row { display: flex; justify-content: space-between; gap: var(--space-3); font-size: var(--text-xs); }
.info-label { display: inline-flex; align-items: center; gap: var(--space-2); color: var(--color-text-secondary); }
.info-label i { width: 14px; color: var(--color-text-tertiary); text-align: center; }
.info-val { max-width: 55%; color: var(--color-text); font-weight: var(--fw-semibold); text-align: right; overflow-wrap: anywhere; }
.sidebar-divider { height: 1px; margin: var(--space-4) 0; background: var(--color-border); }
.toc-list { display: flex; flex-direction: column; gap: 3px; margin-bottom: var(--space-4); }
.toc-list a { display: flex; align-items: flex-start; gap: var(--space-2); padding: var(--space-2); border-radius: var(--radius-sm); color: var(--color-text-secondary); font-size: var(--text-xs); line-height: 1.4; text-decoration: none; }
.toc-list a:hover { background: var(--color-surface-secondary); color: var(--color-brand); }
.toc-list a span { color: var(--color-brand); font-weight: var(--fw-bold); font-variant-numeric: tabular-nums; }
.markdown-body { color: inherit; }
.markdown-body :deep(p) { margin: 0 0 var(--space-2); }
.markdown-body :deep(p:last-child) { margin-bottom: 0; }
.markdown-body :deep(ul), .markdown-body :deep(ol) { padding-left: var(--space-5); margin: var(--space-2) 0; }
.markdown-body :deep(h2), .markdown-body :deep(h3) { margin: var(--space-3) 0 var(--space-2); color: var(--color-text); }
.markdown-body :deep(a) { color: var(--color-brand); }
@media (max-width: 1100px) {
  .read-layout { grid-template-columns: minmax(0, 1fr) 270px; }
  .manual-hero__visual { right: 2%; opacity: .7; }
}
@media (max-width: 900px) {
  .read-layout { grid-template-columns: 1fr; }
  .read-sidebar { order: -1; }
  .sidebar-card--sticky { position: static; }
  .toc-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 640px) {
  .manual-topline { align-items: flex-start; }
  .manual-hero { min-height: 0; padding: var(--space-4); }
  .manual-hero__content { width: 100%; }
  .manual-hero__visual { display: none; }
  .manual-title { font-size: var(--text-2xl); }
  .manual-desc { font-size: var(--text-sm); }
  .hero-actions { align-items: flex-start; flex-direction: column; gap: var(--space-2); }
  .tools-grid, .details-grid { grid-template-columns: 1fr; }
  .step-card { gap: var(--space-2); padding: var(--space-3); }
  .step-card__rail { flex-basis: 28px; }
  .step-number { width: 28px; height: 28px; }
  .toc-list { grid-template-columns: 1fr; }
  .spec-row { flex-direction: column; gap: 4px; }
  .spec-row strong { text-align: left; }
}


/* Editorial manual reading layout */
.manual-topline { display:flex; align-items:center; justify-content:space-between; gap:var(--space-3); }
.read-layout { display:grid; grid-template-columns:minmax(0, 1fr) 276px; align-items:start; gap:var(--space-6); }
.read-main { display:flex; min-width:0; flex-direction:column; gap:var(--space-5); }
.manual-hero { display:flex; flex-direction:column; align-items:flex-start; min-height:0; padding:var(--space-2) var(--space-1) var(--space-1); border:0; border-radius:0; background:transparent; overflow:visible; }
.manual-meta { display:flex; flex-wrap:wrap; align-items:center; gap:var(--space-2); margin:0 0 var(--space-4); }
.hero-meta-item { display:inline-flex; align-items:center; gap:7px; color:var(--color-text-secondary); font-size:var(--text-sm); }
.manual-title { max-width:900px; margin:0; color:var(--color-text); font-size:clamp(28px,3.2vw,40px); font-weight:var(--fw-bold); line-height:1.12; letter-spacing:-.025em; }
.manual-desc { max-width:760px; margin-top:var(--space-3); color:var(--color-text-secondary); font-size:var(--text-sm); line-height:var(--leading-relaxed); }
.manual-start-btn { margin-top:var(--space-4); }
.read-sidebar { min-width:0; }
.sidebar-card { padding:var(--space-4); border:1px solid var(--color-border); border-radius:var(--radius-lg); background:var(--color-surface); }
.sidebar-card--sticky { position:sticky; top:24px; }
.sidebar-title { display:flex; align-items:center; gap:var(--space-2); margin:0 0 var(--space-3); color:var(--color-text); font-size:var(--text-base); font-weight:var(--fw-bold); }
.sidebar-title i { color:var(--color-text-secondary); }
.info-list { display:flex; flex-direction:column; gap:0; }
.info-row { display:flex; align-items:center; justify-content:space-between; gap:var(--space-3); padding:var(--space-2) 0; border-bottom:1px solid var(--color-border-light); font-size:var(--text-xs); }
.info-row:last-child { border-bottom:0; }
.info-label { display:inline-flex; align-items:center; gap:var(--space-2); color:var(--color-text-secondary); }
.info-label i { width:15px; color:var(--color-text-tertiary); text-align:center; }
.info-val { max-width:58%; color:var(--color-text); font-weight:var(--fw-semibold); text-align:right; overflow-wrap:anywhere; }
.sidebar-divider { height:1px; margin:var(--space-4) 0; background:var(--color-border); }
.toc-list { display:flex; flex-direction:column; gap:3px; margin:0 0 var(--space-4); }
.toc-list a { display:flex; align-items:center; gap:var(--space-2); padding:var(--space-2); border-radius:var(--radius-sm); color:var(--color-text-secondary); font-size:var(--text-xs); line-height:1.4; text-decoration:none; transition:background var(--transition-fast),color var(--transition-fast); }
.toc-list a i { width:14px; color:var(--color-text-tertiary); }
.toc-list a:hover { background:var(--color-brand-soft); color:var(--color-brand); }
.content-section { min-width:0; scroll-margin-top:24px; }
.section-heading { display:flex; align-items:center; gap:var(--space-3); margin-bottom:var(--space-3); }
.section-heading--between { justify-content:space-between; }
.section-heading__main { display:flex; align-items:center; gap:var(--space-3); min-width:0; }
.section-heading__icon { display:grid; flex:0 0 32px; width:32px; height:32px; place-items:center; border-radius:var(--radius-sm); background:var(--color-brand-soft); color:var(--color-brand); }
.section-heading__icon--warning { background:var(--color-warning-soft); color:var(--color-warning-strong); }
.section-heading__icon--success { background:var(--color-success-soft); color:var(--color-success-strong); }
.section-title { margin:0; color:var(--color-text); font-size:var(--text-lg); font-weight:var(--fw-bold); }
.section-caption { margin:3px 0 0; color:var(--color-text-tertiary); font-size:var(--text-xs); line-height:var(--leading-base); }
.tools-grid,.details-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:var(--space-3); }
.resource-card,.detail-tile { min-width:0; padding:var(--space-4); border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface); }
.resource-card__title { display:flex; align-items:center; gap:var(--space-2); margin-bottom:var(--space-2); color:var(--color-text); font-size:var(--text-sm); font-weight:var(--fw-semibold); }
.resource-card__title i { color:var(--color-brand); }
.resource-card p,.safety-item p { margin:0; color:var(--color-text-secondary); font-size:var(--text-xs); line-height:var(--leading-relaxed); }
.safety-list { display:flex; flex-direction:column; gap:var(--space-2); }
.safety-item { display:flex; align-items:flex-start; gap:var(--space-3); padding:var(--space-3) var(--space-4); border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface); }
.safety-item>i { margin-top:2px; }
.safety-item--danger { background:var(--color-warning-soft); border-color:color-mix(in srgb,var(--color-warning-strong) 18%,var(--color-border)); }
.safety-item--danger>i { color:var(--color-warning-strong); }
.safety-item--info>i { color:var(--color-info); }
.safety-item--success>i { color:var(--color-success); }
.safety-label { display:block; margin-bottom:4px; color:var(--color-text); font-size:var(--text-xs); font-weight:var(--fw-semibold); }
.details-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
.detail-tile { display:flex; flex-direction:column; gap:var(--space-2); }
.detail-tile__label { color:var(--color-text-tertiary); font-size:var(--text-xs); }
.detail-tile strong { color:var(--color-text); font-size:var(--text-sm); }
.detail-tile--tip { flex-direction:row; align-items:flex-start; grid-column:1/-1; background:var(--color-info-soft); border-color:transparent; }
.detail-tile--tip i { color:var(--color-info-strong); margin-top:3px; }
.detail-tile--tip p { margin:0; color:var(--color-info-strong); font-size:var(--text-sm); line-height:var(--leading-relaxed); }
.steps-list { display:flex; flex-direction:column; gap:var(--space-2); }
.step-card { display:flex; gap:var(--space-3); padding:var(--space-3) var(--space-4); border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface); }
.step-card__rail { display:flex; flex:0 0 32px; flex-direction:column; align-items:center; }
.step-number { display:grid; width:30px; height:30px; place-items:center; border:0; border-radius:50%; background:var(--color-brand-soft); color:var(--color-brand); font-size:var(--text-sm); font-weight:var(--fw-bold); }
.step-rail-line { width:1px; flex:1; min-height:16px; margin-top:7px; background:var(--color-border); }
.step-card:last-child .step-rail-line { display:none; }
.step-content { display:flex; min-width:0; flex:1; flex-direction:column; gap:var(--space-2); padding-top:4px; }
.step-title { margin:0; color:var(--color-text); font-size:var(--text-sm); font-weight:var(--fw-semibold); }
.step-text { color:var(--color-text-secondary); font-size:var(--text-sm); line-height:var(--leading-relaxed); }
.step-image { display:block; max-width:min(100%,560px); max-height:360px; object-fit:contain; margin-top:var(--space-2); border:1px solid var(--color-border); border-radius:var(--radius-md); }
.step-alert,.step-result { display:flex; align-items:flex-start; gap:var(--space-2); padding:var(--space-3); border-radius:var(--radius-md); font-size:var(--text-sm); line-height:var(--leading-relaxed); }
.step-alert.tip { background:var(--color-info-soft); color:var(--color-info-strong); }
.step-alert.warning { background:var(--color-danger-soft); color:var(--color-danger-strong); }
.step-result { background:var(--color-success-soft); color:var(--color-success-strong); }
.step-result>i { margin-top:3px; }
.step-result p { margin:3px 0 0; }
.specs-table,.aftercare-card { overflow:hidden; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface); }
.spec-row { display:flex; justify-content:space-between; gap:var(--space-4); padding:var(--space-3) var(--space-4); border-bottom:1px solid var(--color-border-light); font-size:var(--text-sm); }
.spec-row:last-child { border-bottom:0; }
.spec-row span { color:var(--color-text-secondary); }
.spec-row strong { color:var(--color-text); text-align:right; overflow-wrap:anywhere; }
.aftercare-card { padding:var(--space-4); color:var(--color-text-secondary); }
.source-list { display:flex; flex-direction:column; gap:var(--space-2); margin:0; padding:0; list-style:none; }
.source-list li { display:flex; align-items:center; gap:var(--space-2); padding:var(--space-3); border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface); font-size:var(--text-sm); }
.source-list i { color:var(--color-brand); }
.source-list a { color:var(--color-text); text-decoration:none; }
.source-list a:hover { color:var(--color-brand); }
@media (max-width:1100px) { .read-layout { grid-template-columns:minmax(0,1fr) 260px; gap:var(--space-4); } }
@media (max-width:900px) {
  .read-layout { grid-template-columns:minmax(0,1fr); }
  .read-sidebar { order:-1; }
  .sidebar-card--sticky { position:static; }
  .toc-list { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); }
}
@media (max-width:640px) {
  .manual-topline { align-items:center; }
  .manual-hero { padding:0; }
  .manual-title { font-size:var(--text-2xl); }
  .manual-desc { font-size:var(--text-sm); }
  .manual-start-btn { width:100%; }
  .tools-grid,.details-grid { grid-template-columns:minmax(0,1fr); }
  .step-card { gap:var(--space-2); padding:var(--space-3); }
  .step-card__rail { flex-basis:28px; }
  .step-number { width:28px; height:28px; }
  .toc-list { grid-template-columns:minmax(0,1fr); }
  .spec-row { flex-direction:column; gap:4px; }
  .spec-row strong { text-align:left; }
}
</style>
