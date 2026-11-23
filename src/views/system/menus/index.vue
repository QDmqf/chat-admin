<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { message, type FormInstance } from 'ant-design-vue'
import {
  AppstoreOutlined,
  DeleteOutlined,
  DownOutlined,
  EditOutlined,
  PlusOutlined,
  ReloadOutlined,
  RightOutlined,
  SearchOutlined,
} from '@ant-design/icons-vue'
import MenuIcon from '@/components/MenuIcon.vue'
import PageHeader from '@/components/PageHeader.vue'
import {
  createMenuApi,
  deleteMenuApi,
  getMenusApi,
  updateMenuApi,
} from '@/api/system'
import type { MenuRecord } from '@/types'

defineOptions({ name: 'SystemMenus' })

const loading = ref(false)
const saving = ref(false)
const menus = ref<MenuRecord[]>([])
const keyword = ref('')
const expandedRowKeys = ref<number[]>([])
const modalOpen = ref(false)
const editingId = ref<number | null>(null)
const formRef = ref<FormInstance>()

const iconOptions = [
  { label: '设置', value: 'setting' },
  { label: '用户组', value: 'team' },
  { label: '安全盾牌', value: 'safety' },
  { label: '菜单', value: 'menu' },
  { label: '购物', value: 'shopping' },
  { label: '文档', value: 'file-text' },
  { label: '消息', value: 'message' },
  { label: '监控', value: 'monitor' },
  { label: '登录', value: 'login' },
  { label: '历史', value: 'history' },
]

const form = reactive({
  parentId: 0,
  title: '',
  name: '',
  path: '',
  icon: 'menu',
  type: 'menu' as MenuRecord['type'],
  permission: '',
  sort: 1,
  status: 'active' as 'active' | 'disabled',
})

const columns = [
  { title: '菜单名称', key: 'title', width: 235 },
  { title: '类型', dataIndex: 'type', key: 'type', width: 74 },
  { title: '路由地址', dataIndex: 'path', key: 'path', width: 160 },
  { title: '权限标识', dataIndex: 'permission', key: 'permission', width: 180 },
  { title: '排序', dataIndex: 'sort', key: 'sort', width: 55, align: 'center' as const },
  { title: '状态', dataIndex: 'status', key: 'status', width: 72 },
  { title: '操作', key: 'action', width: 184, fixed: 'right' as const },
]

function flattenMenus(nodes: MenuRecord[]): MenuRecord[] {
  return nodes.flatMap((node) => [node, ...(node.children?.length ? flattenMenus(node.children) : [])])
}

const flatMenus = computed(() => flattenMenus(menus.value))
const allKeys = computed(() =>
  flatMenus.value.filter((item) => item.children?.length).map((item) => item.id),
)

const stats = computed(() => ({
  total: flatMenus.value.length,
  directories: flatMenus.value.filter((item) => item.type === 'directory').length,
  pages: flatMenus.value.filter((item) => item.type === 'menu').length,
  buttons: flatMenus.value.filter((item) => item.type === 'button').length,
}))

function filterTree(nodes: MenuRecord[], query: string): MenuRecord[] {
  const normalized = query.trim().toLowerCase()
  if (!normalized) return nodes
  return nodes.reduce<MenuRecord[]>((acc, node) => {
    const children = node.children ? filterTree(node.children, query) : []
    const matched =
      node.title.toLowerCase().includes(normalized) ||
      node.path.toLowerCase().includes(normalized) ||
      node.permission.toLowerCase().includes(normalized)
    if (matched || children.length) {
      acc.push({ ...node, children: children.length ? children : node.children })
    }
    return acc
  }, [])
}

const tableData = computed(() => filterTree(menus.value, keyword.value))
const visibleCount = computed(() => flattenMenus(tableData.value).length)

function parentOptions(nodes: MenuRecord[]): Array<Record<string, unknown>> {
  return nodes
    .filter((node) => node.type === 'directory')
    .map((node) => ({
      title: node.title,
      value: node.id,
      children: node.children ? parentOptions(node.children) : undefined,
    }))
}

const parentTreeData = computed(() => [
  { title: '主目录', value: 0, children: parentOptions(menus.value) },
])

const typeMap = {
  directory: { label: '目录', color: 'processing' },
  menu: { label: '页面', color: 'success' },
  button: { label: '按钮', color: 'default' },
} as const

async function loadMenus(): Promise<void> {
  loading.value = true
  try {
    menus.value = await getMenusApi()
    expandedRowKeys.value = allKeys.value
  } finally {
    loading.value = false
  }
}

function expandAll(): void {
  expandedRowKeys.value = allKeys.value
}

function collapseAll(): void {
  expandedRowKeys.value = []
}

function openCreate(parent?: MenuRecord): void {
  editingId.value = null
  Object.assign(form, {
    parentId: parent?.id || 0,
    title: '',
    name: '',
    path: parent?.type === 'directory' ? `${parent.path}/` : '',
    icon: 'menu',
    type: 'menu',
    permission: '',
    sort: 1,
    status: 'active',
  })
  modalOpen.value = true
  formRef.value?.clearValidate()
}

function openEdit(record: MenuRecord): void {
  editingId.value = record.id
  Object.assign(form, {
    parentId: record.parentId,
    title: record.title,
    name: record.name,
    path: record.path,
    icon: record.icon,
    type: record.type,
    permission: record.permission,
    sort: record.sort,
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
  if (form.type !== 'button' && !form.path.trim()) {
    message.warning('请填写路由地址')
    return
  }
  saving.value = true
  try {
    if (editingId.value) {
      await updateMenuApi(editingId.value, { ...form })
      message.success('菜单配置已更新')
    } else {
      await createMenuApi({ ...form })
      message.success('菜单创建成功')
    }
    modalOpen.value = false
    await loadMenus()
  } finally {
    saving.value = false
  }
}

async function removeMenu(record: MenuRecord): Promise<void> {
  await deleteMenuApi(record.id)
  message.success('菜单已删除')
  await loadMenus()
}

onMounted(loadMenus)
</script>

<template>
  <div class="page-container menu-page">
    <PageHeader title="菜单管理" description="维护后台导航结构与页面权限标识，菜单变更会同步到侧边栏">
      <template #actions>
        <a-button @click="loadMenus">
          <ReloadOutlined />
          刷新
        </a-button>
        <a-button type="primary" @click="openCreate()">
          <PlusOutlined />
          新增菜单
        </a-button>
      </template>
    </PageHeader>

    <section class="menu-stats">
      <div class="menu-stat surface-card">
        <span class="menu-stat__icon" style="--tone: #6366f1"><AppstoreOutlined /></span>
        <div>
          <strong>{{ stats.total }}</strong>
          <span>菜单节点</span>
        </div>
      </div>
      <div class="menu-stat surface-card">
        <span class="menu-stat__icon" style="--tone: #0ea5e9"><MenuIcon name="menu" /></span>
        <div>
          <strong>{{ stats.directories }}</strong>
          <span>目录分组</span>
        </div>
      </div>
      <div class="menu-stat surface-card">
        <span class="menu-stat__icon" style="--tone: #14b8a6"><MenuIcon name="file-text" /></span>
        <div>
          <strong>{{ stats.pages }}</strong>
          <span>页面菜单</span>
        </div>
      </div>
      <div class="menu-stat surface-card">
        <span class="menu-stat__icon" style="--tone: #f59e0b"><MenuIcon name="safety" /></span>
        <div>
          <strong>{{ stats.buttons }}</strong>
          <span>操作按钮</span>
        </div>
      </div>
    </section>

    <a-card :bordered="false" class="menu-card">
      <div class="menu-toolbar">
        <div class="menu-toolbar__search">
          <a-input
            v-model:value="keyword"
            allow-clear
            placeholder="搜索菜单名称、路由或权限标识"
            style="width: 280px"
          >
            <template #prefix><SearchOutlined class="filter-icon" /></template>
          </a-input>
          <span class="menu-toolbar__hint">
            共 <b>{{ flatMenus.length }}</b> 个节点，当前显示 {{ visibleCount }} 个
          </span>
        </div>
        <div class="menu-toolbar__actions">
          <a-button type="text" size="small" @click="expandAll">
            <DownOutlined />
            展开全部
          </a-button>
          <a-button type="text" size="small" @click="collapseAll">
            <RightOutlined />
            折叠全部
          </a-button>
        </div>
      </div>

      <a-table
        v-model:expanded-row-keys="expandedRowKeys"
        :columns="columns"
        :data-source="tableData"
        :loading="loading"
        :pagination="false"
        row-key="id"
        size="middle"
        :scroll="{ x: 1020 }"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'title'">
            <div class="menu-name">
              <span class="menu-name__icon" :class="`is-${record.type}`">
                <MenuIcon :name="record.icon" />
              </span>
              <div>
                <strong>{{ record.title }}</strong>
                <code>{{ record.name }}</code>
              </div>
            </div>
          </template>
          <template v-else-if="column.key === 'type'">
            <a-tag :color="typeMap[record.type as MenuRecord['type']].color">
              {{ typeMap[record.type as MenuRecord['type']].label }}
            </a-tag>
          </template>
          <template v-else-if="column.key === 'path'">
            <code class="path-text">{{ record.path || '-' }}</code>
          </template>
          <template v-else-if="column.key === 'permission'">
            <code v-if="record.permission" class="permission-text">{{ record.permission }}</code>
            <span v-else class="text-tertiary">-</span>
          </template>
          <template v-else-if="column.key === 'status'">
            <span class="status-dot" :class="{ 'is-disabled': record.status !== 'active' }">
              <i />
              {{ record.status === 'active' ? '正常' : '停用' }}
            </span>
          </template>
          <template v-else-if="column.key === 'action'">
            <div class="menu-actions">
              <a-button
                v-if="record.type === 'directory'"
                type="link"
                size="small"
                @click="openCreate(record)"
              >
                <PlusOutlined />
                新增子级
              </a-button>
              <a-button type="link" size="small" @click="openEdit(record)">
                <EditOutlined />
                编辑
              </a-button>
              <a-popconfirm
                title="确定删除该菜单吗？存在子菜单时无法删除。"
                ok-text="删除"
                cancel-text="取消"
                @confirm="removeMenu(record)"
              >
                <a-button type="link" size="small" danger>
                  <DeleteOutlined />
                </a-button>
              </a-popconfirm>
            </div>
          </template>
        </template>
      </a-table>
    </a-card>

    <a-modal
      v-model:open="modalOpen"
      :title="editingId ? '编辑菜单' : '新增菜单'"
      :confirm-loading="saving"
      ok-text="保存"
      cancel-text="取消"
      :width="580"
      @ok="submitForm"
    >
      <a-form ref="formRef" :model="form" layout="vertical" class="menu-form">
        <div class="form-grid">
          <a-form-item
            label="上级菜单"
            name="parentId"
            :rules="[{ required: true, message: '请选择上级菜单' }]"
          >
            <a-tree-select
              v-model:value="form.parentId"
              :tree-data="parentTreeData"
              placeholder="请选择上级菜单"
              tree-default-expand-all
              :disabled="Boolean(editingId)"
            />
          </a-form-item>
          <a-form-item label="菜单类型" name="type">
            <a-radio-group v-model:value="form.type">
              <a-radio-button value="directory">目录</a-radio-button>
              <a-radio-button value="menu">页面</a-radio-button>
              <a-radio-button value="button">按钮</a-radio-button>
            </a-radio-group>
          </a-form-item>
        </div>

        <div class="form-grid">
          <a-form-item
            label="菜单名称"
            name="title"
            :rules="[{ required: true, message: '请输入菜单名称' }]"
          >
            <a-input v-model:value="form.title" placeholder="显示在侧边栏的名称" />
          </a-form-item>
          <a-form-item
            label="路由名称"
            name="name"
            :rules="[{ required: true, message: '请输入路由名称' }]"
          >
            <a-input v-model:value="form.name" placeholder="例如 SystemUsers" />
          </a-form-item>
        </div>

        <div class="form-grid">
          <a-form-item label="路由地址" name="path">
            <a-input v-model:value="form.path" placeholder="例如 /system/users" />
          </a-form-item>
          <a-form-item label="权限标识" name="permission">
            <a-input v-model:value="form.permission" placeholder="例如 system:user:list" />
          </a-form-item>
        </div>

        <div class="form-grid">
          <a-form-item label="菜单图标" name="icon">
            <a-select v-model:value="form.icon" :options="iconOptions" />
          </a-form-item>
          <a-form-item label="显示排序" name="sort">
            <a-input-number v-model:value="form.sort" :min="1" :max="999" style="width: 100%" />
          </a-form-item>
        </div>

        <a-form-item label="菜单状态" name="status">
          <a-radio-group v-model:value="form.status">
            <a-radio value="active">正常显示</a-radio>
            <a-radio value="disabled">暂时停用</a-radio>
          </a-radio-group>
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

<style scoped lang="less">
.menu-stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
}

.menu-stat {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 14px 16px;

  &__icon {
    display: inline-flex;
    width: 36px;
    height: 36px;
    flex: none;
    align-items: center;
    justify-content: center;
    color: var(--tone);
    font-size: 16px;
    background: color-mix(in srgb, var(--tone) 11%, transparent);
    border-radius: 10px;
  }

  > div {
    display: flex;
    flex-direction: column;
    gap: 0;
  }

  strong {
    color: var(--text-primary);
    font-size: 19px;
    font-weight: 650;
    letter-spacing: -0.02em;
  }

  span {
    color: var(--text-tertiary);
    font-size: 9px;
  }
}

.menu-card {
  .card-surface();

  :deep(.ant-card-body) {
    padding: 16px 18px 18px;
  }
}

.menu-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
  flex-wrap: wrap;

  &__search {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
  }

  &__hint {
    color: var(--text-tertiary);
    font-size: 10px;

    b {
      color: var(--text-primary);
      font-weight: 600;
    }
  }

  &__actions {
    display: flex;
    align-items: center;
    gap: 2px;

    :deep(.ant-btn) {
      color: var(--text-tertiary);
      font-size: 10px;

      .anticon {
        font-size: 9px;
      }
    }
  }
}

.filter-icon {
  color: var(--text-tertiary);
}

.menu-name {
  display: flex;
  align-items: center;
  gap: 9px;

  &__icon {
    display: inline-flex;
    width: 29px;
    height: 29px;
    flex: none;
    align-items: center;
    justify-content: center;
    color: var(--brand-color);
    font-size: 13px;
    background: color-mix(in srgb, var(--brand-color) 9%, transparent);
    border-radius: 8px;

    &.is-directory {
      color: #0ea5e9;
      background: rgba(14, 165, 233, 0.09);
    }

    &.is-button {
      color: #f59e0b;
      background: rgba(245, 158, 11, 0.09);
    }
  }

  > div {
    display: flex;
    flex-direction: column;
    gap: 0;
  }

  strong {
    color: var(--text-primary);
    font-size: 11px;
    font-weight: 500;
  }

  code {
    color: var(--text-tertiary);
    font-family: 'SFMono-Regular', Consolas, monospace;
    font-size: 8px;
  }
}

.path-text,
.permission-text {
  padding: 2px 6px;
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 9px;
  background: var(--bg-soft);
  border: 1px solid var(--border-color);
  border-radius: 4px;

  &.permission-text {
    color: var(--brand-color);
    background: color-mix(in srgb, var(--brand-color) 5%, transparent);
    border-color: color-mix(in srgb, var(--brand-color) 12%, transparent);
  }
}

.status-dot {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: #059669;
  font-size: 10px;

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

.time-text {
  color: var(--text-tertiary);
  font-size: 9px;
  white-space: nowrap;
}

.menu-actions {
  display: flex;
  align-items: center;
  gap: 1px;

  :deep(.ant-btn-link) {
    height: 25px;
    padding: 0 4px;
    font-size: 10px;

    .anticon {
      font-size: 9px;
    }
  }
}

:deep(.ant-table-tbody > tr > td) {
  font-size: 11px;
}

:deep(.ant-tag) {
  font-size: 9px;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 14px;
}

.menu-form {
  :deep(.ant-form-item-label > label) {
    font-size: 12px;
  }
}

@media (max-width: 1100px) {
  .menu-stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 700px) {
  .menu-stats {
    grid-template-columns: 1fr;
  }

  .form-grid {
    grid-template-columns: 1fr;
  }

  .menu-toolbar__search :deep(.ant-input-affix-wrapper) {
    width: 100% !important;
  }

  .menu-toolbar__search {
    width: 100%;
  }
}
</style>
