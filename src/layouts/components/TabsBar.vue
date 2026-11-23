<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  CloseOutlined,
  MoreOutlined,
  ReloadOutlined,
  VerticalRightOutlined,
} from '@ant-design/icons-vue'
import { useTabsStore } from '@/stores/tabs'
import type { TabItem } from '@/types'

const emit = defineEmits<{
  reload: []
}>()

const route = useRoute()
const router = useRouter()
const tabsStore = useTabsStore()
const scrollRef = ref<HTMLDivElement | null>(null)

const tabs = computed(() => tabsStore.tabs)
const activePath = computed(() => route.path)

function navigate(tab: TabItem): void {
  if (route.path !== tab.path) router.push(tab.path)
}

function closeTab(tab: TabItem): void {
  if (tab.affix) return
  const wasActive = tab.path === route.path
  const fallback = tabsStore.getSiblingPath(tab.path)
  tabsStore.removeTab(tab.path)
  if (wasActive) router.push(fallback)
}

function onWheel(event: WheelEvent): void {
  if (!scrollRef.value) return
  scrollRef.value.scrollLeft += event.deltaY + event.deltaX
}

function handleCommand(command: string): void {
  if (command === 'reload') {
    emit('reload')
    return
  }
  if (command === 'others') {
    tabsStore.closeOthers(route.path)
    return
  }
  if (command === 'all') {
    tabsStore.closeAll()
    if (route.path !== '/business/orders') router.push('/business/orders')
  }
}

async function scrollActiveIntoView(): Promise<void> {
  await nextTick()
  scrollRef.value
    ?.querySelector<HTMLElement>('.tab-item.is-active')
    ?.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'nearest' })
}

watch(() => route.path, scrollActiveIntoView, { immediate: true })
</script>

<template>
  <div class="tabs-bar">
    <div ref="scrollRef" class="tabs-bar__scroll" @wheel.prevent="onWheel">
      <button
        v-for="tab in tabs"
        :key="tab.path"
        type="button"
        class="tab-item"
        :class="{ 'is-active': activePath === tab.path }"
        @click="navigate(tab)"
      >
        <span class="tab-item__dot" />
        <span class="tab-item__title">{{ tab.title }}</span>
        <span
          v-if="!tab.affix"
          class="tab-item__close"
          role="button"
          tabindex="0"
          aria-label="关闭标签"
          @click.stop="closeTab(tab)"
          @keydown.enter.stop="closeTab(tab)"
        >
          <CloseOutlined />
        </span>
      </button>
    </div>

    <a-dropdown :trigger="['click']" placement="bottomRight">
      <button type="button" class="tabs-bar__more" aria-label="标签页操作">
        <MoreOutlined />
      </button>
      <template #overlay>
        <a-menu @click="(info: { key: string | number }) => handleCommand(String(info.key))">
          <a-menu-item key="reload">
            <ReloadOutlined />
            <span>刷新当前页</span>
          </a-menu-item>
          <a-menu-item key="others">
            <VerticalRightOutlined />
            <span>关闭其他标签</span>
          </a-menu-item>
          <a-menu-divider />
          <a-menu-item key="all">
            <CloseOutlined />
            <span>关闭全部标签</span>
          </a-menu-item>
        </a-menu>
      </template>
    </a-dropdown>
  </div>
</template>

<style scoped lang="less">
.tabs-bar {
  display: flex;
  height: @tabs-height;
  align-items: center;
  padding: 0 14px 0 16px;
  background: var(--bg-card);
  border-bottom: 1px solid var(--border-color);

  &__scroll {
    display: flex;
    flex: 1;
    align-items: center;
    gap: 5px;
    min-width: 0;
    height: 100%;
    overflow-x: auto;
    overflow-y: hidden;
    scrollbar-width: none;

    &::-webkit-scrollbar {
      display: none;
    }
  }

  &__more {
    display: inline-flex;
    flex: none;
    width: 28px;
    height: 28px;
    align-items: center;
    justify-content: center;
    margin-left: 8px;
    color: var(--text-tertiary);
    font-size: 11px;
    background: transparent;
    border: 1px solid var(--border-color);
    border-radius: 7px;
    cursor: pointer;
    transition: all 0.18s ease;

    &:hover {
      color: var(--brand-color);
      border-color: color-mix(in srgb, var(--brand-color) 35%, var(--border-color));
    }
  }
}

.tab-item {
  display: inline-flex;
  flex: none;
  height: 28px;
  align-items: center;
  gap: 6px;
  padding: 0 8px 0 10px;
  color: var(--text-secondary);
  font-size: 12px;
  background: transparent;
  border: 1px solid transparent;
  border-radius: 7px;
  cursor: pointer;
  transition: color 0.18s ease, background-color 0.18s ease, border-color 0.18s ease;

  &__dot {
    width: 5px;
    height: 5px;
    background: var(--border-strong);
    border-radius: 50%;
    transition: background-color 0.18s ease;
  }

  &__title {
    white-space: nowrap;
  }

  &__close {
    display: inline-flex;
    width: 15px;
    height: 15px;
    align-items: center;
    justify-content: center;
    margin-left: 1px;
    color: var(--text-tertiary);
    font-size: 8px;
    border-radius: 4px;
    opacity: 0;
    transition: opacity 0.15s ease, background-color 0.15s ease, color 0.15s ease;

    &:hover {
      color: var(--danger-color);
      background: color-mix(in srgb, var(--danger-color) 10%, transparent);
    }
  }

  &:hover {
    color: var(--text-primary);
    background: var(--bg-hover);

    .tab-item__close {
      opacity: 1;
    }
  }

  &.is-active {
    color: var(--brand-color);
    font-weight: 500;
    background: color-mix(in srgb, var(--brand-color) 8%, var(--bg-card));
    border-color: color-mix(in srgb, var(--brand-color) 16%, var(--border-color));

    .tab-item__dot {
      background: var(--brand-color);
      box-shadow: 0 0 0 3px color-mix(in srgb, var(--brand-color) 12%, transparent);
    }

    .tab-item__close {
      opacity: 1;
    }
  }
}

:deep(.ant-dropdown-menu-item .anticon) {
  margin-right: 8px;
  font-size: 12px;
}
</style>
