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
.landing {
  --bg: #09090b;
  --panel: #111114;
  --text: #f4f3f1;
  --muted: #a4a2a5;
  --line: rgba(255,255,255,.13);
  --purple: #8b35ff;
  position: relative;
  overflow: clip;
  color: var(--text);
  background: var(--bg);
  font-family: var(--font-sans, system-ui, sans-serif);
}
.container { position: relative; z-index: 1; width: min(100% - 48px, 1280px); margin-inline: auto; }
.landing-header { position: absolute; inset: 0 0 auto; z-index: 20; padding: 25px 0; background: transparent; border: 0; }
.header-inner { display:flex; align-items:center; justify-content:space-between; gap:24px; }
.wordmark { display:inline-flex; align-items:center; color:#fff; text-decoration:none; font-size:26px; font-weight:900; letter-spacing:-1.2px; text-transform:uppercase; font-style:italic; white-space:nowrap; }
.wordmark-mark { width:10px; height:29px; margin-right:10px; background:#7625ef; color:transparent; transform:skew(-18deg); }
.wordmark-accent { color:var(--purple); }
.header-actions { display:flex; align-items:center; gap:22px; }
.login-link { color:rgba(255,255,255,.78); text-decoration:none; font-size:12px; text-transform:uppercase; letter-spacing:.12em; }
.login-link:hover { color:#fff; }
.theme-toggle { width:38px; height:38px; border:1px solid rgba(255,255,255,.3); border-radius:50%; color:#fff; background:rgba(0,0,0,.2); cursor:pointer; transition:.2s; }
.theme-toggle:hover { background:#7625ef; border-color:#7625ef; }
.hero { position:relative; display:flex; flex-direction:column; justify-content:center; min-height:max(720px,100svh); overflow:hidden; isolation:isolate; background:#080809; }
.hero-backdrop { position:absolute; inset:0; z-index:-2; overflow:hidden; }
.hero-backdrop-image { display:block; width:100%; height:100%; object-fit:cover; object-position:center 42%; filter:grayscale(1) contrast(1.08); transform:scale(1.015); }
.hero-backdrop::after { content:''; position:absolute; inset:0; background:linear-gradient(90deg,rgba(5,5,7,.98) 0%,rgba(5,5,7,.91) 31%,rgba(5,5,7,.48) 58%,rgba(5,5,7,.08) 100%),linear-gradient(0deg,rgba(5,5,7,.86),transparent 28%,rgba(5,5,7,.22)); }
.hero-container { width:min(100% - 48px,1280px); }
.hero-grid { position:relative; display:flex; align-items:center; min-height:500px; }
.hero-copy { position:relative; z-index:2; display:flex; flex-direction:column; align-items:flex-start; gap:26px; width:min(720px,62%); padding:130px 0 105px; }
.eyebrow { display:flex; align-items:center; gap:14px; margin:0 0 18px; color:#d5d2d7; font-size:11px; font-weight:600; letter-spacing:.24em; line-height:1.5; }
.eyebrow-slash { display:inline-block; flex:0 0 42px; width:42px; height:3px; margin:0; background:#7625ef; font-size:0; }
.hero-title { margin:0; color:#fff; font-size:clamp(54px,7.3vw,104px); font-weight:950; line-height:.91; letter-spacing:-.065em; text-transform:uppercase; font-style:italic; }
.hero-title > span { display:block; }
.hero-title-outline { color:transparent; -webkit-text-stroke:1px rgba(255,255,255,.82); }
.hero-description { max-width:490px; margin:0; color:rgba(255,255,255,.72); font-size:clamp(15px,1.35vw,18px); line-height:1.75; }
.hero-actions { display:flex; align-items:center; flex-wrap:wrap; gap:28px; margin-top:4px; }
.hero-secondary-link { display:inline-flex; align-items:center; gap:10px; padding:0 0 8px; color:#fff; border-bottom:1px solid rgba(255,255,255,.55); text-decoration:none; font-size:12px; font-weight:700; letter-spacing:.12em; text-transform:uppercase; transition:.2s; }
.hero-secondary-link i { font-size:10px; }
.hero-secondary-link:hover { color:#b88cff; border-color:var(--purple); }
.hero-visual { position:absolute; inset:0; z-index:1; pointer-events:none; }
.visual-caption { position:absolute; right:0; bottom:30px; display:flex; align-items:center; color:rgba(255,255,255,.55); font-size:9px; letter-spacing:.18em; white-space:nowrap; }
.visual-caption span { display:inline-block; width:44px; height:1px; margin-right:12px; background:var(--purple); }
.hero-bottom { position:absolute; bottom:0; left:50%; display:flex; justify-content:space-between; align-items:center; gap:20px; min-height:60px; padding-top:18px; padding-bottom:20px; border-top:1px solid rgba(255,255,255,.22); color:rgba(255,255,255,.55); font-size:9px; letter-spacing:.2em; transform:translateX(-50%); }
.hero-bottom a { display:inline-flex; align-items:center; gap:12px; color:#fff; text-decoration:none; white-space:nowrap; }
.hero-bottom a i { color:var(--purple); }
.feature-strip { display:grid; grid-template-columns:repeat(4,1fr); margin-top:0; border-top:1px solid var(--line); border-bottom:1px solid var(--line); }
.strip-item { display:grid; grid-template-columns:35px 1fr 18px; grid-template-rows:auto auto; column-gap:12px; align-items:center; min-width:0; padding:24px 18px; color:inherit; border-right:1px solid var(--line); text-decoration:none; transition:background .2s; }
.strip-item:first-child { border-left:1px solid var(--line); }
.strip-item:hover { background:rgba(255,255,255,.035); }
.strip-number { grid-row:1/3; color:var(--purple); font-size:12px; font-weight:700; }
.strip-title { color:#eeeef0; font-size:12px; font-weight:750; letter-spacing:.08em; }
.strip-description { margin-top:5px; color:#858188; font-size:11px; }
.strip-item i { grid-column:3; grid-row:1/3; color:#77747b; font-size:11px; }
.showcase-section,.steps-section,.community-section,.pricing-section { padding:clamp(76px,9vw,132px) 0; }
.showcase-section { background:#111114; border-block:1px solid var(--line); }
.showcase-heading { display:flex; justify-content:space-between; align-items:end; gap:48px; margin-bottom:48px; }
.showcase-heading .eyebrow { margin-bottom:18px; }
.showcase-heading h2,.section-heading h2,.community-copy h2,.telegram-copy h2,.pricing-copy h2,.final-inner h2 { margin:0; color:#f4f3f1; font-size:clamp(34px,4.2vw,58px); font-weight:850; line-height:1.02; letter-spacing:-.045em; text-transform:uppercase; }
.showcase-heading h2 span,.community-copy h2 span,.telegram-copy h2 span { color:var(--purple); }
.showcase-intro { max-width:360px; margin:0 0 4px; color:var(--muted); font-size:14px; line-height:1.8; }
.showcase-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:26px; }
.showcase-card { display:flex; flex-direction:column; min-width:0; overflow:hidden; color:inherit; background:#0b0b0d; border:1px solid var(--line); text-decoration:none; transition:border-color .2s,transform .2s,background .2s; }
.showcase-card:hover { border-color:var(--purple); background:#101014; transform:translateY(-3px); }
.showcase-image { position:relative; overflow:hidden; aspect-ratio:16/9; background:#080809; border-bottom:1px solid var(--line); }
.showcase-image img { display:block; width:100%; height:100%; object-fit:contain; transition:transform .35s; }
.showcase-card:hover .showcase-image img { transform:scale(1.02); }
.showcase-image-index { position:absolute; left:14px; bottom:12px; padding:6px 9px; color:#eeeef0; background:rgba(10,10,12,.84); border:1px solid rgba(255,255,255,.14); font-size:9px; font-weight:700; letter-spacing:.14em; }
.showcase-card-copy { display:grid; grid-template-columns:minmax(0,1fr) 24px; gap:12px 20px; align-items:end; padding:22px 24px 24px; }
.showcase-kicker { margin:0 0 8px; color:#a879f1; font-size:9px; font-weight:800; letter-spacing:.18em; }
.showcase-card h3 { margin:0; color:#f1f1f3; font-size:22px; font-weight:800; letter-spacing:-.025em; }
.showcase-card-copy>p { grid-column:1; max-width:480px; margin:0; color:#99969c; font-size:13px; line-height:1.7; }
.showcase-arrow { grid-column:2; grid-row:1/3; align-self:center; color:#858188; font-size:23px; transition:color .2s,transform .2s; }
.showcase-card:hover .showcase-arrow { color:var(--purple); transform:translate(3px,-3px); }
.steps-section { background:#0b0b0d; border-bottom:1px solid var(--line); }
.section-heading { margin-bottom:46px; }
.section-heading .eyebrow { margin-bottom:18px; }
.steps-list { border-top:1px solid var(--line); }
.step { display:grid; grid-template-columns:100px 1fr 30px; gap:24px; align-items:center; padding:28px 8px; border-bottom:1px solid var(--line); }
.step-index { color:var(--purple); font-size:28px; font-weight:850; font-style:italic; }
.step h3 { margin:0 0 7px; color:#f4f3f1; font-size:19px; font-weight:750; }
.step p { margin:0; color:var(--muted); font-size:14px; }
.step>i { color:#77747b; transition:transform .18s,color .18s; }
.step:hover>i { color:var(--purple); transform:translateX(5px); }
.community-section { background:#111114; }
.community-grid { display:grid; grid-template-columns:1fr 1fr; gap:clamp(32px,6vw,86px); align-items:center; }
.community-image { overflow:hidden; aspect-ratio:1.25/1; border:1px solid var(--line); }
.community-image .content-image { display:block; width:100%; height:100%; object-fit:cover; filter:grayscale(1) contrast(1.04); }
.community-copy h2 { font-size:clamp(34px,3.6vw,49px); }
.community-description { max-width:510px; margin:22px 0 30px; color:var(--muted); font-size:15px; line-height:1.75; }
.principles { display:grid; grid-template-columns:1fr 1fr; gap:0 24px; border-top:1px solid var(--line); }
.principles>div { padding:17px 0; border-bottom:1px solid var(--line); }
.principles strong { display:block; color:#eeeef0; font-size:11px; letter-spacing:.07em; }
.principles span { display:block; margin-top:7px; color:#858188; font-size:12px; line-height:1.5; }
.telegram-section { padding:62px 0; background:#09090b; border-block:1px solid var(--line); }
.telegram-grid { display:grid; grid-template-columns:100px 1fr auto; gap:34px; align-items:center; }
.telegram-mark { display:grid; place-items:center; width:78px; height:78px; color:var(--purple); border:1px solid #46404f; font-size:38px; }
.telegram-copy .eyebrow { margin-bottom:12px; }
.telegram-copy h2 { font-size:clamp(30px,3.2vw,42px); }
.telegram-copy>p:last-child { max-width:600px; margin:13px 0 0; color:var(--muted); font-size:14px; line-height:1.65; }
.telegram-link { display:inline-flex; align-items:center; gap:12px; padding:16px 21px; color:#fff; border:1px solid var(--purple); text-decoration:none; font-size:11px; font-weight:750; letter-spacing:.1em; white-space:nowrap; transition:background .2s,color .2s; }
.telegram-link i,.telegram-link span { color:#b78aff; }
.telegram-link:hover { color:#111; background:var(--purple); }
.telegram-link:hover i,.telegram-link:hover span { color:#111; }
.pricing-grid { display:grid; grid-template-columns:1fr .72fr; gap:clamp(32px,7vw,100px); align-items:center; }
.pricing-copy h2 { font-size:clamp(38px,4.2vw,56px); }
.pricing-copy>p:last-child { max-width:590px; margin:24px 0 0; color:var(--muted); font-size:15px; line-height:1.8; }
.pricing-card { padding:34px; background:#0a0a0c; border:1px solid rgba(139,53,255,.55); }
.pricing-label { color:#b78aff; font-size:10px; font-weight:750; letter-spacing:.18em; }
.pricing-price { margin-top:16px; color:#fff; font-size:64px; line-height:1; font-weight:850; letter-spacing:-.06em; }
.pricing-price small { color:#a5a6ad; font-size:27px; }
.pricing-card>p { margin:13px 0 22px; color:var(--muted); font-size:13px; }
.pricing-card ul { margin:0 0 20px; padding:17px 0; list-style:none; border-block:1px solid var(--line); }
.pricing-card li { padding:6px 0; color:#d1d2d6; font-size:13px; }
.pricing-card li::before { margin-right:9px; color:#a879f1; content:'／'; }
.pricing-button { width:100%; }
.pricing-legal { display:block; margin-top:15px; color:#77747b; font-size:10px; text-align:center; }
.pricing-legal a { color:#b7aaff; }
.final-section { padding:86px 0; background:#080809; border-top:1px solid var(--line); }
.final-inner { display:flex; justify-content:space-between; align-items:center; gap:32px; }
.final-inner h2 { font-size:clamp(36px,4vw,54px); }
@media(max-width:1050px) {
  .hero-copy { width:min(760px,85%); }
  .hero-backdrop-image { object-position:62% center; }
  .hero-backdrop::after { background:linear-gradient(90deg,rgba(5,5,7,.96),rgba(5,5,7,.72) 58%,rgba(5,5,7,.35)),linear-gradient(0deg,rgba(5,5,7,.8),transparent 55%); }
  .pricing-grid { grid-template-columns:1fr 380px; gap:40px; }
}
@media(max-width:800px) {
  .container,.hero-container { width:min(100% - 40px,620px); }
  .landing-header { padding:20px 0; }
  .hero { min-height:720px; }
  .hero-grid { min-height:560px; }
  .hero-copy { width:min(100%,620px); padding:130px 0 110px; }
  .hero-title { font-size:clamp(48px,9vw,76px); }
  .hero-backdrop-image { object-position:63% center; }
  .hero-backdrop::after { background:linear-gradient(90deg,rgba(5,5,7,.98),rgba(5,5,7,.82) 48%,rgba(5,5,7,.38)),linear-gradient(0deg,rgba(5,5,7,.9),transparent 60%); }
  .feature-strip { grid-template-columns:1fr 1fr; }
  .strip-item:nth-child(2) { border-right:0; }
  .strip-item:nth-child(-n+2) { border-bottom:1px solid var(--line); }
  .showcase-heading { align-items:flex-start; flex-direction:column; gap:18px; margin-bottom:30px; }
  .showcase-grid { gap:16px; }
  .showcase-card-copy { padding:18px; }
  .showcase-card h3 { font-size:19px; }
  .community-grid { gap:34px; }
  .telegram-grid { grid-template-columns:64px 1fr; gap:20px; }
  .telegram-mark { width:58px; height:58px; font-size:29px; }
  .telegram-link { grid-column:2; justify-self:start; }
  .pricing-grid { grid-template-columns:1fr; gap:34px; }
  .pricing-card { max-width:520px; }
}
@media(max-width:600px) {
  .container,.hero-container { width:min(100% - 36px,460px); }
  .landing-header { padding:18px 0; }
  .wordmark { font-size:21px; }
  .wordmark-mark { width:8px; height:24px; margin-right:8px; }
  .header-actions { gap:12px; }
  .theme-toggle { width:34px; height:34px; }
  .hero { min-height:100svh; }
  .hero-backdrop-image { object-position:65% center; }
  .hero-backdrop::after { background:linear-gradient(90deg,rgba(5,5,7,.94),rgba(5,5,7,.68)),linear-gradient(0deg,rgba(5,5,7,.94),transparent 70%); }
  .hero-grid { min-height:calc(100svh - 70px); }
  .hero-copy { width:100%; gap:22px; padding:130px 0 130px; }
  .eyebrow { font-size:8px; letter-spacing:.16em; }
  .hero-title { font-size:clamp(43px,11vw,62px); line-height:.94; }
  .hero-description { max-width:420px; font-size:14px; }
  .hero-actions { align-items:flex-start; flex-direction:column; gap:20px; }
  .visual-caption { display:none; }
  .hero-bottom { min-height:54px; font-size:7px; letter-spacing:.1em; }
  .hero-bottom a { gap:7px; }
  .feature-strip { grid-template-columns:1fr; }
  .strip-item { border-left:1px solid var(--line); border-bottom:1px solid var(--line); }
  .strip-item:last-child { border-bottom:0; }
  .showcase-heading h2,.section-heading h2,.community-copy h2,.pricing-copy h2 { font-size:34px; }
  .showcase-grid { grid-template-columns:1fr; gap:18px; }
  .showcase-card-copy { padding:18px 16px 20px; }
  .showcase-card h3 { font-size:20px; }
  .step { grid-template-columns:54px 1fr 18px; gap:14px; padding:22px 0; }
  .step-index { font-size:22px; }
  .step h3 { font-size:16px; }
  .step p { font-size:12px; line-height:1.5; }
  .principles { grid-template-columns:1fr; }
  .telegram-grid { grid-template-columns:1fr; }
  .telegram-mark { width:54px; height:54px; }
  .telegram-link { grid-column:auto; }
  .pricing-card { padding:26px; }
  .final-inner { align-items:flex-start; flex-direction:column; }
  .final-inner h2 { font-size:35px; }
  .final-section { padding:66px 0; }
}
@media(prefers-reduced-motion:reduce) {
  *,*::before,*::after { scroll-behavior:auto!important; transition-duration:.01ms!important; }
}
</style>