<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import dayjs from 'dayjs'
import { message } from 'ant-design-vue'
import {
  BellOutlined,
  CheckOutlined,
  FullscreenExitOutlined,
  FullscreenOutlined,
  HomeOutlined,
  LogoutOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  NotificationOutlined,
  SearchOutlined,
  SettingOutlined,
  ShoppingCartOutlined,
  UserOutlined,
  WarningOutlined,
} from '@ant-design/icons-vue'
import SettingsDrawer from './SettingsDrawer.vue'
import ThemeIcon from '@/components/ThemeIcon.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { getNotificationsApi, markAllNotificationsReadApi } from '@/api/auth'
import { useAppStore } from '@/stores/app'
import { useTabsStore } from '@/stores/tabs'
import { useUserStore } from '@/stores/user'
import type { NotificationItem } from '@/types'

const emit = defineEmits<{
  toggleMenu: []
  openSearch: []
}>()

const route = useRoute()
const router = useRouter()
const appStore = useAppStore()
const userStore = useUserStore()
const tabsStore = useTabsStore()

const notifications = ref<NotificationItem[]>([])
const fullscreen = ref(false)
const logoutOpen = ref(false)
const logoutLoading = ref(false)

const unreadCount = computed(() => notifications.value.filter((item) => !item.read).length)
const isMac = /mac/i.test(navigator.platform || navigator.userAgent)
const shortcut = isMac ? '⌘ K' : 'Ctrl K'
const dateText = dayjs().format('M月D日 dddd')
const roleText = computed(() => userStore.roleNames.join(' / ') || userStore.profile?.role || '')

const breadcrumbs = computed(() =>
  route.matched
    .filter((item) => item.meta.title && item.path !== '/')
    .map((item, index, list) => ({
      title: item.meta.title as string,
      path: item.path,
      linkable: index < list.length - 1,
    })),
)

const noticeMeta = {
  system: { icon: NotificationOutlined, color: '#6366f1' },
  order: { icon: ShoppingCartOutlined, color: '#10b981' },
  warning: { icon: WarningOutlined, color: '#f59e0b' },
} as const

async function loadNotifications(): Promise<void> {
  try {
    notifications.value = await getNotificationsApi()
  } catch {
    notifications.value = []
  }
}

async function markAllRead(): Promise<void> {
  if (!unreadCount.value) return
  try {
    await markAllNotificationsReadApi()
    notifications.value.forEach((item) => {
      item.read = true
    })
    message.success('已全部标记为已读')
  } catch {
    // 拦截器已提示
  }
}

function openNotification(item: NotificationItem): void {
  item.read = true
  if (item.type === 'order') router.push('/business/orders')
  if (item.type === 'warning') router.push('/monitor/login-logs')
}

function onUserMenu({ key }: { key: string | number }): void {
  if (key === 'profile') router.push('/profile')
  if (key === 'settings') appStore.settingsOpen = true
  if (key === 'logout') logoutOpen.value = true
}

async function confirmLogout(): Promise<void> {
  logoutLoading.value = true
  try {
    await userStore.logout()
    tabsStore.reset()
    logoutOpen.value = false
    message.success('已安全退出登录')
    await router.replace('/login')
  } finally {
    logoutLoading.value = false
  }
}

function syncFullscreen(): void {
  fullscreen.value = Boolean(document.fullscreenElement)
}

async function toggleFullscreen(): Promise<void> {
  try {
    if (!document.fullscreenElement) {
      await document.documentElement.requestFullscreen()
    } else {
      await document.exitFullscreen()
    }
    syncFullscreen()
  } catch {
    message.warning('当前浏览器暂不支持全屏显示')
  }
}

function toggleMenu(): void {
  emit('toggleMenu')
}

onMounted(() => {
  loadNotifications()
  syncFullscreen()
  document.addEventListener('fullscreenchange', syncFullscreen)
})

onBeforeUnmount(() => {
  document.removeEventListener('fullscreenchange', syncFullscreen)
})
</script>

<template>
  <header class="header-bar">
    <div class="header-bar__left">
      <button type="button" class="icon-btn" aria-label="切换侧边栏" @click="toggleMenu">
        <MenuUnfoldOutlined v-if="appStore.collapsed || appStore.isMobile" />
        <MenuFoldOutlined v-else />
      </button>

      <span class="header-divider" />

      <a-breadcrumb class="header-breadcrumb">
        <a-breadcrumb-item>
          <router-link to="/business/orders" class="header-breadcrumb__home">
            <HomeOutlined />
            <span>首页</span>
          </router-link>
        </a-breadcrumb-item>
        <a-breadcrumb-item v-for="(item, index) in breadcrumbs" :key="item.path">
          <router-link v-if="item.linkable && index < breadcrumbs.length - 1" :to="item.path">
            {{ item.title }}
          </router-link>
          <span v-else>{{ item.title }}</span>
        </a-breadcrumb-item>
      </a-breadcrumb>
    </div>

    <div class="header-bar__right">
      <button type="button" class="search-trigger" @click="emit('openSearch')">
        <SearchOutlined />
        <span>搜索菜单</span>
        <kbd>{{ shortcut }}</kbd>
      </button>

      <span class="header-date">{{ dateText }}</span>

      <a-tooltip title="全屏显示" placement="bottom">
        <button type="button" class="icon-btn" aria-label="全屏显示" @click="toggleFullscreen">
          <FullscreenExitOutlined v-if="fullscreen" />
          <FullscreenOutlined v-else />
        </button>
      </a-tooltip>

      <a-tooltip :title="appStore.isDark ? '切换到明亮模式' : '切换到深色模式'" placement="bottom">
        <button type="button" class="icon-btn" aria-label="切换主题" @click="appStore.toggleTheme()">
          <ThemeIcon :mode="appStore.isDark ? 'sun' : 'moon'" />
        </button>
      </a-tooltip>

      <a-dropdown :trigger="['click']" placement="bottomRight">
        <button type="button" class="icon-btn notice-trigger" aria-label="通知">
          <a-badge :count="unreadCount" :offset="[1, -2]" size="small">
            <BellOutlined />
          </a-badge>
        </button>
        <template #overlay>
          <div class="notice-panel">
            <div class="notice-panel__head">
              <div>
                <strong>通知中心</strong>
                <span>{{ unreadCount }} 条未读</span>
              </div>
              <button type="button" class="notice-panel__read-all" @click="markAllRead">
                <CheckOutlined />
                全部已读
              </button>
            </div>
            <div v-if="notifications.length" class="notice-panel__list">
              <button
                v-for="item in notifications"
                :key="item.id"
                type="button"
                class="notice-item"
                :class="{ 'is-unread': !item.read }"
                @click="openNotification(item)"
              >
                <span
                  class="notice-item__icon"
                  :style="{
                    color: noticeMeta[item.type].color,
                    background: `color-mix(in srgb, ${noticeMeta[item.type].color} 12%, transparent)`,
                  }"
                >
                  <component :is="noticeMeta[item.type].icon" />
                </span>
                <span class="notice-item__content">
                  <span class="notice-item__title">
                    {{ item.title }}
                    <i v-if="!item.read" class="notice-item__dot" />
                  </span>
                  <span class="notice-item__desc">{{ item.description }}</span>
                  <span class="notice-item__time">{{ item.time }}</span>
                </span>
              </button>
            </div>
            <div v-else class="notice-panel__empty">暂无通知</div>
            <div class="notice-panel__footer">
              <router-link to="/monitor/operation-logs">查看全部动态</router-link>
            </div>
          </div>
        </template>
      </a-dropdown>

      <span class="header-divider header-divider--user" />

      <a-dropdown :trigger="['click']" placement="bottomRight">
        <button type="button" class="user-trigger">
          <UserAvatar
            :name="userStore.displayName"
            :color="userStore.avatarColor"
            :size="34"
            show-status
          />
          <span class="user-trigger__meta">
            <span class="user-trigger__name">{{ userStore.displayName }}</span>
            <span class="user-trigger__role">{{ roleText }}</span>
          </span>
          <span class="user-trigger__more">···</span>
        </button>
        <template #overlay>
          <div class="user-menu">
            <div class="user-menu__head">
              <UserAvatar
                :name="userStore.displayName"
                :color="userStore.avatarColor"
                :size="40"
              />
              <div>
                <strong>{{ userStore.displayName }}</strong>
                <span>{{ userStore.profile?.email }}</span>
              </div>
            </div>
            <a-menu class="user-menu__list" @click="onUserMenu">
              <a-menu-item key="profile">
                <UserOutlined />
                <span>个人中心</span>
              </a-menu-item>
              <a-menu-item key="settings">
                <SettingOutlined />
                <span>界面设置</span>
              </a-menu-item>
              <a-menu-divider />
              <a-menu-item key="logout" danger>
                <LogoutOutlined />
                <span>退出登录</span>
              </a-menu-item>
            </a-menu>
          </div>
        </template>
      </a-dropdown>
    </div>

    <SettingsDrawer v-model:open="appStore.settingsOpen" />

    <a-modal
      v-model:open="logoutOpen"
      title="退出登录"
      :confirm-loading="logoutLoading"
      ok-text="确认退出"
      cancel-text="取消"
      :width="400"
      @ok="confirmLogout"
    >
      <div class="logout-confirm">
        <span class="logout-confirm__icon"><LogoutOutlined /></span>
        <div>
          <p>确定要退出当前账号吗？</p>
          <span>退出后需要重新输入账号密码才能进入管理台。</span>
        </div>
      </div>
    </a-modal>
  </header>
</template>

<style scoped lang="less">
.header-bar {
  display: flex;
  height: @header-height;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 0 18px 0 14px;

  &__left,
  &__right {
    display: flex;
    align-items: center;
  }

  &__left {
    gap: 8px;
    min-width: 0;
  }

  &__right {
    flex: none;
    gap: 4px;
  }
}

.icon-btn {
  .flex-center();
  width: 36px;
  height: 36px;
  padding: 0;
  color: var(--text-secondary);
  font-size: 16px;
  background: transparent;
  border: none;
  border-radius: 9px;
  cursor: pointer;
  transition: color 0.18s ease, background-color 0.18s ease;

  &:hover {
    color: var(--brand-color);
    background: var(--bg-hover);
  }
}

.header-divider {
  width: 1px;
  height: 20px;
  margin: 0 8px;
  background: var(--border-color);

  &--user {
    height: 24px;
    margin: 0 7px 0 5px;
  }
}

.header-breadcrumb {
  min-width: 0;

  :deep(.ant-breadcrumb-link) {
    color: var(--text-tertiary);
    font-size: 12px;
  }

  :deep(.ant-breadcrumb-separator) {
    color: var(--border-strong);
    font-size: 10px;
  }

  :deep(.ant-breadcrumb li:last-child .ant-breadcrumb-link) {
    color: var(--text-primary);
    font-weight: 500;
  }

  &__home {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    color: var(--text-tertiary);

    &:hover {
      color: var(--brand-color);
    }
  }
}

.search-trigger {
  display: flex;
  height: 34px;
  align-items: center;
  gap: 7px;
  padding: 0 8px 0 11px;
  color: var(--text-tertiary);
  font-size: 12px;
  background: var(--bg-soft);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  cursor: pointer;
  transition: border-color 0.18s ease, background-color 0.18s ease;

  &:hover {
    background: var(--bg-card);
    border-color: var(--border-strong);
  }

  kbd {
    display: inline-flex;
    height: 20px;
    align-items: center;
    margin-left: 8px;
    padding: 0 5px;
    color: var(--text-tertiary);
    font-family: inherit;
    font-size: 9px;
    background: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: 4px;
  }
}

.header-date {
  margin: 0 8px;
  padding-right: 4px;
  color: var(--text-tertiary);
  font-size: 11px;
  white-space: nowrap;
}

.notice-trigger {
  :deep(.ant-badge) {
    color: inherit;
  }

  :deep(.ant-scroll-number) {
    font-size: 9px;
    box-shadow: 0 0 0 2px var(--bg-card);
  }
}

.user-trigger {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 3px 7px 3px 3px;
  text-align: left;
  background: transparent;
  border: 1px solid transparent;
  border-radius: 10px;
  cursor: pointer;
  transition: background-color 0.18s ease, border-color 0.18s ease;

  &:hover {
    background: var(--bg-hover);
    border-color: var(--border-color);
  }

  &__meta {
    display: flex;
    flex-direction: column;
    gap: 0;
    line-height: 1.25;
  }

  &__name {
    color: var(--text-primary);
    font-size: 12px;
    font-weight: 600;
  }

  &__role {
    max-width: 110px;
    overflow: hidden;
    color: var(--text-tertiary);
    font-size: 10px;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__more {
    margin-left: 2px;
    color: var(--text-tertiary);
    font-size: 12px;
    letter-spacing: 1px;
  }
}

.notice-panel {
  width: 366px;
  overflow: hidden;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 14px;
  box-shadow: var(--shadow-popover);

  &__head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 15px 17px 13px;
    border-bottom: 1px solid var(--border-color);

    > div {
      display: flex;
      align-items: baseline;
      gap: 8px;
    }

    strong {
      color: var(--text-primary);
      font-size: 14px;
    }

    span {
      color: var(--text-tertiary);
      font-size: 10px;
    }
  }

  &__read-all {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 0;
    color: var(--brand-color);
    font-size: 11px;
    background: transparent;
    border: none;
    cursor: pointer;
  }

  &__list {
    max-height: 360px;
    overflow-y: auto;
    .custom-scrollbar();
  }

  &__empty {
    padding: 40px 0;
    color: var(--text-tertiary);
    font-size: 12px;
    text-align: center;
  }

  &__footer {
    padding: 10px;
    text-align: center;
    background: var(--bg-soft);
    border-top: 1px solid var(--border-color);

    a {
      font-size: 11px;
    }
  }
}

.notice-item {
  display: flex;
  width: 100%;
  gap: 11px;
  padding: 12px 17px;
  text-align: left;
  background: transparent;
  border: none;
  border-bottom: 1px solid var(--border-color);
  cursor: pointer;
  transition: background-color 0.16s ease;

  &:last-child {
    border-bottom: none;
  }

  &:hover {
    background: var(--bg-hover);
  }

  &.is-unread {
    background: color-mix(in srgb, var(--brand-color) 3.5%, transparent);
  }

  &__icon {
    display: inline-flex;
    flex: none;
    width: 34px;
    height: 34px;
    align-items: center;
    justify-content: center;
    font-size: 14px;
    border-radius: 9px;
  }

  &__content {
    display: flex;
    flex: 1;
    flex-direction: column;
    min-width: 0;
    gap: 1px;
  }

  &__title {
    display: flex;
    align-items: center;
    gap: 5px;
    color: var(--text-primary);
    font-size: 12px;
    font-weight: 500;
  }

  &__dot {
    width: 5px;
    height: 5px;
    background: var(--brand-color);
    border-radius: 50%;
  }

  &__desc {
    display: -webkit-box;
    overflow: hidden;
    color: var(--text-secondary);
    font-size: 11px;
    line-height: 1.6;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
  }

  &__time {
    margin-top: 2px;
    color: var(--text-tertiary);
    font-size: 9px;
  }
}

.user-menu {
  width: 236px;
  overflow: hidden;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 13px;
  box-shadow: var(--shadow-popover);

  &__head {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 14px 15px;
    border-bottom: 1px solid var(--border-color);

    > div {
      display: flex;
      flex-direction: column;
      min-width: 0;
      gap: 2px;
    }

    strong {
      color: var(--text-primary);
      font-size: 13px;
    }

    span {
      overflow: hidden;
      color: var(--text-tertiary);
      font-size: 10px;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  &__list {
    padding: 5px;
    background: transparent;
    border: none;

    :deep(.ant-menu-item) {
      height: 34px;
      margin: 2px 0;
      padding: 0 10px;
      color: var(--text-secondary);
      font-size: 12px;
      line-height: 34px;
      border-radius: 7px;

      .anticon {
        font-size: 13px;
      }

      &:hover {
        color: var(--text-primary);
        background: var(--bg-hover);
      }
    }

    :deep(.ant-menu-item-danger) {
      color: var(--danger-color);
    }
  }
}

.logout-confirm {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 4px 0;

  &__icon {
    display: inline-flex;
    flex: none;
    width: 34px;
    height: 34px;
    align-items: center;
    justify-content: center;
    color: var(--danger-color);
    background: color-mix(in srgb, var(--danger-color) 10%, transparent);
    border-radius: 9px;
  }

  p {
    color: var(--text-primary);
    font-size: 13px;
    font-weight: 500;
  }

  span {
    color: var(--text-secondary);
    font-size: 12px;
  }
}

@media (max-width: 1280px) {
  .header-date {
    display: none;
  }

  .header-breadcrumb {
    max-width: 240px;
    overflow: hidden;
    white-space: nowrap;
  }
}

@media (max-width: 991px) {
  .header-bar {
    padding: 0 10px;
  }

  .header-breadcrumb {
    display: none;
  }

  .search-trigger {
    span,
    kbd {
      display: none;
    }

    padding: 0;
    width: 36px;
    justify-content: center;
    background: transparent;
    border-color: transparent;

    &:hover {
      background: var(--bg-hover);
      border-color: transparent;
    }
  }

  .user-trigger__meta,
  .user-trigger__more,
  .header-divider--user {
    display: none;
  }

  .user-trigger {
    padding: 3px;
    border: none;
  }

  .notice-panel {
    width: min(366px, calc(100vw - 24px));
  }
}
</style>
