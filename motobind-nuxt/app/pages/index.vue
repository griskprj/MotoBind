<script setup lang="ts">
import { ref, onMounted } from 'vue'
definePageMeta({ layout: 'landing' })

const auth = useAuthStore()
const { resolvedTheme, toggleTheme } = useTheme()

const ctaLink = computed(() => auth.isAuthenticated ? '/garage' : '/login')

// Плавное появление при скролле
const observer = ref<IntersectionObserver | null>(null)
const animatedElements = ref<HTMLElement[]>([])

onMounted(() => {
  // Настраиваем IntersectionObserver для анимаций
  observer.value = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-visible')
        observer.value?.unobserve(entry.target)
      }
    })
  }, { threshold: 0.1, rootMargin: '0px 0px -50px 0px' })

  // Находим все элементы с классом .reveal и подписываемся
  document.querySelectorAll('.reveal').forEach((el) => {
    observer.value?.observe(el)
  })
})

onBeforeUnmount(() => {
  observer.value?.disconnect()
})
</script>

<template>
  <div class="landing">
    <header class="landing-header">
      <div class="container header-inner">
        <NuxtLink to="/" class="wordmark" aria-label="MotoBind">
          <span class="wordmark-mark">／</span><span>Moto</span><span class="wordmark-accent">Bind</span>
        </NuxtLink>

        <nav class="main-nav" aria-label="Основная навигация">
          <a href="#features">Возможности</a>
          <a href="#interface">Приложение</a>
          <a href="#community">Сообщество</a>
          <a href="#telegram">Telegram</a>
        </nav>

        <div class="header-actions">
          <NuxtLink v-if="!auth.isAuthenticated" to="/login" class="login-link">Войти</NuxtLink>
          <BaseButton :to="ctaLink" variant="primary" size="sm">
            {{ auth.isAuthenticated ? 'В гараж' : 'Начать' }}
          </BaseButton>
          <button class="theme-toggle" @click="toggleTheme" :aria-label="resolvedTheme === 'dark' ? 'Светлая тема' : 'Тёмная тема'">
            <i :class="resolvedTheme === 'dark' ? 'fa-solid fa-sun' : 'fa-solid fa-moon'"></i>
          </button>
        </div>
      </div>
    </header>

    <main>
      <section class="hero">
        <div class="container">
          <div class="hero-grid">
            <div class="hero-copy">
              <p class="eyebrow"><span class="eyebrow-slash">／</span> СЕРВИС ДЛЯ МОТОЦИКЛИСТОВ</p>
              <h1 class="hero-title">
                ВСЁ ДЛЯ ВАШЕГО<br />
                <span class="hero-title-accent">МОТОЦИКЛА</span><br />
                В ОДНОМ МЕСТЕ
              </h1>
              <p class="hero-description">
                Обслуживание, история работ, мануалы и полезные материалы —
                всё, что нужно для вашего мотоцикла.
              </p>
              <div class="hero-actions">
                <BaseButton :to="ctaLink" variant="primary" size="lg">
                  Начать бесплатно
                  <template #icon><i class="fa-solid fa-arrow-right"></i></template>
                </BaseButton>
                <BaseButton to="/manuals" variant="secondary" size="lg">Смотреть мануалы</BaseButton>
              </div>
              <p class="hero-note">БАЗОВЫЕ ВОЗМОЖНОСТИ БЕСПЛАТНО <span>／</span> БЕЗ ПОДПИСКИ</p>
            </div>

            <div class="hero-visual">
              <img src="/hero-moto.webp" alt="Мотоцикл — главный образ MotoBind" class="hero-image" />
              <div class="visual-caption"><span>01</span> МОТОЦИКЛИЗМ — ЭТО ВНИМАНИЕ К ДЕТАЛЯМ</div>
            </div>
          </div>

          <div class="feature-strip" id="features">
            <NuxtLink to="/garage" class="strip-item">
              <span class="strip-number">01</span><span class="strip-title">ГАРАЖ</span>
              <span class="strip-description">Мотоциклы и история</span><i class="fa-solid fa-arrow-up-right-from-square"></i>
            </NuxtLink>
            <NuxtLink to="/maintenance" class="strip-item">
              <span class="strip-number">02</span><span class="strip-title">ОБСЛУЖИВАНИЕ</span>
              <span class="strip-description">Планирование и контроль ТО</span><i class="fa-solid fa-arrow-up-right-from-square"></i>
            </NuxtLink>
            <NuxtLink to="/manuals" class="strip-item">
              <span class="strip-number">03</span><span class="strip-title">МАНУАЛЫ</span>
              <span class="strip-description">Инструкции по ремонту</span><i class="fa-solid fa-arrow-up-right-from-square"></i>
            </NuxtLink>
            <NuxtLink to="/training" class="strip-item">
              <span class="strip-number">04</span><span class="strip-title">ОБУЧЕНИЕ</span>
              <span class="strip-description">Курсы и статьи</span><i class="fa-solid fa-arrow-up-right-from-square"></i>
            </NuxtLink>
          </div>
        </div>
      </section>

      <section class="editorial-section" id="interface">
        <div class="container split-grid">
          <div class="section-copy">
            <p class="eyebrow"><span class="eyebrow-slash">／</span> УДОБНЫЙ ИНТЕРФЕЙС</p>
            <h2>ПРОДУМАНО<br />ДЛЯ МОТОЦИКЛИСТОВ</h2>
            <p>Понятная навигация и нужная информация под рукой. Следите за состоянием техники, фиксируйте работы и возвращайтесь к истории в любой момент.</p>
            <NuxtLink to="/garage" class="text-link">ОТКРЫТЬ ГАРАЖ <span>↗</span></NuxtLink>
          </div>
          <div class="image-frame app-frame">
            <img src="/app-mockup.webp" alt="Интерфейс MotoBind на смартфонах" class="content-image" />
          </div>
        </div>
      </section>

      <section class="catalog-section">
        <div class="container split-grid split-reverse">
          <div class="image-frame catalog-frame">
            <img src="/app-mockup-catalog.webp" alt="Каталог технических мануалов MotoBind" class="content-image" />
          </div>
          <div class="section-copy">
            <p class="eyebrow"><span class="eyebrow-slash">／</span> БАЗА ЗНАНИЙ</p>
            <h2>МЕНЬШЕ ПОИСКА.<br />БОЛЬШЕ ДЕЛА.</h2>
            <p>Готовые инструкции по обслуживанию и ремонту мотоциклов для разных моделей — от простых операций до сложных работ.</p>
            <NuxtLink to="/manuals" class="text-link">СМОТРЕТЬ МАНУАЛЫ <span>↗</span></NuxtLink>
          </div>
        </div>
      </section>

      <section class="steps-section">
        <div class="container">
          <div class="section-heading">
            <p class="eyebrow"><span class="eyebrow-slash">／</span> КАК ЭТО РАБОТАЕТ</p>
            <h2>ТРИ ШАГА ДО ПОРЯДКА<br />В ВАШЕМ ГАРАЖЕ</h2>
          </div>
          <div class="steps-list">
            <article class="step">
              <span class="step-index">01</span>
              <div><h3>Создайте гараж</h3><p>Добавьте мотоцикл и сохраните его основные характеристики.</p></div>
              <i class="fa-solid fa-arrow-right"></i>
            </article>
            <article class="step">
              <span class="step-index">02</span>
              <div><h3>Ведите обслуживание</h3><p>Планируйте ТО, фиксируйте работы и контролируйте состояние.</p></div>
              <i class="fa-solid fa-arrow-right"></i>
            </article>
            <article class="step">
              <span class="step-index">03</span>
              <div><h3>Используйте мануалы</h3><p>Находите проверенные инструкции и сохраняйте полезные материалы.</p></div>
              <i class="fa-solid fa-arrow-right"></i>
            </article>
          </div>
        </div>
      </section>

      <section class="community-section" id="community">
        <div class="container community-grid">
          <div class="community-image image-frame">
            <img src="/riders.webp" alt="Мотоциклисты на совместной поездке" class="content-image" />
          </div>
          <div class="community-copy">
            <p class="eyebrow"><span class="eyebrow-slash">／</span> НАША ФИЛОСОФИЯ</p>
            <h2>СОЗДАН<br />МОТОЦИКЛИСТАМИ<br /><span>ДЛЯ МОТОЦИКЛИСТОВ</span></h2>
            <p class="community-description">MotoBind создан, чтобы уход за мотоциклом был понятным и организованным. Один инструмент для тех, кто ценит свою технику и время.</p>
            <div class="principles">
              <div><strong>БЕЗ РИСКОВ</strong><span>История и состояние техники под контролем</span></div>
              <div><strong>РАБОТАЕТ БЫСТРО</strong><span>Удобно на любом устройстве</span></div>
              <div><strong>РАЗВИВАЕТСЯ</strong><span>Новые функции и улучшения</span></div>
              <div><strong>ВАШИ ДАННЫЕ — ВАШИ</strong><span>Контроль над своей информацией</span></div>
            </div>
          </div>
        </div>
      </section>

      <section class="telegram-section" id="telegram">
        <div class="container telegram-grid">
          <div class="telegram-mark" aria-hidden="true"><i class="fa-brands fa-telegram"></i></div>
          <div class="telegram-copy">
            <p class="eyebrow"><span class="eyebrow-slash">／</span> TELEGRAM-КАНАЛ</p>
            <h2>MOTOBIND<br /><span>ВНЕ ДОРОГИ И ГАРАЖА</span></h2>
            <p>Полезные статьи, технические разборы, практические советы и новости проекта. Подписывайтесь, чтобы не пропускать новые материалы.</p>
          </div>
          <a class="telegram-link" href="https://t.me/MotoBind" target="_blank" rel="noopener noreferrer">
            <i class="fa-brands fa-telegram"></i> ПЕРЕЙТИ В КАНАЛ <span>↗</span>
          </a>
        </div>
      </section>

      <section class="pricing-section">
        <div class="container pricing-grid">
          <div class="pricing-copy">
            <p class="eyebrow"><span class="eyebrow-slash">／</span> ПРОСТО И ПРОЗРАЧНО</p>
            <h2>БЕСПЛАТНО<br />ДЛЯ КАЖДОГО.</h2>
            <p>Основной функционал MotoBind доступен бесплатно. Если понадобится больше места для мотоциклов, можно приобрести дополнительный слот — без подписки и скрытых списаний.</p>
          </div>
          <div class="pricing-card">
            <span class="pricing-label">ДОПОЛНИТЕЛЬНОЕ МЕСТО</span>
            <div class="pricing-price">49 <small>₽</small></div>
            <p>Разовый платёж за один дополнительный мотоцикл в гараже.</p>
            <ul>
              <li>+1 мотоцикл в гараже</li><li>Закрепляется за аккаунтом</li><li>Действует бессрочно</li>
            </ul>
            <BaseButton :to="ctaLink" variant="primary" size="lg" class="pricing-button">Купить место</BaseButton>
            <small class="pricing-legal">Оплата через Robokassa. <NuxtLink to="/payment-info">Условия оплаты и возврата</NuxtLink>.</small>
          </div>
        </div>
      </section>

      <section class="final-section">
        <div class="container final-inner">
          <div>
            <p class="eyebrow"><span class="eyebrow-slash">／</span> НАЧНИТЕ СЕЙЧАС</p>
            <h2>ПОРА ЗАНЯТЬСЯ<br />СВОИМ МОТОЦИКЛОМ.</h2>
          </div>
          <BaseButton :to="ctaLink" variant="primary" size="lg">
            Начать бесплатно <template #icon><i class="fa-solid fa-arrow-right"></i></template>
          </BaseButton>
        </div>
      </section>
    </main>
  </div>
</template>

<style scoped lang="scss">
@use '~/assets/styles/breakpoints' as *;

.landing {
  --landing-ink: #f2f2f3;
  --landing-muted: #a4a6ad;
  --landing-line: #303238;
  --landing-purple: #927bff;
  background: #101114;
  color: var(--landing-ink);
  overflow: hidden;
  font-family: var(--font-sans, system-ui, sans-serif);
}

.container { width: min(100% - 64px, 1280px); margin-inline: auto; }
.landing-header {
  position: sticky; inset-block-start: 0; z-index: 20;
  background: rgb(16 17 20 / 96%); border-bottom: 1px solid var(--landing-line);
}
.header-inner { min-height: 76px; display: flex; align-items: center; justify-content: space-between; gap: 32px; }
.wordmark { display: inline-flex; align-items: center; color: #fff; text-decoration: none; font-size: 24px; font-weight: 850; letter-spacing: -1.2px; white-space: nowrap; }
.wordmark-mark { color: var(--landing-purple); margin-right: 7px; font-size: 28px; }
.wordmark-accent { color: var(--landing-purple); }
.main-nav, .header-actions { display: flex; align-items: center; gap: 28px; }
.main-nav a, .login-link { color: #c0c1c6; text-decoration: none; font-size: 13px; transition: color .18s ease; }
.main-nav a:hover, .login-link:hover { color: #fff; }
.header-actions { gap: 18px; }
.theme-toggle { width: 38px; height: 38px; border: 1px solid #3a3c43; border-radius: 50%; background: transparent; color: #e8e8eb; cursor: pointer; }
.theme-toggle:hover { border-color: var(--landing-purple); color: var(--landing-purple); }

.hero { padding: 82px 0 0; }
.hero-grid { display: grid; grid-template-columns: .9fr 1.1fr; gap: 58px; align-items: center; }
.hero-copy { padding-bottom: 32px; }
.eyebrow { margin: 0 0 24px; color: #d3d3d7; font-size: 11px; font-weight: 600; letter-spacing: .28em; line-height: 1.5; }
.eyebrow-slash { color: var(--landing-purple); font-size: 20px; font-weight: 900; margin-right: 7px; }
.hero-title, .section-copy h2, .section-heading h2, .community-copy h2, .telegram-copy h2, .pricing-copy h2, .final-inner h2 {
  margin: 0; color: #f5f5f6; font-size: clamp(42px, 5vw, 68px);
  line-height: .98; font-weight: 900; letter-spacing: -.045em; font-style: italic; text-transform: uppercase;
}
.hero-title-accent { color: var(--landing-purple); }
.hero-description { max-width: 470px; margin: 26px 0 28px; color: var(--landing-muted); font-size: 16px; line-height: 1.7; }
.hero-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; }
.hero-note { margin: 30px 0 0; color: #777a83; font-size: 10px; letter-spacing: .17em; }
.hero-note span { color: var(--landing-purple); padding-inline: 8px; }
.hero-visual { min-width: 0; }
.hero-image { display: block; width: 100%; aspect-ratio: 1.28 / 1; object-fit: cover; filter: grayscale(1) contrast(1.08); }
.visual-caption { display: flex; gap: 12px; align-items: center; border-bottom: 1px solid var(--landing-line); padding: 14px 0; color: #858891; font-size: 10px; letter-spacing: .16em; }
.visual-caption span { color: var(--landing-purple); }

.feature-strip { display: grid; grid-template-columns: repeat(4, 1fr); border-top: 1px solid var(--landing-line); border-bottom: 1px solid var(--landing-line); margin-top: 52px; }
.strip-item { display: grid; grid-template-columns: 35px 1fr 18px; grid-template-rows: auto auto; column-gap: 12px; align-items: center; padding: 24px 18px; min-width: 0; color: inherit; text-decoration: none; border-right: 1px solid var(--landing-line); transition: background .2s ease; }
.strip-item:first-child { border-left: 1px solid var(--landing-line); }
.strip-item:hover { background: #191b20; }
.strip-number { grid-row: 1 / 3; color: var(--landing-purple); font-size: 12px; font-weight: 700; }
.strip-title { color: #eeeef0; font-size: 12px; font-weight: 750; letter-spacing: .08em; }
.strip-description { color: #858891; font-size: 11px; margin-top: 5px; }
.strip-item i { grid-column: 3; grid-row: 1 / 3; color: #777a83; font-size: 11px; }

.editorial-section, .catalog-section, .steps-section, .community-section, .pricing-section { padding: 112px 0; }
.editorial-section, .community-section, .pricing-section { background: #14161a; }
.split-grid { display: grid; grid-template-columns: .78fr 1.22fr; gap: 74px; align-items: center; }
.split-reverse { grid-template-columns: 1.22fr .78fr; }
.section-copy h2 { font-size: clamp(34px, 3.8vw, 52px); }
.section-copy > p:not(.eyebrow) { max-width: 430px; margin: 24px 0; color: var(--landing-muted); font-size: 15px; line-height: 1.8; }
.text-link { display: inline-flex; gap: 14px; align-items: center; margin-top: 8px; color: #fff; font-size: 11px; font-weight: 750; letter-spacing: .12em; text-decoration: none; border-bottom: 1px solid var(--landing-purple); padding-bottom: 9px; }
.text-link span { color: var(--landing-purple); font-size: 18px; }
.image-frame { overflow: hidden; background: #17191e; }
.content-image { display: block; width: 100%; height: 100%; object-fit: cover; }
.app-frame, .catalog-frame { aspect-ratio: 1.45 / 1; }
.app-frame .content-image, .catalog-frame .content-image { object-fit: contain; }

.steps-section { border-top: 1px solid var(--landing-line); border-bottom: 1px solid var(--landing-line); }
.section-heading { margin-bottom: 46px; }
.section-heading .eyebrow { margin-bottom: 18px; }
.section-heading h2 { font-size: clamp(34px, 4vw, 50px); }
.steps-list { border-top: 1px solid var(--landing-line); }
.step { display: grid; grid-template-columns: 100px 1fr 30px; gap: 24px; align-items: center; padding: 28px 8px; border-bottom: 1px solid var(--landing-line); }
.step-index { color: var(--landing-purple); font-size: 28px; font-weight: 850; font-style: italic; }
.step h3 { margin: 0 0 7px; font-size: 19px; font-weight: 750; }
.step p { margin: 0; color: var(--landing-muted); font-size: 14px; }
.step > i { color: #777a83; transition: transform .18s ease, color .18s ease; }
.step:hover > i { transform: translateX(5px); color: var(--landing-purple); }

.community-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 76px; align-items: center; }
.community-image { aspect-ratio: 1.25 / 1; }
.community-image .content-image { filter: grayscale(1); }
.community-copy h2 { font-size: clamp(34px, 3.6vw, 49px); }
.community-copy h2 span, .telegram-copy h2 span { color: var(--landing-purple); }
.community-description { max-width: 510px; margin: 22px 0 30px; color: var(--landing-muted); font-size: 15px; line-height: 1.75; }
.principles { display: grid; grid-template-columns: 1fr 1fr; gap: 0 24px; border-top: 1px solid var(--landing-line); }
.principles > div { padding: 17px 0; border-bottom: 1px solid var(--landing-line); }
.principles strong { display: block; color: #eeeef0; font-size: 11px; letter-spacing: .07em; }
.principles span { display: block; margin-top: 7px; color: #858891; font-size: 12px; line-height: 1.5; }

.telegram-section { padding: 62px 0; border-top: 1px solid var(--landing-line); border-bottom: 1px solid var(--landing-line); }
.telegram-grid { display: grid; grid-template-columns: 100px 1fr auto; gap: 34px; align-items: center; }
.telegram-mark { width: 78px; height: 78px; display: grid; place-items: center; border: 1px solid #46404f; color: var(--landing-purple); font-size: 38px; }
.telegram-copy .eyebrow { margin-bottom: 12px; }
.telegram-copy h2 { font-size: clamp(30px, 3.2vw, 42px); }
.telegram-copy > p:last-child { max-width: 600px; margin: 13px 0 0; color: var(--landing-muted); font-size: 14px; line-height: 1.65; }
.telegram-link { display: inline-flex; align-items: center; gap: 12px; padding: 16px 21px; border: 1px solid var(--landing-purple); color: #fff; text-decoration: none; font-size: 11px; font-weight: 750; letter-spacing: .1em; white-space: nowrap; transition: background .2s ease, color .2s ease; }
.telegram-link i, .telegram-link span { color: var(--landing-purple); }
.telegram-link:hover { background: var(--landing-purple); color: #111; }
.telegram-link:hover i, .telegram-link:hover span { color: #111; }

.pricing-grid { display: grid; grid-template-columns: 1fr 430px; gap: 80px; align-items: center; }
.pricing-copy h2 { font-size: clamp(38px, 4.2vw, 56px); }
.pricing-copy > p:last-child { max-width: 590px; margin: 24px 0 0; color: var(--landing-muted); font-size: 15px; line-height: 1.8; }
.pricing-card { padding: 30px; border: 1px solid #41404b; background: #101114; }
.pricing-label { color: var(--landing-purple); font-size: 10px; font-weight: 750; letter-spacing: .18em; }
.pricing-price { margin-top: 16px; color: #fff; font-size: 60px; line-height: 1; font-weight: 850; letter-spacing: -.05em; }
.pricing-price small { font-size: 27px; color: #a5a6ad; }
.pricing-card > p { margin: 13px 0 22px; color: var(--landing-muted); font-size: 13px; }
.pricing-card ul { list-style: none; padding: 17px 0; margin: 0 0 20px; border-top: 1px solid var(--landing-line); border-bottom: 1px solid var(--landing-line); }
.pricing-card li { padding: 6px 0; color: #d1d2d6; font-size: 13px; }
.pricing-card li::before { content: '／'; margin-right: 9px; color: var(--landing-purple); }
.pricing-button { width: 100%; }
.pricing-legal { display: block; margin-top: 15px; color: #777a83; font-size: 10px; text-align: center; }
.pricing-legal a { color: #b7aaff; }

.final-section { padding: 86px 0; background: #0c0d10; border-top: 1px solid var(--landing-line); }
.final-inner { display: flex; justify-content: space-between; align-items: center; gap: 32px; }
.final-inner h2 { font-size: clamp(36px, 4vw, 54px); }

@media (max-width: 1050px) {
  .main-nav { gap: 16px; }
  .hero-grid { gap: 34px; }
  .split-grid, .split-reverse, .community-grid { gap: 42px; }
  .pricing-grid { grid-template-columns: 1fr 380px; gap: 40px; }
}
@media (max-width: 800px) {
  .container { width: min(100% - 40px, 620px); }
  .header-inner { min-height: 66px; }
  .main-nav { display: none; }
  .hero { padding-top: 58px; }
  .hero-grid, .split-grid, .split-reverse, .community-grid, .pricing-grid { grid-template-columns: 1fr; }
  .hero-copy { padding-bottom: 0; }
  .hero-title { font-size: clamp(38px, 9vw, 58px); }
  .hero-visual { margin-top: 14px; }
  .hero-image { aspect-ratio: 1.25 / 1; }
  .feature-strip { grid-template-columns: 1fr 1fr; margin-top: 38px; }
  .strip-item:nth-child(2) { border-right: 0; }
  .strip-item:nth-child(-n + 2) { border-bottom: 1px solid var(--landing-line); }
  .editorial-section, .catalog-section, .steps-section, .community-section, .pricing-section { padding: 72px 0; }
  .split-grid, .split-reverse { gap: 32px; }
  .split-reverse .section-copy { order: -1; }
  .app-frame, .catalog-frame { aspect-ratio: 1.2 / 1; }
  .community-grid { gap: 34px; }
  .telegram-grid { grid-template-columns: 64px 1fr; gap: 20px; }
  .telegram-mark { width: 58px; height: 58px; font-size: 29px; }
  .telegram-link { grid-column: 2; justify-self: start; }
  .pricing-grid { gap: 34px; }
  .pricing-card { max-width: 520px; }
}
@media (max-width: 520px) {
  .container { width: min(100% - 32px, 460px); }
  .wordmark { font-size: 21px; }
  .header-actions { gap: 10px; }
  .theme-toggle { width: 34px; height: 34px; }
  .hero { padding-top: 44px; }
  .eyebrow { font-size: 9px; letter-spacing: .2em; margin-bottom: 18px; }
  .hero-title { font-size: 38px; }
  .hero-description { font-size: 14px; margin: 19px 0 22px; }
  .hero-actions { align-items: stretch; flex-direction: column; }
  .hero-actions > * { width: 100%; }
  .hero-note { font-size: 8px; letter-spacing: .1em; }
  .feature-strip { grid-template-columns: 1fr; }
  .strip-item { border-left: 1px solid var(--landing-line); border-right: 1px solid var(--landing-line); border-bottom: 1px solid var(--landing-line); }
  .strip-item:last-child { border-bottom: 0; }
  .section-copy h2, .section-heading h2, .community-copy h2, .pricing-copy h2 { font-size: 34px; }
  .step { grid-template-columns: 54px 1fr 18px; gap: 14px; padding: 22px 0; }
  .step-index { font-size: 22px; }
  .step h3 { font-size: 16px; }
  .step p { font-size: 12px; line-height: 1.5; }
  .principles { grid-template-columns: 1fr; }
  .telegram-grid { grid-template-columns: 1fr; }
  .telegram-mark { width: 54px; height: 54px; }
  .telegram-link { grid-column: auto; }
  .pricing-card { padding: 24px 20px; }
  .final-inner { align-items: flex-start; flex-direction: column; }
  .final-inner h2 { font-size: 35px; }
  .final-section { padding: 66px 0; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { scroll-behavior: auto !important; transition-duration: .01ms !important; }
}
</style>
