<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { message, type FormInstance } from 'ant-design-vue'
import {
  AccountBookOutlined,
  CrownOutlined,
  CustomerServiceOutlined,
  DeleteOutlined,
  EditOutlined,
  EyeOutlined,
  PlusOutlined,
  SafetyCertificateOutlined,
  SaveOutlined,
  ThunderboltOutlined,
  UserOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import {
  createRoleApi,
  deleteRoleApi,
  getPermissionTreeApi,
  getRolesApi,
  updateRoleApi,
  updateRolePermissionsApi,
} from '@/api/system'
import type { PermissionNode, RoleRecord } from '@/types'
import { formatDateTime } from '@/utils/format'

defineOptions({ name: 'SystemRoles' })

const loading = ref(false)
const saving = ref(false)
const permissionSaving = ref(false)
const roles = ref<RoleRecord[]>([])
const permissionTree = ref<PermissionNode[]>([])
const selectedId = ref<number | null>(null)
const checkedKeys = ref<string[]>([])
const modalOpen = ref(false)
const editingId = ref<number | null>(null)
const formRef = ref<FormInstance>()

const roleIcons: Record<string, unknown> = {
  admin: CrownOutlined,
  operator: ThunderboltOutlined,
  service: CustomerServiceOutlined,
  finance: AccountBookOutlined,
  guest: EyeOutlined,
}

const colorOptions = ['#6366f1', '#0ea5e9', '#14b8a6', '#f59e0b', '#f43f5e', '#8b5cf6', '#64748b']

const form = reactive({
  name: '',
  code: '',
  description: '',
  color: '#6366f1',
  status: 'active' as 'active' | 'disabled',
})

const rules = {
  name: [{ required: true, message: '请输入角色名称', trigger: 'blur' }],
  code: [
    { required: true, message: '请输入角色标识', trigger: 'blur' },
    {
      pattern: /^[a-z][a-z0-9_]{2,19}$/,
      message: '标识需为 3-20 位小写字母、数字或下划线',
      trigger: 'blur',
    },
  ],
  description: [{ required: true, message: '请填写角色说明', trigger: 'blur' }],
}

const selectedRole = computed(() => roles.value.find((item) => item.id === selectedId.value) || null)
const isAdminRole = computed(() => selectedRole.value?.code === 'admin')

function collectLeafKeys(nodes: PermissionNode[]): string[] {
  return nodes.flatMap((node) =>
    node.children?.length ? collectLeafKeys(node.children) : [node.key],
  )
}

const leafKeys = computed(() => collectLeafKeys(permissionTree.value))
const permissionTotal = computed(() => leafKeys.value.length)

const selectedIcon = computed(
  () => roleIcons[selectedRole.value?.code || ''] || SafetyCertificateOutlined,
)

function permissionCount(role: RoleRecord): number {
  return role.code === 'admin' ? permissionTotal.value : role.permissions.length
}

async function loadData(): Promise<void> {
  loading.value = true
  try {
    const [roleList, tree] = await Promise.all([getRolesApi(), getPermissionTreeApi()])
    roles.value = roleList
    permissionTree.value = tree
    const current = roleList.find((item) => item.id === selectedId.value) || roleList[0]
    selectRole(current)
  } finally {
    loading.value = false
  }
}

function selectRole(role?: RoleRecord): void {
  if (!role) return
  selectedId.value = role.id
  checkedKeys.value = [...role.permissions]
}

function openCreate(): void {
  editingId.value = null
  Object.assign(form, {
    name: '',
    code: '',
    description: '',
    color: '#6366f1',
    status: 'active',
  })
  modalOpen.value = true
  formRef.value?.clearValidate()
}

function openEdit(): void {
  if (!selectedRole.value) return
  editingId.value = selectedRole.value.id
  Object.assign(form, {
    name: selectedRole.value.name,
    code: selectedRole.value.code,
    description: selectedRole.value.description,
    color: selectedRole.value.color,
    status: selectedRole.value.status,
  })
  modalOpen.value = true
  formRef.value?.clearValidate()
}

async function submitForm(): Promise<void> {
  try {
    await formRef.value?.validate()
  } catch {
    return
  }
  saving.value = true
  try {
    if (editingId.value) {
      const updated = await updateRoleApi(editingId.value, { ...form })
      message.success('角色资料已更新')
      selectedId.value = updated.id
    } else {
      const created = await createRoleApi({ ...form, permissions: ['profile:view'] })
      message.success('角色创建成功')
      selectedId.value = created.id
    }
    modalOpen.value = false
    await loadData()
  } finally {
    saving.value = false
  }
}

async function savePermissions(): Promise<void> {
  if (!selectedRole.value || isAdminRole.value) return
  permissionSaving.value = true
  try {
    const permissions = checkedKeys.value.filter((key) => leafKeys.value.includes(key))
    await updateRolePermissionsApi(selectedRole.value.id, permissions)
    selectedRole.value.permissions = permissions
    message.success('角色权限配置已保存')
  } finally {
    permissionSaving.value = false
  }
}

async function removeRole(): Promise<void> {
  if (!selectedRole.value) return
  await deleteRoleApi(selectedRole.value.id)
  message.success('角色已删除')
  selectedId.value = null
  await loadData()
}

onMounted(loadData)
</script>

<template>
  <div class="page-container role-page">
    <PageHeader title="角色管理" description="通过角色统一配置功能权限，保障数据安全与职责边界">
      <template #actions>
        <a-button type="primary" @click="openCreate">
          <PlusOutlined />
          新增角色
        </a-button>
      </template>
    </PageHeader>

    <div v-if="loading" class="role-skeleton">
      <a-skeleton active :paragraph="{ rows: 3 }" />
      <a-skeleton active :paragraph="{ rows: 10 }" />
    </div>

    <template v-else>
      <section class="role-grid">
        <button
          v-for="role in roles"
          :key="role.id"
          type="button"
          class="role-card"
          :class="{ 'is-active': role.id === selectedId }"
          :style="{ '--role-color': role.color }"
          @click="selectRole(role)"
        >
          <div class="role-card__head">
            <span class="role-card__icon">
              <component :is="roleIcons[role.code] || SafetyCertificateOutlined" />
            </span>
            <span class="role-card__status" :class="{ 'is-disabled': role.status !== 'active' }">
              <i />
              {{ role.status === 'active' ? '启用中' : '已停用' }}
            </span>
          </div>
          <div class="role-card__name">
            {{ role.name }}
            <code>{{ role.code }}</code>
          </div>
          <p class="role-card__desc">{{ role.description }}</p>
          <div class="role-card__foot">
            <span><UserOutlined /> {{ role.memberCount }} 名成员</span>
            <span><SafetyCertificateOutlined /> {{ permissionCount(role) }} 项权限</span>
          </div>
        </button>
      </section>

      <section v-if="selectedRole" class="role-detail">
        <a-card :bordered="false" class="detail-card">
          <div class="detail-card__hero" :style="{ '--role-color': selectedRole.color }">
            <span class="detail-card__icon">
              <component :is="selectedIcon" />
            </span>
            <div class="detail-card__name">
              <h3>{{ selectedRole.name }}</h3>
              <code>{{ selectedRole.code }}</code>
            </div>
            <a-tag :color="selectedRole.status === 'active' ? 'success' : 'default'">
              {{ selectedRole.status === 'active' ? '正常启用' : '已停用' }}
            </a-tag>
          </div>

          <p class="detail-card__desc">{{ selectedRole.description }}</p>

          <div class="detail-stats">
            <div>
              <span>角色成员</span>
              <strong>{{ selectedRole.memberCount }}<small>人</small></strong>
            </div>
            <div>
              <span>功能权限</span>
              <strong>{{ permissionCount(selectedRole) }}<small>项</small></strong>
            </div>
            <div>
              <span>创建时间</span>
              <strong class="is-date">{{ formatDateTime(selectedRole.createdAt, 'YYYY-MM-DD') }}</strong>
            </div>
          </div>

          <div class="detail-card__actions">
            <a-button block @click="openEdit">
              <EditOutlined />
              编辑角色资料
            </a-button>
            <a-popconfirm
              v-if="!isAdminRole"
              title="删除后不可恢复，确认删除该角色？"
              ok-text="确认删除"
              cancel-text="取消"
              @confirm="removeRole"
            >
              <a-button block danger :disabled="selectedRole.memberCount > 0">
                <DeleteOutlined />
                删除角色
              </a-button>
            </a-popconfirm>
          </div>
          <p v-if="selectedRole.memberCount > 0" class="detail-card__hint">
            角色下仍有成员，需先移除成员后才能删除。
          </p>

          <div class="permission-note">
            <SafetyCertificateOutlined />
            <div>
              <strong>权限实时生效</strong>
              <span>保存后，该角色下所有成员将在下一次操作时应用新权限。</span>
            </div>
          </div>
        </a-card>

        <a-card :bordered="false" class="permission-card">
          <div class="permission-card__head">
            <div>
              <h3>功能权限</h3>
              <p>为「{{ selectedRole.name }}」勾选可访问的功能与操作</p>
            </div>
            <div class="permission-card__actions">
              <span class="permission-count">
                已选 <b>{{ checkedKeys.filter((key) => leafKeys.includes(key)).length }}</b> /
                {{ permissionTotal }}
              </span>
              <a-button
                type="primary"
                :disabled="isAdminRole"
                :loading="permissionSaving"
                @click="savePermissions"
              >
                <SaveOutlined />
                保存权限
              </a-button>
            </div>
          </div>

          <a-alert
            v-if="isAdminRole"
            type="info"
            show-icon
            message="超级管理员角色默认拥有全部权限，不支持修改权限范围。"
            class="permission-alert"
          />

          <div class="permission-tree">
            <a-tree
              v-model:checked-keys="checkedKeys"
              :tree-data="permissionTree"
              checkable
              :selectable="false"
              :default-expand-all="true"
              :disabled="isAdminRole"
            >
              <template #title="{ title, key }">
                <span class="tree-title">
                  {{ title }}
                  <code v-if="!String(key).includes(':')">{{ key }}</code>
                </span>
              </template>
            </a-tree>
          </div>

          <div class="permission-card__foot">
            <span>
              <SafetyCertificateOutlined />
              最小权限原则：仅授予完成工作所必需的权限
            </span>
            <span>权限变更会记录至操作日志</span>
          </div>
        </a-card>
      </section>
    </template>

    <a-modal
      v-model:open="modalOpen"
      :title="editingId ? '编辑角色' : '新增角色'"
      :confirm-loading="saving"
      ok-text="保存"
      cancel-text="取消"
      :width="520"
      @ok="submitForm"
    >
      <a-form ref="formRef" :model="form" :rules="rules" layout="vertical">
        <div class="form-grid">
          <a-form-item label="角色名称" name="name">
            <a-input v-model:value="form.name" placeholder="例如：运营管理员" />
          </a-form-item>
          <a-form-item label="角色标识" name="code">
            <a-input
              v-model:value="form.code"
              placeholder="例如：operator"
              :disabled="Boolean(editingId)"
            />
          </a-form-item>
        </div>
        <a-form-item label="角色说明" name="description">
          <a-textarea
            v-model:value="form.description"
            :rows="3"
            placeholder="简要描述该角色的职责范围"
            show-count
            :maxlength="120"
          />
        </a-form-item>
        <div class="form-grid">
          <a-form-item label="标识颜色">
            <div class="color-options">
              <button
                v-for="color in colorOptions"
                :key="color"
                type="button"
                class="color-option"
                :class="{ 'is-active': form.color === color }"
                :style="{ background: color }"
                @click="form.color = color"
              />
            </div>
          </a-form-item>
          <a-form-item label="角色状态">
            <a-radio-group v-model:value="form.status">
              <a-radio value="active">正常</a-radio>
              <a-radio value="disabled">停用</a-radio>
            </a-radio-group>
          </a-form-item>
        </div>
      </a-form>
    </a-modal>
  </div>
</template>

<style scoped lang="less">
.role-skeleton {
  display: flex;
  flex-direction: column;
  gap: 16px;

  :deep(.ant-skeleton) {
    padding: 20px;
    background: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: 16px;
  }
}

.role-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 14px;
}

.role-card {
  position: relative;
  padding: 16px;
  text-align: left;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 14px;
  box-shadow: var(--shadow-card);
  cursor: pointer;
  transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;

  &::before {
    position: absolute;
    top: 0;
    right: 18px;
    left: 18px;
    height: 2px;
    content: '';
    background: var(--role-color);
    border-radius: 0 0 2px 2px;
    opacity: 0;
    transition: opacity 0.2s ease;
  }

  &:hover {
    transform: translateY(-2px);
    border-color: color-mix(in srgb, var(--role-color) 30%, var(--border-color));
  }

  &.is-active {
    border-color: color-mix(in srgb, var(--role-color) 45%, var(--border-color));
    box-shadow: 0 10px 28px -20px color-mix(in srgb, var(--role-color) 65%, transparent);

    &::before {
      opacity: 1;
    }
  }

  &__head {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }

  &__icon {
    display: inline-flex;
    width: 36px;
    height: 36px;
    align-items: center;
    justify-content: center;
    color: var(--role-color);
    font-size: 17px;
    background: color-mix(in srgb, var(--role-color) 11%, transparent);
    border-radius: 10px;
  }

  &__status {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    color: #059669;
    font-size: 9px;

    i {
      width: 5px;
      height: 5px;
      background: #10b981;
      border-radius: 50%;
    }

    &.is-disabled {
      color: var(--text-tertiary);

      i {
        background: var(--text-tertiary);
      }
    }
  }

  &__name {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-top: 12px;
    color: var(--text-primary);
    font-size: 13px;
    font-weight: 600;

    code {
      padding: 1px 5px;
      color: var(--text-tertiary);
      font-family: 'SFMono-Regular', Consolas, monospace;
      font-size: 8px;
      font-weight: 400;
      background: var(--bg-soft);
      border-radius: 3px;
    }
  }

  &__desc {
    display: -webkit-box;
    min-height: 33px;
    margin-top: 4px;
    overflow: hidden;
    color: var(--text-tertiary);
    font-size: 10px;
    line-height: 1.65;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
  }

  &__foot {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    padding-top: 10px;
    margin-top: 11px;
    color: var(--text-tertiary);
    font-size: 9px;
    border-top: 1px dashed var(--border-color);

    span {
      display: inline-flex;
      align-items: center;
      gap: 3px;
    }

    .anticon {
      font-size: 9px;
    }
  }
}

.role-detail {
  display: grid;
  grid-template-columns: minmax(280px, 0.72fr) minmax(0, 1.6fr);
  gap: 16px;
}

.detail-card,
.permission-card {
  .card-surface();

  :deep(.ant-card-body) {
    padding: 20px;
  }
}

.detail-card {
  :deep(.ant-card-body) {
    display: flex;
    height: 100%;
    flex-direction: column;
  }

  &__hero {
    display: flex;
    align-items: center;
    gap: 11px;
    padding-bottom: 16px;
    border-bottom: 1px solid var(--border-color);

    > .ant-tag {
      margin-left: auto;
      margin-right: 0;
      font-size: 9px;
    }
  }

  &__icon {
    display: inline-flex;
    width: 42px;
    height: 42px;
    flex: none;
    align-items: center;
    justify-content: center;
    color: var(--role-color);
    font-size: 20px;
    background: color-mix(in srgb, var(--role-color) 11%, transparent);
    border-radius: 12px;
  }

  &__name {
    display: flex;
    flex-direction: column;
    gap: 2px;

    h3 {
      color: var(--text-primary);
      font-size: 16px;
      font-weight: 650;
    }

    code {
      color: var(--text-tertiary);
      font-family: 'SFMono-Regular', Consolas, monospace;
      font-size: 9px;
    }
  }

  &__desc {
    min-height: 48px;
    margin-top: 14px;
    color: var(--text-secondary);
    font-size: 11px;
    line-height: 1.8;
  }

  &__actions {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-top: 18px;

    :deep(.ant-btn) {
      height: 34px;
      font-size: 11px;
    }
  }

  &__hint {
    margin-top: 8px;
    color: var(--text-tertiary);
    font-size: 9px;
    text-align: center;
  }
}

.detail-stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  padding: 14px 0;
  margin-top: 4px;

  > div {
    display: flex;
    flex-direction: column;
    gap: 2px;

    span {
      color: var(--text-tertiary);
      font-size: 9px;
    }

    strong {
      color: var(--text-primary);
      font-size: 18px;
      font-weight: 650;
      letter-spacing: -0.02em;

      small {
        margin-left: 2px;
        color: var(--text-tertiary);
        font-size: 9px;
        font-weight: 400;
      }

      &.is-date {
        font-size: 11px;
        letter-spacing: 0;
      }
    }
  }
}

.permission-note {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  padding: 11px;
  margin-top: auto;
  color: var(--brand-color);
  background: color-mix(in srgb, var(--brand-color) 5%, transparent);
  border: 1px solid color-mix(in srgb, var(--brand-color) 11%, transparent);
  border-radius: 9px;

  > .anticon {
    margin-top: 2px;
    font-size: 13px;
  }

  > div {
    display: flex;
    flex-direction: column;
    gap: 1px;
  }

  strong {
    font-size: 10px;
    font-weight: 600;
  }

  span {
    color: var(--text-tertiary);
    font-size: 9px;
    line-height: 1.6;
  }
}

.permission-card {
  :deep(.ant-card-body) {
    display: flex;
    height: 100%;
    flex-direction: column;
  }

  &__head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 14px;
    padding-bottom: 14px;
    border-bottom: 1px solid var(--border-color);

    h3 {
      color: var(--text-primary);
      font-size: 15px;
      font-weight: 600;
    }

    p {
      margin-top: 2px;
      color: var(--text-tertiary);
      font-size: 10px;
    }
  }

  &__actions {
    display: flex;
    align-items: center;
    gap: 10px;

    :deep(.ant-btn) {
      height: 32px;
      font-size: 11px;
    }
  }

  &__foot {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding-top: 12px;
    margin-top: auto;
    color: var(--text-tertiary);
    font-size: 9px;
    border-top: 1px dashed var(--border-color);

    span {
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }
  }
}

.permission-count {
  color: var(--text-tertiary);
  font-size: 10px;

  b {
    color: var(--brand-color);
    font-weight: 600;
  }
}

.permission-alert {
  margin-top: 14px;

  :deep(.ant-alert-message) {
    font-size: 10px;
  }
}

.permission-tree {
  flex: 1;
  margin-top: 14px;

  :deep(.ant-tree) {
    background: transparent;
  }

  :deep(.ant-tree-treenode) {
    padding: 2px 0;
  }

  :deep(.ant-tree-node-content-wrapper) {
    font-size: 12px;

    &:hover {
      background: var(--bg-hover);
    }
  }

  :deep(.ant-tree-checkbox) {
    margin-top: 2px;
  }

  :deep(.ant-tree-switcher) {
    color: var(--text-tertiary);
  }
}

.tree-title {
  display: inline-flex;
  align-items: center;
  gap: 7px;

  code {
    color: var(--text-tertiary);
    font-family: 'SFMono-Regular', Consolas, monospace;
    font-size: 8px;
    background: var(--bg-soft);
    border-radius: 3px;
    padding: 0 4px;
  }
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 14px;
}

.color-options {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding-top: 4px;
}

.color-option {
  width: 22px;
  height: 22px;
  padding: 0;
  border: 2px solid var(--bg-card);
  border-radius: 6px;
  outline: 1px solid transparent;
  cursor: pointer;
  transition: transform 0.16s ease;

  &:hover {
    transform: scale(1.1);
  }

  &.is-active {
    outline-color: currentColor;
    box-shadow: 0 0 0 1px var(--text-primary);
  }
}

@media (max-width: 1380px) {
  .role-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 1100px) {
  .role-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .role-detail {
    grid-template-columns: minmax(0, 1fr);
  }

  .permission-card__head {
    flex-direction: column;
  }
}

@media (max-width: 700px) {
  .role-grid {
    grid-template-columns: 1fr;
  }

  .form-grid {
    grid-template-columns: 1fr;
  }

  .permission-card__actions {
    width: 100%;
    justify-content: space-between;
  }

  .permission-card__foot {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
