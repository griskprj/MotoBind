<script setup lang="ts">
import { ref, computed } from 'vue'
import { SYMPTOM_GROUPS, SYMPTOMS, SYMPTOM_BY_ID, getRelevantQuestions, getSafetyAlerts, diagnose } from '~/utils/constants/diagnosticsRules'
import DiagnosticSafetyNotices from '~/components/diagnostics/DiagnosticSafetyNotices.vue'
import type { Motorcycle } from '~/types'

const props = defineProps<{
  motorcycle: Motorcycle
}>()

const selectedSymptoms = ref<Set<string>>(new Set())
const symptomSearch = ref('')
const completedPlanSteps = ref<string[]>([])
const popularSymptomIds = ['engine_wont_start', 'engine_rough_idle', 'engine_loss_power', 'engine_noise', 'engine_oil_leak', 'battery_dead']
const answers = ref<Record<string, string>>({})
const results = ref<any[]>([])
const hasDiagnosed = ref(false)
const selectedRule = ref<any>(null)

const symptomsByGroup = (groupId: string) => SYMPTOMS.filter(s => s.group === groupId)
const popularSymptoms = computed(() => popularSymptomIds.map(id => SYMPTOM_BY_ID[id]).filter(Boolean))
const filteredSymptoms = computed(() => {
  const query = symptomSearch.value.trim().toLocaleLowerCase('ru-RU')
  if (!query) return []
  return SYMPTOMS.filter(symptom => symptom.label.toLocaleLowerCase('ru-RU').includes(query))
})
const primaryResult = computed(() => results.value[0] || null)
const planSteps = computed(() => primaryResult.value?.steps || [])
function togglePlanStep(title: string) {
  completedPlanSteps.value = completedPlanSteps.value.includes(title)
    ? completedPlanSteps.value.filter(item => item !== title)
    : [...completedPlanSteps.value, title]
}
function selectSystem(groupId: string) {
  activeZoneFilter.value = null
  activeSystemFilter.value = activeSystemFilter.value === groupId ? null : groupId
  symptomSearch.value = ''
  results.value = []
  hasDiagnosed.value = false
  selectedRule.value = null
}

const DRIVE_TYPE_LABELS: Record<string, string> = {
  chain: 'Цепной привод',
  belt: 'Ременной привод',
  shaft: 'Карданный привод',
}

const CHAIN_SYMPTOM_IDS = ['chain_noise', 'chain_slack', 'chain_rust']
const MAINTENANCE_CATEGORIES_BY_GROUP: Record<string, string[]> = {
  engine: ['engine', 'cooling', 'fuel'],
  drive: ['drive'],
  brakes: ['brakes'],
  electrics: ['electronics'],
  suspension: ['suspension', 'steering'],
  wheels: ['wheel', 'steering'],
}

function toggleSymptom(id: string) {
  const set = new Set(selectedSymptoms.value)
  if (set.has(id)) set.delete(id)
  else set.add(id)
  selectedSymptoms.value = set
  results.value = []
  hasDiagnosed.value = false
  selectedRule.value = null
}

const activeZoneFilter = ref<string | null>(null)
const activeSystemFilter = ref<string | null>(null)

const ZONE_LABELS: Record<string, string> = {
  engine: 'Двигатель',
  fuel: 'Топливо',
  ignition: 'Зажигание',
  shift: 'Коробка передач',
  chain: 'Цепь',
  brakes_front: 'Передний тормоз',
  brakes_rear: 'Задний тормоз',
  electrics: 'Электрика',
  fork: 'Вилка',
  wheels: 'Колёса',
}

const SYMPTOM_GROUP_BY_ZONE: Record<string, string> = {
  engine: 'engine',
  fuel: 'engine',
  ignition: 'engine',
  shift: 'drive',
  chain: 'drive',
  brakes_front: 'brakes',
  brakes_rear: 'brakes',
  electrics: 'electrics',
  fork: 'suspension',
  wheels: 'wheels',
}

const activeFilterGroupId = computed(() =>
  activeSystemFilter.value || (activeZoneFilter.value ? SYMPTOM_GROUP_BY_ZONE[activeZoneFilter.value] || null : null),
)
const activeFilterGroupLabel = computed(() =>
  SYMPTOM_GROUPS.find(group => group.id === activeFilterGroupId.value)?.label || '',
)
const activeZoneLabel = computed(() =>
  activeZoneFilter.value ? ZONE_LABELS[activeZoneFilter.value] || '' : '',
)
const visibleSymptomGroups = computed(() =>
  SYMPTOM_GROUPS.filter(group => !activeFilterGroupId.value || group.id === activeFilterGroupId.value),
)
const diagnosticSymptoms = computed(() => {
  if (!activeFilterGroupId.value) return selectedSymptoms.value
  return new Set(Array.from(selectedSymptoms.value).filter(id => SYMPTOM_BY_ID[id]?.group === activeFilterGroupId.value))
})

const relevantQuestions = computed(() => getRelevantQuestions(diagnosticSymptoms.value))
const allQuestionsAnswered = computed(() =>
  relevantQuestions.value.every(question => answers.value[question.id] !== undefined),
)

const ZONES_BY_SYMPTOM_GROUP: Record<string, string[]> = {
  engine: ['engine'],
  drive: ['chain'],
  brakes: ['brakes_front', 'brakes_rear'],
  electrics: ['electrics'],
  suspension: ['fork'],
  wheels: ['wheels'],
}

const ADDITIONAL_ZONES_BY_SYMPTOM: Record<string, string[]> = {
  engine_wont_start: ['fuel', 'ignition'],
}

const safetyAlerts = computed(() => getSafetyAlerts(diagnosticSymptoms.value))
const vehicleProfile = computed(() => {
  const bike = props.motorcycle
  return [
    bike.name,
    bike.years ? `${bike.years} г.` : null,
    bike.volume ? `${bike.volume} см³` : null,
    bike.drive_type ? DRIVE_TYPE_LABELS[bike.drive_type] : null,
    bike.mileage != null ? `${bike.mileage.toLocaleString('ru-RU')} км` : null,
  ].filter(Boolean).join(' · ')
})
const drivetrainMismatch = computed(() =>
  Boolean(props.motorcycle.drive_type && props.motorcycle.drive_type !== 'chain'
    && CHAIN_SYMPTOM_IDS.some(id => diagnosticSymptoms.value.has(id))),
)
const drivetrainLabel = computed(() => DRIVE_TYPE_LABELS[props.motorcycle.drive_type || ''] || '')
const selectedMaintenanceCategories = computed(() => {
  const categories = new Set<string>()
  for (const symptomId of diagnosticSymptoms.value) {
    const group = SYMPTOM_BY_ID[symptomId]?.group
    for (const category of MAINTENANCE_CATEGORIES_BY_GROUP[group || ''] || []) {
      categories.add(category)
    }
  }
  return categories
})
const plannedMaintenanceAtMileage = computed(() => {
  const mileage = props.motorcycle.mileage
  if (mileage == null) return []

  return (props.motorcycle.maintenances || [])
    .filter(item => item.status === 'planned'
      && item.planned_mileage != null
      && item.planned_mileage <= mileage
      && selectedMaintenanceCategories.value.has(item.category))
    .sort((a, b) => (a.planned_mileage || 0) - (b.planned_mileage || 0))
})

const activeZones = computed(() => {
  const zones = new Set<string>()

  for (const id of diagnosticSymptoms.value) {
    const symptom = SYMPTOMS.find(s => s.id === id)
    if (!symptom) continue

    for (const zoneId of ZONES_BY_SYMPTOM_GROUP[symptom.group] || []) {
      zones.add(zoneId)
    }
    for (const zoneId of ADDITIONAL_ZONES_BY_SYMPTOM[id] || []) {
      zones.add(zoneId)
    }
  }

  if (activeZoneFilter.value) zones.add(activeZoneFilter.value)
  return Array.from(zones)
})

function onZoneClick(zoneId: string) {
  activeSystemFilter.value = null
  activeZoneFilter.value = activeZoneFilter.value === zoneId ? null : zoneId
  results.value = []
  hasDiagnosed.value = false
  selectedRule.value = null
}

function clearZoneFilter() {
  activeZoneFilter.value = null
  activeSystemFilter.value = null
  results.value = []
  hasDiagnosed.value = false
  selectedRule.value = null
}

function selectAnswer(qId: string, optId: string) {
  answers.value = { ...answers.value, [qId]: optId }
}

function runDiagnostics() {
  results.value = diagnose(diagnosticSymptoms.value, answers.value)
  hasDiagnosed.value = true
}

function reset() {
  selectedSymptoms.value = new Set()
  activeZoneFilter.value = null
  activeSystemFilter.value = null
  answers.value = {}
  results.value = []
  hasDiagnosed.value = false
  selectedRule.value = null
  completedPlanSteps.value = []
}

function startSteps(rule: any) {
  selectedRule.value = rule
}

function closeSteps() {
  selectedRule.value = null
}

const selectedSymptomLabels = computed(() =>
  Array.from(diagnosticSymptoms.value)
    .map(id => SYMPTOMS.find(s => s.id === id)?.label)
    .filter(Boolean)
)
</script>

<template>
  <div class="diagnostics-tab">
    <section class="diag-banner">
      <div class="banner-icon"><i class="fa-solid fa-heart-pulse"></i></div>
      <div>
        <h2>Диагностика неисправностей</h2>
        <p>Определите возможную причину проблемы и получите пошаговый план проверки.</p>
      </div>
    </section>

    <div class="diagnostic-grid">
      <section class="panel symptom-panel">
        <header class="panel-heading">
          <div class="heading-icon"><i class="fa-solid fa-magnifying-glass"></i></div>
          <div><h3>Опишите проблему</h3><p>Выберите симптомы или укажите их вручную, чтобы сузить круг причин.</p></div>
        </header>

        <label class="symptom-search">
          <i class="fa-solid fa-magnifying-glass"></i>
          <input v-model="symptomSearch" type="search" placeholder="Поиск симптома..." />
          <button v-if="symptomSearch" type="button" aria-label="Очистить поиск" @click="symptomSearch = ''">×</button>
        </label>

        <div v-if="symptomSearch" class="search-results">
          <button v-for="symptom in filteredSymptoms" :key="symptom.id" type="button"
            class="symptom-chip" :class="{ active: selectedSymptoms.has(symptom.id) }"
            @click="toggleSymptom(symptom.id)">
            <i :class="symptom.icon"></i>{{ symptom.label }}
          </button>
          <p v-if="!filteredSymptoms.length" class="muted">Ничего не найдено.</p>
        </div>
        <template v-else>
          <div class="subsection-title">Популярные симптомы</div>
          <div class="symptom-chips">
            <button v-for="symptom in popularSymptoms" :key="symptom.id" type="button"
              class="symptom-chip" :class="{ active: selectedSymptoms.has(symptom.id) }"
              @click="toggleSymptom(symptom.id)">
              <i :class="symptom.icon"></i>{{ symptom.label }}
            </button>
          </div>
        </template>

        <div class="subsection-title systems-title">По системам</div>
        <div class="system-grid">
          <button v-for="group in SYMPTOM_GROUPS" :key="group.id" type="button" class="system-button"
            :class="{ active: activeFilterGroupId === group.id }" @click="selectSystem(group.id)">
            <i :class="group.icon"></i><span>{{ group.label }}</span><i class="fa-solid fa-chevron-right arrow"></i>
          </button>
        </div>

        <section v-if="activeFilterGroupId" class="system-symptoms">
          <header class="system-symptoms-heading">
            <div>
              <h4>{{ activeZoneFilter ? activeZoneLabel : activeFilterGroupLabel }}</h4>
              <p>Выберите один или несколько симптомов</p>
            </div>
            <span class="selected-count">{{ diagnosticSymptoms.size }} выбрано</span>
          </header>
          <div class="symptom-chips">
            <button v-for="symptom in symptomsByGroup(activeFilterGroupId)" :key="symptom.id"
              type="button" class="symptom-chip"
              :class="{ active: selectedSymptoms.has(symptom.id) }"
              :aria-pressed="selectedSymptoms.has(symptom.id)"
              @click="toggleSymptom(symptom.id)">
              <i :class="symptom.icon"></i>{{ symptom.label }}
              <i v-if="selectedSymptoms.has(symptom.id)" class="fa-solid fa-check selected-check"></i>
            </button>
          </div>
          <button type="button" class="clear-system-filter" @click="clearZoneFilter">Показать все системы</button>
        </section>

        <div v-if="activeZoneFilter" class="zone-filter-notice">
          <span>Выбран узел: {{ activeZoneLabel }} · {{ activeFilterGroupLabel }}</span>
          <button type="button" @click="clearZoneFilter">Сбросить</button>
        </div>

        <div v-if="diagnosticSymptoms.size && !hasDiagnosed" class="questions-inline">
          <div class="subsection-title">Уточняющие вопросы</div>
          <div v-for="q in relevantQuestions" :key="q.id" class="question-item">
            <p>{{ q.text }}</p>
            <div class="question-options">
              <button v-for="opt in q.options" :key="opt.id" type="button" class="option-chip"
                :class="{ active: answers[q.id] === opt.id }" @click="selectAnswer(q.id, opt.id)">{{ opt.label }}</button>
            </div>
          </div>
          <div class="diagnose-actions">
            <button type="button" class="text-button" @click="reset">Сбросить</button>
            <BaseButton variant="primary" :disabled="!allQuestionsAnswered" @click="runDiagnostics">
              <i class="fa-solid fa-bolt"></i> Диагностировать
            </BaseButton>
          </div>
        </div>
        <div v-if="drivetrainMismatch" class="context-warning" role="status">
          <i class="fa-solid fa-circle-info"></i>
          <span>В профиле указан {{ drivetrainLabel }}, но выбраны симптомы цепи. Проверьте тип привода.</span>
        </div>
        <DiagnosticSafetyNotices :alerts="safetyAlerts" />
      </section>

      <section class="panel zones-panel">
        <header class="panel-heading">
          <div class="heading-icon"><i class="fa-solid fa-motorcycle"></i></div>
          <div><h3>Диагностика по узлу</h3><p>Выберите узел на схеме мотоцикла, чтобы посмотреть типичные неисправности.</p></div>
        </header>
        <DiagnosticsZones :active-zones="activeZones" @zone-click="onZoneClick" />
      </section>

      <section class="panel causes-panel">
        <header class="panel-heading">
          <div class="heading-icon"><i class="fa-solid fa-bullseye"></i></div>
          <div><h3>Возможные причины</h3><p>На основе выбранных симптомов.</p></div>
          <span v-if="results.length" class="count-pill">{{ results.length }}</span>
        </header>
        <div v-if="!hasDiagnosed" class="empty-inline">
          Выберите симптомы и ответьте на уточняющие вопросы, чтобы увидеть возможные причины.
        </div>
        <div v-else-if="!results.length" class="empty-inline">
          Точной причины не найдено. Проверьте выбранные симптомы или обратитесь к специалисту.
        </div>
        <template v-else>
          <p class="result-method-note">Это вероятные причины, а не подтверждённый диагноз.</p>
          <button v-for="(result, index) in results" :key="result.id" type="button" class="cause-row"
            :class="{ selected: selectedRule?.id === result.id }" @click="startSteps(result)">
            <span class="cause-dot" :class="'severity-' + result.severity"></span>
            <span class="cause-copy"><strong>{{ result.title }}</strong><small>{{ result.cause }}</small></span>
            <span class="severity-pill" :class="'severity-' + result.severity">
              {{ index === 0 ? 'Высокая' : index === 1 ? 'Средняя' : 'Низкая' }}
            </span>
            <i class="fa-solid fa-chevron-right"></i>
          </button>
        </template>
        <div v-if="hasDiagnosed" class="causes-footer">
          <button type="button" class="text-button" @click="reset"><i class="fa-solid fa-rotate-right"></i> Пройти заново</button>
        </div>
      </section>

      <section class="panel plan-panel">
        <header class="panel-heading">
          <div class="heading-icon"><i class="fa-regular fa-clipboard"></i></div>
          <div><h3>План проверки</h3><p>Рекомендуемый порядок действий для диагностики.</p></div>
        </header>
        <div v-if="!primaryResult" class="empty-inline">
          После диагностики здесь появятся последовательные шаги проверки.
        </div>
        <div v-else-if="planSteps.length" class="plan-list">
          <button v-for="(step, index) in planSteps" :key="step.title" type="button" class="plan-step"
            :class="{ completed: completedPlanSteps.includes(step.title) }" @click="togglePlanStep(step.title)">
            <span class="step-number"><i v-if="completedPlanSteps.includes(step.title)" class="fa-solid fa-check"></i><template v-else>{{ index + 1 }}</template></span>
            <span class="step-copy"><strong>{{ step.title }}</strong><small>{{ step.description }}</small></span>
            <i class="fa-solid fa-chevron-right step-chevron"></i>
          </button>
          <p class="plan-progress">{{ completedPlanSteps.length }} из {{ planSteps.length }} шагов отмечено</p>
          <button type="button" class="start-plan" @click="startSteps(primaryResult)">
            Открыть пошаговую инструкцию <i class="fa-solid fa-arrow-right"></i>
          </button>
        </div>
        <div v-else class="empty-inline">Для этой причины пока нет пошагового плана.</div>
      </section>
    </div>

    <div v-if="plannedMaintenanceAtMileage.length" class="diagnostic-maintenance-context">
      <h4>План обслуживания по выбранным узлам</h4>
      <ul><li v-for="item in plannedMaintenanceAtMileage" :key="item.id">
        {{ item.title }}: запланировано на {{ item.planned_mileage?.toLocaleString('ru-RU') }} км; текущий пробег — {{ motorcycle.mileage?.toLocaleString('ru-RU') }} км.
      </li></ul>
      <p>Это данные из плана обслуживания, а не подтверждение причины неисправности.</p>
    </div>

    <DiagnosticsStep v-if="selectedRule" :rule="selectedRule" @close="closeSteps" />
  </div>
</template>

<style scoped lang="scss">
.diagnostics-tab { display:flex; flex-direction:column; gap:var(--space-3); color:var(--color-text-primary); min-width:0; }
.diag-banner { display:flex; align-items:center; gap:var(--space-4); padding:var(--space-4); border:1px solid rgba(168,85,247,.25); border-radius:var(--radius-lg); background:rgba(112,0,255,.09); }
.banner-icon,.heading-icon { display:grid; place-items:center; flex:0 0 2.8rem; width:2.8rem; height:2.8rem; border-radius:var(--radius-md); background:rgba(112,0,255,.16); color:#b47aff; font-size:1.35rem; }
.diag-banner h2 { margin:0 0 .2rem; font-size:var(--text-lg); font-weight:var(--fw-bold); }
.diag-banner p,.panel-heading p { margin:0; color:var(--color-text-secondary); font-size:var(--text-sm); line-height:1.45; }
.diagnostic-grid { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:var(--space-3); align-items:stretch; }
.panel { min-width:0; padding:var(--space-4); border:1px solid var(--color-border); border-radius:var(--radius-lg); background:var(--color-surface); }
.panel-heading { display:flex; align-items:center; gap:var(--space-3); margin-bottom:var(--space-3); min-width:0; }
.panel-heading>div:nth-child(2) { min-width:0; flex:1; }
.panel-heading h3 { margin:0 0 .15rem; font-size:var(--text-base); font-weight:var(--fw-semibold); }
.heading-icon { width:2.35rem; height:2.35rem; flex-basis:2.35rem; background:transparent; color:var(--color-text-secondary); font-size:1.2rem; }
.symptom-search { display:flex; align-items:center; gap:.6rem; min-height:2.55rem; padding:0 .8rem; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-text-secondary); }
.symptom-search input { width:100%; min-width:0; border:0; outline:0; background:transparent; color:var(--color-text-primary); font:inherit; font-size:var(--text-sm); }
.symptom-search button { border:0; background:none; color:var(--color-text-secondary); font-size:1.2rem; cursor:pointer; }
.subsection-title { margin:.8rem 0 .5rem; color:var(--color-text-secondary); font-size:var(--text-sm); font-weight:var(--fw-semibold); }
.symptom-chips,.search-results { display:flex; flex-wrap:wrap; gap:.45rem; }
.symptom-chip { display:inline-flex; align-items:center; gap:.4rem; padding:.45rem .7rem; border:1px solid var(--color-border); border-radius:999px; background:var(--color-surface-secondary); color:var(--color-text-primary); font:inherit; font-size:var(--text-xs); cursor:pointer; }
.symptom-chip:hover,.symptom-chip.active { border-color:var(--color-brand); background:var(--color-brand-soft); color:var(--color-brand); }
.systems-title { margin-top:.85rem; }
.system-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.4rem; }
.system-button { display:flex; align-items:center; gap:.5rem; min-width:0; padding:.6rem .65rem; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-text-primary); text-align:left; font:inherit; font-size:var(--text-xs); cursor:pointer; }
.system-button>span { flex:1; min-width:0; }
.system-button .arrow { color:var(--color-text-tertiary); font-size:.65rem; }
.system-button.active,.system-button:hover { border-color:var(--color-brand); color:var(--color-brand); }
.system-symptoms { margin-top:.75rem; padding:.75rem; border:1px solid rgba(168,85,247,.28); border-radius:var(--radius-md); background:rgba(112,0,255,.045); }
.system-symptoms-heading { display:flex; align-items:center; justify-content:space-between; gap:.5rem; margin-bottom:.65rem; }
.system-symptoms-heading h4 { margin:0 0 .15rem; color:var(--color-text-primary); font-size:var(--text-sm); font-weight:var(--fw-semibold); }
.system-symptoms-heading p { margin:0; color:var(--color-text-tertiary); font-size:var(--text-xs); }
.selected-count { flex:0 0 auto; padding:.25rem .5rem; border-radius:999px; background:var(--color-brand-soft); color:var(--color-brand); font-size:var(--text-xs); }
.selected-check { margin-left:.1rem; }
.clear-system-filter { margin-top:.65rem; padding:0; border:0; background:none; color:var(--color-brand); font:inherit; font-size:var(--text-xs); cursor:pointer; }
.zones-panel :deep(.zones-title),.zones-panel :deep(.zones-legend) { display:none; }
.zones-panel :deep(.zones-widget) { gap:0; height:100%; }
.zones-panel :deep(.bike-schema-wrapper) { flex:1; display:flex; align-items:center; padding:.2rem; border:0; background:radial-gradient(circle at center,rgba(112,0,255,.16),transparent 68%); }
.zones-panel :deep(.bike-schema) { width:100%; aspect-ratio:400/240; }
.zones-panel :deep(.zone-marker) { width:clamp(25px,2.4vw,34px); height:clamp(25px,2.4vw,34px); border:1px solid var(--color-brand); background:rgba(15,15,22,.92); color:#fff; }
.causes-panel,.plan-panel { min-height:14rem; }
.count-pill { display:grid; place-items:center; min-width:1.5rem; height:1.5rem; border-radius:50%; background:var(--color-surface-secondary); color:var(--color-text-secondary); font-size:var(--text-xs); }
.empty-inline { padding:1rem .7rem; border:1px dashed var(--color-border); border-radius:var(--radius-md); color:var(--color-text-tertiary); text-align:center; font-size:var(--text-sm); line-height:1.5; }
.result-method-note { margin:0 0 .55rem; color:var(--color-text-tertiary); font-size:var(--text-xs); }
.cause-row { display:flex; align-items:center; gap:.65rem; width:100%; padding:.65rem .5rem; border:0; border-bottom:1px solid var(--color-border); background:transparent; color:var(--color-text-primary); text-align:left; cursor:pointer; }
.cause-row:last-of-type { border-bottom:0; }
.cause-row.selected,.cause-row:hover { border-radius:var(--radius-md); background:var(--color-brand-soft); }
.cause-dot { width:.65rem; height:.65rem; flex:0 0 .65rem; border-radius:50%; background:#f97316; }
.cause-dot.severity-danger { background:#ef4444; }.cause-dot.severity-warning { background:#eab308; }.cause-dot.severity-info { background:#f97316; }
.cause-copy { display:flex; flex:1; min-width:0; flex-direction:column; gap:.15rem; }
.cause-copy strong { font-size:var(--text-sm); font-weight:var(--fw-semibold); }
.cause-copy small { overflow:hidden; color:var(--color-text-secondary); font-size:var(--text-xs); text-overflow:ellipsis; }
.severity-pill { padding:.3rem .55rem; border-radius:999px; background:rgba(234,179,8,.13); color:#eab308; font-size:var(--text-xs); white-space:nowrap; }
.severity-pill.severity-danger { background:rgba(239,68,68,.13); color:#ef4444; }.severity-pill.severity-info { background:rgba(34,197,94,.13); color:#22c55e; }
.causes-footer { display:flex; justify-content:flex-end; padding-top:.5rem; }
.text-button { border:0; background:none; color:var(--color-brand); font:inherit; font-size:var(--text-sm); cursor:pointer; }
.plan-list { display:flex; flex-direction:column; }
.plan-step { display:flex; align-items:center; gap:.7rem; width:100%; padding:.65rem .1rem; border:0; border-bottom:1px solid var(--color-border); background:transparent; color:var(--color-text-primary); text-align:left; cursor:pointer; }
.step-number { display:grid; place-items:center; width:1.8rem; height:1.8rem; flex:0 0 1.8rem; border:1px solid var(--color-border); border-radius:50%; color:var(--color-text-secondary); font-size:var(--text-xs); }
.plan-step.completed .step-number { border-color:var(--color-brand); background:var(--color-brand); color:white; }
.step-copy { display:flex; flex:1; min-width:0; flex-direction:column; gap:.15rem; }
.step-copy strong { font-size:var(--text-sm); font-weight:var(--fw-semibold); }
.step-copy small { color:var(--color-text-secondary); font-size:var(--text-xs); line-height:1.4; }
.step-chevron { color:var(--color-text-tertiary); font-size:.7rem; }
.plan-progress { margin:.6rem 0; color:var(--color-text-tertiary); font-size:var(--text-xs); }
.start-plan { display:flex; align-items:center; justify-content:center; gap:.5rem; width:100%; margin-top:.35rem; padding:.65rem; border:1px solid var(--color-brand); border-radius:var(--radius-md); background:var(--color-brand-soft); color:var(--color-brand); font:inherit; font-size:var(--text-sm); cursor:pointer; }
.questions-inline { margin-top:.9rem; padding-top:.7rem; border-top:1px solid var(--color-border); }
.question-item { padding:.55rem 0; }.question-item p { margin:0 0 .45rem; font-size:var(--text-sm); }
.question-options { display:flex; flex-wrap:wrap; gap:.35rem; }
.option-chip { padding:.4rem .6rem; border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface-secondary); color:var(--color-text-secondary); font:inherit; font-size:var(--text-xs); cursor:pointer; }
.option-chip.active { border-color:var(--color-brand); background:var(--color-brand-soft); color:var(--color-brand); }
.diagnose-actions { display:flex; align-items:center; justify-content:space-between; gap:.5rem; margin-top:.7rem; }
.zone-filter-notice,.context-warning { display:flex; align-items:center; justify-content:space-between; gap:.5rem; margin-top:.6rem; color:var(--color-text-secondary); font-size:var(--text-xs); }
.zone-filter-notice button { border:0; background:none; color:var(--color-brand); cursor:pointer; }
.context-warning { justify-content:flex-start; margin-bottom:.9rem; color:#eab308; }
.symptom-panel :deep(.safety-notices) { margin-top:.9rem; }
.diagnostic-maintenance-context { padding:var(--space-4); border:1px solid var(--color-border); border-radius:var(--radius-md); background:var(--color-surface); color:var(--color-text-secondary); font-size:var(--text-sm); }
.diagnostic-maintenance-context h4 { margin-bottom:.5rem; color:var(--color-text-primary); font-weight:var(--fw-semibold); }
.diagnostic-maintenance-context ul { padding-left:1.2rem; }.diagnostic-maintenance-context>p { margin-top:.5rem; color:var(--color-text-tertiary); font-size:var(--text-xs); }
@media(max-width:1050px) { .diagnostic-grid { grid-template-columns:minmax(0,1fr) minmax(0,1fr); } .system-grid { grid-template-columns:repeat(2,minmax(0,1fr)); } }
@media(max-width:760px) {
  .diagnostic-grid { grid-template-columns:1fr; }
  .zones-panel { min-height:19rem; }
  .zones-panel :deep(.bike-schema) { max-width:34rem; margin:auto; }
  .causes-panel { order:3; }.plan-panel { order:4; }
}
@media(max-width:520px) {
  .diag-banner { align-items:flex-start; padding:.85rem; }
  .banner-icon { width:2.3rem; height:2.3rem; flex-basis:2.3rem; font-size:1.1rem; }
  .diag-banner h2 { font-size:var(--text-base); }
  .panel { padding:.85rem; }
  .panel-heading { gap:.5rem; }
  .heading-icon { width:2rem; height:2rem; flex-basis:2rem; }
  .system-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .cause-row { gap:.45rem; }.severity-pill { display:none; }
  /* Keep the complete bike diagram and every absolutely positioned marker
     inside the panel instead of letting the lower wheel markers overlap
     the next card. */
  .zones-panel { min-height:19rem; }
  .zones-panel :deep(.zones-widget) { height:auto; }
  .zones-panel :deep(.bike-schema-wrapper) {
    flex:0 0 auto;
    min-height:0;
    padding:.35rem .2rem .75rem;
    overflow:visible;
  }
  .zones-panel :deep(.bike-schema) {
    width:100%;
    max-width:34rem;
    aspect-ratio:400 / 280;
    margin:0 auto;
  }
  .zones-panel :deep(.bike-img) { object-fit:contain; }
}
</style>
