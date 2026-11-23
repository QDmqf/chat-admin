<script setup lang="ts">
import { CheckOutlined } from '@ant-design/icons-vue'
import ThemeIcon from '@/components/ThemeIcon.vue'
import { useAppStore } from '@/stores/app'

const open = defineModel<boolean>('open', { default: false })
const appStore = useAppStore()

const colors = ['#6366f1', '#1677ff', '#0ea5e9', '#14b8a6', '#f59e0b', '#f43f5e', '#8b5cf6']

function reset(): void {
  appStore.setThemeMode('light')
  appStore.setPrimaryColor('#6366f1')
  appStore.setShowTabs(true)
  appStore.setFixedHeader(true)
}
</script>

<template>
  <a-drawer
    v-model:open="open"
    title="界面设置"
    placement="right"
    :width="336"
    class="settings-drawer"
  >
    <div class="settings-block">
      <div class="settings-block__title">主题模式</div>
      <p class="settings-block__desc">选择适合当前环境的界面明暗风格</p>
      <div class="theme-options">
        <button
          type="button"
          class="theme-card"
          :class="{ 'is-active': !appStore.isDark }"
          @click="appStore.setThemeMode('light')"
        >
          <span class="theme-preview theme-preview--light">
            <i class="theme-preview__aside" />
            <i class="theme-preview__bar" />
            <i class="theme-preview__block" />
            <i class="theme-preview__block theme-preview__block--wide" />
          </span>
          <span class="theme-card__label"><ThemeIcon mode="sun" /> 明亮</span>
          <CheckOutlined v-if="!appStore.isDark" class="theme-card__check" />
        </button>
        <button
          type="button"
          class="theme-card"
          :class="{ 'is-active': appStore.isDark }"
          @click="appStore.setThemeMode('dark')"
        >
          <span class="theme-preview theme-preview--dark">
            <i class="theme-preview__aside" />
            <i class="theme-preview__bar" />
            <i class="theme-preview__block" />
            <i class="theme-preview__block theme-preview__block--wide" />
          </span>
          <span class="theme-card__label"><ThemeIcon mode="moon" /> 深色</span>
          <CheckOutlined v-if="appStore.isDark" class="theme-card__check" />
        </button>
      </div>
    </div>

    <div class="settings-block">
      <div class="settings-block__title">品牌色</div>
      <p class="settings-block__desc">主题色会同步应用到按钮、菜单和图表</p>
      <div class="color-swatches">
        <button
          v-for="color in colors"
          :key="color"
          type="button"
          class="color-swatch"
          :class="{ 'is-active': appStore.primaryColor === color }"
          :style="{ background: color }"
          :aria-label="color"
          @click="appStore.setPrimaryColor(color)"
        >
          <CheckOutlined v-if="appStore.primaryColor === color" />
        </button>
      </div>
    </div>

    <div class="settings-block">
      <div class="settings-block__title">显示选项</div>
      <div class="settings-row">
        <div>
          <div class="settings-row__label">多标签页</div>
          <div class="settings-row__desc">记录已访问页面，快速来回切换</div>
        </div>
        <a-switch
          :checked="appStore.showTabs"
          size="small"
          @change="(checked: boolean) => appStore.setShowTabs(Boolean(checked))"
        />
      </div>
      <div class="settings-row">
        <div>
          <div class="settings-row__label">固定顶栏</div>
          <div class="settings-row__desc">滚动页面时保持导航栏可见</div>
        </div>
        <a-switch
          :checked="appStore.fixedHeader"
          size="small"
          @change="(checked: boolean) => appStore.setFixedHeader(Boolean(checked))"
        />
      </div>
    </div>

    <div class="settings-tip">
      <span>提示</span>
      <p>设置会自动保存在本地，下次访问时继续生效。</p>
    </div>

    <template #footer>
      <a-button block @click="reset">恢复默认设置</a-button>
    </template>
  </a-drawer>
</template>

<style scoped lang="less">
.settings-block {
  margin-bottom: 30px;

  &__title {
    color: var(--text-primary);
    font-size: 14px;
    font-weight: 600;
  }

  &__desc {
    margin-top: 3px;
    margin-bottom: 14px;
    color: var(--text-tertiary);
    font-size: 12px;
  }
}

.theme-options {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.theme-card {
  position: relative;
  padding: 7px;
  text-align: left;
  background: var(--bg-card);
  border: 1.5px solid var(--border-color);
  border-radius: 12px;
  cursor: pointer;
  transition: border-color 0.18s ease, box-shadow 0.18s ease;

  &.is-active {
    border-color: var(--brand-color);
    box-shadow: 0 0 0 3px color-mix(in srgb, var(--brand-color) 10%, transparent);
  }

  &__label {
    display: flex;
    align-items: center;
    gap: 5px;
    padding: 8px 5px 2px;
    color: var(--text-primary);
    font-size: 12px;
    font-weight: 500;
  }

  &__check {
    position: absolute;
    right: 13px;
    bottom: 13px;
    color: var(--brand-color);
    font-size: 11px;
  }
}

.theme-preview {
  position: relative;
  display: block;
  height: 74px;
  overflow: hidden;
  border-radius: 8px;

  &__aside {
    position: absolute;
    top: 0;
    bottom: 0;
    left: 0;
    width: 25%;
  }

  &__bar {
    position: absolute;
    top: 0;
    right: 0;
    left: 25%;
    height: 18%;
    border-bottom: 1px solid transparent;
  }

  &__block {
    position: absolute;
    top: 32%;
    left: 32%;
    width: 28%;
    height: 24%;
    border-radius: 3px;
  }

  &__block--wide {
    top: 64%;
    left: 32%;
    width: 58%;
    height: 22%;
  }

  &--light {
    background: #f4f6fa;
    border: 1px solid #e8edf4;

    .theme-preview__aside {
      background: #0d1526;
    }

    .theme-preview__bar {
      background: #fff;
      border-color: #eef2f7;
    }

    .theme-preview__block {
      background: #fff;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.06);
    }
  }

  &--dark {
    background: #070d19;
    border: 1px solid #1e2b40;

    .theme-preview__aside {
      background: #080f1d;
    }

    .theme-preview__bar {
      background: #0f1828;
      border-color: #1e2b40;
    }

    .theme-preview__block {
      background: #142033;
    }
  }
}

.color-swatches {
  display: flex;
  flex-wrap: wrap;
  gap: 11px;
}

.color-swatch {
  display: flex;
  width: 28px;
  height: 28px;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 11px;
  border: 2px solid var(--bg-card);
  border-radius: 8px;
  outline: 1px solid transparent;
  cursor: pointer;
  transition: transform 0.16s ease, outline-color 0.16s ease;

  &:hover {
    transform: scale(1.08);
  }

  &.is-active {
    outline-color: currentColor;
    box-shadow: 0 0 0 2px var(--bg-card), 0 0 0 3px currentColor;
  }
}

.settings-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 12px 0;
  border-bottom: 1px dashed var(--border-color);

  &:last-child {
    border-bottom: none;
  }

  &__label {
    color: var(--text-primary);
    font-size: 13px;
  }

  &__desc {
    margin-top: 2px;
    color: var(--text-tertiary);
    font-size: 11px;
  }
}

.settings-tip {
  padding: 13px 15px;
  background: color-mix(in srgb, var(--brand-color) 6%, transparent);
  border: 1px solid color-mix(in srgb, var(--brand-color) 13%, transparent);
  border-radius: 10px;

  span {
    color: var(--brand-color);
    font-size: 11px;
    font-weight: 600;
  }

  p {
    margin-top: 2px;
    color: var(--text-secondary);
    font-size: 11px;
    line-height: 1.7;
  }
}

:deep(.ant-drawer-body) {
  padding: 24px;
  background: var(--bg-card);
}

:deep(.ant-drawer-header) {
  background: var(--bg-card);
  border-bottom-color: var(--border-color);
}

:deep(.ant-drawer-footer) {
  padding: 14px 24px;
  background: var(--bg-card);
  border-top-color: var(--border-color);
}
</style>
