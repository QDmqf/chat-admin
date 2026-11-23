<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { message, type FormInstance, type TableProps } from 'ant-design-vue'
import {
  ClockCircleOutlined,
  DeleteOutlined,
  DownloadOutlined,
  EditOutlined,
  EyeOutlined,
  FileTextOutlined,
  MoreOutlined,
  PlusOutlined,
  ReloadOutlined,
  RollbackOutlined,
  SearchOutlined,
  WalletOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import {
  createOrderApi,
  deleteOrderApi,
  getOrdersApi,
  getOrderStatsApi,
  updateOrderApi,
} from '@/api/business'
import type {
  OrderFormPayload,
  OrderQuery,
  OrderRecord,
  OrderStats,
  OrderStatus,
  PayMethod,
} from '@/types'
import { downloadCsv } from '@/utils/export'
import { formatAmount, formatDateTime, getOrderStatus, maskPhone } from '@/utils/format'
import { useUserStore } from '@/stores/user'

defineOptions({ name: 'BusinessOrders' })

const userStore = useUserStore()
const loading = ref(false)
const list = ref<OrderRecord[]>([])
const total = ref(0)
const stats = ref<OrderStats>({
  total: 0,
  totalAmount: 0,
  paid: 0,
  pending: 0,
  refunding: 0,
  today: 0,
})
const detailOpen = ref(false)
const activeOrder = ref<OrderRecord | null>(null)
const formOpen = ref(false)
const formRef = ref<FormInstance>()
const editingOrder = ref<OrderRecord | null>(null)
const submitting = ref(false)
const deleteTarget = ref<OrderRecord | null>(null)
const deleting = ref(false)

const canCreateOrder = computed(() => userStore.hasPermission('business:order:add'))
const canEditOrder = computed(() => userStore.hasPermission('business:order:edit'))
const canDeleteOrder = computed(() => userStore.hasPermission('business:order:delete'))
const canManageOrder = computed(() => canEditOrder.value || canDeleteOrder.value)

const productOptions = [
  '企业版 · 年度套餐',
  '专业版 · 月度套餐',
  '智能坐席扩容包',
  'AI 质检增值服务',
  '私有化部署服务',
  '智能客服机器人包',
]
const channelOptions = ['官网自助', '销售直签', '代理商', '小程序']
const payMethodOptions: PayMethod[] = ['微信支付', '支付宝', '银行卡', '余额支付']
const orderStatusOptions = [
  { label: '已支付', value: 'paid' },
  { label: '待支付', value: 'pending' },
  { label: '退款中', value: 'refunding' },
  { label: '已关闭', value: 'closed' },
]

const orderForm = reactive<OrderFormPayload>({
  customer: '',
  phone: '',
  product: productOptions[0],
  amount: 899,
  status: 'pending',
  payMethod: '微信支付',
  channel: '官网自助',
})

const orderRules = {
  customer: [{ required: true, message: '请输入客户姓名', trigger: 'blur' }],
  phone: [
    { required: true, message: '请输入客户手机号', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '手机号格式不正确', trigger: 'blur' },
  ],
  product: [{ required: true, message: '请选择购买产品', trigger: 'change' }],
  amount: [
    { required: true, message: '请输入订单金额', trigger: 'change' },
    {
      validator: (_rule: unknown, value: number) =>
        Number(value) > 0
          ? Promise.resolve()
          : Promise.reject(new Error('订单金额必须大于 0')),
      trigger: 'change',
    },
  ],
  status: [{ required: true, message: '请选择订单状态', trigger: 'change' }],
  payMethod: [{ required: true, message: '请选择支付方式', trigger: 'change' }],
  channel: [{ required: true, message: '请选择来源渠道', trigger: 'change' }],
}

const query = reactive<OrderQuery>({
  page: 1,
  pageSize: 10,
  keyword: '',
  status: '',
})

const columns: TableProps['columns'] = [
  { title: '订单信息', key: 'order', width: 240 },
  { title: '产品', dataIndex: 'product', key: 'product', width: 180, ellipsis: true },
  { title: '订单金额', dataIndex: 'amount', key: 'amount', width: 120, align: 'right' },
  { title: '支付方式', dataIndex: 'payMethod', key: 'payMethod', width: 110 },
  { title: '来源渠道', dataIndex: 'channel', key: 'channel', width: 110 },
  { title: '状态', dataIndex: 'status', key: 'status', width: 92 },
  { title: '下单时间', dataIndex: 'createdAt', key: 'createdAt', width: 150 },
  { title: '操作', key: 'action', width: 108, fixed: 'right' as const },
]

const statusTabs = computed(() => [
  { key: '', label: '全部订单', count: stats.value.total },
  { key: 'paid', label: '已支付', count: stats.value.paid },
  { key: 'pending', label: '待支付', count: stats.value.pending },
  { key: 'refunding', label: '退款中', count: stats.value.refunding },
  { key: 'closed', label: '已关闭', count: Math.max(0, stats.value.total - stats.value.paid - stats.value.pending - stats.value.refunding) },
])

const pagination = computed(() => ({
  current: query.page,
  pageSize: query.pageSize,
  total: total.value,
  showSizeChanger: true,
  showQuickJumper: true,
  pageSizeOptions: ['10', '20', '50'],
  showTotal: (count: number) => `共 ${count} 条订单`,
}))

const stepCurrent = computed(() => {
  if (!activeOrder.value) return 0
  if (activeOrder.value.status === 'paid') return 3
  if (activeOrder.value.status === 'pending') return 1
  if (activeOrder.value.status === 'refunding') return 2
  return 1
})

async function loadStats(): Promise<void> {
  stats.value = await getOrderStatsApi()
}

async function loadOrders(): Promise<void> {
  loading.value = true
  try {
    const result = await getOrdersApi({
      ...query,
      status: query.status || undefined,
    })
    list.value = result.list
    total.value = result.total
  } finally {
    loading.value = false
  }
}

function selectStatus(status: OrderStatus | ''): void {
  query.status = status
  query.page = 1
  loadOrders()
}

function handleSearch(): void {
  query.page = 1
  loadOrders()
}

function onTableChange(pageInfo: { current?: number; pageSize?: number }): void {
  query.page = pageInfo.current || 1
  query.pageSize = pageInfo.pageSize || 10
  loadOrders()
}

function openDetail(record: OrderRecord): void {
  activeOrder.value = record
  detailOpen.value = true
}

function resetOrderForm(): void {
  Object.assign(orderForm, {
    customer: '',
    phone: '',
    product: productOptions[0],
    amount: 899,
    status: 'pending',
    payMethod: '微信支付',
    channel: '官网自助',
  })
}

function openCreate(): void {
  editingOrder.value = null
  resetOrderForm()
  formOpen.value = true
  nextTick(() => formRef.value?.clearValidate())
}

function openEdit(record: OrderRecord): void {
  editingOrder.value = record
  Object.assign(orderForm, {
    customer: record.customer,
    phone: record.phone,
    product: record.product,
    amount: record.amount,
    status: record.status,
    payMethod: record.payMethod,
    channel: record.channel,
  })
  detailOpen.value = false
  formOpen.value = true
  nextTick(() => formRef.value?.clearValidate())
}

async function submitOrder(): Promise<void> {
  try {
    await formRef.value?.validate()
  } catch {
    return
  }
  submitting.value = true
  try {
    if (editingOrder.value) {
      const updated = await updateOrderApi(editingOrder.value.id, { ...orderForm })
      message.success(`订单 ${updated.orderNo} 已更新`)
      if (activeOrder.value?.id === updated.id) activeOrder.value = updated
    } else {
      const created = await createOrderApi({ ...orderForm })
      message.success(`订单 ${created.orderNo} 创建成功`)
      query.keyword = ''
      query.status = ''
      query.page = 1
    }
    formOpen.value = false
    await refreshAll()
  } finally {
    submitting.value = false
  }
}

function askDelete(record: OrderRecord): void {
  deleteTarget.value = record
}

async function confirmDelete(): Promise<void> {
  if (!deleteTarget.value) return
  deleting.value = true
  try {
    await deleteOrderApi(deleteTarget.value.id)
    message.success(`订单 ${deleteTarget.value.orderNo} 已删除`)
    deleteTarget.value = null
    if (list.value.length === 1 && (query.page || 1) > 1) {
      query.page = (query.page || 1) - 1
    }
    await refreshAll()
  } finally {
    deleting.value = false
  }
}

function handleRowAction(key: string | number, record: OrderRecord): void {
  if (key === 'edit') openEdit(record)
  if (key === 'delete') askDelete(record)
}

async function refreshAll(): Promise<void> {
  await Promise.all([loadOrders(), loadStats()])
}

function exportOrders(): void {
  if (!list.value.length) {
    message.warning('当前没有可导出的订单')
    return
  }
  downloadCsv(
    `订单列表_${new Date().toLocaleDateString('sv-SE')}.csv`,
    ['订单号', '客户', '手机号', '产品', '金额', '状态', '支付方式', '渠道', '下单时间'],
    list.value.map((item) => [
      item.orderNo,
      item.customer,
      item.phone,
      item.product,
      item.amount,
      getOrderStatus(item.status).label,
      item.payMethod,
      item.channel,
      item.createdAt,
    ]),
  )
  message.success('订单数据已导出')
}

function downloadReceipt(): void {
  message.success('订单凭证已生成，正在下载...')
}

onMounted(refreshAll)
</script>

<template>
  <div class="page-container order-page">
    <PageHeader title="订单管理" description="查看订单流水、支付状态与客户交易明细">
      <template #actions>
        <a-button @click="exportOrders">
          <DownloadOutlined />
          导出订单
        </a-button>
        <a-button :loading="loading" @click="refreshAll">
          <ReloadOutlined />
          刷新数据
        </a-button>
        <a-button v-if="canCreateOrder" type="primary" @click="openCreate">
          <PlusOutlined />
          新增订单
        </a-button>
      </template>
    </PageHeader>

    <section class="order-stats">
      <div class="order-stat surface-card">
        <span class="order-stat__icon" style="--tone: #6366f1"><FileTextOutlined /></span>
        <div class="order-stat__body">
          <span>订单总数</span>
          <strong>{{ stats.total.toLocaleString() }}<small>笔</small></strong>
          <em>今日新增 {{ stats.today }} 笔</em>
        </div>
      </div>
      <div class="order-stat surface-card">
        <span class="order-stat__icon" style="--tone: #10b981"><WalletOutlined /></span>
        <div class="order-stat__body">
          <span>累计成交金额</span>
          <strong>{{ formatAmount(stats.totalAmount, false) }}<small>元</small></strong>
          <em>已完成支付订单</em>
        </div>
      </div>
      <div class="order-stat surface-card">
        <span class="order-stat__icon" style="--tone: #f59e0b"><ClockCircleOutlined /></span>
        <div class="order-stat__body">
          <span>待支付订单</span>
          <strong>{{ stats.pending }}<small>笔</small></strong>
          <em>需要跟进提醒</em>
        </div>
      </div>
      <div class="order-stat surface-card">
        <span class="order-stat__icon" style="--tone: #f43f5e"><RollbackOutlined /></span>
        <div class="order-stat__body">
          <span>退款处理中</span>
          <strong>{{ stats.refunding }}<small>笔</small></strong>
          <em>请及时处理退款</em>
        </div>
      </div>
    </section>

    <a-card :bordered="false" class="order-card">
      <div class="order-tabs">
        <button
          v-for="tab in statusTabs"
          :key="tab.key"
          type="button"
          class="order-tab"
          :class="{ 'is-active': query.status === tab.key }"
          @click="selectStatus(tab.key as OrderStatus | '')"
        >
          {{ tab.label }}
          <span>{{ tab.count }}</span>
        </button>
        <div class="order-tabs__search">
          <a-input
            v-model:value="query.keyword"
            allow-clear
            placeholder="订单号 / 客户 / 产品"
            style="width: 230px"
            @press-enter="handleSearch"
          >
            <template #prefix><SearchOutlined class="filter-icon" /></template>
          </a-input>
          <a-button type="primary" @click="handleSearch">查询</a-button>
        </div>
      </div>

      <a-table
        :columns="columns"
        :data-source="list"
        :loading="loading"
        :pagination="pagination"
        row-key="id"
        size="middle"
        :scroll="{ x: 1155 }"
        @change="onTableChange"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'order'">
            <div class="order-cell">
              <UserAvatar :name="record.customer" :color="record.id % 2 ? '#6366f1' : '#0ea5e9'" :size="32" />
              <div>
                <strong>{{ record.customer }}</strong>
                <span>{{ record.orderNo }}</span>
              </div>
            </div>
          </template>
          <template v-else-if="column.key === 'product'">
            <span class="product-text">{{ record.product }}</span>
          </template>
          <template v-else-if="column.key === 'amount'">
            <span class="amount-text">{{ formatAmount(record.amount) }}</span>
          </template>
          <template v-else-if="column.key === 'payMethod'">
            <span class="pay-method">{{ record.payMethod }}</span>
          </template>
          <template v-else-if="column.key === 'status'">
            <a-tag :color="getOrderStatus(record.status).color">
              {{ getOrderStatus(record.status).label }}
            </a-tag>
          </template>
          <template v-else-if="column.key === 'createdAt'">
            <span class="time-text">{{ formatDateTime(record.createdAt) }}</span>
          </template>
          <template v-else-if="column.key === 'action'">
            <div class="action-cell">
              <a-button type="link" size="small" class="detail-btn" @click="openDetail(record)">
                <EyeOutlined />
                详情
              </a-button>
              <a-dropdown v-if="canManageOrder" :trigger="['click']" placement="bottomRight">
                <a-button type="text" size="small" class="more-btn" aria-label="更多操作">
                  <MoreOutlined />
                  更多
                </a-button>
                <template #overlay>
                  <a-menu @click="(info: { key: string | number }) => handleRowAction(String(info.key), record)">
                    <a-menu-item v-if="canEditOrder" key="edit">
                      <EditOutlined />
                      编辑订单
                    </a-menu-item>
                    <a-menu-item v-if="canDeleteOrder" key="delete" danger>
                      <DeleteOutlined />
                      删除订单
                    </a-menu-item>
                  </a-menu>
                </template>
              </a-dropdown>
            </div>
          </template>
        </template>
      </a-table>
    </a-card>

    <a-drawer v-model:open="detailOpen" title="订单详情" placement="right" :width="450">
      <template v-if="activeOrder">
        <div class="detail-hero">
          <span class="detail-hero__icon" :class="`is-${activeOrder.status}`">
            <FileTextOutlined />
          </span>
          <div>
            <span>订单金额</span>
            <strong>{{ formatAmount(activeOrder.amount) }}</strong>
          </div>
          <a-tag :color="getOrderStatus(activeOrder.status).color">
            {{ getOrderStatus(activeOrder.status).label }}
          </a-tag>
        </div>

        <div class="detail-block">
          <div class="detail-block__title">订单进度</div>
          <a-steps :current="stepCurrent" size="small" class="order-steps">
            <a-step title="提交订单" />
            <a-step title="支付完成" />
            <a-step title="服务交付" />
          </a-steps>
        </div>

        <div class="detail-block">
          <div class="detail-block__title">客户信息</div>
          <div class="customer-info">
            <UserAvatar :name="activeOrder.customer" color="#6366f1" :size="38" />
            <div>
              <strong>{{ activeOrder.customer }}</strong>
              <span>{{ maskPhone(activeOrder.phone) }}</span>
            </div>
          </div>
        </div>

        <div class="detail-block">
          <div class="detail-block__title">订单信息</div>
          <div class="detail-rows">
            <div class="detail-row"><span>订单编号</span><strong>{{ activeOrder.orderNo }}</strong></div>
            <div class="detail-row"><span>购买产品</span><strong>{{ activeOrder.product }}</strong></div>
            <div class="detail-row"><span>支付方式</span><strong>{{ activeOrder.payMethod }}</strong></div>
            <div class="detail-row"><span>来源渠道</span><strong>{{ activeOrder.channel }}</strong></div>
            <div class="detail-row"><span>下单时间</span><strong>{{ formatDateTime(activeOrder.createdAt, 'YYYY-MM-DD HH:mm:ss') }}</strong></div>
          </div>
        </div>

        <div class="detail-amount">
          <div><span>商品金额</span><strong>{{ formatAmount(activeOrder.amount) }}</strong></div>
          <div><span>优惠金额</span><strong>¥0.00</strong></div>
          <div class="detail-amount__total">
            <span>实付金额</span>
            <strong>{{ formatAmount(activeOrder.amount) }}</strong>
          </div>
        </div>

        <a-button v-if="canEditOrder" block class="edit-order-btn" @click="openEdit(activeOrder)">
          <EditOutlined />
          编辑订单
        </a-button>
        <a-button block class="receipt-btn" @click="downloadReceipt">
          <DownloadOutlined />
          下载订单凭证
        </a-button>
      </template>
    </a-drawer>

    <a-modal
      v-model:open="formOpen"
      :title="editingOrder ? '编辑订单' : '新增订单'"
      :confirm-loading="submitting"
      :ok-text="editingOrder ? '保存修改' : '创建订单'"
      cancel-text="取消"
      :width="600"
      @ok="submitOrder"
    >
      <div v-if="editingOrder" class="order-form__meta">
        <span>订单编号</span>
        <strong>{{ editingOrder.orderNo }}</strong>
        <em>创建于 {{ formatDateTime(editingOrder.createdAt, 'YYYY-MM-DD HH:mm') }}</em>
      </div>

      <a-form
        ref="formRef"
        :model="orderForm"
        :rules="orderRules"
        layout="vertical"
        class="order-form"
      >
        <div class="order-form__grid">
          <a-form-item label="客户姓名" name="customer">
            <a-input v-model:value="orderForm.customer" placeholder="请输入客户姓名" allow-clear />
          </a-form-item>
          <a-form-item label="客户手机号" name="phone">
            <a-input v-model:value="orderForm.phone" placeholder="请输入 11 位手机号" allow-clear />
          </a-form-item>
        </div>

        <a-form-item label="购买产品" name="product">
          <a-select
            v-model:value="orderForm.product"
            :options="productOptions.map((item) => ({ label: item, value: item }))"
            placeholder="请选择购买产品"
          />
        </a-form-item>

        <div class="order-form__grid">
          <a-form-item label="订单金额" name="amount">
            <a-input-number
              v-model:value="orderForm.amount"
              :min="0.01"
              :precision="2"
              :step="100"
              style="width: 100%"
              placeholder="请输入订单金额"
            />
          </a-form-item>
          <a-form-item label="订单状态" name="status">
            <a-select
              v-model:value="orderForm.status"
              :options="orderStatusOptions"
              placeholder="请选择订单状态"
            />
          </a-form-item>
        </div>

        <div class="order-form__grid">
          <a-form-item label="支付方式" name="payMethod">
            <a-select
              v-model:value="orderForm.payMethod"
              :options="payMethodOptions.map((item) => ({ label: item, value: item }))"
              placeholder="请选择支付方式"
            />
          </a-form-item>
          <a-form-item label="来源渠道" name="channel">
            <a-select
              v-model:value="orderForm.channel"
              :options="channelOptions.map((item) => ({ label: item, value: item }))"
              placeholder="请选择来源渠道"
            />
          </a-form-item>
        </div>
      </a-form>
    </a-modal>

    <a-modal
      :open="Boolean(deleteTarget)"
      title="删除订单"
      :confirm-loading="deleting"
      ok-text="确认删除"
      cancel-text="取消"
      :width="430"
      @cancel="deleteTarget = null"
      @ok="confirmDelete"
    >
      <div class="delete-confirm">
        <span class="delete-confirm__icon"><DeleteOutlined /></span>
        <p>
          确定要删除订单 <strong>{{ deleteTarget?.orderNo }}</strong> 吗？
          <br />
          客户：{{ deleteTarget?.customer }} · 金额：{{ formatAmount(deleteTarget?.amount || 0) }}
          <br />
          删除后订单数据不可恢复，请谨慎操作。
        </p>
      </div>
    </a-modal>
  </div>
</template>

<style scoped lang="less">
.order-stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
}

.order-stat {
  display: flex;
  gap: 11px;
  padding: 16px;

  &__icon {
    display: inline-flex;
    width: 38px;
    height: 38px;
    flex: none;
    align-items: center;
    justify-content: center;
    color: var(--tone);
    font-size: 17px;
    background: color-mix(in srgb, var(--tone) 11%, transparent);
    border-radius: 10px;
  }

  &__body {
    display: flex;
    flex-direction: column;
    gap: 0;
    min-width: 0;

    > span {
      color: var(--text-tertiary);
      font-size: 9px;
    }

    strong {
      color: var(--text-primary);
      font-size: 20px;
      font-weight: 650;
      letter-spacing: -0.025em;
      font-variant-numeric: tabular-nums;

      small {
        margin-left: 2px;
        color: var(--text-tertiary);
        font-size: 9px;
        font-weight: 400;
      }
    }

    em {
      color: var(--text-tertiary);
      font-size: 9px;
      font-style: normal;
    }
  }
}

.order-card {
  .card-surface();

  :deep(.ant-card-body) {
    padding: 14px 18px 18px;
  }
}

.order-tabs {
  display: flex;
  align-items: center;
  gap: 3px;
  margin-bottom: 14px;
  padding-bottom: 13px;
  overflow-x: auto;
  border-bottom: 1px solid var(--border-color);

  &__search {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-left: auto;
    padding-left: 12px;
  }
}

.order-tab {
  display: inline-flex;
  height: 30px;
  flex: none;
  align-items: center;
  gap: 5px;
  padding: 0 10px;
  color: var(--text-secondary);
  font-size: 11px;
  background: transparent;
  border: 1px solid transparent;
  border-radius: 7px;
  cursor: pointer;
  transition: all 0.16s ease;

  span {
    display: inline-flex;
    min-width: 17px;
    height: 16px;
    align-items: center;
    justify-content: center;
    padding: 0 4px;
    color: var(--text-tertiary);
    font-size: 8px;
    background: var(--bg-soft);
    border-radius: 999px;
  }

  &:hover {
    color: var(--text-primary);
    background: var(--bg-hover);
  }

  &.is-active {
    color: var(--brand-color);
    font-weight: 500;
    background: color-mix(in srgb, var(--brand-color) 7%, transparent);
    border-color: color-mix(in srgb, var(--brand-color) 14%, transparent);

    span {
      color: var(--brand-color);
      background: color-mix(in srgb, var(--brand-color) 10%, transparent);
    }
  }
}

.filter-icon {
  color: var(--text-tertiary);
}

.order-cell {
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
    color: var(--text-primary);
    font-size: 11px;
    font-weight: 500;
  }

  span {
    color: var(--text-tertiary);
    font-family: 'SFMono-Regular', Consolas, monospace;
    font-size: 8px;
  }
}

.product-text {
  display: block;
  overflow: hidden;
  color: var(--text-secondary);
  font-size: 11px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.amount-text {
  color: var(--text-primary);
  font-size: 11px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.pay-method {
  color: var(--text-secondary);
  font-size: 10px;
}

.time-text {
  color: var(--text-tertiary);
  font-size: 10px;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.detail-btn {
  height: 26px;
  padding: 0 3px;
  font-size: 10px;

  .anticon {
    font-size: 10px;
  }
}

:deep(.ant-table-tbody > tr > td) {
  font-size: 11px;
}

:deep(.ant-tag) {
  font-size: 9px;
}

.detail-hero {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 17px;
  margin-bottom: 22px;
  background:
    radial-gradient(circle at 100% 0, rgba(99, 102, 241, 0.16), transparent 55%),
    var(--bg-soft);
  border: 1px solid var(--border-color);
  border-radius: 13px;

  &__icon {
    display: inline-flex;
    width: 44px;
    height: 44px;
    flex: none;
    align-items: center;
    justify-content: center;
    color: var(--brand-color);
    font-size: 20px;
    background: color-mix(in srgb, var(--brand-color) 11%, transparent);
    border-radius: 12px;

    &.is-pending {
      color: #f59e0b;
      background: rgba(245, 158, 11, 0.1);
    }

    &.is-refunding {
      color: #0ea5e9;
      background: rgba(14, 165, 233, 0.1);
    }

    &.is-closed {
      color: var(--text-tertiary);
      background: rgba(148, 163, 184, 0.1);
    }
  }

  > div {
    display: flex;
    flex: 1;
    flex-direction: column;
    gap: 1px;

    span {
      color: var(--text-tertiary);
      font-size: 9px;
    }

    strong {
      color: var(--text-primary);
      font-size: 22px;
      font-weight: 700;
      letter-spacing: -0.03em;
    }
  }

  :deep(.ant-tag) {
    margin: 0;
  }
}

.detail-block {
  margin-bottom: 22px;

  &__title {
    margin-bottom: 12px;
    color: var(--text-primary);
    font-size: 12px;
    font-weight: 600;
  }
}

.order-steps {
  padding: 8px 0 0;

  :deep(.ant-steps-item-title) {
    font-size: 9px !important;
  }

  :deep(.ant-steps-item-icon) {
    width: 22px;
    height: 22px;
    margin-top: 1px;
    font-size: 10px;
    line-height: 22px;
  }

  :deep(.ant-steps-item-tail) {
    top: 10px;
  }
}

.customer-info {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px;
  background: var(--bg-soft);
  border-radius: 10px;

  > div {
    display: flex;
    flex-direction: column;
    gap: 1px;
  }

  strong {
    color: var(--text-primary);
    font-size: 12px;
  }

  span {
    color: var(--text-tertiary);
    font-size: 10px;
  }
}

.detail-rows {
  display: flex;
  flex-direction: column;
  gap: 11px;
}

.detail-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
  font-size: 11px;

  span {
    flex: none;
    color: var(--text-tertiary);
  }

  strong {
    color: var(--text-primary);
    font-weight: 500;
    text-align: right;
    word-break: break-all;
  }
}

.detail-amount {
  padding: 13px;
  margin-bottom: 18px;
  background: var(--bg-soft);
  border-radius: 10px;

  > div {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 3px 0;
    font-size: 10px;

    span {
      color: var(--text-secondary);
    }

    strong {
      color: var(--text-secondary);
      font-weight: 500;
    }
  }

  &__total {
    padding-top: 9px !important;
    margin-top: 5px;
    border-top: 1px dashed var(--border-strong);

    span {
      color: var(--text-primary);
      font-weight: 500;
    }

    strong {
      color: var(--brand-color) !important;
      font-size: 16px;
      font-weight: 700 !important;
    }
  }
}

.receipt-btn {
  height: 38px;
  font-size: 11px;
}

:deep(.ant-drawer-body) {
  padding: 20px;
  background: var(--bg-card);
}

:deep(.ant-drawer-header) {
  background: var(--bg-card);
  border-bottom-color: var(--border-color);
}

.edit-order-btn {
  height: 36px;
  margin-bottom: 8px;
  font-size: 11px;
}

.action-cell {
  display: flex;
  align-items: center;
  gap: 1px;
}

.more-btn {
  width: 25px;
  height: 25px;
  color: var(--text-tertiary);

  &:hover {
    color: var(--brand-color);
    background: var(--bg-hover);
  }
}

.order-form {
  :deep(.ant-form-item-label > label) {
    color: var(--text-secondary);
    font-size: 11px;
  }

  &__meta {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 9px 12px;
    margin-bottom: 16px;
    font-size: 10px;
    background: var(--bg-soft);
    border: 1px solid var(--border-color);
    border-radius: 8px;

    span {
      color: var(--text-tertiary);
    }

    strong {
      color: var(--text-primary);
      font-family: 'SFMono-Regular', Consolas, monospace;
      font-size: 10px;
      font-weight: 500;
    }

    em {
      margin-left: auto;
      color: var(--text-tertiary);
      font-size: 9px;
      font-style: normal;
    }
  }

  &__grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0 14px;
  }
}

.more-btn {
  width: auto;
  padding: 0 3px;
  font-size: 10px;

  > .anticon {
    font-size: 9px;
  }
}

.delete-confirm {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 4px 0;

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
    font-size: 11px;
    line-height: 1.9;

    strong {
      color: var(--text-primary);
      font-family: 'SFMono-Regular', Consolas, monospace;
      font-size: 10px;
    }
  }
}

@media (max-width: 1200px) {
  .order-stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 900px) {
  .order-tabs {
    flex-wrap: wrap;

    &__search {
      width: 100%;
      margin-left: 0;
      padding-left: 0;
    }
  }
}

@media (max-width: 600px) {
  .order-form__grid {
    grid-template-columns: 1fr;
  }

  .order-form__meta {
    align-items: flex-start;
    flex-wrap: wrap;

    em {
      width: 100%;
      margin-left: 0;
    }
  }
}

@media (max-width: 600px) {
  .order-stats {
    grid-template-columns: 1fr;
    gap: 10px;
  }

  .order-tabs__search {
    :deep(.ant-input-affix-wrapper) {
      flex: 1;
      width: auto !important;
    }
  }
}
</style>
