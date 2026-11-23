<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { message, type TableProps } from 'ant-design-vue'
import {
  ClockCircleOutlined,
  DownloadOutlined,
  FileSearchOutlined,
  ReloadOutlined,
  SearchOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import { getOperationLogsApi } from '@/api/logs'
import type { LogQuery, OperationLogRecord } from '@/types'
import { downloadCsv } from '@/utils/export'
import { formatDateTime } from '@/utils/format'

defineOptions({ name: 'MonitorOperationLogs' })

const loading = ref(false)
const list = ref<OperationLogRecord[]>([])
const total = ref(0)

const query = reactive<LogQuery>({
  page: 1,
  pageSize: 10,
  keyword: '',
  status: '',
})

const columns: TableProps['columns'] = [
  { title: '操作人', key: 'operator', width: 150 },
  { title: '功能模块', dataIndex: 'module', key: 'module', width: 110 },
  { title: '操作类型', dataIndex: 'action', key: 'action', width: 120 },
  { title: '请求方式', dataIndex: 'method', key: 'method', width: 90 },
  { title: '请求路径', key: 'path', width: 230 },
  { title: 'IP 地址', dataIndex: 'ip', key: 'ip', width: 130 },
  { title: '耗时', dataIndex: 'duration', key: 'duration', width: 88, align: 'right' },
  { title: '状态', dataIndex: 'status', key: 'status', width: 86 },
  { title: '操作时间', dataIndex: 'createdAt', key: 'createdAt', width: 160 },
]

const methodColors: Record<string, string> = {
  GET: 'blue',
  POST: 'green',
  PUT: 'orange',
  DELETE: 'red',
}

const pagination = computed(() => ({
  current: query.page,
  pageSize: query.pageSize,
  total: total.value,
  showSizeChanger: true,
  showQuickJumper: true,
  pageSizeOptions: ['10', '20', '50'],
  showTotal: (count: number) => `共 ${count} 条操作记录`,
}))

async function loadLogs(): Promise<void> {
  loading.value = true
  try {
    const result = await getOperationLogsApi({ ...query, status: query.status || undefined })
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
    message.warning('当前没有可导出的操作日志')
    return
  }
  downloadCsv(
    `操作日志_${new Date().toLocaleDateString('sv-SE')}.csv`,
    ['操作人', '模块', '操作类型', '请求方式', '请求路径', 'IP', '耗时(ms)', '状态', '操作时间'],
    list.value.map((item) => [
      item.operator,
      item.module,
      item.action,
      item.method,
      item.path,
      item.ip,
      item.duration,
      item.status === 'success' ? '成功' : '失败',
      item.createdAt,
    ]),
  )
  message.success('操作日志已导出')
}

onMounted(loadLogs)
</script>

<template>
  <div class="page-container log-page">
    <PageHeader title="操作日志" description="审计后台关键操作行为，满足安全合规与问题追溯要求">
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

    <div class="audit-note">
      <span class="audit-note__icon"><FileSearchOutlined /></span>
      <div>
        <strong>全量操作审计</strong>
        <span>所有写操作均已记录操作人、请求路径与执行耗时，日志默认保留 180 天。</span>
      </div>
      <div class="audit-note__meta">
        <ClockCircleOutlined />
        实时记录
      </div>
    </div>

    <a-card :bordered="false" class="filter-card">
      <a-form layout="inline" class="filter-form" @submit.prevent="handleSearch">
        <a-form-item label="关键字">
          <a-input
            v-model:value="query.keyword"
            allow-clear
            placeholder="操作人 / 模块 / 请求路径"
            style="width: 260px"
            @press-enter="handleSearch"
          >
            <template #prefix><SearchOutlined class="filter-icon" /></template>
          </a-input>
        </a-form-item>
        <a-form-item label="执行状态">
          <a-select
            v-model:value="query.status"
            allow-clear
            placeholder="全部状态"
            style="width: 140px"
            :options="[
              { label: '执行成功', value: 'success' },
              { label: '执行失败', value: 'failed' },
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
          <h3>操作记录</h3>
          <p>按时间倒序展示后台操作流水</p>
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
        :scroll="{ x: 1260 }"
        @change="onTableChange"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'operator'">
            <div class="operator-cell">
              <span class="operator-cell__avatar">
                {{ String(record.operator).slice(-1) }}
              </span>
              <span>{{ record.operator }}</span>
            </div>
          </template>
          <template v-else-if="column.key === 'module'">
            <span class="module-text">{{ record.module }}</span>
          </template>
          <template v-else-if="column.key === 'method'">
            <a-tag :color="methodColors[record.method]">{{ record.method }}</a-tag>
          </template>
          <template v-else-if="column.key === 'path'">
            <code class="path-text">{{ record.path }}</code>
          </template>
          <template v-else-if="column.key === 'duration'">
            <span class="duration-text" :class="{ 'is-slow': record.duration > 300 }">
              {{ record.duration }} ms
            </span>
          </template>
          <template v-else-if="column.key === 'status'">
            <a-tag :color="record.status === 'success' ? 'success' : 'error'">
              {{ record.status === 'success' ? '成功' : '失败' }}
            </a-tag>
          </template>
          <template v-else-if="column.key === 'createdAt'">
            <span class="time-text">{{ formatDateTime(record.createdAt, 'YYYY-MM-DD HH:mm:ss') }}</span>
          </template>
        </template>
      </a-table>
    </a-card>
  </div>
</template>

<style scoped lang="less">
.audit-note {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 18px;
  background:
    radial-gradient(circle at 100% 50%, rgba(99, 102, 241, 0.1), transparent 42%),
    var(--bg-card);
  border: 1px solid color-mix(in srgb, var(--brand-color) 13%, var(--border-color));
  border-radius: 14px;
  box-shadow: var(--shadow-card);

  &__icon {
    display: inline-flex;
    width: 36px;
    height: 36px;
    flex: none;
    align-items: center;
    justify-content: center;
    color: var(--brand-color);
    font-size: 16px;
    background: color-mix(in srgb, var(--brand-color) 9%, transparent);
    border-radius: 10px;
  }

  > div:nth-child(2) {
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

  &__meta {
    display: flex;
    align-items: center;
    gap: 4px;
    color: #059669;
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

.operator-cell {
  display: flex;
  align-items: center;
  gap: 7px;
  color: var(--text-primary);
  font-size: 11px;

  &__avatar {
    display: inline-flex;
    width: 25px;
    height: 25px;
    flex: none;
    align-items: center;
    justify-content: center;
    color: var(--brand-color);
    font-size: 9px;
    font-weight: 600;
    background: color-mix(in srgb, var(--brand-color) 9%, transparent);
    border-radius: 7px;
  }
}

.module-text {
  color: var(--text-secondary);
  font-size: 10px;
}

.path-text {
  display: inline-block;
  max-width: 220px;
  overflow: hidden;
  padding: 2px 5px;
  color: var(--text-secondary);
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 8px;
  text-overflow: ellipsis;
  white-space: nowrap;
  background: var(--bg-soft);
  border-radius: 3px;
}

.duration-text {
  color: var(--text-secondary);
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 9px;
  font-variant-numeric: tabular-nums;

  &.is-slow {
    color: #f59e0b;
  }
}

.time-text {
  color: var(--text-tertiary);
  font-size: 9px;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

:deep(.ant-table-tbody > tr > td) {
  font-size: 11px;
}

:deep(.ant-tag) {
  font-size: 9px;
}

@media (max-width: 700px) {
  .audit-note {
    align-items: flex-start;

    &__meta {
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
