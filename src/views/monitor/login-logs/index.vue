<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { message, type TableProps } from 'ant-design-vue'
import {
  DownloadOutlined,
  LockOutlined,
  ReloadOutlined,
  SearchOutlined,
  SafetyCertificateOutlined,
  WarningOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import { getLoginLogsApi } from '@/api/logs'
import type { LoginLogRecord, LogQuery } from '@/types'
import { downloadCsv } from '@/utils/export'
import { formatDateTime } from '@/utils/format'

defineOptions({ name: 'MonitorLoginLogs' })

const loading = ref(false)
const list = ref<LoginLogRecord[]>([])
const total = ref(0)

const query = reactive<LogQuery>({
  page: 1,
  pageSize: 10,
  keyword: '',
  status: '',
})

const columns: TableProps['columns'] = [
  { title: '登录用户', key: 'username', width: 180 },
  { title: 'IP 地址', dataIndex: 'ip', key: 'ip', width: 145 },
  { title: '登录地点', dataIndex: 'location', key: 'location', width: 130 },
  { title: '浏览器', dataIndex: 'browser', key: 'browser', width: 120 },
  { title: '操作系统', dataIndex: 'os', key: 'os', width: 120 },
  { title: '状态', dataIndex: 'status', key: 'status', width: 92 },
  { title: '登录时间', dataIndex: 'createdAt', key: 'createdAt', width: 160 },
  { title: '说明', dataIndex: 'message', key: 'message', width: 170 },
]

const pagination = computed(() => ({
  current: query.page,
  pageSize: query.pageSize,
  total: total.value,
  showSizeChanger: true,
  showQuickJumper: true,
  pageSizeOptions: ['10', '20', '50'],
  showTotal: (count: number) => `共 ${count} 条日志`,
}))

async function loadLogs(): Promise<void> {
  loading.value = true
  try {
    const result = await getLoginLogsApi({ ...query, status: query.status || undefined })
    list.value = result.list
    total.value = result.total
  } finally {
    loading.value = false
  }
}

function handleSearch(): void {
  query.page = 1
  loadLogs()
}

function resetFilters(): void {
  query.keyword = ''
  query.status = ''
  query.page = 1
  loadLogs()
}

function onTableChange(pageInfo: { current?: number; pageSize?: number }): void {
  query.page = pageInfo.current || 1
  query.pageSize = pageInfo.pageSize || 10
  loadLogs()
}

function exportLogs(): void {
  if (!list.value.length) {
    message.warning('当前没有可导出的登录日志')
    return
  }
  downloadCsv(
    `登录日志_${new Date().toLocaleDateString('sv-SE')}.csv`,
    ['用户', 'IP', '地点', '浏览器', '操作系统', '状态', '时间', '说明'],
    list.value.map((item) => [
      item.username,
      item.ip,
      item.location,
      item.browser,
      item.os,
      item.status === 'success' ? '成功' : '失败',
      item.createdAt,
      item.message,
    ]),
  )
  message.success('登录日志已导出')
}

onMounted(loadLogs)
</script>

<template>
  <div class="page-container log-page">
    <PageHeader title="登录日志" description="追踪账号登录记录，及时发现异常访问与安全风险">
      <template #actions>
        <a-button @click="exportLogs">
          <DownloadOutlined />
          导出日志
        </a-button>
        <a-button type="primary" @click="loadLogs">
          <ReloadOutlined />
          刷新
        </a-button>
      </template>
    </PageHeader>

    <div class="security-banner">
      <span class="security-banner__icon"><SafetyCertificateOutlined /></span>
      <div>
        <strong>账号安全防护已开启</strong>
        <span>系统会记录每一次登录行为，连续 5 次密码错误将自动锁定账号 30 分钟。</span>
      </div>
      <a-tag color="success">安全运行中</a-tag>
    </div>

    <a-card :bordered="false" class="filter-card">
      <a-form layout="inline" class="filter-form" @submit.prevent="handleSearch">
        <a-form-item label="关键字">
          <a-input
            v-model:value="query.keyword"
            allow-clear
            placeholder="账号 / IP / 登录地点"
            style="width: 240px"
            @press-enter="handleSearch"
          >
            <template #prefix><SearchOutlined class="filter-icon" /></template>
          </a-input>
        </a-form-item>
        <a-form-item label="登录状态">
          <a-select
            v-model:value="query.status"
            allow-clear
            placeholder="全部状态"
            style="width: 140px"
            :options="[
              { label: '登录成功', value: 'success' },
              { label: '登录失败', value: 'failed' },
            ]"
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

    <a-card :bordered="false" class="log-card">
      <div class="log-card__head">
        <div>
          <h3>登录记录</h3>
          <p>最近 90 天的账号登录明细</p>
        </div>
        <span class="log-card__total">共 {{ total }} 条记录</span>
      </div>

      <a-table
        :columns="columns"
        :data-source="list"
        :loading="loading"
        :pagination="pagination"
        row-key="id"
        size="middle"
        :scroll="{ x: 1150 }"
        @change="onTableChange"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'username'">
            <div class="log-user">
              <span class="log-user__icon"><LockOutlined /></span>
              <div>
                <strong>{{ record.username }}</strong>
                <span>{{ record.status === 'success' ? '安全登录' : '登录异常' }}</span>
              </div>
            </div>
          </template>
          <template v-else-if="column.key === 'ip'">
            <code class="ip-text">{{ record.ip }}</code>
          </template>
          <template v-else-if="column.key === 'status'">
            <a-tag :color="record.status === 'success' ? 'success' : 'error'">
              <WarningOutlined v-if="record.status === 'failed'" />
              {{ record.status === 'success' ? '成功' : '失败' }}
            </a-tag>
          </template>
          <template v-else-if="column.key === 'createdAt'">
            <span class="time-text">{{ formatDateTime(record.createdAt, 'YYYY-MM-DD HH:mm:ss') }}</span>
          </template>
          <template v-else-if="column.key === 'message'">
            <span :class="record.status === 'success' ? 'message-text' : 'message-text is-error'">
              {{ record.message }}
            </span>
          </template>
        </template>
      </a-table>
    </a-card>
  </div>
</template>

<style scoped lang="less">
.security-banner {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 18px;
  background:
    radial-gradient(circle at 100% 50%, rgba(16, 185, 129, 0.12), transparent 40%),
    var(--bg-card);
  border: 1px solid color-mix(in srgb, #10b981 16%, var(--border-color));
  border-radius: 14px;
  box-shadow: var(--shadow-card);

  &__icon {
    display: inline-flex;
    width: 36px;
    height: 36px;
    flex: none;
    align-items: center;
    justify-content: center;
    color: #059669;
    font-size: 16px;
    background: rgba(16, 185, 129, 0.1);
    border-radius: 10px;
  }

  > div {
    display: flex;
    flex: 1;
    flex-direction: column;
    gap: 1px;
  }

  strong {
    color: var(--text-primary);
    font-size: 11px;
    font-weight: 600;
  }

  span {
    color: var(--text-tertiary);
    font-size: 9px;
  }

  :deep(.ant-tag) {
    margin: 0;
    font-size: 9px;
  }
}

.filter-card,
.log-card {
  .card-surface();

  :deep(.ant-card-body) {
    padding: 16px 18px;
  }
}

.filter-form {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;

  :deep(.ant-form-item) {
    margin-right: 8px;
    margin-bottom: 0;
  }

  :deep(.ant-form-item-label > label) {
    color: var(--text-secondary);
    font-size: 11px;
  }

  &__actions {
    margin-left: auto;

    :deep(.ant-form-item-control-input-content) {
      display: flex;
      gap: 8px;
    }
  }
}

.filter-icon {
  color: var(--text-tertiary);
}

.log-card {
  :deep(.ant-card-body) {
    padding: 0 18px 18px;
  }

  &__head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 12px;
    padding: 16px 0 13px;

    h3 {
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

  &__total {
    padding-top: 3px;
    color: var(--text-tertiary);
    font-size: 9px;
  }
}

.log-user {
  display: flex;
  align-items: center;
  gap: 8px;

  &__icon {
    display: inline-flex;
    width: 28px;
    height: 28px;
    flex: none;
    align-items: center;
    justify-content: center;
    color: var(--text-secondary);
    font-size: 11px;
    background: var(--bg-soft);
    border: 1px solid var(--border-color);
    border-radius: 7px;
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

  span {
    color: var(--text-tertiary);
    font-size: 8px;
  }
}

.ip-text {
  padding: 2px 6px;
  color: var(--text-secondary);
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 9px;
  background: var(--bg-soft);
  border-radius: 4px;
}

.time-text {
  color: var(--text-tertiary);
  font-size: 9px;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.message-text {
  color: var(--text-secondary);
  font-size: 9px;

  &.is-error {
    color: var(--danger-color);
  }
}

:deep(.ant-table-tbody > tr > td) {
  font-size: 11px;
}

:deep(.ant-tag) {
  font-size: 9px;
}

@media (max-width: 700px) {
  .security-banner {
    align-items: flex-start;

    :deep(.ant-tag) {
      display: none;
    }
  }

  .filter-form {
    :deep(.ant-form-item) {
      width: 100%;
      margin-right: 0;
    }

    :deep(.ant-input-affix-wrapper),
    :deep(.ant-select) {
      width: 100% !important;
    }

    &__actions {
      margin-left: 0;
    }
  }
}
</style>
