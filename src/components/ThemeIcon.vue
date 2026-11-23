<script setup lang="ts">
withDefaults(
  defineProps<{
    mode?: 'sun' | 'moon'
    size?: number
  }>(),
  {
    mode: 'sun',
    size: 16,
  },
)
</script>

<template>
  <svg
    v-if="mode === 'sun'"
    class="theme-icon"
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.8"
    stroke-linecap="round"
    aria-hidden="true"
  >
    <circle cx="12" cy="12" r="4.1" />
    <path d="M12 2.6v2.1M12 19.3v2.1M2.6 12h2.1M19.3 12h2.1M5.36 5.36l1.49 1.49M17.15 17.15l1.49 1.49M18.64 5.36l-1.49 1.49M6.85 17.15l-1.49 1.49" />
  </svg>
  <svg
    v-else
    class="theme-icon"
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.8"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path d="M20.4 14.2A8.6 8.6 0 0 1 9.8 3.6 8.7 8.7 0 1 0 20.4 14.2Z" />
    <path d="M16.8 4.2v2M15.8 5.2h2M20 8.2v1.6M19.2 9h1.6" />
  </svg>
</template>

<style scoped>
.theme-icon {
  display: inline-block;
  vertical-align: -0.18em;
}
</style>
