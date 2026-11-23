<script setup lang="ts">
import { useRouter } from 'vue-router'
import {
  ArrowLeftOutlined,
  HomeOutlined,
  LockOutlined,
  SafetyCertificateOutlined,
} from '@ant-design/icons-vue'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()
</script>

<template>
  <div class="forbidden-page">
    <div class="forbidden-card surface-card">
      <div class="forbidden-visual">
        <div class="forbidden-visual__halo" />
        <span class="forbidden-visual__shield"><LockOutlined /></span>
        <span class="forbidden-visual__code">403</span>
      </div>

      <span class="forbidden-eyebrow">ACCESS DENIED</span>
      <h1>暂无访问权限</h1>
      <p>
        当前账号「{{ userStore.displayName }}」没有访问该页面的权限。<br />
        如需使用此功能，请联系系统管理员为你的角色分配对应权限。
      </p>

      <div class="forbidden-account">
        <span class="forbidden-account__icon"><SafetyCertificateOutlined /></span>
        <div>
          <span>当前角色</span>
          <strong>{{ userStore.roleNames.join(' / ') || '未分配角色' }}</strong>
        </div>
      </div>

      <div class="forbidden-actions">
        <a-button type="primary" size="large" @click="router.push('/business/orders')">
          <HomeOutlined />
          返回首页
        </a-button>
        <a-button size="large" @click="router.back()">
          <ArrowLeftOutlined />
          返回上一页
        </a-button>
      </div>
    </div>
  </div>
</template>

<style scoped lang="less">
.forbidden-page {
  display: flex;
  min-height: calc(100vh - 250px);
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
}

.forbidden-card {
  width: 100%;
  max-width: 560px;
  padding: 42px;
  text-align: center;
  background:
    radial-gradient(circle at 50% 0, color-mix(in srgb, var(--brand-color) 7%, transparent), transparent 32%),
    var(--bg-card);
}

.forbidden-visual {
  position: relative;
  display: flex;
  height: 150px;
  align-items: center;
  justify-content: center;
  margin-bottom: 10px;

  &__halo {
    position: absolute;
    width: 190px;
    height: 190px;
    background: radial-gradient(
      circle,
      color-mix(in srgb, var(--brand-color) 18%, transparent),
      transparent 66%
    );
    border-radius: 50%;
  }

  &__shield {
    position: relative;
    z-index: 1;
    display: flex;
    width: 82px;
    height: 82px;
    align-items: center;
    justify-content: center;
    color: #fff;
    font-size: 33px;
    background: linear-gradient(145deg, var(--brand-color), #8b5cf6);
    border-radius: 24px;
    box-shadow: 0 22px 44px -20px color-mix(in srgb, var(--brand-color) 70%, transparent);
    transform: rotate(-4deg);
  }

  &__code {
    margin-left: 18px;
    color: transparent;
    font-size: 76px;
    font-weight: 800;
    letter-spacing: -0.07em;
    background: linear-gradient(135deg, var(--brand-color), #a78bfa);
    background-clip: text;
    -webkit-text-fill-color: transparent;
    opacity: 0.2;
  }
}

.forbidden-eyebrow {
  color: var(--brand-color);
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.16em;
}

.forbidden-card {
  h1 {
    margin-top: 8px;
    color: var(--text-primary);
    font-size: 26px;
    font-weight: 700;
    letter-spacing: -0.035em;
  }

  > p {
    max-width: 420px;
    margin: 10px auto 0;
    color: var(--text-secondary);
    font-size: 12px;
    line-height: 1.9;
  }
}

.forbidden-account {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  padding: 9px 14px;
  margin-top: 22px;
  text-align: left;
  background: var(--bg-soft);
  border: 1px solid var(--border-color);
  border-radius: 9px;

  &__icon {
    display: flex;
    width: 28px;
    height: 28px;
    align-items: center;
    justify-content: center;
    color: var(--brand-color);
    font-size: 12px;
    background: color-mix(in srgb, var(--brand-color) 9%, transparent);
    border-radius: 7px;
  }

  > div {
    display: flex;
    flex-direction: column;
    gap: 0;
  }

  span {
    color: var(--text-tertiary);
    font-size: 8px;
  }

  strong {
    color: var(--text-primary);
    font-size: 10px;
    font-weight: 500;
  }
}

.forbidden-actions {
  display: flex;
  justify-content: center;
  gap: 10px;
  margin-top: 26px;

  :deep(.ant-btn) {
    height: 38px;
    padding: 0 18px;
    font-size: 11px;
    border-radius: 9px;
  }
}

@media (max-width: 600px) {
  .forbidden-card {
    padding: 30px 20px;
  }

  .forbidden-visual {
    height: 125px;

    &__shield {
      width: 66px;
      height: 66px;
      font-size: 26px;
      border-radius: 19px;
    }

    &__code {
      font-size: 58px;
    }
  }
}
</style>
