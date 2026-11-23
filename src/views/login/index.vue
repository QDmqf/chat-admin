<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { message, type FormInstance } from 'ant-design-vue'
import {
  ArrowRightOutlined,
  CheckCircleFilled,
  LockOutlined,
  SafetyCertificateOutlined,
  UserOutlined,
} from '@ant-design/icons-vue'
import AppLogo from '@/components/AppLogo.vue'
import { useUserStore } from '@/stores/user'
import type { LoginPayload } from '@/types'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const formRef = ref<FormInstance>()
const loading = ref(false)

const form = reactive<LoginPayload>({
  username: 'admin',
  password: 'admin123',
  remember: true,
})

const rules = {
  username: [{ required: true, message: '请输入登录账号', trigger: 'blur' }],
  password: [
    { required: true, message: '请输入登录密码', trigger: 'blur' },
    { min: 6, message: '密码长度至少为 6 位', trigger: 'blur' },
  ],
}

function fillAccount(type: 'admin' | 'operator'): void {
  form.username = type
  form.password = type === 'admin' ? 'admin123' : 'operator123'
}

function forgotPassword(): void {
  message.info('请联系系统管理员重置密码，或使用演示账号体验。')
}

async function handleLogin(): Promise<void> {
  loading.value = true
  try {
    const user = await userStore.login(form)
    message.success(`欢迎回来，${user.name}`)
    const redirect = String(route.query.redirect || '')
    const target = redirect.startsWith('/') && !redirect.startsWith('//') ? redirect : '/business/orders'
    await router.replace(target)
  } catch {
    // 错误提示由 Axios 响应拦截器统一处理
  } finally {
    loading.value = false
  }
}

</script>

<template>
  <div class="login-page">
    <section class="login-hero">
      <div class="login-hero__grid" />
      <div class="login-hero__orb login-hero__orb--one" />
      <div class="login-hero__orb login-hero__orb--two" />

      <div class="login-hero__top">
        <AppLogo />
        <span class="login-hero__version">v3.8.0</span>
      </div>

      <div class="login-hero__content">
        <div class="login-hero__eyebrow">
          <span class="login-hero__eyebrow-dot" />
          AI-Powered Customer Operations
        </div>
        <h1>
          让智能服务
          <br />
          成为你的<span>增长引擎</span>
        </h1>
        <p class="login-hero__subtitle">
          统一管理订单、客户资料与团队权限，<br />
          用清晰的数据驱动每一次高效协作。
        </p>

        <ul class="login-hero__features">
          <li>
            <span class="feature-icon"><CheckCircleFilled /></span>
            全渠道订单统一管理与状态追踪
          </li>
          <li>
            <span class="feature-icon"><CheckCircleFilled /></span>
            客户资料与账号权限精细化管理
          </li>
          <li>
            <span class="feature-icon"><CheckCircleFilled /></span>
            关键操作日志与安全审计
          </li>
        </ul>

        <div class="login-hero__stats">
          <div class="hero-stat">
            <strong>12,000<span>+</span></strong>
            <span>服务企业客户</span>
          </div>
          <i />
          <div class="hero-stat">
            <strong>98.6<span>%</span></strong>
            <span>客户满意度</span>
          </div>
          <i />
          <div class="hero-stat">
            <strong>1.2<span>s</span></strong>
            <span>平均响应时间</span>
          </div>
        </div>
      </div>

      <div class="quality-preview">
        <div class="quality-preview__head">
          <span class="quality-preview__live"><i /> LIVE</span>
          <span>服务过程质检</span>
          <span class="quality-preview__score">
            <SafetyCertificateOutlined />
            96 分
          </span>
        </div>
        <div class="preview-chat">
          <div class="preview-chat__row">
            <span class="preview-avatar preview-avatar--customer">张</span>
            <div class="preview-bubble">
              我们团队大概 30 人，企业版可以按年付费吗？
            </div>
          </div>
          <div class="preview-chat__row preview-chat__row--agent">
            <span class="preview-avatar preview-avatar--agent">梦</span>
            <div class="preview-bubble preview-bubble--agent">
              可以的，30 坐席年度套餐可享 8 折优惠，我把报价方案发您～
            </div>
          </div>
        </div>
        <div class="quality-preview__foot">
          <span><i class="dot dot--green" /> 情绪识别：积极</span>
          <span><i class="dot dot--green" /> 合规检查通过</span>
          <span>响应时长 12s</span>
        </div>
      </div>

      <div class="login-hero__footer">© 2026 ChatAdmin. All rights reserved.</div>
    </section>

    <section class="login-panel">
      <div class="login-panel__inner">
        <div class="login-panel__mobile-brand">
          <span class="mobile-brand-mark">
            <svg viewBox="0 0 40 40" fill="none">
              <path
                d="M8 12.5A5.5 5.5 0 0 1 13.5 7h13A5.5 5.5 0 0 1 32 12.5v10a5.5 5.5 0 0 1-5.5 5.5H20l-7 6v-6h-.5A4.5 4.5 0 0 1 8 23.5v-11Z"
                fill="currentColor"
              />
              <circle cx="15.5" cy="17.5" r="1.8" fill="#fff" />
              <circle cx="21" cy="17.5" r="1.8" fill="#fff" />
              <circle cx="26.5" cy="17.5" r="1.8" fill="#fff" />
            </svg>
          </span>
          <span class="mobile-brand-name">Chat<span>Admin</span></span>
        </div>

        <div class="login-panel__heading">
          <span class="login-panel__welcome">WELCOME BACK</span>
          <h2>欢迎回来 👋</h2>
          <p>登录你的管理账号，继续今天的运营工作。</p>
        </div>

        <a-form
          ref="formRef"
          :model="form"
          :rules="rules"
          layout="vertical"
          class="login-form"
          @finish="handleLogin"
        >
          <a-form-item label="登录账号" name="username">
            <a-input
              v-model:value="form.username"
              size="large"
              placeholder="请输入账号"
              autocomplete="username"
            >
              <template #prefix><UserOutlined class="login-form__icon" /></template>
            </a-input>
          </a-form-item>

          <a-form-item label="登录密码" name="password">
            <a-input-password
              v-model:value="form.password"
              size="large"
              placeholder="请输入密码"
              autocomplete="current-password"
            >
              <template #prefix><LockOutlined class="login-form__icon" /></template>
            </a-input-password>
          </a-form-item>

          <div class="login-form__options">
            <a-checkbox v-model:checked="form.remember">记住登录状态</a-checkbox>
            <button type="button" class="text-button" @click="forgotPassword">忘记密码？</button>
          </div>

          <a-button
            type="primary"
            size="large"
            block
            html-type="submit"
            class="login-form__submit"
            :loading="loading"
          >
            登录管理台
            <ArrowRightOutlined v-if="!loading" />
          </a-button>
        </a-form>

        <div class="demo-accounts">
          <div class="demo-accounts__title">
            <span>演示账号</span>
            <i />
          </div>
          <div class="demo-accounts__list">
            <button type="button" class="demo-account" @click="fillAccount('admin')">
              <span class="demo-account__avatar demo-account__avatar--admin">管</span>
              <span class="demo-account__info">
                <strong>超级管理员</strong>
                <span>admin / admin123</span>
              </span>
              <ArrowRightOutlined />
            </button>
            <button type="button" class="demo-account" @click="fillAccount('operator')">
              <span class="demo-account__avatar demo-account__avatar--operator">运</span>
              <span class="demo-account__info">
                <strong>运营管理员</strong>
                <span>operator / operator123</span>
              </span>
              <ArrowRightOutlined />
            </button>
          </div>
        </div>

        <div class="login-panel__footer">
          <span>登录即表示同意</span>
          <a href="javascript:void(0)">《服务条款》</a>
          <span>与</span>
          <a href="javascript:void(0)">《隐私政策》</a>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped lang="less">
.login-page {
  display: flex;
  min-height: 100vh;
  background: var(--bg-body);
}

.login-hero {
  position: relative;
  display: flex;
  width: 56%;
  min-height: 100vh;
  flex-direction: column;
  padding: 36px 52px 28px;
  overflow: hidden;
  color: #fff;
  background:
    radial-gradient(circle at 16% 14%, rgba(99, 102, 241, 0.34), transparent 32%),
    radial-gradient(circle at 86% 78%, rgba(14, 165, 233, 0.18), transparent 34%),
    linear-gradient(155deg, #0d1526 0%, #0a1120 54%, #0a1424 100%);

  &__grid {
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgba(148, 163, 184, 0.045) 1px, transparent 1px),
      linear-gradient(90deg, rgba(148, 163, 184, 0.045) 1px, transparent 1px);
    background-size: 56px 56px;
    mask-image: radial-gradient(circle at 50% 46%, #000 28%, transparent 78%);
  }

  &__orb {
    position: absolute;
    border-radius: 50%;
    filter: blur(4px);
    pointer-events: none;

    &--one {
      top: 12%;
      right: -120px;
      width: 420px;
      height: 420px;
      background: radial-gradient(circle, rgba(139, 92, 246, 0.22), transparent 68%);
      animation: float 12s ease-in-out infinite;
    }

    &--two {
      bottom: 4%;
      left: -100px;
      width: 340px;
      height: 340px;
      background: radial-gradient(circle, rgba(14, 165, 233, 0.14), transparent 70%);
      animation: float 16s ease-in-out infinite reverse;
    }
  }

  &__top {
    position: relative;
    z-index: 2;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }

  &__version {
    padding: 4px 9px;
    color: #94a3b8;
    font-size: 10px;
    background: rgba(148, 163, 184, 0.08);
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-radius: 999px;
  }

  &__content {
    position: relative;
    z-index: 2;
    max-width: 620px;
    margin-top: clamp(50px, 9vh, 100px);
  }

  &__eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 12px;
    color: #c7d2fe;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.13em;
    text-transform: uppercase;
    background: rgba(99, 102, 241, 0.1);
    border: 1px solid rgba(129, 140, 248, 0.2);
    border-radius: 999px;
  }

  &__eyebrow-dot {
    width: 6px;
    height: 6px;
    background: #818cf8;
    border-radius: 50%;
    box-shadow: 0 0 0 4px rgba(129, 140, 248, 0.12);
  }

  h1 {
    margin-top: 22px;
    color: #f8fafc;
    font-size: clamp(36px, 4.1vw, 56px);
    font-weight: 700;
    line-height: 1.18;
    letter-spacing: -0.045em;

    span {
      background: linear-gradient(110deg, #a5b4fc, #818cf8 42%, #38bdf8);
      background-clip: text;
      -webkit-text-fill-color: transparent;
    }
  }

  &__subtitle {
    margin-top: 20px;
    color: #94a3b8;
    font-size: 14px;
    line-height: 1.9;
  }

  &__features {
    display: flex;
    flex-wrap: wrap;
    gap: 11px 26px;
    margin: 28px 0 0;
    padding: 0;
    list-style: none;

    li {
      display: flex;
      align-items: center;
      gap: 8px;
      color: #cbd5e1;
      font-size: 12px;
    }

    .feature-icon {
      display: inline-flex;
      color: #34d399;
      font-size: 13px;
    }
  }

  &__stats {
    display: flex;
    align-items: center;
    gap: clamp(22px, 3vw, 38px);
    margin-top: 40px;

    > i {
      width: 1px;
      height: 34px;
      background: rgba(148, 163, 184, 0.15);
    }
  }

  &__footer {
    position: relative;
    z-index: 2;
    margin-top: auto;
    padding-top: 28px;
    color: #475569;
    font-size: 10px;
    letter-spacing: 0.02em;
  }
}

.hero-stat {
  display: flex;
  flex-direction: column;
  gap: 2px;

  strong {
    color: #f1f5f9;
    font-size: 23px;
    font-weight: 650;
    letter-spacing: -0.03em;

    span {
      margin-left: 1px;
      color: #818cf8;
      font-size: 14px;
    }
  }

  > span {
    color: #64748b;
    font-size: 10px;
  }
}

.quality-preview {
  position: relative;
  z-index: 2;
  width: min(470px, 74%);
  margin: clamp(28px, 5vh, 54px) 0 0 auto;
  padding: 16px;
  background: rgba(17, 28, 46, 0.62);
  border: 1px solid rgba(148, 163, 184, 0.16);
  border-radius: 16px;
  box-shadow: 0 30px 80px -30px rgba(2, 6, 23, 0.8);
  backdrop-filter: blur(18px);
  animation: rise 0.65s 0.2s ease both;

  &__head {
    display: flex;
    align-items: center;
    gap: 8px;
    color: #94a3b8;
    font-size: 10px;

    .quality-preview__live {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 2px 6px;
      color: #34d399;
      font-size: 8px;
      font-weight: 700;
      letter-spacing: 0.06em;
      background: rgba(16, 185, 129, 0.1);
      border-radius: 4px;

      i {
        width: 4px;
        height: 4px;
        background: #34d399;
        border-radius: 50%;
        animation: blink 1.6s ease infinite;
      }
    }
  }

  &__score {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    margin-left: auto;
    color: #a5b4fc;
    font-size: 10px;
  }

  &__foot {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    padding-top: 11px;
    margin-top: 11px;
    color: #64748b;
    font-size: 9px;
    border-top: 1px solid rgba(148, 163, 184, 0.1);

    span {
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }
  }
}

.previews,
.dot {
  &.dot {
    width: 4px;
    height: 4px;
    border-radius: 50%;

    &--green {
      background: #34d399;
    }
  }
}

.preview-chat {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 13px;

  &__row {
    display: flex;
    align-items: flex-start;
    gap: 7px;

    &--agent {
      flex-direction: row-reverse;
    }
  }
}

.preview-avatar {
  display: inline-flex;
  flex: none;
  width: 22px;
  height: 22px;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 9px;
  font-weight: 600;
  border-radius: 7px;

  &--customer {
    background: linear-gradient(135deg, #0ea5e9, #06b6d4);
  }

  &--agent {
    background: linear-gradient(135deg, #6366f1, #8b5cf6);
  }
}

.preview-bubble {
  max-width: 78%;
  padding: 8px 11px;
  color: #cbd5e1;
  font-size: 10px;
  line-height: 1.65;
  background: rgba(148, 163, 184, 0.09);
  border-radius: 2px 9px 9px 9px;

  &--agent {
    color: #e0e7ff;
    background: rgba(99, 102, 241, 0.16);
    border-radius: 9px 2px 9px 9px;
  }
}

.login-panel {
  position: relative;
  display: flex;
  width: 44%;
  min-height: 100vh;
  align-items: center;
  justify-content: center;
  padding: 46px clamp(28px, 5vw, 84px);
  background:
    radial-gradient(circle at 100% 0, color-mix(in srgb, var(--brand-color) 5%, transparent), transparent 28%),
    var(--bg-card);

  &__inner {
    width: 100%;
    max-width: 382px;
  }

  &__mobile-brand {
    display: none;
    align-items: center;
    gap: 9px;
    margin-bottom: 42px;
  }

  &__heading {
    margin-bottom: 28px;

    h2 {
      margin-top: 7px;
      color: var(--text-primary);
      font-size: 28px;
      font-weight: 700;
      letter-spacing: -0.035em;
    }

    p {
      margin-top: 8px;
      color: var(--text-secondary);
      font-size: 13px;
    }
  }

  &__welcome {
    color: var(--brand-color);
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 0.16em;
  }

  &__footer {
    margin-top: 30px;
    color: var(--text-tertiary);
    font-size: 10px;
    text-align: center;

    a {
      color: var(--text-secondary);

      &:hover {
        color: var(--brand-color);
      }
    }
  }
}

.mobile-brand-mark {
  display: inline-flex;
  width: 34px;
  height: 34px;
  align-items: center;
  justify-content: center;
  color: #fff;
  background: linear-gradient(145deg, var(--brand-color), #8b5cf6);
  border-radius: 10px;

  svg {
    width: 26px;
    height: 26px;
  }
}

.mobile-brand-name {
  color: var(--text-primary);
  font-size: 17px;
  font-weight: 700;
  letter-spacing: -0.02em;

  span {
    color: var(--brand-color);
  }
}

.login-form {
  :deep(.ant-form-item) {
    margin-bottom: 18px;
  }

  :deep(.ant-form-item-label > label) {
    color: var(--text-primary);
    font-size: 12px;
    font-weight: 500;
  }

  :deep(.ant-input-affix-wrapper) {
    height: 46px;
    padding: 0 14px;
    background: var(--bg-soft);
    border-color: var(--border-color);

    &:hover,
    &:focus-within {
      border-color: color-mix(in srgb, var(--brand-color) 55%, var(--border-color));
    }
  }

  :deep(.ant-input) {
    font-size: 13px;
    background: transparent;
  }

  &__icon {
    margin-right: 5px;
    color: var(--text-tertiary);
    font-size: 15px;
  }

  &__options {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin: -2px 0 22px;

    :deep(.ant-checkbox-wrapper) {
      color: var(--text-secondary);
      font-size: 11px;
    }
  }

  &__submit {
    height: 46px;
    font-size: 13px;
    border-radius: 10px;
    box-shadow: 0 12px 26px -14px color-mix(in srgb, var(--brand-color) 65%, transparent);

    .anticon {
      margin-left: 4px;
      font-size: 11px;
    }
  }
}

.text-button {
  padding: 0;
  color: var(--brand-color);
  font-size: 11px;
  background: transparent;
  border: none;
  cursor: pointer;

  &:hover {
    color: color-mix(in srgb, var(--brand-color) 80%, #000);
  }
}

.demo-accounts {
  margin-top: 27px;

  &__title {
    display: flex;
    align-items: center;
    gap: 10px;
    color: var(--text-tertiary);
    font-size: 10px;
    white-space: nowrap;

    i {
      width: 100%;
      height: 1px;
      background: var(--border-color);
    }
  }

  &__list {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 9px;
    margin-top: 13px;
  }
}

.demo-account {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px;
  text-align: left;
  background: var(--bg-soft);
  border: 1px solid var(--border-color);
  border-radius: 9px;
  cursor: pointer;
  transition: border-color 0.18s ease, background-color 0.18s ease;

  &:hover {
    background: color-mix(in srgb, var(--brand-color) 5%, var(--bg-soft));
    border-color: color-mix(in srgb, var(--brand-color) 30%, var(--border-color));

    > .anticon {
      color: var(--brand-color);
      transform: translateX(2px);
    }
  }

  &__avatar {
    display: inline-flex;
    flex: none;
    width: 27px;
    height: 27px;
    align-items: center;
    justify-content: center;
    color: #fff;
    font-size: 10px;
    font-weight: 600;
    border-radius: 7px;

    &--admin {
      background: linear-gradient(135deg, #6366f1, #8b5cf6);
    }

    &--operator {
      background: linear-gradient(135deg, #0ea5e9, #06b6d4);
    }
  }

  &__info {
    display: flex;
    flex: 1;
    flex-direction: column;
    min-width: 0;
    gap: 1px;

    strong {
      color: var(--text-primary);
      font-size: 10px;
      font-weight: 600;
    }

    span {
      overflow: hidden;
      color: var(--text-tertiary);
      font-size: 9px;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  > .anticon {
    color: var(--text-tertiary);
    font-size: 9px;
    transition: transform 0.18s ease, color 0.18s ease;
  }
}

@keyframes float {
  0%,
  100% {
    transform: translate3d(0, 0, 0) scale(1);
  }
  50% {
    transform: translate3d(0, -22px, 0) scale(1.04);
  }
}

@keyframes blink {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.35;
  }
}

@keyframes rise {
  from {
    opacity: 0;
    transform: translateY(14px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@media (max-width: 1180px) {
  .login-hero {
    width: 52%;
    padding: 32px 40px 24px;
  }

  .login-panel {
    width: 48%;
    padding: 40px;
  }

  .quality-preview {
    width: 92%;
  }

  .login-hero__features {
    flex-direction: column;
    gap: 9px;
  }
}

@media (max-width: 900px) {
  .login-hero {
    display: none;
  }

  .login-panel {
    width: 100%;
    min-height: 100vh;
    padding: 32px 24px;

    &__inner {
      max-width: 400px;
    }

    &__mobile-brand {
      display: flex;
    }
  }
}

@media (max-width: 480px) {
  .login-panel {
    padding: 24px 20px;
    align-items: flex-start;

    &__mobile-brand {
      margin-top: 10px;
      margin-bottom: 36px;
    }

    &__heading h2 {
      font-size: 25px;
    }
  }

  .demo-accounts__list {
    grid-template-columns: 1fr;
  }
}
</style>
