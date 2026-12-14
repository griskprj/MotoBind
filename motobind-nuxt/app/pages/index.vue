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

        <div class="header-actions">
          <NuxtLink v-if="!auth.isAuthenticated" to="/login" class="login-link">Войти</NuxtLink>
          <BaseButton :to="ctaLink" variant="primary" size="sm">
            {{ auth.isAuthenticated ? 'В гараж' : 'Начать' }}
          </BaseButton>
          <button class="theme-toggle" @click="toggleTheme" :aria-label="resolvedTheme === 'dark' ? 'Светлая тема' : 'Тёмная тема'">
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

        <div class="container hero-container">
          <div class="hero-grid">
            <div class="hero-copy">
              <p class="eyebrow"><span class="eyebrow-slash"></span> МОТОЦИКЛЕТНАЯ ЭНЦИКЛОПЕДИЯ И ИНСТРУМЕНТАРИЙ</p>
              <h1 class="hero-title">
                <span>ТВОЙ</span>
                <span>МОТОЦИКЛ.</span>
                <span class="hero-title-outline">ПОД ТВОИМ</span>
                <span>КОНТРОЛЕМ.</span>
              </h1>
              <p class="hero-description">
                Обслуживание, история работ, технические мануалы и знания —
                в одном пространстве для тех, кто действительно ездит.
              </p>
              <div class="hero-actions">
                <BaseButton :to="ctaLink" variant="primary" size="lg">
                  <template #icon><i class="fa-solid fa-arrow-right"></i></template>
                  Открыть MotoBind
                </BaseButton>
                <NuxtLink to="/manuals" class="hero-secondary-link">
                  ИЗУЧИТЬ КАТАЛОГ <i class="fa-solid fa-arrow-up-right-from-square"></i>
                </NuxtLink>
              </div>
            </div>

            <div class="hero-visual" aria-hidden="true">
              <div class="visual-caption"><span></span> 01 / 04&nbsp; ТЕХНИКА · УХОД · ДВИЖЕНИЕ</div>
            </div>
          </div>

          <div class="hero-bottom">
            <span>МОТОЦИКЛ — ЭТО БОЛЬШЕ, ЧЕМ ПОЕЗДКА</span>
            <a href="#features">ЛИСТАЙТЕ ВНИЗ <i class="fa-solid fa-arrow-down"></i></a>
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
      <section class="showcase-section" id="showcase">
        <div class="container">
          <div class="showcase-heading">
            <div>
              <p class="eyebrow"><span class="eyebrow-slash">／</span> ВСЁ ДЛЯ ТВОЕГО МОТОЦИКЛА</p>
              <h2>ОДНО ПРОСТРАНСТВО.<br /><span>ШЕСТЬ ВОЗМОЖНОСТЕЙ.</span></h2>
            </div>
            <p class="showcase-intro">От первого мотоцикла в гараже до подробной истории обслуживания — нужные инструменты собраны в MotoBind.</p>
          </div>

          <div class="showcase-grid">
            <NuxtLink to="/garage" class="showcase-card">
              <div class="showcase-image">
                <img src="~/assets/images/motobind-garage-overview.webp" alt="Обзор гаража MotoBind с информацией о мотоцикле" loading="lazy" />
                <span class="showcase-image-index">01 / GARAGE</span>
              </div>
              <div class="showcase-card-copy">
                <div><p class="showcase-kicker">ТВОЯ ТЕХНИКА</p><h3>Личный гараж</h3></div>
                <p>Собери все свои мотоциклы в одном месте. Характеристики, пробег и основные данные всегда под рукой.</p>
                <span class="showcase-arrow" aria-hidden="true">↗</span>
              </div>
            </NuxtLink>

            <NuxtLink to="/garage" class="showcase-card">
              <div class="showcase-image">
                <img src="~/assets/images/motobind-motorcycle-page.webp" alt="Подробная страница мотоцикла Bajaj Pulsar NS 125 в MotoBind" loading="lazy" />
                <span class="showcase-image-index">02 / MOTORCYCLE</span>
              </div>
              <div class="showcase-card-copy">
                <div><p class="showcase-kicker">ПОЛНАЯ КАРТИНА</p><h3>Страница мотоцикла</h3></div>
                <p>Пробег, ближайшие работы, состояние и расходы — подробная информация по каждой единице техники.</p>
                <span class="showcase-arrow" aria-hidden="true">↗</span>
              </div>
            </NuxtLink>

            <NuxtLink to="/maintenance" class="showcase-card">
              <div class="showcase-image">
                <img src="~/assets/images/motobind-maintenance-center.webp" alt="Центр обслуживания MotoBind с планом и историей работ" loading="lazy" />
                <span class="showcase-image-index">03 / MAINTENANCE</span>
              </div>
              <div class="showcase-card-copy">
                <div><p class="showcase-kicker">НИЧЕГО НЕ ЗАБУДЕШЬ</p><h3>Контроль обслуживания</h3></div>
                <p>Планируй ТО, отмечай выполненные работы и веди единую историю обслуживания мотоцикла.</p>
                <span class="showcase-arrow" aria-hidden="true">↗</span>
              </div>
            </NuxtLink>

            <NuxtLink to="/maintenance" class="showcase-card">
              <div class="showcase-image">
                <img src="~/assets/images/motobind-maintenance-plan.webp" alt="План предстоящих работ по обслуживанию мотоцикла" loading="lazy" />
                <span class="showcase-image-index">04 / SERVICE PLAN</span>
              </div>
              <div class="showcase-card-copy">
                <div><p class="showcase-kicker">ПЛАНИРУЙ ЗАРАНЕЕ</p><h3>Предстоящие работы</h3></div>
                <p>Следи за сроками и пробегом, чтобы вовремя менять расходники и проверять важные узлы.</p>
                <span class="showcase-arrow" aria-hidden="true">↗</span>
              </div>
            </NuxtLink>

            <NuxtLink to="/manuals" class="showcase-card">
              <div class="showcase-image">
                <img src="~/assets/images/motobind-manuals.webp" alt="Технический мануал MotoBind с пошаговым руководством" loading="lazy" />
                <span class="showcase-image-index">05 / MANUALS</span>
              </div>
              <div class="showcase-card-copy">
                <div><p class="showcase-kicker">ПОНЯТНЫЕ ИНСТРУКЦИИ</p><h3>Технические мануалы</h3></div>
                <p>Практические руководства по обслуживанию и ремонту с инструментами, материалами и последовательностью действий.</p>
                <span class="showcase-arrow" aria-hidden="true">↗</span>
              </div>
            </NuxtLink>

            <NuxtLink to="/training" class="showcase-card">
              <div class="showcase-image">
                <img src="~/assets/images/motobind-training.webp" alt="Раздел обучения MotoBind с курсами и статьями для мотоциклистов" loading="lazy" />
                <span class="showcase-image-index">06 / LEARNING</span>
              </div>
              <div class="showcase-card-copy">
                <div><p class="showcase-kicker">РАЗВИВАЙ НАВЫКИ</p><h3>Обучение и статьи</h3></div>
                <p>Разбирайся в устройстве мотоцикла, дорожной безопасности и экипировке — от базовых тем до практики.</p>
                <span class="showcase-arrow" aria-hidden="true">↗</span>
              </div>
            </NuxtLink>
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
  --landing-purple: #600FD8;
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

.hero {
  position: relative;
  min-height: 660px;
  padding: 54px 0 0;
  overflow: hidden;
  isolation: isolate;
}
.hero-backdrop { position: absolute; z-index: -1; inset: 0; overflow: hidden; }
.hero-backdrop::after {
  content: ''; position: absolute; inset: 0;
  background:
    linear-gradient(90deg, #101114 0%, rgb(16 17 20 / 96%) 27%, rgb(16 17 20 / 68%) 48%, rgb(16 17 20 / 10%) 82%),
    linear-gradient(0deg, #101114 0%, rgb(16 17 20 / 8%) 34%, rgb(16 17 20 / 20%) 100%);
}
.hero-backdrop-image {
  display: block; width: 100%; height: 100%; object-fit: cover;
  object-position: 68% 48%; filter: grayscale(1) contrast(1.12) brightness(.78);
}
.hero-container { position: relative; }
.hero-grid { position: relative; min-height: 500px; display: flex; align-items: center; }
.hero-copy { position: relative; z-index: 2; width: min(660px, 64%); padding: 28px 0 52px; }
.eyebrow { margin: 0 0 24px; color: #d3d3d7; font-size: 11px; font-weight: 600; letter-spacing: .28em; line-height: 1.5; }
.eyebrow-slash { display: inline-block; width: 34px; height: 3px; margin: 0 12px 3px 0; background: var(--landing-purple); }
.hero-title, .section-copy h2, .section-heading h2, .community-copy h2, .telegram-copy h2, .pricing-copy h2, .final-inner h2 {
  margin: 0; color: #f5f5f6; font-size: clamp(42px, 5vw, 68px);
  line-height: .98; font-weight: 900; letter-spacing: -.045em; font-style: italic; text-transform: uppercase;
}
.hero-title { font-size: clamp(58px, 7.1vw, 94px); line-height: .88; letter-spacing: -.055em; }
.hero-title > span { display: block; }
.hero-title-outline { color: transparent; -webkit-text-stroke: 1.4px rgb(245 245 246 / 66%); }
.hero-description { max-width: 430px; margin: 27px 0 28px; color: #b7b8be; font-size: 15px; line-height: 1.75; }
.hero-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 24px; }
.hero-secondary-link {
  display: inline-flex; align-items: center; gap: 10px; padding: 10px 0;
  color: #f4f4f5; border-bottom: 1px solid #44454b; text-decoration: none;
  font-size: 10px; font-weight: 800; letter-spacing: .16em; transition: border-color .2s ease, color .2s ease;
}
.hero-secondary-link i { font-size: 10px; }
.hero-secondary-link:hover { color: #fff; border-color: var(--landing-purple); }
.hero-visual { position: absolute; inset: 0; z-index: 1; pointer-events: none; }
.visual-caption {
  position: absolute; right: 0; bottom: 30px; display: flex; align-items: center;
  color: #92939a; font-size: 9px; letter-spacing: .18em; white-space: nowrap;
}
.visual-caption span { display: inline-block; width: 36px; height: 2px; margin-right: 12px; background: var(--landing-purple); }
.hero-bottom {
  display: flex; justify-content: space-between; align-items: center; gap: 20px;
  min-height: 48px; border-top: 1px solid var(--landing-line);
  color: #777a83; font-size: 9px; letter-spacing: .16em;
}
.hero-bottom a { display: inline-flex; align-items: center; gap: 10px; color: #d8d8dc; text-decoration: none; white-space: nowrap; }
.hero-bottom a i { color: var(--landing-purple); }


.feature-strip { display: grid; grid-template-columns: repeat(4, 1fr); border-top: 1px solid var(--landing-line); border-bottom: 1px solid var(--landing-line); margin-top: 0; }
.strip-item { display: grid; grid-template-columns: 35px 1fr 18px; grid-template-rows: auto auto; column-gap: 12px; align-items: center; padding: 24px 18px; min-width: 0; color: inherit; text-decoration: none; border-right: 1px solid var(--landing-line); transition: background .2s ease; }
.strip-item:first-child { border-left: 1px solid var(--landing-line); }
.strip-item:hover { background: #191b20; }
.strip-number { grid-row: 1 / 3; color: var(--landing-purple); font-size: 12px; font-weight: 700; }
.strip-title { color: #eeeef0; font-size: 12px; font-weight: 750; letter-spacing: .08em; }
.strip-description { color: #858891; font-size: 11px; margin-top: 5px; }
.strip-item i { grid-column: 3; grid-row: 1 / 3; color: #777a83; font-size: 11px; }

.showcase-section, .steps-section, .community-section, .pricing-section { padding: 112px 0; }
.showcase-section { background: #14161a; border-top: 1px solid var(--landing-line); border-bottom: 1px solid var(--landing-line); }
.showcase-heading { display: flex; justify-content: space-between; align-items: end; gap: 48px; margin-bottom: 48px; }
.showcase-heading .eyebrow { margin-bottom: 18px; }
.showcase-heading h2 { margin: 0; color: #f5f5f6; font-size: clamp(36px, 4.2vw, 56px); line-height: .98; font-weight: 900; letter-spacing: -.045em; font-style: italic; text-transform: uppercase; }
.showcase-heading h2 span { color: var(--landing-purple); }
.showcase-intro { max-width: 360px; margin: 0 0 4px; color: var(--landing-muted); font-size: 14px; line-height: 1.8; }
.showcase-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 24px; }
.showcase-card { display: flex; flex-direction: column; min-width: 0; overflow: hidden; color: inherit; text-decoration: none; background: #101114; border: 1px solid #303238; transition: border-color .2s ease, transform .2s ease, background .2s ease; }
.showcase-card:hover { border-color: var(--landing-purple); transform: translateY(-3px); background: #121319; }
.showcase-image { position: relative; overflow: hidden; aspect-ratio: 16 / 9; background: #08090c; border-bottom: 1px solid #303238; }
.showcase-image img { display: block; width: 100%; height: 100%; object-fit: contain; transition: transform .35s ease; }
.showcase-card:hover .showcase-image img { transform: scale(1.025); }
.showcase-image-index { position: absolute; left: 14px; bottom: 12px; padding: 6px 9px; color: #eeeef0; background: rgb(10 11 15 / 82%); border: 1px solid rgb(255 255 255 / 12%); font-size: 9px; font-weight: 700; letter-spacing: .14em; }
.showcase-card-copy { display: grid; grid-template-columns: minmax(0, 1fr) 24px; gap: 12px 20px; align-items: end; padding: 22px 24px 24px; }
.showcase-kicker { margin: 0 0 8px; color: var(--landing-purple); font-size: 9px; font-weight: 800; letter-spacing: .18em; }
.showcase-card h3 { margin: 0; color: #f1f1f3; font-size: 22px; font-weight: 800; letter-spacing: -.025em; }
.showcase-card-copy > p { grid-column: 1; max-width: 480px; margin: 0; color: var(--landing-muted); font-size: 13px; line-height: 1.7; }
.showcase-arrow { grid-column: 2; grid-row: 1 / 3; align-self: center; color: #858891; font-size: 23px; transition: color .2s ease, transform .2s ease; }
.showcase-card:hover .showcase-arrow { color: var(--landing-purple); transform: translate(3px, -3px); }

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
  .hero-copy { width: min(650px, 70%); }
  .hero-title { font-size: clamp(54px, 7.5vw, 76px); }
  .split-grid, .split-reverse, .community-grid { gap: 42px; }
  .pricing-grid { grid-template-columns: 1fr 380px; gap: 40px; }
}
@media (max-width: 800px) {
  .container { width: min(100% - 40px, 620px); }
  .header-inner { min-height: 66px; }
  .main-nav { display: none; }
  .hero { min-height: 620px; padding-top: 28px; }
  .hero-backdrop-image { object-position: 63% center; }
  .hero-backdrop::after {
    background:
      linear-gradient(90deg, rgb(16 17 20 / 98%) 0%, rgb(16 17 20 / 82%) 48%, rgb(16 17 20 / 38%) 100%),
      linear-gradient(0deg, #101114 0%, transparent 38%);
  }
  .hero-grid { min-height: 500px; display: flex; align-items: flex-start; }
  .hero-copy { width: min(100%, 620px); padding: 54px 0 72px; }
  .hero-title { font-size: clamp(48px, 9vw, 72px); }
  .hero-visual { display: block; }
  .visual-caption { bottom: 18px; right: 0; font-size: 8px; }
  .hero-bottom { min-height: 44px; font-size: 8px; }
  .feature-strip { grid-template-columns: 1fr 1fr; margin-top: 0; }
  .strip-item:nth-child(2) { border-right: 0; }
  .strip-item:nth-child(-n + 2) { border-bottom: 1px solid var(--landing-line); }
  .showcase-section, .steps-section, .community-section, .pricing-section { padding: 72px 0; }
  .showcase-heading { align-items: flex-start; flex-direction: column; gap: 18px; margin-bottom: 30px; }
  .showcase-grid { gap: 16px; }
  .showcase-card-copy { padding: 18px; }
  .showcase-card h3 { font-size: 19px; }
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
  .hero { min-height: 590px; padding-top: 20px; }
  .hero-grid { min-height: 470px; }
  .hero-backdrop-image { object-position: 61% center; }
  .hero-title { font-size: clamp(43px, 11vw, 58px); line-height: .92; }
  .eyebrow { font-size: 8px; letter-spacing: .16em; margin-bottom: 20px; }
  .hero-description { max-width: 360px; font-size: 13px; margin: 21px 0 24px; }
  .hero-actions { align-items: flex-start; flex-direction: column; gap: 12px; }
  .hero-actions > * { width: 100%; }
  .hero-secondary-link { min-height: 42px; }
  .hero-bottom { font-size: 7px; letter-spacing: .1em; }
  .hero-bottom a { gap: 6px; }
  .visual-caption { display: none; }
  .feature-strip { grid-template-columns: 1fr; }
  .strip-item { border-left: 1px solid var(--landing-line); border-right: 1px solid var(--landing-line); border-bottom: 1px solid var(--landing-line); }
  .strip-item:last-child { border-bottom: 0; }
  .showcase-heading h2, .section-heading h2, .community-copy h2, .pricing-copy h2 { font-size: 34px; }
  .showcase-grid { grid-template-columns: 1fr; gap: 18px; }
  .showcase-card-copy { padding: 18px 16px 20px; }
  .showcase-card h3 { font-size: 20px; }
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
