<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import dayjs from 'dayjs'
import { message, type FormInstance } from 'ant-design-vue'
import {
  CheckCircleFilled,
  EditOutlined,
  EnvironmentOutlined,
  LaptopOutlined,
  LockOutlined,
  MailOutlined,
  MobileOutlined,
  SafetyCertificateOutlined,
  SaveOutlined,
  StarFilled,
  TeamOutlined,
  UserOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { changePasswordApi } from '@/api/auth'
import { useUserStore } from '@/stores/user'
import type { ProfileForm } from '@/types'
import { formatDateTime } from '@/utils/format'

defineOptions({ name: 'ProfileView' })

const userStore = useUserStore()
const activeTab = ref('profile')
const saving = ref(false)
const profileFormRef = ref<FormInstance>()
const passwordFormRef = ref<FormInstance>()
const passwordModalOpen = ref(false)
const passwordSaving = ref(false)

const form = reactive<ProfileForm>({
  name: '',
  email: '',
  phone: '',
  department: '',
  bio: '',
  location: '',
})

const passwordForm = reactive({
  oldPassword: '',
  newPassword: '',
  confirmPassword: '',
})

const joinedDays = computed(() => {
  if (!userStore.profile?.createdAt) return 0
  return Math.max(1, dayjs().diff(dayjs(userStore.profile.createdAt), 'day'))
})

const completion = computed(() => {
  const fields = [form.name, form.email, form.phone, form.department, form.bio, form.location]
  return Math.round((fields.filter(Boolean).length / fields.length) * 100)
})

const displayRole = computed(() => userStore.profile?.role || '平台成员')

function syncForm(): void {
  const profile = userStore.profile
  if (!profile) return
  Object.assign(form, {
    name: profile.name,
    email: profile.email,
    phone: profile.phone,
    department: profile.department,
    bio: profile.bio || '',
    location: profile.location || '',
  })
}

async function saveProfile(): Promise<void> {
  try {
    await profileFormRef.value?.validate()
  } catch {
    return
  }
  saving.value = true
  try {
    await userStore.updateProfile({ ...form })
    message.success('个人资料已保存')
  } finally {
    saving.value = false
  }
}

function openPasswordModal(): void {
  Object.assign(passwordForm, { oldPassword: '', newPassword: '', confirmPassword: '' })
  passwordModalOpen.value = true
}

async function submitPassword(): Promise<void> {
  try {
    await passwordFormRef.value?.validate()
  } catch {
    return
  }
  passwordSaving.value = true
  try {
    await changePasswordApi({
      oldPassword: passwordForm.oldPassword,
      newPassword: passwordForm.newPassword,
    })
    message.success('密码修改成功，请牢记新密码')
    passwordModalOpen.value = false
  } finally {
    passwordSaving.value = false
  }
}

const passwordRules = {
  oldPassword: [{ required: true, message: '请输入当前密码', trigger: 'blur' }],
  newPassword: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '新密码至少 6 位', trigger: 'blur' },
  ],
  confirmPassword: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    {
      validator: (_rule: unknown, value: string) =>
        value === passwordForm.newPassword
          ? Promise.resolve()
          : Promise.reject(new Error('两次输入的密码不一致')),
      trigger: 'blur',
    },
  ],
}

const devices = [
  { name: 'MacBook Pro · Chrome', location: '上海', time: '当前在线', current: true },
  { name: 'iPhone 16 Pro · Safari', location: '上海', time: '2 小时前', current: false },
  { name: 'Windows 11 · Edge', location: '杭州', time: '3 天前', current: false },
]

onMounted(syncForm)
</script>

<template>
  <div class="page-container profile-page">
    <PageHeader title="个人中心" description="管理个人资料、账号安全与登录设备">
      <template #actions>
        <a-button @click="activeTab = 'security'">
          <SafetyCertificateOutlined />
          账号安全
        </a-button>
        <a-button type="primary" @click="activeTab = 'profile'">
          <EditOutlined />
          编辑资料
        </a-button>
      </template>
    </PageHeader>

    <section class="profile-hero">
      <div class="profile-hero__pattern" />
      <div class="profile-hero__orb" />
      <div class="profile-hero__main">
        <UserAvatar :name="userStore.displayName" :color="userStore.avatarColor" :size="82" show-status />
        <div class="profile-hero__identity">
          <div class="profile-hero__name">
            <h1>{{ userStore.displayName }}</h1>
            <a-tag color="purple">{{ displayRole }}</a-tag>
            <span class="verified-tag"><CheckCircleFilled /> 已实名认证</span>
          </div>
          <p>{{ userStore.profile?.bio || '专注于客户体验与智能服务运营。' }}</p>
          <div class="profile-hero__meta">
            <span><TeamOutlined /> {{ userStore.profile?.department }}</span>
            <span><EnvironmentOutlined /> {{ userStore.profile?.location || '上海 · 徐汇' }}</span>
            <span><MailOutlined /> {{ userStore.profile?.email }}</span>
          </div>
        </div>
      </div>
      <div class="profile-hero__stats">
        <div>
          <strong>1,286</strong>
          <span>已完成订单</span>
        </div>
        <i />
        <div>
          <strong>98.6<small>%</small></strong>
          <span>客户满意度</span>
        </div>
        <i />
        <div>
          <strong>4.9</strong>
          <span>服务评分</span>
        </div>
      </div>
    </section>

    <section class="profile-grid">
      <div class="profile-side">
        <a-card :bordered="false" class="side-card">
          <div class="completion">
            <a-progress
              type="circle"
              :percent="completion"
              :width="82"
              :stroke-color="userStore.avatarColor"
              :stroke-width="7"
            >
              <template #format="percent">
                <span class="completion__percent">{{ percent }}<small>%</small></span>
              </template>
            </a-progress>
            <div>
              <strong>资料完整度</strong>
              <span>完善资料有助于团队协作与客户信任</span>
            </div>
          </div>

          <div class="side-info">
            <div>
              <span>登录账号</span>
              <strong>{{ userStore.profile?.username }}</strong>
            </div>
            <div>
              <span>所属部门</span>
              <strong>{{ userStore.profile?.department }}</strong>
            </div>
            <div>
              <span>加入时间</span>
              <strong>{{ formatDateTime(userStore.profile?.createdAt, 'YYYY-MM-DD') }} · {{ joinedDays }} 天</strong>
            </div>
            <div>
              <span>最近登录</span>
              <strong>{{ formatDateTime(userStore.profile?.lastLogin) }}</strong>
            </div>
          </div>

          <div class="service-badge">
            <span class="service-badge__icon"><StarFilled /></span>
            <div>
              <strong>金牌服务顾问</strong>
              <span>连续 6 个月客户满意度第一</span>
            </div>
          </div>
        </a-card>

        <a-card :bordered="false" class="side-card security-card">
          <div class="side-card__title">
            <span><SafetyCertificateOutlined /> 账号安全</span>
            <strong>92<small>分</small></strong>
          </div>
          <a-progress
            :percent="92"
            :show-info="false"
            :stroke-color="'#10b981'"
            size="small"
          />
          <div class="security-list">
            <div><span><LockOutlined /> 登录密码</span><em>已设置</em></div>
            <div><span><MobileOutlined /> 绑定手机</span><em>已绑定</em></div>
            <div><span><MailOutlined /> 绑定邮箱</span><em>已绑定</em></div>
            <div><span><SafetyCertificateOutlined /> 两步验证</span><em class="is-warning">未开启</em></div>
          </div>
          <a-button block size="small" @click="activeTab = 'security'">管理账号安全</a-button>
        </a-card>
      </div>

      <a-card :bordered="false" class="profile-main">
        <a-tabs v-model:activeKey="activeTab" class="profile-tabs">
          <a-tab-pane key="profile" tab="基本资料">
            <a-form
              ref="profileFormRef"
              :model="form"
              layout="vertical"
              class="profile-form"
            >
              <div class="form-section-title">
                <span>基础信息</span>
                <p>这些信息将展示在团队协作与订单处理中</p>
              </div>
              <div class="form-grid">
                <a-form-item
                  label="姓名"
                  name="name"
                  :rules="[{ required: true, message: '请输入姓名', trigger: 'blur' }]"
                >
                  <a-input v-model:value="form.name" placeholder="请输入姓名">
                    <template #prefix><UserOutlined /></template>
                  </a-input>
                </a-form-item>
                <a-form-item label="所属部门" name="department">
                  <a-input v-model:value="form.department" disabled>
                    <template #prefix><TeamOutlined /></template>
                  </a-input>
                </a-form-item>
                <a-form-item
                  label="邮箱地址"
                  name="email"
                  :rules="[
                    { required: true, message: '请输入邮箱', trigger: 'blur' },
                    { type: 'email', message: '邮箱格式不正确', trigger: 'blur' },
                  ]"
                >
                  <a-input v-model:value="form.email" placeholder="name@chatadmin.cn">
                    <template #prefix><MailOutlined /></template>
                  </a-input>
                </a-form-item>
                <a-form-item
                  label="手机号码"
                  name="phone"
                  :rules="[
                    { required: true, message: '请输入手机号', trigger: 'blur' },
                    { pattern: /^1[3-9]\d{9}$/, message: '手机号格式不正确', trigger: 'blur' },
                  ]"
                >
                  <a-input v-model:value="form.phone" placeholder="请输入手机号">
                    <template #prefix><MobileOutlined /></template>
                  </a-input>
                </a-form-item>
                <a-form-item label="所在城市" name="location">
                  <a-input v-model:value="form.location" placeholder="例如 上海 · 徐汇">
                    <template #prefix><EnvironmentOutlined /></template>
                  </a-input>
                </a-form-item>
              </div>

              <a-form-item label="个人简介" name="bio">
                <a-textarea
                  v-model:value="form.bio"
                  :rows="4"
                  show-count
                  :maxlength="160"
                  placeholder="介绍一下你自己..."
                />
              </a-form-item>

              <div class="form-actions">
                <a-button @click="syncForm">重置</a-button>
                <a-button type="primary" :loading="saving" @click="saveProfile">
                  <SaveOutlined />
                  保存修改
                </a-button>
              </div>
            </a-form>
          </a-tab-pane>

          <a-tab-pane key="security" tab="账号安全">
            <div class="security-panel">
              <div class="security-item">
                <span class="security-item__icon"><LockOutlined /></span>
                <div class="security-item__info">
                  <strong>登录密码</strong>
                  <span>建议定期更换密码，使用字母、数字与符号组合</span>
                </div>
                <div class="security-item__meta">
                  <span>上次修改：32 天前</span>
                  <a-button size="small" @click="openPasswordModal">修改密码</a-button>
                </div>
              </div>

              <div class="security-item">
                <span class="security-item__icon"><MobileOutlined /></span>
                <div class="security-item__info">
                  <strong>绑定手机</strong>
                  <span>已绑定 {{ userStore.profile?.phone }}，用于安全验证</span>
                </div>
                <div class="security-item__meta">
                  <a-tag color="success">已绑定</a-tag>
                  <a-button size="small">更换手机</a-button>
                </div>
              </div>

              <div class="security-item">
                <span class="security-item__icon"><MailOutlined /></span>
                <div class="security-item__info">
                  <strong>绑定邮箱</strong>
                  <span>已绑定 {{ userStore.profile?.email }}</span>
                </div>
                <div class="security-item__meta">
                  <a-tag color="success">已绑定</a-tag>
                  <a-button size="small">更换邮箱</a-button>
                </div>
              </div>

              <div class="security-item">
                <span class="security-item__icon is-warning"><SafetyCertificateOutlined /></span>
                <div class="security-item__info">
                  <strong>两步验证</strong>
                  <span>开启后登录时需额外验证，可显著提升账号安全性</span>
                </div>
                <div class="security-item__meta">
                  <a-switch size="small" @change="(checked: boolean) => message.info(checked ? '已开启两步验证（演示）' : '已关闭两步验证（演示）')" />
                </div>
              </div>
            </div>

            <div class="device-section">
              <div class="form-section-title">
                <span>登录设备</span>
                <p>当前账号最近活跃的设备，如发现异常请及时修改密码</p>
              </div>
              <div v-for="device in devices" :key="device.name" class="device-item">
                <span class="device-item__icon"><LaptopOutlined /></span>
                <div>
                  <strong>
                    {{ device.name }}
                    <a-tag v-if="device.current" color="success">当前设备</a-tag>
                  </strong>
                  <span>{{ device.location }} · {{ device.time }}</span>
                </div>
                <a-button v-if="!device.current" type="link" size="small" danger>下线</a-button>
              </div>
            </div>
          </a-tab-pane>
        </a-tabs>
      </a-card>
    </section>

    <a-modal
      v-model:open="passwordModalOpen"
      title="修改登录密码"
      :confirm-loading="passwordSaving"
      ok-text="确认修改"
      cancel-text="取消"
      :width="460"
      @ok="submitPassword"
    >
      <a-form ref="passwordFormRef" :model="passwordForm" :rules="passwordRules" layout="vertical">
        <a-form-item label="当前密码" name="oldPassword">
          <a-input-password v-model:value="passwordForm.oldPassword" placeholder="请输入当前登录密码" />
        </a-form-item>
        <a-form-item label="新密码" name="newPassword">
          <a-input-password v-model:value="passwordForm.newPassword" placeholder="至少 6 位字符" />
        </a-form-item>
        <a-form-item label="确认新密码" name="confirmPassword">
          <a-input-password v-model:value="passwordForm.confirmPassword" placeholder="请再次输入新密码" />
        </a-form-item>
      </a-form>
      <div class="password-tip">修改成功后当前登录状态仍会保留，下次登录请使用新密码。</div>
    </a-modal>
  </div>
</template>

<style scoped lang="less">
.profile-hero {
  position: relative;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 30px;
  padding: 30px;
  overflow: hidden;
  color: #fff;
  background:
    radial-gradient(circle at 76% 10%, rgba(139, 92, 246, 0.34), transparent 34%),
    radial-gradient(circle at 12% 100%, rgba(14, 165, 233, 0.16), transparent 36%),
    linear-gradient(120deg, #111a2e, #0f172a 58%, #151e36);
  border: 1px solid rgba(148, 163, 184, 0.13);
  border-radius: 18px;
  box-shadow: 0 20px 44px -32px rgba(2, 6, 23, 0.65);

  &__pattern {
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgba(148, 163, 184, 0.04) 1px, transparent 1px),
      linear-gradient(90deg, rgba(148, 163, 184, 0.04) 1px, transparent 1px);
    background-size: 42px 42px;
    mask-image: linear-gradient(90deg, #000, transparent 80%);
  }

  &__orb {
    position: absolute;
    right: -50px;
    bottom: -110px;
    width: 300px;
    height: 300px;
    background: var(--brand-color);
    border-radius: 50%;
    filter: blur(110px);
    opacity: 0.24;
  }

  &__main {
    position: relative;
    z-index: 1;
    display: flex;
    align-items: center;
    gap: 18px;
    min-width: 0;

    :deep(.ant-avatar) {
      border: 3px solid rgba(255, 255, 255, 0.15);
    }
  }

  &__identity {
    display: flex;
    flex-direction: column;
    min-width: 0;
    gap: 5px;

    p {
      max-width: 520px;
      overflow: hidden;
      color: #9aa9c0;
      font-size: 11px;
      line-height: 1.6;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  &__name {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;

    h1 {
      color: #f8fafc;
      font-size: 25px;
      font-weight: 650;
      letter-spacing: -0.03em;
    }

    :deep(.ant-tag) {
      margin: 0;
      font-size: 9px;
      background: rgba(139, 92, 246, 0.14);
      border-color: rgba(167, 139, 250, 0.22);
    }
  }

  &__meta {
    display: flex;
    flex-wrap: wrap;
    gap: 15px;
    margin-top: 2px;
    color: #7d8da6;
    font-size: 9px;

    span {
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }

    .anticon {
      color: #64748b;
      font-size: 9px;
    }
  }

  &__stats {
    position: relative;
    z-index: 1;
    display: flex;
    align-items: center;
    gap: 22px;
    flex: none;
    padding: 12px 18px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(148, 163, 184, 0.13);
    border-radius: 12px;
    backdrop-filter: blur(10px);

    > i {
      width: 1px;
      height: 26px;
      background: rgba(148, 163, 184, 0.16);
    }

    > div {
      display: flex;
      flex-direction: column;
      gap: 1px;

      strong {
        color: #f1f5f9;
        font-size: 18px;
        font-weight: 650;
        letter-spacing: -0.02em;

        small {
          color: #818cf8;
          font-size: 9px;
        }
      }

      span {
        color: #64748b;
        font-size: 8px;
      }
    }
  }
}

.verified-tag {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: #6ee7b7;
  font-size: 9px;
}

.profile-grid {
  display: grid;
  grid-template-columns: 302px minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

.profile-side {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.side-card,
.profile-main {
  .card-surface();

  :deep(.ant-card-body) {
    padding: 18px;
  }
}

.completion {
  display: flex;
  align-items: center;
  gap: 13px;
  padding-bottom: 15px;
  border-bottom: 1px solid var(--border-color);

  &__percent {
    color: var(--text-primary);
    font-size: 18px;
    font-weight: 650;

    small {
      font-size: 9px;
    }
  }

  > div:last-child {
    display: flex;
    flex-direction: column;
    gap: 2px;

    strong {
      color: var(--text-primary);
      font-size: 11px;
      font-weight: 600;
    }

    span {
      color: var(--text-tertiary);
      font-size: 9px;
      line-height: 1.55;
    }
  }
}

.side-info {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 15px 0;

  > div {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 12px;
    font-size: 9px;

    span {
      flex: none;
      color: var(--text-tertiary);
    }

    strong {
      color: var(--text-secondary);
      font-weight: 500;
      text-align: right;
    }
  }
}

.service-badge {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 10px;
  color: #fbbf24;
  background: linear-gradient(120deg, rgba(245, 158, 11, 0.09), rgba(245, 158, 11, 0.03));
  border: 1px solid rgba(245, 158, 11, 0.14);
  border-radius: 9px;

  &__icon {
    display: inline-flex;
    width: 28px;
    height: 28px;
    flex: none;
    align-items: center;
    justify-content: center;
    font-size: 13px;
    background: rgba(245, 158, 11, 0.1);
    border-radius: 7px;
  }

  > div {
    display: flex;
    flex-direction: column;
    gap: 0;
  }

  strong {
    color: var(--text-primary);
    font-size: 10px;
    font-weight: 600;
  }

  span {
    color: var(--text-tertiary);
    font-size: 8px;
  }
}

.security-card {
  .side-card__title {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 8px;

    > span {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      color: var(--text-primary);
      font-size: 11px;
      font-weight: 600;

      .anticon {
        color: #10b981;
      }
    }

    > strong {
      color: #059669;
      font-size: 18px;
      font-weight: 700;

      small {
        font-size: 9px;
      }
    }
  }

  :deep(.ant-progress-inner) {
    background: var(--bg-soft);
  }
}

.security-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px 0;

  > div {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    font-size: 9px;

    span {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      color: var(--text-secondary);
    }

    em {
      color: #059669;
      font-style: normal;

      &.is-warning {
        color: #f59e0b;
      }
    }
  }
}

.profile-main {
  min-width: 0;

  :deep(.ant-card-body) {
    padding: 0 22px 22px;
  }
}

.profile-tabs {
  :deep(.ant-tabs-nav) {
    margin-bottom: 20px;
  }

  :deep(.ant-tabs-tab) {
    padding: 15px 0;
    font-size: 12px;
  }

  :deep(.ant-tabs-ink-bar) {
    height: 2px;
    border-radius: 2px;
  }
}

.form-section-title {
  margin-bottom: 16px;

  span {
    color: var(--text-primary);
    font-size: 13px;
    font-weight: 600;
  }

  p {
    margin-top: 2px;
    color: var(--text-tertiary);
    font-size: 9px;
  }
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 16px;
}

.profile-form {
  max-width: 760px;

  :deep(.ant-form-item-label > label) {
    color: var(--text-secondary);
    font-size: 11px;
  }
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding-top: 8px;
  margin-top: 4px;
  border-top: 1px solid var(--border-color);

  :deep(.ant-btn) {
    height: 34px;
    font-size: 11px;
  }
}

.security-panel {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.security-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px;
  background: var(--bg-soft);
  border: 1px solid var(--border-color);
  border-radius: 10px;

  &__icon {
    display: inline-flex;
    width: 36px;
    height: 36px;
    flex: none;
    align-items: center;
    justify-content: center;
    color: #059669;
    font-size: 15px;
    background: rgba(16, 185, 129, 0.09);
    border-radius: 9px;

    &.is-warning {
      color: #f59e0b;
      background: rgba(245, 158, 11, 0.09);
    }
  }

  &__info {
    display: flex;
    flex: 1;
    flex-direction: column;
    gap: 1px;

    strong {
      color: var(--text-primary);
      font-size: 11px;
      font-weight: 600;
    }

    span {
      color: var(--text-tertiary);
      font-size: 9px;
    }
  }

  &__meta {
    display: flex;
    align-items: center;
    gap: 9px;

    > span {
      color: var(--text-tertiary);
      font-size: 9px;
    }

    :deep(.ant-btn) {
      font-size: 9px;
    }

    :deep(.ant-tag) {
      margin: 0;
      font-size: 8px;
    }
  }
}

.device-section {
  margin-top: 24px;
}

.device-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 0;
  border-bottom: 1px dashed var(--border-color);

  &:last-child {
    border-bottom: none;
  }

  &__icon {
    display: inline-flex;
    width: 32px;
    height: 32px;
    flex: none;
    align-items: center;
    justify-content: center;
    color: var(--text-secondary);
    font-size: 14px;
    background: var(--bg-soft);
    border-radius: 8px;
  }

  > div {
    display: flex;
    flex: 1;
    flex-direction: column;
    gap: 1px;

    strong {
      display: flex;
      align-items: center;
      gap: 6px;
      color: var(--text-primary);
      font-size: 10px;
      font-weight: 500;

      :deep(.ant-tag) {
        margin: 0;
        font-size: 8px;
      }
    }

    span {
      color: var(--text-tertiary);
      font-size: 9px;
    }
  }
}

.password-tip {
  padding: 9px 11px;
  color: var(--text-tertiary);
  font-size: 9px;
  line-height: 1.6;
  background: var(--bg-soft);
  border-radius: 7px;
}

:deep(.ant-modal-body) {
  padding-bottom: 4px;
}

@media (max-width: 1100px) {
  .profile-grid {
    grid-template-columns: 1fr;
  }

  .profile-side {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 900px) {
  .profile-hero {
    flex-direction: column;
    align-items: flex-start;
    padding: 22px;

    &__stats {
      width: 100%;
      justify-content: space-between;
    }
  }
}

@media (max-width: 700px) {
  .profile-side {
    grid-template-columns: 1fr;
  }

  .form-grid {
    grid-template-columns: 1fr;
  }

  .profile-hero {
    &__main {
      align-items: flex-start;
    }

    &__name h1 {
      font-size: 21px;
    }

    &__meta {
      flex-direction: column;
      gap: 4px;
    }

    &__stats {
      gap: 14px;
      padding: 10px 12px;

      > div strong {
        font-size: 15px;
      }
    }
  }

  .security-item {
    align-items: flex-start;
    flex-wrap: wrap;

    &__meta {
      width: 100%;
      justify-content: flex-end;
      padding-left: 48px;
    }
  }
}
</style>
