import { ref, onMounted, watch } from 'vue'

const THEME_KEY = 'sf_theme'
export type Theme = 'dark' | 'light'

const theme = ref<Theme>('light')

function applyTheme(value: Theme) {
  document.documentElement.setAttribute('data-theme', value)
  try {
    localStorage.setItem(THEME_KEY, value)
  } catch (_) {}
}

export function useTheme() {
  onMounted(() => {
    try {
      const saved = localStorage.getItem(THEME_KEY) as Theme | null
      if (saved === 'dark' || saved === 'light') {
        theme.value = saved
      }
    } catch (_) {}
    applyTheme(theme.value)
  })

  watch(theme, applyTheme)

  function setTheme(value: Theme) {
    theme.value = value
  }

  function toggleTheme() {
    theme.value = theme.value === 'dark' ? 'light' : 'dark'
  }

  return { theme, setTheme, toggleTheme }
}
