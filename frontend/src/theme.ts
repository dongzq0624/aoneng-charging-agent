import { readonly, ref } from 'vue';

export type ThemeMode = 'dark' | 'light';

const STORAGE_KEY = 'aoneng-theme';
const themeMode = ref<ThemeMode>('dark');

function normalizeTheme(value: string | null): ThemeMode {
  return value === 'light' ? 'light' : 'dark';
}

function applyTheme(mode: ThemeMode) {
  const root = document.documentElement;
  root.dataset.theme = mode;
  root.style.colorScheme = mode;
  document
    .querySelector('meta[name="theme-color"]')
    ?.setAttribute('content', mode === 'light' ? '#f4f8fd' : '#050b14');
}

export function initTheme() {
  let stored: string | null = null;
  try {
    stored = window.localStorage.getItem(STORAGE_KEY);
  } catch {
    stored = null;
  }
  themeMode.value = normalizeTheme(stored);
  applyTheme(themeMode.value);
}

export function useTheme() {
  function setTheme(mode: ThemeMode) {
    themeMode.value = mode;
    applyTheme(mode);
    try {
      window.localStorage.setItem(STORAGE_KEY, mode);
    } catch {
      // 本地存储不可用时仅切换当前会话主题
    }
  }

  return {
    themeMode: readonly(themeMode),
    setTheme,
    toggleTheme() {
      setTheme(themeMode.value === 'dark' ? 'light' : 'dark');
    },
  };
}
