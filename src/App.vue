<script setup lang="ts">
import { computed, watchEffect } from 'vue'
import { theme } from 'ant-design-vue'
import zhCN from 'ant-design-vue/es/locale/zh_CN'
import { useAppStore } from '@/stores/app'

const appStore = useAppStore()

function withAlpha(hex: string, alpha: number): string {
  const normalized = hex.replace('#', '')
  const full = normalized.length === 3 ? normalized.split('').map((c) => c + c).join('') : normalized
  const r = Number.parseInt(full.slice(0, 2), 16)
  const g = Number.parseInt(full.slice(2, 4), 16)
  const b = Number.parseInt(full.slice(4, 6), 16)
  return `rgba(${r}, ${g}, ${b}, ${alpha})`
}

const antdTheme = computed(() => {
  const dark = appStore.isDark
  return {
    algorithm: dark ? theme.darkAlgorithm : theme.defaultAlgorithm,
    token: {
      colorPrimary: appStore.primaryColor,
      colorInfo: appStore.primaryColor,
      colorSuccess: '#10b981',
      colorWarning: '#f59e0b',
      colorError: '#f43f5e',
      colorBgLayout: dark ? '#070d19' : '#f4f6fa',
      colorBgContainer: dark ? '#0f1828' : '#ffffff',
      colorBgElevated: dark ? '#142033' : '#ffffff',
      colorText: dark ? '#e7edf7' : '#172033',
      colorTextSecondary: dark ? '#94a3b8' : '#64748b',
      colorBorder: dark ? '#2a3a55' : '#e2e8f0',
      colorBorderSecondary: dark ? '#1e2b40' : '#e9edf4',
      borderRadius: 8,
      controlHeight: 36,
      fontFamily:
        "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif",
    },
    components: {
      Layout: {
        bodyBg: 'transparent',
        headerBg: 'transparent',
        siderBg: '#0d1526',
        triggerBg: '#131e33',
      },
      Menu: {
        darkItemBg: 'transparent',
        darkSubMenuItemBg: 'transparent',
        darkPopupBg: '#131e33',
        darkItemColor: '#94a3b8',
        darkItemHoverColor: '#ffffff',
        darkItemSelectedBg: withAlpha(appStore.primaryColor, dark ? 0.28 : 0.2),
        darkItemSelectedColor: '#ffffff',
        itemBorderRadius: 9,
        itemMarginInline: 10,
      },
      Button: {
        fontWeight: 500,
        primaryShadow: 'none',
      },
      Card: {
        headerFontSize: 15,
      },
      Table: {
        headerBg: dark ? '#0b1423' : '#f8fafc',
        headerColor: dark ? '#94a3b8' : '#64748b',
        rowHoverBg: dark ? '#162238' : '#f7f9fd',
        borderColor: dark ? '#1e2b40' : '#e9edf4',
      },
      Tabs: {
        itemSelectedColor: appStore.primaryColor,
        inkBarColor: appStore.primaryColor,
      },
      Input: {
        activeShadow: `0 0 0 3px ${withAlpha(appStore.primaryColor, 0.1)}`,
      },
      Select: {
        optionSelectedBg: withAlpha(appStore.primaryColor, 0.1),
      },
    },
  }
})

watchEffect(() => {
  const root = document.documentElement
  root.dataset.theme = appStore.themeMode
  root.style.setProperty('--brand-color', appStore.primaryColor)
  root.style.setProperty('--brand-color-dark', appStore.primaryColor)
  const meta = document.querySelector('meta[name="theme-color"]')
  meta?.setAttribute('content', appStore.isDark ? '#070d19' : '#ffffff')
})
</script>

<template>
  <a-config-provider :locale="zhCN" :theme="antdTheme">
    <router-view />
  </a-config-provider>
</template>
