<script setup lang="ts">
import type { AdminUser } from '~/types'

definePageMeta({ middleware: ['auth', 'admin'] })
useSeoMeta({ title: 'Рассылки — Админка', robots: 'noindex' })

type MailingStatus = 'queued' | 'sending' | 'completed' | 'partial' | 'failed'
type Mailing = {
  id: number
  subject: string
  content?: string
  target: 'all' | 'active' | 'admins' | 'user' | string
  status: MailingStatus
  created_by_email: string
  total_count: number
  sent_count: number
  failed_count: number
  skipped_count: number
  failed_emails?: string[]
  recipient_emails?: string[]
  created_at: string
  started_at?: string | null
  completed_at?: string | null
}

const api = useApi()
const toast = useToast()

const mailings = ref<Mailing[]>([])
const loading = ref(false)
const page = ref(1)
const totalPages = ref(1)

const form = reactive({
  subject: '',
  content: '',
  target: 'all' as 'all' | 'active' | 'admins' | 'user',
  user_id: undefined as number | undefined,
})
const submitting = ref(false)
const showPreview = ref(false)

const userSearch = ref('')
const debouncedUserSearch = useDebounce(userSearch, 300)
const userResults = ref<AdminUser[]>([])
const searchingUsers = ref(false)
const selectedUser = ref<AdminUser | null>(null)

const selectedMailing = ref<Mailing | null>(null)
const loadingDetails = ref(false)

async function loadMailings() {
  loading.value = true
  try {
    const result = await api.admin.getMailings({ page: page.value, per_page: 20 })
    mailings.value = result.mailings
    totalPages.value = result.pages
  } catch (error: any) {
    toast.error(error?.message || 'Не удалось загрузить историю рассылок')
  } finally {
    loading.value = false
  }
}

async function searchUsers() {
  if (form.target !== 'user' || debouncedUserSearch.value.trim().length < 2) {
    userResults.value = []
    return
  }
  searchingUsers.value = true
  try {
    const result = await api.admin.getUsers({
      page: 1,
      per_page: 8,
      search: debouncedUserSearch.value.trim(),
    })
    userResults.value = result.users
  } catch {
    userResults.value = []
  } finally {
    searchingUsers.value = false
  }
}

watch(debouncedUserSearch, searchUsers)
watch(() => form.target, (target) => {
  if (target !== 'user') {
    selectedUser.value = null
    form.user_id = undefined
    userSearch.value = ''
    userResults.value = []
  }
})

onMounted(loadMailings)

function chooseUser(user: AdminUser) {
  selectedUser.value = user
  form.user_id = user.id
  userSearch.value = ''
  userResults.value = []
}

function clearSelectedUser() {
  selectedUser.value = null
  form.user_id = undefined
}

async function submitMailing() {
  if (!form.subject.trim() || !form.content.trim()) {
    toast.error('Заполни тему и содержание письма')
    return
  }
  if (form.target === 'user' && !form.user_id) {
    toast.error('Сначала выбери пользователя')
    return
  }

  const audience = form.target === 'user'
    ? selectedUser.value?.email
    : ({ all: 'всем пользователям', active: 'активным пользователям', admins: 'администраторам' } as const)[form.target]
  if (!confirm(`Запустить отправку ${audience}? Письма будут отправлены по email.`)) return

  submitting.value = true
  try {
    await api.admin.createMailing({
      subject: form.subject.trim(),
      content: form.content.trim(),
      target: form.target,
      user_id: form.user_id,
    })
    toast.success('Отправка запущена')
    form.subject = ''
    form.content = ''
    form.target = 'all'
    showPreview.value = false
    page.value = 1
    await loadMailings()
  } catch (error: any) {
    toast.error(error?.message || 'Не удалось запустить отправку')
  } finally {
    submitting.value = false
  }
}

async function openDetails(mailing: Mailing) {
  selectedMailing.value = mailing
  loadingDetails.value = true
  try {
    const result = await api.admin.getMailing(mailing.id)
    selectedMailing.value = result.mailing
  } catch (error: any) {
    toast.error(error?.message || 'Не удалось загрузить подробности')
  } finally {
    loadingDetails.value = false
  }
}

const targetLabels: Record<string, string> = {
  all: 'Все пользователи',
  active: 'Активные пользователи',
  admins: 'Администраторы',
  user: 'Личное письмо',
}
const statusLabels: Record<MailingStatus, string> = {
  queued: 'В очереди',
  sending: 'Отправляется',
  completed: 'Завершена',
  partial: 'Частично отправлена',
  failed: 'Ошибка',
}
const statusClasses: Record<MailingStatus, string> = {
  queued: 'status--queued',
  sending: 'status--sending',
  completed: 'status--completed',
  partial: 'status--partial',
  failed: 'status--failed',
}

function formatDate(value?: string | null) {
  if (!value) return '—'
  return new Date(value).toLocaleString('ru-RU', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}
</script>

<template>
  <div class="mailings-page">
    <header class="page-header">
      <div>
        <h1 class="page-title">Рассылки</h1>
        <p class="page-subtitle">Личные письма пользователям и массовые email-рассылки.</p>
      </div>
      <BaseButton variant="secondary" :disabled="loading" @click="loadMailings">
        <i class="fa-solid fa-rotate" :class="{ 'fa-spin': loading }"></i>
        Обновить
      </BaseButton>
    </header>

    <BaseCard padding="lg" class="composer-card">
      <div class="section-heading">
        <div>
          <h2>Новое письмо</h2>
          <p>Выбери получателя, напиши тему и содержание.</p>
        </div>
        <span class="section-icon"><i class="fa-solid fa-paper-plane"></i></span>
      </div>

      <form class="mailing-form" @submit.prevent="submitMailing">
        <div class="field">
          <label for="mailing-target">Получатели</label>
          <select id="mailing-target" v-model="form.target" class="control">
            <option value="all">Все пользователи с включёнными подписками</option>
            <option value="active">Только активные пользователи</option>
            <option value="admins">Только администраторы</option>
            <option value="user">Одному пользователю</option>
          </select>
          <p class="field-hint">Массовые письма получают только пользователи, разрешившие email-уведомления и новостную рассылку.</p>
        </div>

        <div v-if="form.target === 'user'" class="field">
          <label>Пользователь</label>
          <div v-if="selectedUser" class="selected-user">
            <div class="selected-user-info">
              <strong>{{ selectedUser.username }}</strong>
              <span>{{ selectedUser.email }}</span>
            </div>
            <button type="button" class="clear-user" aria-label="Убрать пользователя" @click="clearSelectedUser">
              <i class="fa-solid fa-xmark"></i>
            </button>
          </div>
          <template v-else>
            <input v-model="userSearch" class="control" type="search" placeholder="Начни вводить имя или email..." autocomplete="off" />
            <div v-if="searchingUsers" class="search-state">Поиск пользователей...</div>
            <div v-else-if="userResults.length" class="user-results">
              <button v-for="user in userResults" :key="user.id" type="button" class="user-result" @click="chooseUser(user)">
                <span><strong>{{ user.username }}</strong><small>{{ user.email }}</small></span>
                <i class="fa-solid fa-arrow-turn-down"></i>
              </button>
            </div>
            <p v-else-if="userSearch.trim().length >= 2" class="field-hint">Пользователи не найдены.</p>
            <p v-else class="field-hint">Введи минимум два символа для поиска.</p>
          </template>
          <p class="field-hint">Личное письмо учитывает настройку email-уведомлений пользователя, но не требует подписки на новости.</p>
        </div>

        <div class="field">
          <label for="mailing-subject">Тема письма</label>
          <input id="mailing-subject" v-model="form.subject" class="control" maxlength="255" placeholder="Например, важное обновление MotoBind" required />
        </div>

        <div class="field">
          <div class="label-row">
            <label for="mailing-content">Содержание</label>
            <button type="button" class="text-action" @click="showPreview = !showPreview">
              <i :class="showPreview ? 'fa-solid fa-pen' : 'fa-regular fa-eye'"></i>
              {{ showPreview ? 'Редактировать' : 'Предпросмотр' }}
            </button>
          </div>
          <textarea
            v-if="!showPreview"
            id="mailing-content"
            v-model="form.content"
            class="control content-editor"
            placeholder="Текст письма. Можно использовать HTML-разметку."
            rows="9"
            required
          ></textarea>
          <div v-else class="email-preview" v-html="form.content || '<span class=&quot;preview-placeholder&quot;>Здесь появится содержание письма</span>'"></div>
          <p class="field-hint">Поддерживается HTML-разметка. Не вставляй скрипты и сторонние формы.</p>
        </div>

        <div class="form-footer">
          <span class="delivery-note"><i class="fa-solid fa-circle-info"></i> Отправка выполняется в фоне. Результат появится в истории.</span>
          <BaseButton type="submit" :loading="submitting" :disabled="submitting || !form.subject.trim() || !form.content.trim() || (form.target === 'user' && !form.user_id)">
            <i class="fa-solid fa-paper-plane"></i>
            Запустить отправку
          </BaseButton>
        </div>
      </form>
    </BaseCard>

    <section class="history-section">
      <div class="section-heading history-heading">
        <div>
          <h2>История отправок</h2>
          <p>Все отправленные и запущенные письма.</p>
        </div>
        <span class="history-count">{{ mailings.length }} на странице</span>
      </div>

      <BaseCard padding="none" class="history-card">
        <div v-if="loading && !mailings.length" class="loading-state">
          <BaseSkeleton v-for="i in 4" :key="i" height="58px" />
        </div>
        <div v-else-if="!mailings.length" class="empty-state">
          <i class="fa-regular fa-envelope-open"></i>
          <strong>Рассылок пока нет</strong>
          <span>Создай первое письмо — оно появится здесь.</span>
        </div>
        <div v-else class="table-wrap">
          <table class="mailings-table">
            <thead>
              <tr>
                <th>Письмо</th>
                <th>Получатели</th>
                <th>Результат</th>
                <th>Статус</th>
                <th>Дата</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="mailing in mailings" :key="mailing.id">
                <td>
                  <div class="mailing-subject">{{ mailing.subject }}</div>
                  <div class="mailing-author">{{ mailing.created_by_email || 'Администратор' }}</div>
                </td>
                <td>
                  <span class="target-label">{{ targetLabels[mailing.target] || mailing.target }}</span>
                  <small>{{ mailing.total_count }} адрес.</small>
                </td>
                <td>
                  <div class="result-counts">
                    <span class="sent-count">{{ mailing.sent_count }} доставлено</span>
                    <span v-if="mailing.failed_count" class="failed-count">{{ mailing.failed_count }} ошибок</span>
                    <span v-if="mailing.skipped_count" class="skipped-count">{{ mailing.skipped_count }} пропущено</span>
                  </div>
                </td>
                <td><span class="status-pill" :class="statusClasses[mailing.status]">{{ statusLabels[mailing.status] || mailing.status }}</span></td>
                <td class="date-cell">{{ formatDate(mailing.created_at) }}</td>
                <td><button type="button" class="details-button" @click="openDetails(mailing)">Подробнее <i class="fa-solid fa-arrow-right"></i></button></td>
              </tr>
            </tbody>
          </table>
        </div>
      </BaseCard>

      <div v-if="totalPages > 1" class="pagination">
        <BaseButton variant="secondary" :disabled="page <= 1 || loading" @click="page--; loadMailings()"><i class="fa-solid fa-chevron-left"></i></BaseButton>
        <span>Страница {{ page }} из {{ totalPages }}</span>
        <BaseButton variant="secondary" :disabled="page >= totalPages || loading" @click="page++; loadMailings()"><i class="fa-solid fa-chevron-right"></i></BaseButton>
      </div>
    </section>

    <BaseModal v-if="selectedMailing" :title="`Рассылка #${selectedMailing.id}`" @close="selectedMailing = null">
      <div v-if="loadingDetails" class="details-loading"><BaseSkeleton height="80px" /></div>
      <div v-else class="mailing-details">
        <div class="detail-meta">
          <span class="status-pill" :class="statusClasses[selectedMailing.status]">{{ statusLabels[selectedMailing.status] || selectedMailing.status }}</span>
          <span>{{ formatDate(selectedMailing.created_at) }}</span>
        </div>
        <h3>{{ selectedMailing.subject }}</h3>
        <p class="detail-target">{{ targetLabels[selectedMailing.target] || selectedMailing.target }} · {{ selectedMailing.total_count }} получателей</p>
        <div class="detail-stats">
          <div><strong class="sent-count">{{ selectedMailing.sent_count }}</strong><span>Доставлено</span></div>
          <div><strong class="failed-count">{{ selectedMailing.failed_count }}</strong><span>Ошибок</span></div>
          <div><strong>{{ selectedMailing.skipped_count }}</strong><span>Пропущено</span></div>
        </div>
        <div class="detail-content">
          <strong>Содержание письма</strong>
          <div class="email-preview" v-html="selectedMailing.content || ''"></div>
        </div>
        <div v-if="selectedMailing.recipient_emails?.length" class="recipient-list">
          <strong>Получатели ({{ selectedMailing.recipient_emails.length }})</strong>
          <div>{{ selectedMailing.recipient_emails.join(', ') }}</div>
        </div>
        <div v-if="selectedMailing.failed_emails?.length" class="recipient-list recipient-list--failed">
          <strong>Не удалось отправить</strong>
          <div>{{ selectedMailing.failed_emails.join(', ') }}</div>
        </div>
      </div>
      <template #footer>
        <BaseButton variant="secondary" @click="selectedMailing = null">Закрыть</BaseButton>
      </template>
    </BaseModal>
  </div>
</template>

<style scoped lang="scss">
.mailings-page { display: flex; flex-direction: column; gap: var(--space-5); min-width: 0; }
.page-header { display: flex; justify-content: space-between; align-items: flex-start; gap: var(--space-3); }
.page-title { font-size: var(--text-2xl); font-weight: var(--fw-bold); }
.page-subtitle, .section-heading p { color: var(--color-text-secondary); margin-top: var(--space-1); font-size: var(--text-sm); }
.composer-card, .history-card { border: 1px solid var(--color-border); }
.section-heading { display: flex; align-items: center; justify-content: space-between; gap: var(--space-3); margin-bottom: var(--space-4); }
.section-heading h2 { font-size: var(--text-lg); font-weight: var(--fw-semibold); }
.section-icon { display: grid; place-items: center; width: 40px; height: 40px; border-radius: var(--radius-md); color: var(--color-brand); background: var(--color-brand-soft); }
.mailing-form { display: flex; flex-direction: column; gap: var(--space-4); }
.field { display: flex; flex-direction: column; gap: var(--space-2); min-width: 0; }
.field label { font-size: var(--text-sm); font-weight: var(--fw-medium); color: var(--color-text); }
.control { width: 100%; padding: 11px 13px; border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface); color: var(--color-text); font: inherit; font-size: var(--text-sm); transition: border-color var(--transition-fast), box-shadow var(--transition-fast); }
.control:focus { outline: none; border-color: var(--color-brand); box-shadow: var(--shadow-focus); }
.content-editor { resize: vertical; min-height: 180px; font-family: var(--font-mono); font-size: var(--text-xs); line-height: 1.6; }
.field-hint { color: var(--color-text-tertiary); font-size: var(--text-xs); line-height: 1.5; }
.label-row { display: flex; align-items: center; justify-content: space-between; gap: var(--space-2); }
.text-action { display: inline-flex; align-items: center; gap: 6px; color: var(--color-brand); font-size: var(--text-xs); background: none; border: 0; cursor: pointer; }
.email-preview { min-height: 90px; max-height: 420px; overflow: auto; padding: var(--space-4); border: 1px solid var(--color-border); border-radius: var(--radius-md); background: #fff; color: #252525; font-size: 14px; line-height: 1.65; }
.email-preview :deep(img) { max-width: 100%; height: auto; }
.email-preview :deep(a) { color: #7c3aed; }
.preview-placeholder { color: #888; }
.form-footer { display: flex; align-items: center; justify-content: space-between; gap: var(--space-3); padding-top: var(--space-3); border-top: 1px solid var(--color-border-light); }
.delivery-note { display: flex; align-items: center; gap: 8px; color: var(--color-text-tertiary); font-size: var(--text-xs); }
.selected-user { display: flex; align-items: center; justify-content: space-between; padding: 11px 13px; border: 1px solid var(--color-brand); border-radius: var(--radius-md); background: var(--color-brand-soft); }
.selected-user-info { display: flex; flex-direction: column; gap: 2px; font-size: var(--text-sm); }
.selected-user-info span { color: var(--color-text-secondary); font-size: var(--text-xs); }
.clear-user { color: var(--color-text-secondary); padding: 5px; cursor: pointer; background: none; border: 0; }
.user-results { display: flex; flex-direction: column; border: 1px solid var(--color-border); border-radius: var(--radius-md); overflow: hidden; }
.user-result { display: flex; align-items: center; justify-content: space-between; padding: 10px 13px; text-align: left; background: var(--color-surface); color: var(--color-text); border: 0; border-bottom: 1px solid var(--color-border-light); cursor: pointer; }
.user-result:last-child { border-bottom: 0; }.user-result:hover { background: var(--color-surface-hover); }
.user-result span { display: flex; flex-direction: column; gap: 2px; }.user-result small { color: var(--color-text-tertiary); }.user-result i { color: var(--color-brand); }
.search-state { padding: 10px 0; color: var(--color-text-tertiary); font-size: var(--text-xs); }
.history-section { display: flex; flex-direction: column; gap: var(--space-3); }
.history-heading { margin-bottom: 0; }.history-count { color: var(--color-text-tertiary); font-size: var(--text-xs); }
.table-wrap { overflow-x: auto; }.mailings-table { width: 100%; border-collapse: collapse; font-size: var(--text-sm); }
.mailings-table th { padding: var(--space-3); text-align: left; color: var(--color-text-tertiary); font-size: var(--text-xs); font-weight: var(--fw-semibold); white-space: nowrap; border-bottom: 1px solid var(--color-border); }
.mailings-table td { padding: var(--space-3); vertical-align: middle; border-bottom: 1px solid var(--color-border-light); }
.mailings-table tr:last-child td { border-bottom: 0; }
.mailing-subject { max-width: 260px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: var(--fw-medium); }
.mailing-author, .target-label, .mailings-table td small { display: block; color: var(--color-text-tertiary); font-size: var(--text-xs); margin-top: 3px; }
.result-counts { display: flex; flex-direction: column; gap: 3px; font-size: var(--text-xs); white-space: nowrap; }
.sent-count { color: var(--color-success-strong); }.failed-count { color: var(--color-danger-strong); }.skipped-count { color: var(--color-text-tertiary); }
.status-pill { display: inline-flex; align-items: center; padding: 4px 9px; border-radius: var(--radius-full); font-size: var(--text-xs); font-weight: var(--fw-medium); white-space: nowrap; }
.status--queued { background: var(--color-surface-secondary); color: var(--color-text-secondary); }
.status--sending { background: var(--color-info-soft); color: var(--color-info); }
.status--completed { background: var(--color-success-soft); color: var(--color-success-strong); }
.status--partial { background: var(--color-warning-soft); color: var(--color-warning-strong); }
.status--failed { background: var(--color-danger-soft); color: var(--color-danger-strong); }
.date-cell { color: var(--color-text-secondary); font-size: var(--text-xs); white-space: nowrap; }
.details-button { display: inline-flex; align-items: center; gap: 6px; color: var(--color-brand); font-size: var(--text-xs); background: none; border: 0; cursor: pointer; white-space: nowrap; }
.empty-state { display: flex; flex-direction: column; align-items: center; gap: var(--space-2); padding: var(--space-8); color: var(--color-text-secondary); text-align: center; }
.empty-state i { font-size: 26px; color: var(--color-text-tertiary); margin-bottom: var(--space-1); }
.empty-state strong { color: var(--color-text); }.empty-state span { font-size: var(--text-sm); }
.loading-state { display: flex; flex-direction: column; gap: var(--space-2); padding: var(--space-4); }
.pagination { display: flex; align-items: center; justify-content: center; gap: var(--space-3); font-size: var(--text-sm); color: var(--color-text-secondary); }
.mailing-details { display: flex; flex-direction: column; gap: var(--space-3); min-width: 0; }
.detail-meta { display: flex; align-items: center; gap: var(--space-3); color: var(--color-text-tertiary); font-size: var(--text-xs); }
.mailing-details h3 { font-size: var(--text-lg); font-weight: var(--fw-semibold); }
.detail-target { color: var(--color-text-secondary); font-size: var(--text-sm); }
.detail-stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: var(--space-2); }
.detail-stats > div { display: flex; flex-direction: column; gap: 2px; padding: var(--space-3); background: var(--color-surface-secondary); border-radius: var(--radius-md); }
.detail-stats strong { font-size: var(--text-xl); }.detail-stats span { color: var(--color-text-tertiary); font-size: var(--text-xs); }
.detail-content, .recipient-list { display: flex; flex-direction: column; gap: var(--space-2); font-size: var(--text-sm); }
.recipient-list > div { padding: var(--space-3); background: var(--color-surface-secondary); border-radius: var(--radius-md); color: var(--color-text-secondary); font-size: var(--text-xs); line-height: 1.6; overflow-wrap: anywhere; }
.recipient-list--failed > div { background: var(--color-danger-soft); }
.details-loading { min-width: 300px; }
@media (max-width: 700px) {
  .page-header, .form-footer { flex-direction: column; align-items: stretch; }
  .form-footer :deep(button) { width: 100%; }
  .section-heading { align-items: flex-start; }
  .mailings-table { min-width: 850px; }
}
</style>
