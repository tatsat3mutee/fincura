export type Theme = 'system' | 'light' | 'dark'
const KEY = 'fincura_theme'
const dark = window.matchMedia('(prefers-color-scheme: dark)')

export const getTheme = (): Theme => (localStorage.getItem(KEY) as Theme | null) ?? 'system'

/** index.html runs the same rule before the first paint. */
export function applyTheme(theme: Theme = getTheme()) {
  localStorage.setItem(KEY, theme)
  document.documentElement.dataset.theme = theme === 'system' ? (dark.matches ? 'dark' : 'light') : theme
}

dark.addEventListener('change', () => applyTheme())
