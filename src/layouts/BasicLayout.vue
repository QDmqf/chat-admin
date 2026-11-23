<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { message } from 'ant-design-vue'
import HeaderBar from './components/HeaderBar.vue'
import SideMenu from './components/SideMenu.vue'
import TabsBar from './components/TabsBar.vue'
import GlobalSearch from './components/GlobalSearch.vue'
import AppLogo from '@/components/AppLogo.vue'
import { useAppStore } from '@/stores/app'
import { useTabsStore } from '@/stores/tabs'

const appStore = useAppStore()
const tabsStore = useTabsStore()
const route = useRoute()

const searchOpen = ref(false)
const mobileOpen = ref(false)
const refreshKey = ref(0)
let mediaQuery: MediaQueryList | null = null

function syncScreen(): void {
  if (!mediaQuery) return
  appStore.setMobile(mediaQuery.matches)
  if (!mediaQuery.matches) mobileOpen.value = false
}

function toggleMenu(): void {
  if (appStore.isMobile) {
    mobileOpen.value = !mobileOpen.value
  } else {
    appStore.toggleSidebar()
  }
}

function reloadPage(): void {
  refreshKey.value += 1
  message.success('页面已刷新')
}

watch(
  () => route.path,
  () => {
    mobileOpen.value = false
  },
)

watch(mobileOpen, (open) => {
  document.body.style.overflow = open ? 'hidden' : ''
})

onMounted(() => {
  mediaQuery = window.matchMedia('(max-width: 991px)')
  syncScreen()
  mediaQuery.addEventListener('change', syncScreen)
})

onBeforeUnmount(() => {
  mediaQuery?.removeEventListener('change', syncScreen)
  document.body.style.overflow = ''
})
</script>

<template>
  <a-layout class="admin-layout">
    <a-layout-sider
      class="admin-sider"
      :class="{ 'is-mobile': appStore.isMobile, 'is-mobile-open': mobileOpen }"
      :width="248"
      :collapsed-width="80"
      :collapsed="appStore.isMobile ? false : appStore.collapsed"
      :trigger="null"
      collapsible
    >
      <div class="admin-sider__brand">
        <AppLogo :collapsed="!appStore.isMobile && appStore.collapsed" />
      </div>
      <SideMenu />
    </a-layout-sider>

    <transition name="fade">
      <div
        v-if="appStore.isMobile && mobileOpen"
        class="mobile-mask"
        @click="mobileOpen = false"
      />
    </transition>

    <a-layout
      class="admin-main"
      :class="{
        'is-collapsed': appStore.collapsed && !appStore.isMobile,
        'is-mobile': appStore.isMobile,
      }"
    >
      <div class="layout-header" :class="{ 'is-fixed': appStore.fixedHeader }">
        <HeaderBar @toggle-menu="toggleMenu" @open-search="searchOpen = true" />
        <TabsBar v-if="appStore.showTabs" @reload="reloadPage" />
      </div>

      <a-layout-content class="layout-content">
        <div class="content-inner">
          <router-view v-slot="{ Component, route: currentRoute }">
            <transition name="fade-slide" mode="out-in">
              <keep-alive :include="tabsStore.cachedViews">
                <component
                  :is="Component"
                  :key="`${currentRoute.fullPath}-${refreshKey}`"
                />
              </keep-alive>
            </transition>
          </router-view>
        </div>

        <footer class="layout-footer">
          <span>© 2026 ChatAdmin · 让每一次沟通更有温度</span>
          <span class="layout-footer__meta">Vue 3 · Ant Design Vue · Vite</span>
        </footer>
      </a-layout-content>
    </a-layout>

    <GlobalSearch v-model:open="searchOpen" />
  </a-layout>
</template>

<style scoped lang="less">
.admin-layout {
  min-height: 100vh;
  background: var(--bg-body);
}

.admin-sider {
  position: fixed !important;
  top: 0;
  bottom: 0;
  left: 0;
  z-index: 100;
  height: 100vh;
  overflow: hidden;
  background: var(--sidebar-bg) !important;
  border-right: 1px solid var(--sidebar-border);
  box-shadow: 18px 0 50px -40px rgba(2, 6, 23, 0.8);
  transition: width 0.24s cubic-bezier(0.2, 0, 0, 1), transform 0.24s ease;

  &::before {
    position: absolute;
    top: -100px;
    left: -80px;
    width: 300px;
    height: 260px;
    pointer-events: none;
    content: '';
    background: radial-gradient(
      circle,
      color-mix(in srgb, var(--brand-color) 22%, transparent),
      transparent 68%
    );
    opacity: 0.6;
  }

  :deep(.ant-layout-sider-children) {
    position: relative;
    display: flex;
    flex-direction: column;
    height: 100%;
    overflow: hidden;
  }

  &__brand {
    display: flex;
    flex: none;
    height: @header-height;
    align-items: center;
    padding: 0 18px;
    border-bottom: 1px solid var(--sidebar-border);
  }
}

.admin-main {
  min-width: 0;
  min-height: 100vh;
  margin-left: 248px;
  background: var(--bg-body);
  transition: margin-left 0.24s cubic-bezier(0.2, 0, 0, 1);

  &.is-collapsed {
    margin-left: 80px;
  }

  &.is-mobile {
    margin-left: 0;
  }
}

.layout-header {
  position: relative;
  z-index: 60;
  background: var(--header-bg);
  border-bottom: 1px solid var(--border-color);
  backdrop-filter: blur(18px);

  &.is-fixed {
    position: sticky;
    top: 0;
  }
}

.layout-content {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: calc(100vh - 108px);
  padding: 20px;
  background:
    radial-gradient(
      circle at 100% 0,
      color-mix(in srgb, var(--brand-color) 4%, transparent),
      transparent 26%
    ),
    var(--bg-body);
}

.content-inner {
  flex: 1;
  width: 100%;
  max-width: 1600px;
  margin: 0 auto;
}

.layout-footer {
  display: flex;
  width: 100%;
  max-width: 1600px;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin: 24px auto 0;
  padding-top: 16px;
  color: var(--text-tertiary);
  font-size: 10px;
  border-top: 1px solid var(--border-color);

  &__meta {
    letter-spacing: 0.02em;
  }
}

.mobile-mask {
  position: fixed;
  inset: 0;
  z-index: 99;
  background: rgba(7, 13, 25, 0.5);
  backdrop-filter: blur(2px);
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

@media (max-width: 991px) {
  .admin-sider {
    width: 248px !important;
    max-width: 248px !important;
    min-width: 248px !important;
    transform: translateX(-100%);

    &.is-mobile-open {
      transform: translateX(0);
    }
  }

  .admin-sider__brand {
    padding-left: 20px;
  }

  .layout-header.is-fixed {
    position: sticky;
  }

  .layout-content {
    padding: 14px 12px;
  }
}

@media (max-width: 575px) {
  .layout-footer {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }
}
</style>
