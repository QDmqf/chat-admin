<script setup lang="ts">
withDefaults(
  defineProps<{
    title: string
    description?: string
    badge?: string
  }>(),
  {
    description: '',
    badge: '',
  },
)
</script>

<template>
  <div class="page-heading">
    <div>
      <div class="page-heading__title">
        {{ title }}
        <a-tag v-if="badge" color="processing" class="page-heading__badge">{{ badge }}</a-tag>
      </div>
      <div v-if="description" class="page-heading__desc">{{ description }}</div>
    </div>
    <div v-if="$slots.actions" class="page-heading__actions">
      <slot name="actions" />
    </div>
  </div>
</template>

<style scoped lang="less">
.page-heading__badge {
  margin-left: 8px;
  vertical-align: 3px;
}

.page-heading__actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
</style>
