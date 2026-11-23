import { computed, ref, watch } from 'vue'
import { defineStore } from 'pinia'
import { APP_SETTINGS_KEY, getStorage, setStorage } from '@/utils/storage'

export type ThemeMode = 'light' | 'dark'

interface AppSettings {
  collapsed: boolean
  themeMode: ThemeMode
  primaryColor: string
  showTabs: boolean
  fixedHeader: boolean
}

const defaultSettings: AppSettings = {
  collapsed: false,
  themeMode: 'light',
  primaryColor: '#6366f1',
  showTabs: true,
  fixedHeader: true,
}

export const useAppStore = defineStore('app', () => {
  const saved = getStorage<Partial<AppSettings>>(APP_SETTINGS_KEY, {})
  const settings = { ...defaultSettings, ...saved }

  const collapsed = ref(settings.collapsed)
  const themeMode = ref<ThemeMode>(settings.themeMode)
  const primaryColor = ref(settings.primaryColor)
  const showTabs = ref(settings.showTabs)
  const fixedHeader = ref(settings.fixedHeader)
  const settingsOpen = ref(false)
  const isMobile = ref(false)

  const isDark = computed(() => themeMode.value === 'dark')

  function persist(): void {
    setStorage(APP_SETTINGS_KEY, {
      collapsed: collapsed.value,
      themeMode: themeMode.value,
      primaryColor: primaryColor.value,
      showTabs: showTabs.value,
      fixedHeader: fixedHeader.value,
    })
  }

  function toggleSidebar(): void {
    collapsed.value = !collapsed.value
  }

  function setCollapsed(value: boolean): void {
    collapsed.value = value
  }

  function toggleTheme(): void {
    themeMode.value = isDark.value ? 'light' : 'dark'
  }

  function setThemeMode(mode: ThemeMode): void {
    themeMode.value = mode
  }

  function setPrimaryColor(color: string): void {
    primaryColor.value = color
  }

  function setShowTabs(value: boolean): void {
    showTabs.value = value
  }

  function setFixedHeader(value: boolean): void {
    fixedHeader.value = value
  }

  function setMobile(value: boolean): void {
    isMobile.value = value
    if (value) collapsed.value = true
  }

  watch([collapsed, themeMode, primaryColor, showTabs, fixedHeader], persist)

  return {
    collapsed,
    themeMode,
    primaryColor,
    showTabs,
    fixedHeader,
    settingsOpen,
    isMobile,
    isDark,
    toggleSidebar,
    setCollapsed,
    toggleTheme,
    setThemeMode,
    setPrimaryColor,
    setShowTabs,
    setFixedHeader,
    setMobile,
  }
})
