<script setup lang="ts">
import { useRouter } from 'vue-router'
import { ArrowLeftOutlined, HomeOutlined, SearchOutlined } from '@ant-design/icons-vue'

const router = useRouter()
</script>

<template>
  <div class="error-page">
    <div class="error-visual">
      <div class="error-visual__ring error-visual__ring--one" />
      <div class="error-visual__ring error-visual__ring--two" />
      <span class="error-visual__code">404</span>
      <div class="error-visual__card">
        <span class="error-visual__card-dot" />
        <span class="error-visual__card-line" />
        <span class="error-visual__card-line is-short" />
        <span class="error-visual__card-icon"><SearchOutlined /></span>
      </div>
    </div>
    <div class="error-content">
      <span class="error-content__eyebrow">PAGE NOT FOUND</span>
      <h1>页面走丢了</h1>
      <p>你访问的页面可能已被移动、删除，或者链接地址有误。<br />可以返回首页，或尝试从菜单中重新进入。</p>
      <div class="error-content__actions">
        <a-button type="primary" size="large" @click="router.push('/business/orders')">
          <HomeOutlined />
          返回首页
        </a-button>
        <a-button size="large" @click="router.back()">
          <ArrowLeftOutlined />
          返回上一页
        </a-button>
      </div>
      <div class="error-content__links">
        <span>常用入口</span>
        <router-link to="/business/orders">订单管理</router-link>
        <router-link to="/monitor/login-logs">登录日志</router-link>
        <router-link to="/monitor/login-logs">登录日志</router-link>
      </div>
    </div>
  </div>
</template>

<style scoped lang="less">
.error-page {
  display: flex;
  min-height: calc(100vh - 250px);
  align-items: center;
  justify-content: center;
  gap: clamp(40px, 8vw, 110px);
  padding: 50px 20px;
  .card-surface();
  background:
    radial-gradient(circle at 12% 90%, color-mix(in srgb, var(--brand-color) 5%, transparent), transparent 30%),
    var(--bg-card);
}

.error-visual {
  position: relative;
  display: flex;
  width: min(390px, 42vw);
  height: 300px;
  flex: none;
  align-items: center;
  justify-content: center;

  &__ring {
    position: absolute;
    border: 1px dashed var(--border-color);
    border-radius: 50%;

    &--one {
      width: 290px;
      height: 290px;
      animation: spin 40s linear infinite;
    }

    &--two {
      width: 210px;
      height: 210px;
      border-style: solid;
      opacity: 0.7;
    }
  }

  &__code {
    position: relative;
    z-index: 1;
    color: transparent;
    font-size: clamp(92px, 10vw, 132px);
    font-weight: 800;
    letter-spacing: -0.07em;
    line-height: 1;
    background: linear-gradient(135deg, var(--brand-color), #a78bfa 60%, #38bdf8);
    background-clip: text;
    -webkit-text-fill-color: transparent;
    opacity: 0.88;
  }

  &__card {
    position: absolute;
    right: 6%;
    bottom: 28px;
    display: flex;
    width: 136px;
    flex-direction: column;
    gap: 7px;
    padding: 14px;
    background: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: 11px;
    box-shadow: 0 18px 34px -22px rgba(15, 23, 42, 0.4);
    transform: rotate(-4deg);

    &-dot {
      width: 7px;
      height: 7px;
      background: var(--brand-color);
      border-radius: 50%;
    }

    &-line {
      height: 6px;
      background: var(--bg-soft);
      border-radius: 3px;

      &.is-short {
        width: 62%;
      }
    }

    &-icon {
      display: flex;
      width: 28px;
      height: 28px;
      align-items: center;
      justify-content: center;
      margin-top: 2px;
      color: var(--brand-color);
      font-size: 12px;
      background: color-mix(in srgb, var(--brand-color) 9%, transparent);
      border-radius: 7px;
    }
  }
}

.error-content {
  max-width: 420px;

  &__eyebrow {
    color: var(--brand-color);
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 0.16em;
  }

  h1 {
    margin-top: 8px;
    color: var(--text-primary);
    font-size: 31px;
    font-weight: 700;
    letter-spacing: -0.04em;
  }

  p {
    margin-top: 10px;
    color: var(--text-secondary);
    font-size: 12px;
    line-height: 1.9;
  }

  &__actions {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-top: 24px;

    :deep(.ant-btn) {
      height: 40px;
      padding: 0 18px;
      font-size: 12px;
      border-radius: 9px;
    }
  }

  &__links {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
    padding-top: 18px;
    margin-top: 24px;
    font-size: 10px;
    border-top: 1px dashed var(--border-color);

    span {
      color: var(--text-tertiary);
    }

    a {
      color: var(--text-secondary);

      &:hover {
        color: var(--brand-color);
      }
    }
  }
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 900px) {
  .error-page {
    flex-direction: column;
    gap: 10px;
    padding: 30px 20px;
  }

  .error-visual {
    width: 100%;
    height: 250px;

    &__ring--one {
      width: 240px;
      height: 240px;
    }

    &__ring--two {
      width: 170px;
      height: 170px;
    }

    &__card {
      right: calc(50% - 150px);
      bottom: 15px;
    }
  }

  .error-content {
    text-align: center;

    &__actions,
    &__links {
      justify-content: center;
    }
  }
}
</style>
