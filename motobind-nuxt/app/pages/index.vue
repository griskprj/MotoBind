<script setup lang="ts">
import { ref, onMounted } from 'vue'
definePageMeta({ layout: 'landing' })

const auth = useAuthStore()
const { resolvedTheme, toggleTheme } = useTheme()

const ctaLink = computed(() => auth.isAuthenticated ? '/garage' : '/login')

const observer = ref<IntersectionObserver | null>(null)
const animatedElements = ref<HTMLElement[]>([])

onMounted(() => {
  const elements = document.querySelectorAll<HTMLElement>('.reveal')

  // Content must remain visible if the observer API is unavailable or fails.
  if (typeof window.IntersectionObserver === 'undefined') {
    elements.forEach((el) => el.classList.add('is-visible'))
    return
  }

  try {
    observer.value = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible')
          observer.value?.unobserve(entry.target)
        }
      })
    }, { threshold: 0, rootMargin: '0px 0px 0px 0px' })

    // Enable the hidden-before-reveal animation only after observer setup succeeds.
    document.documentElement.classList.add('has-reveal-observer')
    elements.forEach((el) => observer.value?.observe(el))
  } catch (error) {
    document.documentElement.classList.remove('has-reveal-observer')
    elements.forEach((el) => el.classList.add('is-visible'))
    console.error('[MotoBind] Landing reveal observer failed:', error)
  }
})

onBeforeUnmount(() => {
  observer.value?.disconnect()
})
</script>

<template>
  <div class="landing">
    <!-- ПАРТИКЛЫ (пока заглушка, добавим позже) -->
    <div class="particles-bg"></div>

    <!-- ХЕДЕР -->
    <header class="landing-header">
      <div class="container header-container">
        <NuxtLink to="/" class="logo">
          <span class="logo-m">Moto</span><span class="accent">Bind</span>
        </NuxtLink>

        <div class="header-actions">
          <NuxtLink v-if="!auth.isAuthenticated" to="/login" class="login-link">
            Войти
          </NuxtLink>
          <BaseButton :to="ctaLink" variant="primary" size="sm">
            {{ auth.isAuthenticated ? 'В гараж' : 'Начать' }}
          </BaseButton>
          <button class="theme-toggle" @click="toggleTheme" title="Сменить тему">
            <i :class="resolvedTheme === 'dark' ? 'fa-solid fa-sun' : 'fa-solid fa-moon'"></i>
          </button>
        </div>
      </div>
    </header>

    <!-- ГЕРОЙ: полноэкранная фотография и журнальная типографика -->
    <section class="hero">
      <div class="hero-photo" aria-hidden="true"></div>
      <div class="hero-shade" aria-hidden="true"></div>
      <div class="container hero-inner">
        <div class="hero-content">
          <p class="hero-kicker"><span></span> МОТОЦИКЛЕТНАЯ ЭНЦИКЛОПЕДИЯ И ИНСТРУМЕНТАРИЙ</p>
          <h1 class="hero-title">ТВОЙ МОТОЦИКЛ.<br><span>ПОД ТВОИМ</span><br>КОНТРОЛЕМ.</h1>
          <p class="hero-desc">Обслуживание, история работ, технические мануалы и знания — в одном пространстве для тех, кто действительно ездит.</p>
          <div class="hero-buttons">
            <BaseButton :to="ctaLink" variant="primary" size="lg">Открыть MotoBind<template #icon><i class="fa-solid fa-arrow-right"></i></template></BaseButton>
            <NuxtLink to="/manuals" class="hero-text-link">Изучить каталог <i class="fa-solid fa-arrow-up-right-from-square"></i></NuxtLink>
          </div>
        </div>
        <div class="hero-index"><span class="hero-index-line"></span><span>01 / 04</span><span>ТЕХНИКА · УХОД · ДВИЖЕНИЕ</span></div>
      </div>
      <div class="hero-bottom container"><span>МОТОЦИКЛ — ЭТО БОЛЬШЕ, ЧЕМ ПОЕЗДКА</span><span class="hero-scroll">ЛИСТАЙТЕ ВНИЗ <i class="fa-solid fa-arrow-down"></i></span></div>
    </section>

    <!-- ФИЧИ -->
    <section class="section features reveal">
      <div class="container">
        <div class="section-header">
          <h2 class="section-title">Всё, что нужно <span class="accent">мотоциклисту</span></h2>
          <p class="section-desc">Продвинутые инструменты для ухода за мотоциклом и ведения истории обслуживания</p>
        </div>
        <div class="features-grid">
          <div class="feature-card">
            <div class="feature-icon"><i class="fa-solid fa-motorcycle"></i></div>
            <h3 class="feature-title">Гараж мотоциклов</h3>
            <p class="feature-desc">Добавляйте мотоциклы и храните всю важную информацию о них.</p>
          </div>
          <div class="feature-card">
            <div class="feature-icon"><i class="fa-solid fa-tools"></i></div>
            <h3 class="feature-title">Обслуживание</h3>
            <p class="feature-desc">Планируйте ТО, записывайте работы и контролируйте состояние.</p>
          </div>
          <div class="feature-card">
            <div class="feature-icon"><i class="fa-solid fa-book"></i></div>
            <h3 class="feature-title">Мануалы</h3>
            <p class="feature-desc">Пошаговые инструкции по ремонту от сообщества.</p>
          </div>
          <div class="feature-card">
            <div class="feature-icon"><i class="fa-solid fa-chart-bar"></i></div>
            <h3 class="feature-title">Статистика</h3>
            <p class="feature-desc">Анализируйте затраты и динамику состояния узлов.</p>
          </div>
        </div>
      </div>
    </section>

    <!-- ИНТЕРФЕЙС -->
    <section class="section section-alt">
      <div class="container">
        <div class="split-layout reveal">
          <div class="split-left">
            <h3 class="split-title">Интерфейс, созданный для мотоциклистов</h3>
            <p class="split-desc">
              Лёгкий дизайн, удобная навигация, всё необходимое под рукой.
              Создан для тех, кто ценит своё время.
            </p>
          </div>
          <div class="split-right">
            <img src="/app-mockup.webp" alt="Интерфейс MotoBind" class="landing-img" />
          </div>
        </div>
      </div>
    </section>

    <!-- КАТАЛОГ -->
    <section class="section">
      <div class="container">
        <div class="split-layout reverse reveal">
          <div class="split-right">
            <img src="/app-mockup-catalog.webp" alt="Каталог мануалов" class="landing-img" />
          </div>
          <div class="split-left">
            <h3 class="split-title">Каталог работ</h3>
            <p class="split-desc">
              Готовые инструкции по обслуживанию и ремонту мотоциклов
              для разных моделей — от замены масла до полной разборки.
            </p>
            <BaseButton to="/manuals" variant="secondary" size="lg" class="split-button">
              Смотреть мануалы
            </BaseButton>
          </div>
        </div>
      </div>
    </section>

    <!-- КАК ЭТО РАБОТАЕТ -->
    <section class="section section-alt">
      <div class="container">
        <div class="section-header reveal">
          <p class="mini-label">КАК ЭТО РАБОТАЕТ</p>
          <h2 class="section-title">Три простых шага <br>к идеальному порядку в гараже</h2>
        </div>
        <div class="steps-grid reveal">
          <div class="step-card">
            <div class="step-number">1</div>
            <div class="step-icon"><i class="fa-solid fa-motorcycle"></i></div>
            <h3 class="step-title">Создайте гараж</h3>
            <p class="step-desc">Добавьте мотоциклы с ключевыми характеристиками и фото.</p>
          </div>
          <div class="step-card">
            <div class="step-number">2</div>
            <div class="step-icon"><i class="fa-solid fa-calendar-check"></i></div>
            <h3 class="step-title">Планируйте и обслуживайте</h3>
            <p class="step-desc">Планируйте ТО, получайте напоминания и записывайте работы.</p>
          </div>
          <div class="step-card">
            <div class="step-number">3</div>
            <div class="step-icon"><i class="fa-solid fa-book"></i></div>
            <h3 class="step-title">Храните и создавайте</h3>
            <p class="step-desc">Храните мануалы и создавайте свои инструкции по ремонту.</p>
          </div>
        </div>
      </div>
    </section>

    <!-- ПЛАТНЫЕ ВОЗМОЖНОСТИ -->
    <section class="section section-alt">
      <div class="container">
        <div class="pricing-layout reveal">
          <div class="pricing-left">
            <h2 class="section-title left-align">Бесплатно для всех.<br><span class="accent">Больше мест — по желанию.</span></h2>
            <p class="section-desc left-align">
              Основной функционал MotoBind доступен бесплатно: создавайте гараж, ведите историю обслуживания и пользуйтесь мануалами. 
              Если вам нужно больше места для мотоциклов, вы можете приобрести дополнительные слоты.
            </p>
          </div>
          <div class="pricing-right">
            <div class="pricing-card">
              <div class="pricing-card__header">
                <span class="pricing-badge">Дополнительное место</span>
                <div class="pricing-price">49 <span>₽</span></div>
                <p class="pricing-note">Разовый платёж. Без подписок и скрытых списаний.</p>
              </div>
              <ul class="pricing-features">
                <li><i class="fa-solid fa-check"></i> +1 мотоцикл в гараже</li>
                <li><i class="fa-solid fa-check"></i> Место закрепляется за аккаунтом</li>
                <li><i class="fa-solid fa-check"></i> Действует бессрочно</li>
              </ul>
              <BaseButton :to="ctaLink" variant="primary" size="lg" class="pricing-button">
                Купить место
              </BaseButton>
              <p class="pricing-legal">
                Оплата через Robokassa. <NuxtLink to="/payment-info">Условия оплаты и возврата</NuxtLink>.
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- МОТОЦИКЛИСТЫ -->
    <section class="section">
      <div class="container riders-layout reveal">
        <div class="riders-left">
          <img src="/riders.webp" alt="Мотоциклисты MotoBind" class="landing-img" />
        </div>
        <div class="riders-right">
          <h2 class="section-title left-align">Создан мотоциклистами <br><span class="accent">для мотоциклистов</span></h2>
          <p class="section-desc left-align">
            Мы создали MotoBind, чтобы каждый мотоциклист мог легко управлять уходом за своим железным конём.
          </p>
          <div class="riders-grid">
            <div class="rider-item">
              <div class="rider-icon"><i class="fa-solid fa-road"></i></div>
              <h4 class="rider-title">Без рисков</h4>
              <p class="rider-desc">Никаких сомнений в состоянии мотоцикла</p>
            </div>
            <div class="rider-item">
              <div class="rider-icon"><i class="fa-solid fa-tools"></i></div>
              <h4 class="rider-title">Работает быстро</h4>
              <p class="rider-desc">Оптимизирован для любых устройств</p>
            </div>
            <div class="rider-item">
              <div class="rider-icon"><i class="fa-solid fa-rocket"></i></div>
              <h4 class="rider-title">Постоянное развитие</h4>
              <p class="rider-desc">Новые функции на основе ваших идей</p>
            </div>
            <div class="rider-item">
              <div class="rider-icon"><i class="fa-solid fa-lock"></i></div>
              <h4 class="rider-title">Ваши данные — ваши</h4>
              <p class="rider-desc">Полный контроль над информацией</p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- CTA -->
    <section class="section">
      <div class="container">
        <div class="cta-layout reveal">
          <div class="cta-left">
            <h2 class="cta-title">Готовы взять контроль <br>над своим мотоциклом?</h2>
            <p class="cta-desc">Присоединяйтесь к MotoBind и сделайте обслуживание простым и понятным.</p>
            <BaseButton :to="ctaLink" variant="primary" size="lg">
              Начать бесплатно
              <template #icon><i class="fa-solid fa-arrow-right"></i></template>
            </BaseButton>
          </div>
          <div class="cta-right">
            <img src="/16x9Auth-Bg.webp" alt="Начните бесплатно" class="landing-img" />
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped lang="scss">
@use '~/assets/styles/breakpoints' as *;

/*
 * Landing uses the shared semantic tokens for all theme-aware surfaces.
 * The photographic hero intentionally stays dark in both themes for contrast.
 */
.landing {
  background: var(--color-bg);
  color: var(--color-text);
  overflow: clip;
  position: relative;
}
.particles-bg { display: none; }
.container { width: min(100% - 48px, 1280px); margin: 0 auto; position: relative; z-index: 1; }
.accent { color: var(--color-brand); }

.landing-header { position: absolute; inset: 0 0 auto; z-index: 20; padding: 25px 0; background: transparent; border: 0; }
.header-container { display:flex; justify-content:space-between; align-items:center; gap:24px; }
.logo { display:inline-flex; align-items:center; gap:10px; color:#fff; font-size:26px; font-weight:900; letter-spacing:-1.2px; text-decoration:none; text-transform:uppercase; font-style:italic; }
.logo::before { content:''; display:block; width:10px; height:29px; background:var(--color-brand); transform:skew(-18deg); }
.logo-m { font-weight:900; }
.header-actions { display:flex; align-items:center; gap:22px; }
.login-link { color:rgba(255,255,255,.78); text-decoration:none; font-size:12px; text-transform:uppercase; letter-spacing:.12em; }
.login-link:hover { color:#fff; }
.theme-toggle { width:38px; height:38px; border:1px solid rgba(255,255,255,.3); border-radius:50%; color:#fff; background:rgba(0,0,0,.2); cursor:pointer; transition:.2s; }
.theme-toggle:hover { background:var(--color-brand); border-color:var(--color-brand); }

/* Hero is a deliberately dark, full-bleed photographic stage in both themes. */
.hero { min-height:max(720px,100svh); position:relative; display:flex; flex-direction:column; justify-content:center; isolation:isolate; background:var(--color-editorial-black); }
.hero-photo { position:absolute; inset:0; z-index:-2; background-image:url('/hero-moto.webp'); background-size:cover; background-position:center 42%; filter:grayscale(1) contrast(1.08); transform:scale(1.015); }
.hero-shade { position:absolute; inset:0; z-index:-1; background:linear-gradient(90deg,rgba(5,5,7,.98) 0%,rgba(5,5,7,.91) 31%,rgba(5,5,7,.48) 58%,rgba(5,5,7,.08) 100%),linear-gradient(0deg,rgba(5,5,7,.86),transparent 28%,rgba(5,5,7,.22)); }
.hero-inner { padding-top:130px; padding-bottom:105px; }
.hero-content { width:min(720px,62%); display:flex; flex-direction:column; align-items:flex-start; gap:26px; }
.hero-kicker { display:flex; align-items:center; gap:14px; margin:0; color:#d5d2d7; font-size:11px; font-weight:600; letter-spacing:.28em; }
.hero-kicker span { width:42px; height:3px; background:var(--color-brand); display:block; }
.hero-title { margin:0; color:#fff; font-size:clamp(54px,7.3vw,104px); font-weight:950; line-height:.91; letter-spacing:-.065em; text-transform:uppercase; font-style:italic; }
.hero-title span { color:transparent; -webkit-text-stroke:1px rgba(255,255,255,.82); }
.hero-desc { max-width:490px; margin:0; color:rgba(255,255,255,.72); font-size:clamp(15px,1.35vw,18px); line-height:1.75; }
.hero-buttons { display:flex; align-items:center; gap:28px; flex-wrap:wrap; margin-top:4px; }
.hero-text-link { color:#fff; text-decoration:none; font-size:12px; font-weight:700; letter-spacing:.12em; text-transform:uppercase; border-bottom:1px solid rgba(255,255,255,.55); padding:0 0 8px; transition:.2s; }
.hero-text-link i { margin-left:8px; font-size:10px; }
.hero-text-link:hover { color:var(--color-brand-hover); border-color:var(--color-brand); }
.hero-index { position:absolute; right:24px; bottom:108px; display:flex; align-items:center; gap:12px; color:rgba(255,255,255,.72); font-size:9px; letter-spacing:.18em; }
.hero-index span:last-child { color:rgba(255,255,255,.45); }
.hero-index-line { width:44px; height:1px; background:var(--color-brand); }
.hero-bottom { position:absolute; bottom:0; left:50%; transform:translateX(-50%); display:flex; justify-content:space-between; align-items:center; padding-top:18px; padding-bottom:20px; border-top:1px solid rgba(255,255,255,.22); color:rgba(255,255,255,.55); font-size:9px; letter-spacing:.2em; }
.hero-scroll { color:#fff; display:flex; align-items:center; gap:14px; }

/* Theme-aware content sections */
.section { padding:clamp(76px,9vw,132px) 0; background:var(--color-bg); }
.section-alt { background:var(--color-bg-secondary); }
.section-header { text-align:left; max-width:760px; margin:0 0 48px; }
.section-title { margin:0 0 18px; color:var(--color-text); font-size:clamp(34px,4.2vw,58px); line-height:1.02; letter-spacing:-.045em; font-weight:850; text-transform:uppercase; }
.section-desc { color:var(--color-text-secondary); font-size:15px; line-height:1.8; max-width:590px; margin:0; }
.section-desc.left-align { max-width:100%; margin:0 0 24px; text-align:left; }
.mini-label { margin:0 0 16px; color:var(--color-brand); font-size:10px; font-weight:700; letter-spacing:.24em; text-transform:uppercase; }

.features-grid { display:grid; grid-template-columns:repeat(4,1fr); gap:0; border-top:1px solid var(--color-border); border-bottom:1px solid var(--color-border); }
.feature-card { min-height:220px; padding:30px 26px 28px 0; background:transparent; border:0; border-right:1px solid var(--color-border); border-radius:0; transition:background .25s; }
.feature-card:not(:first-child) { padding-left:26px; }
.feature-card:last-child { border-right:0; }
.feature-card:hover { background:var(--color-surface-hover); transform:none; }
.feature-icon { width:auto; height:auto; margin:0 0 34px; background:none; color:var(--color-brand); border-radius:0; font-size:20px; }
.feature-title { margin:0 0 12px; color:var(--color-text); font-size:17px; font-weight:750; }
.feature-desc { color:var(--color-text-secondary); font-size:13px; line-height:1.7; }

.split-layout { display:grid; grid-template-columns:.8fr 1.4fr; gap:clamp(32px,6vw,90px); align-items:center; }
.split-layout.reverse { grid-template-columns:1.4fr .8fr; }
.split-title { margin:0 0 18px; color:var(--color-text); font-size:clamp(28px,3vw,42px); line-height:1.08; letter-spacing:-.04em; text-transform:uppercase; }
.split-desc { color:var(--color-text-secondary); font-size:15px; line-height:1.8; }
.split-right { width:100%; aspect-ratio:16/10; overflow:hidden; border:1px solid var(--color-border); border-radius:var(--radius-sm); }
.split-button { margin-top:18px; }
.landing-img { display:block; width:100%; height:100%; object-fit:cover; }

.steps-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:18px; }
.step-card { position:relative; padding:34px 28px; min-height:240px; text-align:left; background:var(--color-surface); border:1px solid var(--color-border); border-radius:var(--radius-sm); }
.step-number { color:var(--color-brand); font-size:12px; font-weight:800; letter-spacing:.15em; margin-bottom:38px; }
.step-icon { color:var(--color-brand); font-size:22px; margin-bottom:24px; }
.step-title { margin:0 0 10px; color:var(--color-text); font-size:17px; }
.step-desc { margin:0; color:var(--color-text-secondary); font-size:13px; line-height:1.7; }

.pricing-layout { display:grid; grid-template-columns:1fr .72fr; gap:clamp(32px,7vw,100px); align-items:center; }
.pricing-card { padding:34px; background:var(--color-surface); border:1px solid var(--color-brand); border-radius:var(--radius-sm); text-align:left; box-shadow:var(--shadow-md); }
.pricing-badge { display:inline-block; margin-bottom:26px; color:var(--color-brand); font-size:10px; letter-spacing:.2em; text-transform:uppercase; background:var(--color-brand-soft); padding:6px 9px; border-radius:var(--radius-sm); }
.pricing-price { color:var(--color-text); font-size:64px; line-height:1; font-weight:850; letter-spacing:-.06em; }
.pricing-price span { font-size:26px; color:var(--color-text-secondary); }
.pricing-note { margin:14px 0 28px; color:var(--color-text-secondary); font-size:12px; }
.pricing-features { display:flex; flex-direction:column; gap:14px; list-style:none; margin:0 0 28px; padding:22px 0; border-top:1px solid var(--color-border); border-bottom:1px solid var(--color-border); text-align:left; }
.pricing-features li { display:flex; gap:12px; color:var(--color-text-secondary); font-size:13px; }
.pricing-features li i { color:var(--color-brand); }
.pricing-button { width:100%; }
.pricing-legal { color:var(--color-text-tertiary); font-size:11px; margin:16px 0 0; }
.pricing-legal a { color:var(--color-brand); }

.riders-layout { display:grid; grid-template-columns:1fr 1fr; gap:clamp(32px,6vw,86px); align-items:center; }
.riders-left { aspect-ratio:4/3; overflow:hidden; border:1px solid var(--color-border); }
.riders-grid { display:grid; grid-template-columns:1fr 1fr; gap:24px 30px; margin-top:34px; }
.rider-icon { color:var(--color-brand); font-size:17px; margin-bottom:12px; }
.rider-title { margin:0 0 6px; color:var(--color-text); font-size:13px; }
.rider-desc { margin:0; color:var(--color-text-secondary); font-size:12px; line-height:1.6; }

.cta-layout { position:relative; display:grid; grid-template-columns:1fr .8fr; gap:40px; align-items:center; padding:clamp(28px,5vw,64px); overflow:hidden; background:var(--color-surface); border:1px solid var(--color-border); border-radius:var(--radius-sm); }
.cta-layout::before { content:''; position:absolute; width:300px; height:300px; right:-130px; top:-150px; background:radial-gradient(circle,color-mix(in srgb,var(--color-brand) 18%,transparent),transparent 70%); }
.cta-title { margin:0 0 18px; color:var(--color-text); font-size:clamp(32px,4vw,54px); line-height:1; letter-spacing:-.05em; text-transform:uppercase; }
.cta-desc { color:var(--color-text-secondary); line-height:1.7; margin:0 0 26px; }
.cta-right { aspect-ratio:16/10; overflow:hidden; border:1px solid var(--color-border); }

.landing-footer { background:var(--color-bg-secondary); border-top:1px solid var(--color-border); padding:48px 0 24px; }
.footer-content { display:flex; justify-content:space-between; gap:40px; margin-bottom:36px; }
.footer-brand { display:flex; flex-direction:column; gap:10px; }
.footer-desc { color:var(--color-text-secondary); font-size:12px; }
.footer-links { display:flex; flex-wrap:wrap; gap:22px; }
.footer-links a { color:var(--color-text-secondary); text-decoration:none; font-size:11px; }
.footer-links a:hover { color:var(--color-text); }
.footer-bottom { padding-top:20px; border-top:1px solid var(--color-border); color:var(--color-text-tertiary); text-align:left; font-size:10px; }

.reveal { opacity:1; transform:none; }
.has-reveal-observer .reveal { opacity:0; transform:translateY(18px); transition:opacity .55s ease,transform .55s ease; }
.has-reveal-observer .reveal.is-visible { opacity:1; transform:translateY(0); }

@media(max-width:900px) {
  .hero-content { width:min(760px,85%); }
  .hero-photo { background-position:62% center; }
  .hero-shade { background:linear-gradient(90deg,rgba(5,5,7,.96),rgba(5,5,7,.72) 58%,rgba(5,5,7,.35)),linear-gradient(0deg,rgba(5,5,7,.8),transparent 55%); }
  .features-grid { grid-template-columns:repeat(2,1fr); }
  .feature-card:nth-child(2) { border-right:0; }
  .feature-card:nth-child(n+3) { border-top:1px solid var(--color-border); }
  .split-layout,.split-layout.reverse,.pricing-layout,.riders-layout,.cta-layout { grid-template-columns:1fr; }
  .split-layout.reverse .split-right { order:2; }
  .section-header { margin-bottom:34px; }
}
@media(max-width:600px) {
  .container { width:min(100% - 36px,1280px); }
  .landing-header { padding:18px 0; }
  .logo { font-size:21px; }
  .logo::before { height:24px; width:8px; }
  .header-actions { gap:12px; }
  .theme-toggle { width:34px; height:34px; }
  .hero { min-height:100svh; }
  .hero-photo { background-position:65% center; }
  .hero-shade { background:linear-gradient(90deg,rgba(5,5,7,.92),rgba(5,5,7,.64)),linear-gradient(0deg,rgba(5,5,7,.92),transparent 70%); }
  .hero-inner { padding-top:130px; padding-bottom:130px; }
  .hero-content { width:100%; gap:22px; }
  .hero-kicker { font-size:8px; letter-spacing:.18em; }
  .hero-title { font-size:clamp(48px,13vw,72px); }
  .hero-desc { max-width:420px; font-size:14px; }
  .hero-buttons { align-items:flex-start; flex-direction:column; gap:22px; }
  .hero-index { display:none; }
  .hero-bottom { font-size:7px; letter-spacing:.12em; }
  .hero-scroll { gap:8px; }
  .section { padding:72px 0; }
  .features-grid { grid-template-columns:1fr; }
  .feature-card,.feature-card:not(:first-child) { min-height:0; padding:24px 0; border-right:0; border-top:1px solid var(--color-border); }
  .feature-card:first-child { border-top:0; }
  .feature-icon { margin-bottom:18px; }
  .steps-grid { grid-template-columns:1fr; gap:12px; }
  .step-card { min-height:0; padding:26px; }
  .step-number { margin-bottom:22px; }
  .riders-grid { gap:20px 14px; }
  .pricing-card { padding:26px; }
  .cta-layout { padding:26px; }
  .footer-content { flex-direction:column; }
  .footer-links { gap:14px; }
}
@media(prefers-reduced-motion:reduce) { .reveal,.has-reveal-observer .reveal { opacity:1; transform:none; transition:none; } }
</style>