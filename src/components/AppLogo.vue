<script setup lang="ts">
defineProps<{
  collapsed?: boolean
}>()
</script>

<template>
  <router-link to="/business/orders" class="app-logo" :class="{ 'is-collapsed': collapsed }">
    <span class="app-logo__mark" aria-hidden="true">
      <svg viewBox="0 0 40 40" fill="none">
        <path
          d="M8 12.5A5.5 5.5 0 0 1 13.5 7h13A5.5 5.5 0 0 1 32 12.5v10a5.5 5.5 0 0 1-5.5 5.5H20l-7 6v-6h-.5A4.5 4.5 0 0 1 8 23.5v-11Z"
          fill="currentColor"
        />
        <circle cx="15.5" cy="17.5" r="1.8" fill="#6366f1" />
        <circle cx="21" cy="17.5" r="1.8" fill="#6366f1" />
        <circle cx="26.5" cy="17.5" r="1.8" fill="#6366f1" />
      </svg>
      <i class="app-logo__spark" />
    </span>
    <span v-if="!collapsed" class="app-logo__text">
      <span class="app-logo__name">Chat<span>Admin</span></span>
      <span class="app-logo__sub">智能运营管理台</span>
    </span>
  </router-link>
</template>

<style scoped lang="less">
.app-logo {
  display: flex;
  align-items: center;
  gap: 11px;
  min-width: 0;
  color: #fff;
  text-decoration: none;

  &__mark {
    position: relative;
    display: flex;
    flex: 0 0 40px;
    width: 40px;
    height: 40px;
    align-items: center;
    justify-content: center;
    color: #fff;
    background: linear-gradient(145deg, var(--brand-color), #8b5cf6);
    border-radius: 12px;
    box-shadow: 0 8px 20px -8px var(--brand-color);
    transition: transform 0.25s ease;

    svg {
      width: 32px;
      height: 32px;
    }
  }

  &:hover &__mark {
    transform: translateY(-1px) rotate(-2deg);
  }

  &__spark {
    position: absolute;
    top: 2px;
    right: 1px;
    width: 7px;
    height: 7px;
    background: #fbbf24;
    border: 1.5px solid #0d1526;
    border-radius: 50%;
  }

  &__text {
    display: flex;
    flex-direction: column;
    min-width: 0;
    line-height: 1.15;
  }

  &__name {
    font-size: 18px;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #fff;

    span {
      color: #a5b4fc;
    }
  }

  &__sub {
    margin-top: 4px;
    font-size: 10px;
    letter-spacing: 0.08em;
    color: rgba(148, 163, 184, 0.8);
    white-space: nowrap;
  }

  &.is-collapsed {
    justify-content: center;
    width: 100%;
  }
}
</style>
