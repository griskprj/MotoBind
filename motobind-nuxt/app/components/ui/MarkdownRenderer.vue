<template>
  <div ref="markdownRoot" class="markdown-body" v-html="html" />
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { marked } from 'marked'

declare global {
  interface Window {
    renderMathInElement?: (
      element: HTMLElement,
      options?: {
        delimiters?: Array<{ left: string; right: string; display: boolean }>
        throwOnError?: boolean
      },
    ) => void
  }
}

const props = defineProps<{ content: string }>()
const markdownRoot = ref<HTMLElement | null>(null)
let mathRendererPromise: Promise<void> | null = null

marked.setOptions({ breaks: true, gfm: true })

function escapeHtml(value: string) {
  return value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

const html = computed(() => {
  if (!props.content) return ''

  // Сначала изымаем LaTeX из Markdown. Иначе marked может удалить
  // обратные слеши в \[...\] и \\(...\\), сломав разделители.
  const formulas: Array<{ source: string; display: boolean }> = []
  const tokenPrefix = 'MOTOBINDLATEXTOKEN'
  let source = props.content

  const protect = (pattern: RegExp, display: boolean) => {
    source = source.replace(pattern, (match) => {
      const token = `${tokenPrefix}${formulas.length}END`
      formulas.push({ source: match, display })
      return token
    })
  }

  // Блочные формулы обрабатываем раньше строчных.
  protect(/\\\\\[[\s\S]*?\\\\\]/g, true)
  protect(/\$\$[\s\S]*?\$\$/g, true)
  protect(/\\\\\([\s\S]*?\\\\\)/g, false)
  protect(/(?<!\\\\)\$(?!\$)(?:\\\\.|[^$\n])*?\$/g, false)

  let rendered = marked.parse(source) as string

  // Возвращаем формулы уже после Markdown-парсинга, сохраняя исходные
  // LaTeX-разделители и экранируя HTML внутри формул.
  formulas.forEach((formula, index) => {
    const token = `${tokenPrefix}${index}END`
    const safeSource = escapeHtml(formula.source)
    const wrapper = formula.display
      ? `<div class="math-source">${safeSource}</div>`
      : `<span class="math-source">${safeSource}</span>`
    rendered = rendered.replace(token, wrapper)
  })

  return rendered
})

function loadScript(src: string): Promise<void> {
  return new Promise((resolve, reject) => {
    const existing = document.querySelector<HTMLScriptElement>(`script[src="${src}"]`)
    if (existing?.dataset.loaded === 'true') return resolve()

    const script = existing || document.createElement('script')
    script.src = src
    script.async = true
    script.onload = () => {
      script.dataset.loaded = 'true'
      resolve()
    }
    script.onerror = () => reject(new Error(`Не удалось загрузить ${src}`))
    if (!existing) document.head.appendChild(script)
  })
}

async function ensureMathRenderer() {
  if (!mathRendererPromise) {
    mathRendererPromise = (async () => {
      const cssHref = 'https://cdn.jsdelivr.net/npm/katex@0.16.22/dist/katex.min.css'
      if (!document.querySelector(`link[href="${cssHref}"]`)) {
        const link = document.createElement('link')
        link.rel = 'stylesheet'
        link.href = cssHref
        document.head.appendChild(link)
      }

      await loadScript('https://cdn.jsdelivr.net/npm/katex@0.16.22/dist/katex.min.js')
      await loadScript('https://cdn.jsdelivr.net/npm/katex@0.16.22/dist/contrib/auto-render.min.js')
    })().catch((error) => {
      mathRendererPromise = null
      console.error('[MarkdownRenderer] Не удалось загрузить KaTeX:', error)
      throw error
    })
  }
  return mathRendererPromise
}

async function renderMath() {
  if (!import.meta.client || !markdownRoot.value) return

  try {
    await ensureMathRenderer()
    await nextTick()
    if (!markdownRoot.value || !window.renderMathInElement) return

    window.renderMathInElement(markdownRoot.value, {
      delimiters: [
        { left: '$$', right: '$$', display: true },
        { left: '\\\\[', right: '\\\\]', display: true },
        { left: '$', right: '$', display: false },
        { left: '\\\\(', right: '\\\\)', display: false },
      ],
      throwOnError: false,
    })
  } catch (error) {
    console.error('[MarkdownRenderer] Ошибка рендеринга формул:', error)
  }
}

onMounted(renderMath)
watch(html, async () => {
  await nextTick()
  await renderMath()
})
</script>

<style scoped lang="scss">
.markdown-body {
  font-size: var(--text-base);
  line-height: var(--leading-relaxed);
  color: var(--color-text);

  :deep(p) { margin: 0 0 1em; }
  :deep(h1), :deep(h2), :deep(h3) { margin-top: 1.5em; margin-bottom: 0.5em; font-weight: var(--fw-semibold); }
  :deep(ul), :deep(ol) { padding-left: 1.5em; margin-bottom: 1em; }
  :deep(a) { color: var(--color-brand); text-decoration: underline; }
  :deep(code) { background: var(--color-surface-secondary); padding: 2px 6px; border-radius: var(--radius-sm); font-family: var(--font-mono); }
  :deep(pre) { background: var(--color-surface-secondary); padding: 12px 16px; border-radius: var(--radius-md); overflow-x: auto; }
  :deep(img) { max-width: 100%; border-radius: var(--radius-md); margin: 0.5em 0; }
  :deep(.math-source) { white-space: normal; }
  :deep(.katex-display) { overflow-x: auto; overflow-y: hidden; padding: 0.35em 0; margin: 1em 0; }
  :deep(.katex) { font-size: 1.08em; }
}
</style>
