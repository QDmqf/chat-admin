<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter, type RouteRecordRaw } from 'vue-router'
import MenuIcon from '@/components/MenuIcon.vue'
import { useAppStore } from '@/stores/app'
import { useUserStore } from '@/stores/user'

interface MenuNode {
  key: string
  title: string
  icon?: string
  children?: MenuNode[]
}

const router = useRouter()
const route = useRoute()
const appStore = useAppStore()
const userStore = useUserStore()

const layoutRoute = router.options.routes.find((item) => item.path === '/')

function buildMenus(records: readonly RouteRecordRaw[], parentPath: string): MenuNode[] {
  const menus: MenuNode[] = []
  for (const record of records) {
    if (record.meta?.hidden || !record.meta?.title) continue

    const fullPath = record.path.startsWith('/')
      ? record.path
      : `${parentPath}/${record.path}`.replace(/\/+/g, '/')

    if (record.children?.length) {
      const children = buildMenus(record.children, fullPath)
      if (children.length) {
        menus.push({
          key: fullPath,
          title: record.meta.title,
          icon: record.meta.icon,
          children,
        })
      }
      continue
    }

    if (!userStore.hasPermission(record.meta.permission)) continue
    menus.push({
      key: fullPath,
      title: record.meta.title,
      icon: record.meta.icon,
    })
  }
  return menus
}

const menuItems = computed(() => buildMenus(layoutRoute?.children || [], ''))
const selectedKeys = computed(() => [route.meta.activeMenu || route.path])
const openKeys = ref<string[]>([])

watch(
  () => route.path,
  (path) => {
    const group = `/${path.split('/').filter(Boolean)[0] || ''}`
    if (group !== path && !openKeys.value.includes(group)) {
      openKeys.value = [...openKeys.value, group]
    }
  },
  { immediate: true },
)

function onMenuClick({ key }: { key: string | number }): void {
  if (typeof key === 'string' && key.startsWith('/') && key !== route.path) {
    router.push(key)
  }
}

</script>

<template>
  <div class="side-menu">
    <div class="side-menu__scroll">
      <a-menu
        :selected-keys="selectedKeys"
        :open-keys="appStore.collapsed ? [] : openKeys"
        mode="inline"
        theme="dark"
        class="side-menu__list"
        @click="onMenuClick"
        @update:open-keys="(keys: string[]) => (openKeys = keys)"
      >
        <template v-for="item in menuItems" :key="item.key">
          <a-sub-menu v-if="item.children?.length" :key="item.key">
            <template #icon>
              <MenuIcon :name="item.icon" />
            </template>
            <template #title>{{ item.title }}</template>
            <a-menu-item v-for="child in item.children" :key="child.key">
              <template #icon>
                <MenuIcon :name="child.icon" />
              </template>
              <span>{{ child.title }}</span>
            </a-menu-item>
          </a-sub-menu>
          <a-menu-item v-else :key="item.key">
            <template #icon>
              <MenuIcon :name="item.icon" />
            </template>
            <span>{{ item.title }}</span>
          </a-menu-item>
        </template>
      </a-menu>
    </div>

    <div class="side-menu__footer">
      <div class="server-status">
        <span class="server-status__dot" />
        <span v-if="!appStore.collapsed">所有服务运行正常</span>
        <span v-else class="server-status__version">v1.0</span>
      </div>
    </div>
  </div>
</template>

<style scoped lang="less">
.side-menu {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;

  &__scroll {
    flex: 1;
    min-height: 0;
    padding: 8px 0;
    overflow-x: hidden;
    overflow-y: auto;
    .custom-scrollbar();

    &::-webkit-scrollbar {
      width: 4px;
    }
  }

  &__list {
    border-inline-end: none !important;
    background: transparent !important;
  }
}

:deep(.ant-menu-dark) {
  background: transparent;
}

:deep(.ant-menu-dark .ant-menu-item),
:deep(.ant-menu-dark .ant-menu-submenu-title) {
  width: calc(100% - 20px);
  height: 42px;
  margin: 3px 10px;
  padding-inline: 13px !important;
  color: var(--sidebar-text);
  font-size: 13px;
  line-height: 42px;
  border-radius: 9px;
  transition: color 0.18s ease, background-color 0.18s ease;

  .anticon {
    font-size: 16px;
    color: #7c8da8;
    transition: color 0.18s ease;
  }

  &:hover {
    color: #fff !important;
    background: rgba(148, 163, 184, 0.09) !important;

    .anticon {
      color: #e2e8f0;
    }
  }
}

:deep(.ant-menu-dark .ant-menu-item-selected) {
  color: #fff !important;
  font-weight: 500;
  background: linear-gradient(
    100deg,
    color-mix(in srgb, var(--brand-color) 42%, transparent),
    color-mix(in srgb, var(--brand-color) 12%, transparent)
  ) !important;
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--brand-color) 25%, transparent);

  .anticon {
    color: #fff;
  }

  &::after {
    display: none;
  }
}

:deep(.ant-menu-dark .ant-menu-sub) {
  background: transparent !important;
}

:deep(.ant-menu-dark .ant-menu-sub .ant-menu-item) {
  height: 38px;
  padding-inline-start: 42px !important;
  font-size: 13px;
  line-height: 38px;
}

:deep(.ant-menu-dark .ant-menu-submenu-selected > .ant-menu-submenu-title) {
  color: #fff;

  .anticon {
    color: #c7d2fe;
  }
}

:deep(.ant-menu-dark .ant-menu-submenu-arrow) {
  color: #64748b;
}

:deep(.ant-menu-inline-collapsed .ant-menu-item),
:deep(.ant-menu-inline-collapsed .ant-menu-submenu-title) {
  width: 52px;
  margin-inline: 14px;
  padding-inline: 0 !important;
  text-align: center;
}

:deep(.ant-menu-inline-collapsed .ant-menu-submenu-title .anticon),
:deep(.ant-menu-inline-collapsed .ant-menu-item .anticon) {
  font-size: 18px;
}

.side-menu__footer {
  flex: none;
  padding: 12px 14px 16px;
}

.server-status {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding-top: 2px;
  color: #5f708a;
  font-size: 10px;
  letter-spacing: 0.02em;

  &__dot {
    width: 6px;
    height: 6px;
    background: #22c55e;
    border-radius: 50%;
    box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.12);
  }

  &__version {
    color: #64748b;
    font-size: 11px;
  }
}

@media (max-width: 991px) {
  .side-menu__footer {
    padding-bottom: 22px;
  }
}
</style>
