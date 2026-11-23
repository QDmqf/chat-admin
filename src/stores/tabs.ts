import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import type { RouteLocationNormalizedLoaded } from 'vue-router'
import type { TabItem } from '@/types'

const HOME_TAB: TabItem = {
  title: '订单管理',
  path: '/business/orders',
  name: 'BusinessOrders',
  affix: true,
}

export const useTabsStore = defineStore('tabs', () => {
  const tabs = ref<TabItem[]>([{ ...HOME_TAB }])

  const cachedViews = computed(() =>
    tabs.value.map((tab) => tab.name).filter((name): name is string => Boolean(name)),
  )

  function addTab(route: RouteLocationNormalizedLoaded): void {
    if (route.meta.hideTab || !route.meta.title) return
    const existing = tabs.value.find((tab) => tab.path === route.path)
    if (existing) {
      existing.title = route.meta.title
      return
    }
    tabs.value.push({
      title: route.meta.title,
      path: route.path,
      name: typeof route.name === 'string' ? route.name : undefined,
      affix: Boolean(route.meta.affix),
    })
  }

  function removeTab(path: string): void {
    const index = tabs.value.findIndex((tab) => tab.path === path)
    if (index === -1 || tabs.value[index].affix) return
    tabs.value.splice(index, 1)
  }

  function closeOthers(path: string): void {
    tabs.value = tabs.value.filter((tab) => tab.affix || tab.path === path)
  }

  function closeAll(): void {
    tabs.value = tabs.value.filter((tab) => tab.affix)
  }

  function reset(): void {
    tabs.value = [{ ...HOME_TAB }]
  }

  function getSiblingPath(path: string): string {
    const index = tabs.value.findIndex((tab) => tab.path === path)
    const next = tabs.value[index + 1] || tabs.value[index - 1]
    return next?.path || HOME_TAB.path
  }

  return { tabs, cachedViews, addTab, removeTab, closeOthers, closeAll, reset, getSiblingPath }
})
