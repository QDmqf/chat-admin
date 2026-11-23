<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter, type RouteRecordRaw } from 'vue-router'
import { EnterOutlined, SearchOutlined } from '@ant-design/icons-vue'
import MenuIcon from '@/components/MenuIcon.vue'
import { useUserStore } from '@/stores/user'

interface SearchItem {
  path: string
  title: string
  icon?: string
  group: string
}

const visible = defineModel<boolean>('open', { default: false })
const router = useRouter()
const userStore = useUserStore()
const keyword = ref('')
const selectedIndex = ref(0)
const inputRef = ref<HTMLInputElement | null>(null)

function collectRoutes(
  records: readonly RouteRecordRaw[],
  parentPath: string,
  group = '',
): SearchItem[] {
  const items: SearchItem[] = []
  for (const record of records) {
    if (record.meta?.hidden || record.meta?.hideTab) continue
    const fullPath = record.path.startsWith('/')
      ? record.path
      : `${parentPath}/${record.path}`.replace(/\/+/g, '/')

    if (record.children?.length) {
      const currentGroup = record.meta?.title || group
      items.push(...collectRoutes(record.children, fullPath, currentGroup))
      continue
    }
    if (!record.meta?.title || !userStore.hasPermission(record.meta.permission)) continue
    items.push({
      path: fullPath,
      title: record.meta.title,
      icon: record.meta.icon,
      group,
    })
  }
  return items
}

const allItems = computed<SearchItem[]>(() => {
  const layoutRoute = router.options.routes.find((item) => item.path === '/')
  return collectRoutes(layoutRoute?.children || [], '')
})

const results = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  if (!query) return allItems.value
  return allItems.value.filter(
    (item) =>
      item.title.toLowerCase().includes(query) || item.path.toLowerCase().includes(query),
  )
})

watch(keyword, () => {
  selectedIndex.value = 0
})

watch(visible, async (open) => {
  if (!open) return
  keyword.value = ''
  selectedIndex.value = 0
  await nextTick()
  window.setTimeout(() => inputRef.value?.focus(), 80)
})

function close(): void {
  visible.value = false
}

function select(item?: SearchItem): void {
  if (!item) return
  router.push(item.path)
  close()
}

function move(step: number): void {
  if (!results.value.length) return
  selectedIndex.value = (selectedIndex.value + step + results.value.length) % results.value.length
}

function onInputKeydown(event: KeyboardEvent): void {
  if (event.key === 'ArrowDown') {
    event.preventDefault()
    move(1)
  } else if (event.key === 'ArrowUp') {
    event.preventDefault()
    move(-1)
  } else if (event.key === 'Enter') {
    event.preventDefault()
    select(results.value[selectedIndex.value])
  }
}

function onGlobalKeydown(event: KeyboardEvent): void {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault()
    visible.value = !visible.value
  }
}

onMounted(() => document.addEventListener('keydown', onGlobalKeydown))
onBeforeUnmount(() => document.removeEventListener('keydown', onGlobalKeydown))
</script>

<template>
  <a-modal
    v-model:open="visible"
    :footer="null"
    :closable="false"
    :width="620"
    :mask-closable="true"
    :style="{ top: '12vh' }"
    :body-style="{ padding: 0 }"
    class="global-search-modal"
  >
    <div class="global-search">
      <div class="global-search__input-wrap">
        <SearchOutlined class="global-search__search-icon" />
        <input
          ref="inputRef"
          v-model="keyword"
          class="global-search__input"
          type="text"
          placeholder="搜索页面、功能或菜单..."
          autocomplete="off"
          @keydown="onInputKeydown"
        />
        <kbd class="global-search__esc" @click="close">ESC</kbd>
      </div>

      <div class="global-search__body">
        <div class="global-search__caption">
          {{ keyword ? `搜索结果 · ${results.length}` : '可访问页面' }}
        </div>
        <div v-if="results.length" class="global-search__list">
          <button
            v-for="(item, index) in results"
            :key="item.path"
            type="button"
            class="global-search__item"
            :class="{ 'is-selected': selectedIndex === index }"
            @mouseenter="selectedIndex = index"
            @click="select(item)"
          >
            <span class="global-search__icon">
              <MenuIcon :name="item.icon" />
            </span>
            <span class="global-search__info">
              <span class="global-search__title">{{ item.title }}</span>
              <span class="global-search__path">{{ item.path }}</span>
            </span>
            <span v-if="item.group" class="global-search__group">{{ item.group }}</span>
            <EnterOutlined v-if="selectedIndex === index" class="global-search__enter" />
          </button>
        </div>
        <div v-else class="global-search__empty">
          <span class="global-search__empty-icon"><SearchOutlined /></span>
          <p>没有找到 “{{ keyword }}” 相关页面</p>
          <span>试试搜索「用户」「订单」或「日志」</span>
        </div>
      </div>

      <div class="global-search__footer">
        <span><kbd>↑</kbd><kbd>↓</kbd> 切换</span>
        <span><kbd>↵</kbd> 打开</span>
        <span><kbd>esc</kbd> 关闭</span>
        <span class="global-search__brand">ChatAdmin 快速导航</span>
      </div>
    </div>
  </a-modal>
</template>

<style scoped lang="less">
.global-search {
  overflow: hidden;
  background: var(--bg-card);
  border-radius: 15px;

  &__input-wrap {
    display: flex;
    height: 62px;
    align-items: center;
    gap: 11px;
    padding: 0 20px;
    border-bottom: 1px solid var(--border-color);
  }

  &__search-icon {
    color: var(--text-tertiary);
    font-size: 18px;
  }

  &__input {
    flex: 1;
    min-width: 0;
    color: var(--text-primary);
    font-size: 15px;
    background: transparent;
    border: none;
    outline: none;

    &::placeholder {
      color: var(--text-tertiary);
    }
  }

  &__esc {
    padding: 3px 7px;
    color: var(--text-tertiary);
    font-family: inherit;
    font-size: 10px;
    background: var(--bg-soft);
    border: 1px solid var(--border-color);
    border-radius: 5px;
    cursor: pointer;
  }

  &__body {
    max-height: min(52vh, 440px);
    padding: 10px;
    overflow-y: auto;
    .custom-scrollbar();
  }

  &__caption {
    padding: 4px 10px 7px;
    color: var(--text-tertiary);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
  }

  &__list {
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  &__item {
    display: flex;
    width: 100%;
    align-items: center;
    gap: 11px;
    padding: 9px 10px;
    text-align: left;
    background: transparent;
    border: none;
    border-radius: 9px;
    cursor: pointer;
    transition: background-color 0.14s ease;

    &.is-selected {
      background: color-mix(in srgb, var(--brand-color) 8%, transparent);
    }
  }

  &__icon {
    display: inline-flex;
    flex: none;
    width: 32px;
    height: 32px;
    align-items: center;
    justify-content: center;
    color: var(--text-secondary);
    font-size: 14px;
    background: var(--bg-soft);
    border: 1px solid var(--border-color);
    border-radius: 8px;
  }

  &__item.is-selected &__icon {
    color: var(--brand-color);
    background: color-mix(in srgb, var(--brand-color) 10%, transparent);
    border-color: color-mix(in srgb, var(--brand-color) 20%, transparent);
  }

  &__info {
    display: flex;
    flex: 1;
    flex-direction: column;
    min-width: 0;
    gap: 1px;
  }

  &__title {
    color: var(--text-primary);
    font-size: 13px;
    font-weight: 500;
  }

  &__path {
    overflow: hidden;
    color: var(--text-tertiary);
    font-family: 'SFMono-Regular', Consolas, monospace;
    font-size: 10px;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__group {
    flex: none;
    padding: 2px 7px;
    color: var(--text-tertiary);
    font-size: 10px;
    background: var(--bg-soft);
    border-radius: 4px;
  }

  &__enter {
    flex: none;
    color: var(--brand-color);
    font-size: 12px;
  }

  &__empty {
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 48px 20px 54px;
    text-align: center;

    p {
      margin-top: 12px;
      color: var(--text-primary);
      font-size: 14px;
      font-weight: 500;
    }

    > span:last-child {
      margin-top: 4px;
      color: var(--text-tertiary);
      font-size: 12px;
    }
  }

  &__empty-icon {
    display: flex;
    width: 46px;
    height: 46px;
    align-items: center;
    justify-content: center;
    color: var(--text-tertiary);
    font-size: 19px;
    background: var(--bg-soft);
    border-radius: 14px;
  }

  &__footer {
    display: flex;
    align-items: center;
    gap: 16px;
    padding: 10px 20px;
    color: var(--text-tertiary);
    font-size: 10px;
    background: var(--bg-soft);
    border-top: 1px solid var(--border-color);

    kbd {
      display: inline-flex;
      min-width: 17px;
      height: 18px;
      align-items: center;
      justify-content: center;
      margin-right: 2px;
      padding: 0 3px;
      font-family: inherit;
      font-size: 9px;
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      border-radius: 4px;
    }
  }

  &__brand {
    margin-left: auto;
    color: var(--text-tertiary);
  }
}
</style>

<style lang="less">
.global-search-modal .ant-modal-content {
  padding: 0 !important;
  overflow: hidden;
  background: transparent !important;
  box-shadow: 0 30px 80px -24px rgba(15, 23, 42, 0.45) !important;
}
</style>
