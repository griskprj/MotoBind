<script setup lang="ts">
import { computed } from 'vue'
import garageOverview from '~/assets/images/motobind-garage-overview.webp'
import motorcyclePage from '~/assets/images/motobind-motorcycle-page.webp'
import maintenanceCenter from '~/assets/images/motobind-maintenance-center.webp'
import maintenancePlan from '~/assets/images/motobind-maintenance-plan.webp'
import manualsImage from '~/assets/images/motobind-manuals.webp'
import trainingImage from '~/assets/images/motobind-training.webp'

definePageMeta({ layout: 'landing' })

const auth = useAuthStore()
const { resolvedTheme, toggleTheme } = useTheme()
const ctaLink = computed(() => auth.isAuthenticated ? '/garage' : '/login')

const features = [
  {
    number: '01',
    title: 'Гараж и обслуживание',
    description: 'Храните информацию о своих мотоциклах, планируйте техническое обслуживание, фиксируйте работы и расходы.',
    image: '/hero-moto.webp',
    imageAlt: 'Мотоцикл на дороге',
    imagePosition: 'center 58%',
    href: '/garage',
    tag: 'ТВОЯ ТЕХНИКА',
  },
  {
    number: '02',
    title: 'Технические мануалы',
    description: 'Находите пошаговые инструкции по обслуживанию и ремонту мотоциклов с перечнем инструментов и материалов.',
    image: '/riders.webp',
    imageAlt: 'Мотоциклисты в поездке',
    imagePosition: 'center 52%',
    href: '/manuals',
    tag: 'ПОНЯТНЫЕ ИНСТРУКЦИИ',
  },
  {
    number: '03',
    title: 'Обучение',
    description: 'Изучайте устройство мотоцикла, дорожную безопасность и экипировку — от базовых знаний до практики.',
    image: '/hero-moto.webp',
    imageAlt: 'Мотоцикл на горной дороге',
    imagePosition: 'left 48%',
    href: '/training',
    tag: 'РАЗВИВАЙ НАВЫКИ',
  },
  {
    number: '04',
    title: 'MotoSocial',
    description: 'Делитесь опытом, публикуйте проекты, задавайте вопросы и находите единомышленников.',
    image: '/riders.webp',
    imageAlt: 'Компания мотоциклистов',
    imagePosition: 'right 55%',
    href: '/social',
    tag: 'СООБЩЕСТВО',
  },
]

const mockups = [
  {
    number: '01',
    title: 'Личный гараж',
    description: 'Все мотоциклы и основная информация в одном месте.',
    image: garageOverview,
    alt: 'Главная страница гаража MotoBind',
  },
  {
    number: '02',
    title: 'Страница мотоцикла',
    description: 'Пробег, состояние, история и расходы по конкретному мотоциклу.',
    image: motorcyclePage,
    alt: 'Подробная страница мотоцикла в MotoBind',
  },
  {
    number: '03',
    title: 'Центр обслуживания',
    description: 'Планируйте и фиксируйте все выполненные работы.',
    image: maintenanceCenter,
    alt: 'Центр обслуживания MotoBind',
  },
  {
    number: '04',
    title: 'План обслуживания',
    description: 'Следите за предстоящими работами и сроками ТО.',
    image: maintenancePlan,
    alt: 'План предстоящего обслуживания MotoBind',
  },
  {
    number: '05',
    title: 'Технические мануалы',
    description: 'Пошаговые руководства по ремонту и обслуживанию.',
    image: manualsImage,
    alt: 'Страница технического мануала MotoBind',
  },
  {
    number: '06',
    title: 'Обучение',
    description: 'Курсы и полезные материалы для мотоциклистов.',
    image: trainingImage,
    alt: 'Раздел обучения MotoBind',
  },
]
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
          <a href="#interface">Интерфейс</a>
          <a href="#telegram">Telegram</a>
          <NuxtLink to="/manuals">Мануалы</NuxtLink>
        </nav>

        <div class="header-actions">
          <NuxtLink v-if="!auth.isAuthenticated" to="/login" class="login-link">Войти</NuxtLink>
          <BaseButton :to="ctaLink" variant="primary" size="sm">
            {{ auth.isAuthenticated ? 'В гараж' : 'Начать' }}
          </BaseButton>
          <button
            class="theme-toggle"
            type="button"
            @click="toggleTheme"
            :aria-label="resolvedTheme === 'dark' ? 'Светлая тема' : 'Тёмная тема'"
          >
            <i :class="resolvedTheme === 'dark' ? 'fa-solid fa-moon' : 'fa-solid fa-sun'"></i>
          </button>
        </div>
      </div>
    </header>

    <main>
      <section class="hero">
        <div class="hero-backdrop" aria-hidden="true">
          <img src="/hero-moto.webp" alt="" class="hero-backdrop-image" />
        </div>
        <div class="hero-shade" aria-hidden="true"></div>

        <div class="container hero-content">
          <p class="eyebrow hero-eyebrow"><span></span> МОТОЦИКЛЕТНАЯ ЭНЦИКЛОПЕДИЯ И ИНСТРУМЕНТАРИЙ</p>
          <h1 class="hero-title">
            ТВОЙ МОТОЦИКЛ.<br />
            ПОД ТВОИМ <span>КОНТРОЛЕМ.</span>
          </h1>
          <p class="hero-description">
            Обслуживание, технические мануалы, обучение и сообщество —
            всё в одном месте.
          </p>
          <div class="hero-actions">
            <BaseButton :to="ctaLink" variant="primary" size="lg">
              <template #icon><i class="fa-solid fa-arrow-right"></i></template>
              Начать бесплатно
            </BaseButton>
            <NuxtLink to="/manuals" class="secondary-button">
              <i class="fa-solid fa-book-open"></i>
              Каталог мануалов
            </NuxtLink>
          </div>
          <a class="scroll-cue" href="#features">ЛИСТАЙТЕ ВНИЗ <i class="fa-solid fa-arrow-down"></i></a>
        </div>
      </section>

      <section class="features-section section-space" id="features">
        <div class="container">
          <div class="section-heading">
            <div>
              <p class="eyebrow">ВОЗМОЖНОСТИ</p>
              <h2>ВСЁ ДЛЯ ТВОЕГО<br /><span>МОТОЦИКЛА.</span></h2>
            </div>
            <p class="section-intro">Четыре направления MotoBind — чтобы держать под контролем технику, знания и всё, что связано с мотоциклом.</p>
          </div>

          <div class="feature-list">
            <article v-for="feature in features" :key="feature.number" class="feature-row">
              <NuxtLink :to="feature.href" class="feature-photo" :aria-label="feature.title">
                <img
                  :src="feature.image"
                  :alt="feature.imageAlt"
                  :style="{ objectPosition: feature.imagePosition }"
                  loading="lazy"
                />
                <span class="feature-photo-number">{{ feature.number }} / 04</span>
              </NuxtLink>
              <div class="feature-copy">
                <p class="feature-tag">{{ feature.tag }}</p>
                <h3>{{ feature.title }}</h3>
                <p>{{ feature.description }}</p>
                <NuxtLink :to="feature.href" class="feature-more">
                  Подробнее <i class="fa-solid fa-arrow-up-right-from-square"></i>
                </NuxtLink>
              </div>
            </article>
          </div>
        </div>
      </section>

      <section class="telegram-section" id="telegram">
        <div class="container">
          <div class="telegram-card">
            <div class="telegram-icon"><i class="fa-brands fa-telegram"></i></div>
            <div class="telegram-copy">
              <p class="eyebrow">TELEGRAM-КАНАЛ</p>
              <h2>MOTOBIND <span>ВНЕ ДОРОГИ И ГАРАЖА</span></h2>
              <p>Полезные статьи, технические разборы, практические советы и новости проекта. Подписывайтесь, чтобы не пропускать новые материалы.</p>
            </div>
            <a class="telegram-link" href="https://t.me/MotoBind" target="_blank" rel="noopener noreferrer">
              Перейти в канал <i class="fa-solid fa-arrow-up-right-from-square"></i>
            </a>
          </div>
        </div>
      </section>

      <section class="interface-section section-space" id="interface">
        <div class="container">
          <div class="section-heading interface-heading">
            <div>
              <p class="eyebrow">ИНТЕРФЕЙС MOTOBIND</p>
              <h2>ТВОЙ МОТОЦИКЛ.<br /><span>ВСЯ ИНФОРМАЦИЯ ПОД РУКОЙ.</span></h2>
            </div>
            <p class="section-intro">Посмотри, как устроен MotoBind. Все основные инструменты доступны с компьютера и смартфона.</p>
          </div>

          <div class="mockup-grid">
            <article v-for="mockup in mockups" :key="mockup.number" class="mockup-card">
              <div class="mockup-image">
                <img
                  :src="mockup.image"
                  :alt="mockup.alt"
                  loading="lazy"
                />
                <span class="mockup-index">{{ mockup.number }} / 06</span>
              </div>
              <div class="mockup-copy">
                <div>
                  <h3>{{ mockup.title }}</h3>
                  <p>{{ mockup.description }}</p>
                </div>
                <span class="mockup-arrow" aria-hidden="true">↗</span>
              </div>
            </article>
          </div>
        </div>
      </section>

      <section class="garage-slot-section">
        <div class="container">
          <div class="garage-slot-card">
            <div class="garage-slot-icon"><i class="fa-solid fa-layer-group"></i></div>
            <div class="garage-slot-copy">
              <p class="eyebrow">БОЛЬШЕ МЕСТА ДЛЯ ТЕХНИКИ</p>
              <h2>Дополнительное место в гараже</h2>
              <p>Добавьте ещё один мотоцикл в свой аккаунт. Без подписки, ежемесячных платежей и скрытых условий.</p>
            </div>
            <div class="garage-slot-buy">
              <p class="garage-slot-price">49 ₽ <span>навсегда</span></p>
              <BaseButton :to="ctaLink" variant="primary" size="lg">
                Добавить место <template #icon><i class="fa-solid fa-arrow-right"></i></template>
              </BaseButton>
            </div>
          </div>
        </div>
      </section>

      <section class="final-section">
        <div class="final-backdrop" aria-hidden="true">
          <img src="/riders.webp" alt="" />
        </div>
        <div class="container final-content">
          <p class="eyebrow">НАЧНИТЕ СЕЙЧАС</p>
          <h2>ВОЗЬМИТЕ МОТОЦИКЛ<br />ПОД СВОЙ <span>КОНТРОЛЬ.</span></h2>
          <BaseButton :to="ctaLink" variant="primary" size="lg">
            Начать бесплатно <template #icon><i class="fa-solid fa-arrow-right"></i></template>
          </BaseButton>
          <p class="final-slogan"><span></span> BIND YOUR MIND <span></span></p>
        </div>
      </section>
    </main>
  </div>
</template>

<style scoped lang="scss">
.landing {
  --landing-bg: #101114;
  --landing-panel: #17181d;
  --landing-panel-soft: #1c1d23;
  --landing-ink: #f5f4f7;
  --landing-muted: #a4a3ad;
  --landing-line: #303039;
  --landing-purple: #7000ff;
  background: var(--landing-bg);
  color: var(--landing-ink);
  overflow-x: clip;
  font-family: var(--font-sans, system-ui, sans-serif);
}

:global(html) { scroll-behavior: smooth; }
:global(#features), :global(#interface), :global(#telegram) { scroll-margin-top: 88px; }

.container { width: min(100% - 64px, 1240px); margin-inline: auto; }
.section-space { padding: 104px 0; }

.landing-header {
  position: sticky;
  inset-block-start: 0;
  z-index: 30;
  background: rgb(16 17 20 / 92%);
  border-bottom: 1px solid var(--landing-line);
  backdrop-filter: blur(16px);
}
.header-inner { min-height: 72px; display: flex; align-items: center; justify-content: space-between; gap: 28px; }
.wordmark { display: inline-flex; align-items: center; color: #fff; text-decoration: none; font-size: 23px; font-weight: 850; letter-spacing: -1.1px; white-space: nowrap; }
.wordmark-mark { color: var(--landing-purple); margin-right: 7px; font-size: 27px; }
.wordmark-accent { color: var(--landing-purple); }
.main-nav, .header-actions { display: flex; align-items: center; }
.main-nav { gap: 30px; }
.main-nav a, .login-link { color: #c4c2cb; text-decoration: none; font-size: 13px; transition: color .2s ease; }
.main-nav a:hover, .login-link:hover { color: #fff; }
.header-actions { gap: 17px; }
.theme-toggle { width: 38px; height: 38px; border: 1px solid #3b3944; border-radius: 50%; background: transparent; color: #e8e6ed; cursor: pointer; }
.theme-toggle:hover { border-color: var(--landing-purple); color: var(--landing-purple); }

.eyebrow { margin: 0 0 18px; color: #c4c0ce; font-size: 10px; font-weight: 700; letter-spacing: .2em; line-height: 1.5; }
.hero { position: relative; min-height: 650px; display: grid; place-items: center; isolation: isolate; overflow: hidden; text-align: center; }
.hero-backdrop, .hero-shade { position: absolute; z-index: -1; inset: 0; }
.hero-backdrop { overflow: hidden; }
.hero-backdrop-image { width: 100%; height: 100%; object-fit: cover; object-position: center 54%; filter: grayscale(1); opacity: .58; }
.hero-shade {
  background:
    linear-gradient(180deg, rgb(16 17 20 / 52%) 0%, rgb(16 17 20 / 34%) 42%, #101114 100%),
    radial-gradient(ellipse at center, rgb(16 17 20 / 12%) 0%, rgb(16 17 20 / 68%) 75%);
}
.hero-content { display: flex; flex-direction: column; align-items: center; padding: 84px 0 72px; }
.hero-eyebrow { display: flex; align-items: center; gap: 13px; margin-bottom: 25px; }
.hero-eyebrow span { width: 34px; height: 2px; background: var(--landing-purple); }
.hero-title { max-width: 1000px; margin: 0; font-size: clamp(48px, 7.3vw, 94px); font-weight: 900; line-height: .96; letter-spacing: -.065em; font-style: italic; text-wrap: balance; }
.hero-title span { color: var(--landing-purple); }
.hero-description { max-width: 560px; margin: 24px auto 30px; color: #d0ced5; font-size: 17px; line-height: 1.65; }
.hero-actions { display: flex; justify-content: center; align-items: center; gap: 14px; }
.secondary-button { min-height: 48px; display: inline-flex; align-items: center; justify-content: center; gap: 11px; padding: 0 22px; border: 1px solid #e1dfe7; border-radius: 8px; color: #f5f4f7; text-decoration: none; font-size: 14px; font-weight: 700; transition: border-color .2s ease, background .2s ease; }
.secondary-button:hover { border-color: var(--landing-purple); background: rgb(112 0 255 / 12%); }
.scroll-cue { display: inline-flex; align-items: center; gap: 10px; margin-top: 68px; color: #92909b; text-decoration: none; font-size: 9px; font-weight: 700; letter-spacing: .18em; }
.scroll-cue i { color: var(--landing-purple); }

.section-heading { display: flex; align-items: end; justify-content: space-between; gap: 48px; margin-bottom: 42px; }
.section-heading h2 { margin: 0; font-size: clamp(36px, 4.5vw, 58px); font-weight: 900; line-height: .98; letter-spacing: -.055em; font-style: italic; }
.section-heading h2 span { color: var(--landing-purple); }
.section-intro { max-width: 390px; margin: 0 0 5px; color: var(--landing-muted); font-size: 14px; line-height: 1.8; }

.feature-list { display: grid; gap: 18px; }
.feature-row { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); min-height: 220px; overflow: hidden; border: 1px solid var(--landing-line); border-radius: 14px; background: linear-gradient(110deg, #17181d, #141519); }
.feature-photo { position: relative; min-height: 220px; overflow: hidden; display: block; }
.feature-photo::after { content: ''; position: absolute; inset: 0; background: linear-gradient(90deg, transparent 55%, rgb(16 17 20 / 28%)); }
.feature-photo img { width: 100%; height: 100%; position: absolute; inset: 0; object-fit: cover; filter: grayscale(1); transition: transform .6s ease; }
.feature-row:hover .feature-photo img { transform: scale(1.045); }
.feature-photo-number { position: absolute; z-index: 1; left: 18px; bottom: 16px; padding: 7px 10px; border: 1px solid rgb(255 255 255 / 28%); background: rgb(10 10 12 / 65%); color: #f1eff5; font-size: 9px; font-weight: 700; letter-spacing: .13em; }
.feature-copy { display: flex; flex-direction: column; justify-content: center; align-items: flex-start; padding: 32px clamp(26px, 4vw, 58px); }
.feature-tag { margin: 0 0 12px; color: var(--landing-purple); font-size: 9px; font-weight: 800; letter-spacing: .17em; }
.feature-copy h3 { margin: 0 0 12px; color: #f4f2f7; font-size: clamp(23px, 2.2vw, 30px); font-weight: 800; letter-spacing: -.035em; }
.feature-copy > p:not(.feature-tag) { max-width: 470px; margin: 0; color: var(--landing-muted); font-size: 14px; line-height: 1.75; }
.feature-more { display: inline-flex; align-items: center; gap: 9px; margin-top: 22px; color: #e9e6ef; text-decoration: none; font-size: 11px; font-weight: 750; }
.feature-more i { color: var(--landing-purple); font-size: 10px; }
.feature-more:hover { color: #b98cff; }

.telegram-section { padding: 8px 0 100px; }
.telegram-card { position: relative; display: grid; grid-template-columns: 76px 1fr auto; gap: 26px; align-items: center; padding: 34px 38px; overflow: hidden; border: 1px solid #48316b; border-radius: 16px; background: radial-gradient(ellipse at 85% 50%, rgb(112 0 255 / 25%), transparent 48%), linear-gradient(110deg, #191620, #17151e); }
.telegram-card::after { content: ''; position: absolute; inset: 0; pointer-events: none; background: linear-gradient(90deg, transparent, rgb(112 0 255 / 7%)); }
.telegram-icon { width: 66px; height: 66px; display: grid; place-items: center; border-radius: 15px; background: #35166a; color: #d9c2ff; font-size: 34px; }
.telegram-copy, .telegram-link { position: relative; z-index: 1; }
.telegram-copy .eyebrow { margin-bottom: 8px; }
.telegram-copy h2 { margin: 0; font-size: clamp(22px, 2.5vw, 32px); font-weight: 850; letter-spacing: -.04em; }
.telegram-copy h2 span { color: #a96aff; }
.telegram-copy > p:last-child { max-width: 630px; margin: 10px 0 0; color: var(--landing-muted); font-size: 13px; line-height: 1.7; }
.telegram-link { display: inline-flex; align-items: center; gap: 12px; padding: 15px 19px; border: 1px solid #9a5aff; border-radius: 8px; color: #f7f4fb; text-decoration: none; font-size: 12px; font-weight: 750; white-space: nowrap; transition: background .2s ease; }
.telegram-link i { color: #b98cff; }
.telegram-link:hover { background: rgb(112 0 255 / 20%); }

.interface-section { padding-top: 20px; }
.interface-heading { margin-bottom: 38px; }
.mockup-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 22px; }
.mockup-card { min-width: 0; overflow: hidden; border: 1px solid #34313e; border-radius: 13px; background: #15151b; }
.mockup-image { position: relative; aspect-ratio: 1.55 / 1; overflow: hidden; background: #0c0c10; }
.mockup-image::after { content: ''; position: absolute; inset: 0; pointer-events: none; background: linear-gradient(180deg, transparent 72%, rgb(12 12 16 / 35%)); }
.mockup-image img { width: 100%; height: 100%; display: block; object-fit: cover; transition: transform .5s ease; }
.mockup-card:hover .mockup-image img { transform: scale(1.025); }
.mockup-index { position: absolute; z-index: 1; left: 15px; bottom: 14px; padding: 7px 9px; border: 1px solid rgb(255 255 255 / 24%); border-radius: 4px; background: rgb(9 9 12 / 75%); color: #eeeaf5; font-size: 9px; font-weight: 750; letter-spacing: .1em; }
.mockup-copy { display: flex; align-items: center; justify-content: space-between; gap: 20px; padding: 20px 22px 22px; }
.mockup-copy h3 { margin: 0 0 7px; font-size: 18px; font-weight: 800; }
.mockup-copy p { margin: 0; color: var(--landing-muted); font-size: 12px; line-height: 1.6; }
.mockup-arrow { color: #a96aff; font-size: 22px; }

.garage-slot-section { padding: 0 0 100px; }
.garage-slot-card { display: grid; grid-template-columns: 76px minmax(0, 1fr) minmax(220px, auto); align-items: center; gap: 28px; padding: 34px 38px; border: 1px solid #49346a; border-radius: 16px; background: linear-gradient(110deg, #1b1723, #17151c 70%); }
.garage-slot-icon { width: 66px; height: 66px; display: grid; place-items: center; border: 1px solid #7040a8; border-radius: 13px; color: #b783ff; font-size: 31px; }
.garage-slot-copy .eyebrow { margin-bottom: 8px; color: #a96aff; }
.garage-slot-copy h2 { margin: 0 0 9px; font-size: clamp(22px, 2.6vw, 31px); font-weight: 850; letter-spacing: -.04em; }
.garage-slot-copy > p:last-child { max-width: 620px; margin: 0; color: var(--landing-muted); font-size: 13px; line-height: 1.7; }
.garage-slot-buy { min-width: 225px; padding-left: 30px; border-left: 1px solid #4a4552; }
.garage-slot-price { margin: 0 0 13px; color: #fff; font-size: 35px; font-weight: 900; letter-spacing: -.05em; }
.garage-slot-price span { margin-left: 5px; color: #c4c0cb; font-size: 14px; font-weight: 500; letter-spacing: 0; }

.final-section { position: relative; min-height: 440px; display: grid; place-items: center; isolation: isolate; overflow: hidden; text-align: center; border-top: 1px solid var(--landing-line); }
.final-backdrop { position: absolute; z-index: -1; inset: 0; overflow: hidden; }
.final-backdrop img { width: 100%; height: 100%; object-fit: cover; object-position: center 48%; filter: grayscale(1); opacity: .22; }
.final-section::before { content: ''; position: absolute; z-index: -1; inset: 0; background: linear-gradient(180deg, #101114 0%, rgb(16 17 20 / 55%) 48%, #101114 100%); }
.final-content { display: flex; flex-direction: column; align-items: center; padding: 78px 0 60px; }
.final-content .eyebrow { margin-bottom: 18px; }
.final-content h2 { margin: 0 0 28px; font-size: clamp(37px, 5.5vw, 68px); font-weight: 900; font-style: italic; line-height: .98; letter-spacing: -.055em; }
.final-content h2 span { color: var(--landing-purple); }
.final-slogan { display: flex; align-items: center; gap: 20px; margin: 42px 0 0; color: #d3cedd; font-size: 12px; letter-spacing: .48em; }
.final-slogan span { width: 58px; height: 1px; background: #77717f; }

@media (max-width: 900px) {
  .container { width: min(100% - 44px, 760px); }
  .main-nav { gap: 17px; }
  .main-nav a { font-size: 12px; }
  .section-heading { align-items: flex-start; flex-direction: column; gap: 18px; }
  .section-intro { max-width: 600px; }
  .garage-slot-card { grid-template-columns: 64px minmax(0, 1fr); }
  .garage-slot-buy { grid-column: 2; min-width: 0; padding: 22px 0 0; border-left: 0; border-top: 1px solid #4a4552; }
}
@media (max-width: 640px) {
  .container { width: min(100% - 32px, 520px); }
  .section-space { padding: 72px 0; }
  .header-inner { min-height: 64px; }
  :global(#features), :global(#interface), :global(#telegram) { scroll-margin-top: 76px; }
  .main-nav { display: none; }
  .wordmark { font-size: 21px; }
  .header-actions { gap: 10px; }
  .theme-toggle { width: 34px; height: 34px; }
  .hero { min-height: 610px; }
  .hero-content { padding: 82px 0 54px; }
  .hero-eyebrow { justify-content: center; font-size: 8px; letter-spacing: .13em; }
  .hero-title { font-size: clamp(42px, 11vw, 64px); }
  .hero-description { max-width: 390px; margin: 20px auto 25px; font-size: 14px; }
  .hero-actions { width: 100%; flex-direction: column; align-items: stretch; }
  .hero-actions > * { width: 100%; min-width: 0; box-sizing: border-box; }
  .hero-actions :deep(a), .hero-actions :deep(button), .hero-actions .secondary-button {
    width: 100%;
    min-width: 0;
    box-sizing: border-box;
    justify-content: center;
  }
  .secondary-button { min-height: 46px; }
  .scroll-cue { margin-top: 48px; }
  .section-heading h2 { font-size: 36px; }
  .feature-row { grid-template-columns: 1fr; }
  .feature-photo { min-height: 190px; aspect-ratio: 1.8 / 1; }
  .feature-copy { padding: 24px 22px 26px; }
  .feature-copy h3 { font-size: 23px; }
  .feature-copy > p:not(.feature-tag) { font-size: 13px; }
  .telegram-section { padding: 0 0 72px; }
  .telegram-card { grid-template-columns: 54px 1fr; gap: 17px; padding: 24px 20px; }
  .telegram-icon { width: 52px; height: 52px; border-radius: 12px; font-size: 27px; }
  .telegram-copy h2 { font-size: 22px; line-height: 1.2; }
  .telegram-copy h2 span { display: block; }
  .telegram-copy > p:last-child { font-size: 12px; }
  .telegram-link { grid-column: 1 / -1; justify-self: start; }
  .interface-section { padding-top: 0; }
  .mockup-grid { grid-template-columns: 1fr; gap: 17px; }
  .mockup-image { aspect-ratio: 1.42 / 1; }
  .mockup-copy { padding: 17px 18px 19px; }
  .garage-slot-section { padding-bottom: 72px; }
  .garage-slot-card { grid-template-columns: 52px 1fr; gap: 17px; padding: 24px 20px; }
  .garage-slot-icon { width: 50px; height: 50px; font-size: 24px; }
  .garage-slot-copy h2 { font-size: 22px; }
  .garage-slot-copy > p:last-child { font-size: 12px; }
  .garage-slot-buy { grid-column: 1 / -1; padding-top: 19px; }
  .garage-slot-price { font-size: 31px; }
  .final-section { min-height: 390px; }
  .final-content { padding: 68px 0 48px; }
  .final-content h2 { font-size: clamp(34px, 9vw, 48px); }
  .final-slogan { gap: 12px; margin-top: 34px; font-size: 10px; letter-spacing: .32em; }
  .final-slogan span { width: 30px; }
}
@media (prefers-reduced-motion: reduce) {
  :global(html) { scroll-behavior: auto !important; }
  *, *::before, *::after { transition-duration: .01ms !important; }
}
</style>
