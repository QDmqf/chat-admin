<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { message, type FormInstance, type TableProps } from 'ant-design-vue'
import {
  DeleteOutlined,
  DownloadOutlined,
  EditOutlined,
  MoreOutlined,
  PlusOutlined,
  ReloadOutlined,
  SearchOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import {
  batchDeleteUsersApi,
  createUserApi,
  deleteUserApi,
  getRolesApi,
  getUsersApi,
  resetUserPasswordApi,
  updateUserApi,
} from '@/api/system'
import type {
  RoleRecord,
  UserFormPayload,
  UserQuery,
  UserRecord,
  UserStatus,
} from '@/types'
import { downloadCsv } from '@/utils/export'
import { formatDateTime, maskPhone } from '@/utils/format'

defineOptions({ name: 'SystemUsers' })

const loading = ref(false)
const saving = ref(false)
const list = ref<UserRecord[]>([])
const total = ref(0)
const roles = ref<RoleRecord[]>([])
const departmentOptions = ref<string[]>([
  '技术中心',
  '产品设计部',
  '市场运营部',
  '客户成功部',
  '财务部',
  '人力资源部',
])
const selectedRowKeys = ref<(string | number)[]>([])
const statusLoadingIds = ref<number[]>([])
const modalOpen = ref(false)
const editingId = ref<number | null>(null)
const deleteTarget = ref<UserRecord | null>(null)
const deleting = ref(false)
const formRef = ref<FormInstance>()

const query = reactive<UserQuery>({
  page: 1,
  pageSize: 10,
  keyword: '',
  status: '',
  roleCode: '',
  department: '',
})

const form = reactive<UserFormPayload>({
  name: '',
  username: '',
  email: '',
  phone: '',
  department: '',
  roleCode: 'operator',
  status: 'active',
})

const rules = {
  name: [{ required: true, message: '请输入用户姓名', trigger: 'blur' }],
  username: [
    { required: true, message: '请输入登录账号', trigger: 'blur' },
    {
      pattern: /^[a-zA-Z][a-zA-Z0-9._]{2,19}$/,
      message: '账号需以字母开头，3-20 位字母、数字或 . _',
      trigger: 'blur',
    },
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '邮箱格式不正确', trigger: 'blur' },
  ],
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '手机号格式不正确', trigger: 'blur' },
  ],
  department: [{ required: true, message: '请选择所属部门', trigger: 'change' }],
  roleCode: [{ required: true, message: '请选择用户角色', trigger: 'change' }],
}

const roleColorMap: Record<string, string> = {
  admin: 'purple',
  operator: 'blue',
  service: 'cyan',
  finance: 'gold',
  guest: 'default',
}

const columns: TableProps['columns'] = [
  { title: '用户', key: 'user', width: 210 },
  { title: '联系方式', key: 'contact', width: 190 },
  { title: '所属部门', dataIndex: 'department', key: 'department', width: 120 },
  { title: '角色', dataIndex: 'role', key: 'role', width: 120 },
  { title: '状态', dataIndex: 'status', key: 'status', width: 96 },
  { title: '最后登录', dataIndex: 'lastLogin', key: 'lastLogin', width: 150 },
  { title: '操作', key: 'action', width: 130, fixed: 'right' as const },
]

const pagination = computed(() => ({
  current: query.page,
  pageSize: query.pageSize,
  total: total.value,
  showSizeChanger: true,
  showQuickJumper: true,
  pageSizeOptions: ['10', '20', '50'],
  showTotal: (count: number) => `共 ${count} 条记录`,
}))

const rowSelection = computed<TableProps['rowSelection']>(() => ({
  selectedRowKeys: selectedRowKeys.value,
  onChange: (keys) => {
    selectedRowKeys.value = keys as (string | number)[]
  },
}))

const modalTitle = computed(() => (editingId.value ? '编辑用户' : '新增用户'))

async function loadMeta(): Promise<void> {
  try {
    roles.value = await getRolesApi()
  } catch {
    // 拦截器统一提示
  }
}

async function loadUsers(): Promise<void> {
  loading.value = true
  try {
    const result = await getUsersApi({
      ...query,
      status: query.status || undefined,
      roleCode: query.roleCode || undefined,
      department: query.department || undefined,
    })
    list.value = result.list
    total.value = result.total
  } finally {
    loading.value = false
  }
}

function handleSearch(): void {
  query.page = 1
  loadUsers()
}

function resetFilters(): void {
  query.keyword = ''
  query.status = ''
  query.roleCode = ''
  query.department = ''
  query.page = 1
  loadUsers()
}

function onTableChange(pageInfo: { current?: number; pageSize?: number }): void {
  query.page = pageInfo.current || 1
  query.pageSize = pageInfo.pageSize || 10
  loadUsers()
}

function openCreate(): void {
  editingId.value = null
  Object.assign(form, {
    name: '',
    username: '',
    email: '',
    phone: '',
    department: departmentOptions.value[0] || '',
    roleCode: 'operator',
    status: 'active',
  })
  modalOpen.value = true
  formRef.value?.clearValidate()
}

function openEdit(record: UserRecord): void {
  editingId.value = record.id
  Object.assign(form, {
    name: record.name,
    username: record.username,
    email: record.email,
    phone: record.phone,
    department: record.department,
    roleCode: record.roleCode,
    status: record.status,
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
      await updateUserApi(editingId.value, { ...form, id: editingId.value })
      message.success('用户信息已更新')
    } else {
      await createUserApi({ ...form })
      message.success('用户创建成功')
    }
    modalOpen.value = false
    await loadUsers()
  } finally {
    saving.value = false
  }
}

async function toggleStatus(record: UserRecord, checked: boolean): Promise<void> {
  if (statusLoadingIds.value.includes(record.id)) return
  statusLoadingIds.value.push(record.id)
  try {
    const nextStatus: UserStatus = checked ? 'active' : 'disabled'
    await updateUserApi(record.id, {
      name: record.name,
      username: record.username,
      email: record.email,
      phone: record.phone,
      department: record.department,
      roleCode: record.roleCode,
      status: nextStatus,
    })
    record.status = nextStatus
    message.success(checked ? '账号已启用' : '账号已停用')
  } finally {
    statusLoadingIds.value = statusLoadingIds.value.filter((id) => id !== record.id)
  }
}

async function resetPassword(record: UserRecord): Promise<void> {
  await resetUserPasswordApi(record.id)
  message.success(`已重置 ${record.name} 的登录密码`)
}

function askDelete(record: UserRecord): void {
  deleteTarget.value = record
}

async function confirmDelete(): Promise<void> {
  if (!deleteTarget.value) return
  deleting.value = true
  try {
    await deleteUserApi(deleteTarget.value.id)
    message.success('用户已删除')
    deleteTarget.value = null
    selectedRowKeys.value = []
    if (list.value.length === 1 && (query.page || 1) > 1) {
      query.page = (query.page || 1) - 1
    }
    await loadUsers()
  } finally {
    deleting.value = false
  }
}

async function batchDelete(): Promise<void> {
  if (!selectedRowKeys.value.length) return
  await batchDeleteUsersApi(selectedRowKeys.value.map(Number))
  message.success('所选用户已删除')
  selectedRowKeys.value = []
  query.page = 1
  await loadUsers()
}

function handleAction(key: string | number, record: UserRecord): void {
  if (key === 'reset') resetPassword(record)
  if (key === 'delete') askDelete(record)
}

function exportUsers(): void {
  if (!list.value.length) {
    message.warning('当前没有可导出的用户数据')
    return
  }
  downloadCsv(
    `用户列表_${new Date().toLocaleDateString('sv-SE')}.csv`,
    ['姓名', '账号', '邮箱', '手机号', '部门', '角色', '状态', '最后登录'],
    list.value.map((item) => [
      item.name,
      item.username,
      item.email,
      item.phone,
      item.department,
      item.role,
      item.status === 'active' ? '正常' : '停用',
      item.lastLogin,
    ]),
  )
  message.success('用户数据已导出')
}

onMounted(async () => {
  await Promise.all([loadMeta(), loadUsers()])
})
</script>

<template>
  <div class="page-container">
    <PageHeader title="用户管理" description="管理系统成员账号、角色分配与账号启停状态">
      <template #actions>
        <a-button @click="exportUsers">
          <DownloadOutlined />
          导出数据
        </a-button>
        <a-button v-permission="'system:user:add'" type="primary" @click="openCreate">
          <PlusOutlined />
          新增用户
        </a-button>
      </template>
    </PageHeader>

    <a-card :bordered="false" class="filter-card">
      <a-form layout="inline" class="filter-form" @submit.prevent="handleSearch">
        <a-form-item label="关键字">
          <a-input
            v-model:value="query.keyword"
            allow-clear
            placeholder="姓名 / 账号 / 手机号"
            style="width: 210px"
            @press-enter="handleSearch"
          >
            <template #prefix><SearchOutlined class="filter-icon" /></template>
          </a-input>
        </a-form-item>
        <a-form-item label="账号状态">
          <a-select
            v-model:value="query.status"
            style="width: 130px"
            placeholder="全部状态"
            allow-clear
            :options="[
              { label: '正常', value: 'active' },
              { label: '已停用', value: 'disabled' },
            ]"
          />
        </a-form-item>
        <a-form-item label="角色">
          <a-select
            v-model:value="query.roleCode"
            style="width: 150px"
            placeholder="全部角色"
            allow-clear
            :options="roles.map((role) => ({ label: role.name, value: role.code }))"
          />
        </a-form-item>
        <a-form-item label="部门">
          <a-select
            v-model:value="query.department"
            style="width: 150px"
            placeholder="全部部门"
            allow-clear
            show-search
            :filter-option="(input: string, option?: { label?: string }) => String(option?.label || '').includes(input)"
            :options="departmentOptions.map((name) => ({ label: name, value: name }))"
          />
        </a-form-item>
        <a-form-item class="filter-form__actions">
          <a-button type="primary" html-type="submit">
            <SearchOutlined />
            查询
          </a-button>
          <a-button @click="resetFilters">重置</a-button>
        </a-form-item>
      </a-form>
    </a-card>

    <a-card :bordered="false" class="table-card">
      <div class="table-card__head">
        <div>
          <h3>
            用户列表
            <span class="table-count">{{ total }}</span>
          </h3>
          <p>账号数据实时同步，停用后该账号将无法登录管理台</p>
        </div>
        <div class="table-card__tools">
          <a-tooltip title="刷新数据">
            <a-button type="text" class="icon-action" :loading="loading" @click="loadUsers">
              <ReloadOutlined />
            </a-button>
          </a-tooltip>
        </div>
      </div>

      <transition name="fade-slide">
        <div v-if="selectedRowKeys.length" class="batch-bar">
          <span>已选择 <strong>{{ selectedRowKeys.length }}</strong> 个用户</span>
          <div>
            <a-button
              v-permission="'system:user:delete'"
              size="small"
              danger
              @click="batchDelete"
            >
              <DeleteOutlined />
              批量删除
            </a-button>
            <a-button size="small" type="text" @click="selectedRowKeys = []">取消选择</a-button>
          </div>
        </div>
      </transition>

      <a-table
        :columns="columns"
        :data-source="list"
        :loading="loading"
        :pagination="pagination"
        :row-selection="rowSelection"
        row-key="id"
        size="middle"
        :scroll="{ x: 1120 }"
        @change="onTableChange"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'user'">
            <div class="user-cell">
              <UserAvatar
                :name="record.name"
                :color="record.avatarColor"
                :size="34"
                show-status
              />
              <div>
                <strong>{{ record.name }}</strong>
                <span>@{{ record.username }}</span>
              </div>
            </div>
          </template>
          <template v-else-if="column.key === 'contact'">
            <div class="contact-cell">
              <span>{{ record.email }}</span>
              <span>{{ maskPhone(record.phone) }}</span>
            </div>
          </template>
          <template v-else-if="column.key === 'role'">
            <a-tag :color="roleColorMap[record.roleCode] || 'default'">{{ record.role }}</a-tag>
          </template>
          <template v-else-if="column.key === 'status'">
            <div class="status-cell">
              <a-switch
                :checked="record.status === 'active'"
                :loading="statusLoadingIds.includes(record.id)"
                size="small"
                :disabled="record.id === 1"
                @change="(checked: boolean) => toggleStatus(record, Boolean(checked))"
              />
              <span :class="{ 'is-disabled': record.status !== 'active' }">
                {{ record.status === 'active' ? '正常' : '停用' }}
              </span>
            </div>
          </template>
          <template v-else-if="column.key === 'lastLogin'">
            <span class="time-cell">{{ formatDateTime(record.lastLogin) }}</span>
          </template>
          <template v-else-if="column.key === 'action'">
            <div class="action-cell">
              <a-button
                v-permission="'system:user:edit'"
                type="link"
                size="small"
                @click="openEdit(record)"
              >
                <EditOutlined />
                编辑
              </a-button>
              <a-dropdown :trigger="['click']" placement="bottomRight">
                <a-button type="text" size="small" class="more-btn">
                  <MoreOutlined />
                </a-button>
                <template #overlay>
                  <a-menu @click="(info: { key: string | number }) => handleAction(String(info.key), record)">
                    <a-menu-item key="reset">重置登录密码</a-menu-item>
                    <a-menu-divider />
                    <a-menu-item key="delete" danger>删除用户</a-menu-item>
                  </a-menu>
                </template>
              </a-dropdown>
            </div>
          </template>
        </template>
      </a-table>
    </a-card>

    <a-modal
      v-model:open="modalOpen"
      :title="modalTitle"
      :confirm-loading="saving"
      ok-text="保存"
      cancel-text="取消"
      :width="560"
      @ok="submitForm"
    >
      <a-form
        ref="formRef"
        :model="form"
        :rules="rules"
        layout="vertical"
        class="user-form"
      >
        <div class="form-grid">
          <a-form-item label="用户姓名" name="name">
            <a-input v-model:value="form.name" placeholder="请输入真实姓名" />
          </a-form-item>
          <a-form-item label="登录账号" name="username">
            <a-input v-model:value="form.username" placeholder="例如 zhangsan" />
          </a-form-item>
          <a-form-item label="邮箱地址" name="email">
            <a-input v-model:value="form.email" placeholder="name@chatadmin.cn" />
          </a-form-item>
          <a-form-item label="手机号码" name="phone">
            <a-input v-model:value="form.phone" placeholder="请输入 11 位手机号" />
          </a-form-item>
          <a-form-item label="所属部门" name="department">
            <a-select
              v-model:value="form.department"
              placeholder="请选择部门"
              show-search
              :options="departmentOptions.map((name) => ({ label: name, value: name }))"
            />
          </a-form-item>
          <a-form-item label="用户角色" name="roleCode">
            <a-select
              v-model:value="form.roleCode"
              placeholder="请选择角色"
              :options="roles.map((role) => ({ label: role.name, value: role.code }))"
            />
          </a-form-item>
        </div>
        <a-form-item label="账号状态" name="status">
          <a-radio-group v-model:value="form.status">
            <a-radio value="active">正常启用</a-radio>
            <a-radio value="disabled">停用账号</a-radio>
          </a-radio-group>
        </a-form-item>
      </a-form>
    </a-modal>

    <a-modal
      :open="Boolean(deleteTarget)"
      title="删除用户"
      :confirm-loading="deleting"
      ok-text="确认删除"
      cancel-text="取消"
      :width="420"
      @cancel="deleteTarget = null"
      @ok="confirmDelete"
    >
      <div class="delete-confirm">
        <span class="delete-confirm__icon"><DeleteOutlined /></span>
        <p>
          确定要删除用户 <strong>{{ deleteTarget?.name }}</strong> 吗？
          <br />
          删除后该账号将无法登录，且此操作不可恢复。
        </p>
      </div>
    </a-modal>
  </div>
</template>

<style scoped lang="less">
.filter-card,
.table-card {
  .card-surface();

  :deep(.ant-card-body) {
    padding: 16px 18px;
  }
}

.filter-form {
  display: flex;
  flex-wrap: wrap;
  row-gap: 12px;

  :deep(.ant-form-item) {
    margin-right: 14px;
    margin-bottom: 0;
  }

  :deep(.ant-form-item-label > label) {
    color: var(--text-secondary);
    font-size: 11px;
  }

  &__actions {
    margin-left: auto;
    margin-right: 0 !important;

    :deep(.ant-form-item-control-input-content) {
      display: flex;
      gap: 8px;
    }
  }
}

.filter-icon {
  color: var(--text-tertiary);
}

.table-card {
  :deep(.ant-card-body) {
    padding: 0 18px 18px;
  }

  &__head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 16px 0 13px;

    h3 {
      display: flex;
      align-items: center;
      gap: 8px;
      color: var(--text-primary);
      font-size: 14px;
      font-weight: 600;
    }

    p {
      margin-top: 2px;
      color: var(--text-tertiary);
      font-size: 10px;
    }
  }

  &__tools {
    display: flex;
    align-items: center;
    gap: 4px;
  }
}

.table-count {
  display: inline-flex;
  min-width: 22px;
  height: 18px;
  align-items: center;
  justify-content: center;
  padding: 0 6px;
  color: var(--brand-color);
  font-size: 9px;
  font-weight: 600;
  background: color-mix(in srgb, var(--brand-color) 9%, transparent);
  border-radius: 999px;
}

.icon-action {
  color: var(--text-tertiary);

  &:hover {
    color: var(--brand-color);
    background: var(--bg-hover);
  }
}

.batch-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
  padding: 8px 12px;
  color: var(--text-secondary);
  font-size: 11px;
  background: color-mix(in srgb, var(--brand-color) 6%, transparent);
  border: 1px solid color-mix(in srgb, var(--brand-color) 14%, var(--border-color));
  border-radius: 8px;

  strong {
    color: var(--brand-color);
  }

  > div {
    display: flex;
    align-items: center;
    gap: 6px;
  }
}

.user-cell {
  display: flex;
  align-items: center;
  gap: 9px;

  > div {
    display: flex;
    flex-direction: column;
    min-width: 0;
    gap: 1px;
  }

  strong {
    overflow: hidden;
    color: var(--text-primary);
    font-size: 12px;
    font-weight: 500;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  span {
    color: var(--text-tertiary);
    font-size: 10px;
  }
}

.contact-cell {
  display: flex;
  flex-direction: column;
  gap: 1px;

  span {
    color: var(--text-secondary);
    font-size: 10px;

    &:last-child {
      color: var(--text-tertiary);
    }
  }
}

.status-cell {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #059669;
  font-size: 10px;

  span.is-disabled {
    color: var(--text-tertiary);
  }
}

.time-cell {
  color: var(--text-tertiary);
  font-size: 10px;
  font-variant-numeric: tabular-nums;
}

.action-cell {
  display: flex;
  align-items: center;
  gap: 2px;

  :deep(.ant-btn-link) {
    height: 26px;
    padding: 0 4px;
    font-size: 11px;

    .anticon {
      font-size: 10px;
    }
  }
}

.more-btn {
  width: 26px;
  height: 26px;
  color: var(--text-tertiary);
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 14px;
}

.user-form {
  :deep(.ant-form-item-label > label) {
    font-size: 12px;
  }
}

.delete-confirm {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 5px 0;

  &__icon {
    display: inline-flex;
    width: 36px;
    height: 36px;
    flex: none;
    align-items: center;
    justify-content: center;
    color: var(--danger-color);
    font-size: 15px;
    background: color-mix(in srgb, var(--danger-color) 10%, transparent);
    border-radius: 10px;
  }

  p {
    color: var(--text-secondary);
    font-size: 12px;
    line-height: 1.8;

    strong {
      color: var(--text-primary);
    }
  }
}

:deep(.ant-table-tbody > tr > td) {
  font-size: 11px;
}

@media (max-width: 768px) {
  .filter-form {
    :deep(.ant-form-item) {
      width: 100%;
      margin-right: 0;
    }

    :deep(.ant-input),
    :deep(.ant-select) {
      width: 100% !important;
    }

    &__actions {
      margin-left: 0;

      :deep(.ant-form-item-control-input-content) {
        width: 100%;
      }
    }
  }

  .table-card :deep(.ant-card-body) {
    padding: 0 12px 12px;
  }

  .form-grid {
    grid-template-columns: 1fr;
  }
}
</style>
