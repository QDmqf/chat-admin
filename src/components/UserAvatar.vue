<script setup lang="ts">
import { computed } from 'vue'
import { initials } from '@/utils/format'

const props = withDefaults(
  defineProps<{
    name: string
    color?: string
    size?: number
    showStatus?: boolean
    status?: 'online' | 'offline'
  }>(),
  {
    color: '#6366f1',
    size: 36,
    showStatus: false,
    status: 'online',
  },
)

const text = computed(() => initials(props.name))
const style = computed(() => ({
  width: `${props.size}px`,
  height: `${props.size}px`,
  lineHeight: `${props.size}px`,
  fontSize: `${Math.max(11, Math.round(props.size * 0.3))}px`,
  background: `linear-gradient(135deg, ${props.color}, ${props.color}bb)`,
}))
</script>

<template>
  <span class="user-avatar">
    <a-avatar :size="size" :style="style">{{ text }}</a-avatar>
    <i
      v-if="showStatus"
      class="user-avatar__status"
      :class="`is-${status}`"
      :style="{ width: `${Math.max(8, size * 0.26)}px`, height: `${Math.max(8, size * 0.26)}px` }"
    />
  </span>
</template>

<style scoped lang="less">
.user-avatar {
  position: relative;
  display: inline-flex;
  flex: none;
  align-items: center;
  justify-content: center;

  :deep(.ant-avatar) {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-weight: 600;
    letter-spacing: -0.04em;
    box-shadow: inset 0 0 0 2px rgba(255, 255, 255, 0.18);
  }

  &__status {
    position: absolute;
    right: -1px;
    bottom: 0;
    background: #10b981;
    border: 2px solid var(--bg-card);
    border-radius: 50%;

    &.is-offline {
      background: #94a3b8;
    }
  }
}
</style>
