# 智能助手开发与排查

先用 mock 规则模式跑通服务，再接模型。Agent 的 mock 与前端 `axios-mock-adapter` 是两个独立概念：助手仍依赖真实 Express 和 MySQL，fetch 聊天也不会经过 Axios mock。

想亲手重建模块，先按 [二十四步开发加十二步部署手册](rebuild-workbook.md)逐步实现；本页用于现有项目的启动、联调和问题排查。

服务部署的逐项配置见 [Python 与 Nginx 说明](deployment.md)，数据库容器职责见 [Docker 说明](docker-explained.md)。

## 默认开发方式使用 Docker 后端

先启动根 compose.yaml 的完整新栈，再在宿主机执行 `npm run dev`。页面位于 5173，业务与助手请求都代理到 Docker 8080，使用新库。配置在 .env.development 的 DEV_API_PROXY_TARGET / DEV_AGENT_PROXY_TARGET，默认均为 `http://127.0.0.1:8080`；VITE_API_BASE_URL 仍为 `/api`。

修改代理地址后重启 Vite。宿主机的 Node/Python 进程不会因为本地前端启动而自动替代容器后端；需要调试本机后端时，显式将两个目标分别改为 3000 与 8000。切换数据库/JWT 后重新登录。

## 独立本机后端的启动与配置

在项目根目录执行。详细安装前置条件及环境配置见 [Agent README](../../agent-service/README.md) 和 [项目 README](../../README.md)。如果数据库已经有数据，不要重复执行重置命令。

```bash
# 首次安装
npm install
npm --prefix server install
python3 -m venv agent-service/.venv
agent-service/.venv/bin/pip install -r agent-service/requirements.txt
# 首次创建配置；已有配置则直接检查，勿覆盖
cp agent-service/.env.example agent-service/.env

npm run db:up
# 仅首次初始化空数据库，先阅读脚本说明
npm run server:db:init
```

分别在三个终端运行：

```bash
npm run server:dev
npm run agent:dev
npm run dev
```

登录有 `agent:use` 的账号后访问 `/agent`。前端环境设置 `VITE_USE_MOCK=false`，避免前端 mock 的登录令牌交给 Express 后校验失败；修改 Vite 环境变量后需重启前端。

| 配置 | 理解方式 |
| --- | --- |
| `EXPRESS_API_BASE` | Python 调用的业务接口，默认 `http://127.0.0.1:3000/api` |
| `DB_*` | Agent 默认与业务服务使用同一个 MySQL，启动自动创建四张 Agent 表 |
| `LLM_MODE` | mock 走规则；auto 有 Key 走真实模型、无 Key 走 mock；deepseek 无 Key 也回退 mock |
| `DEEPSEEK_API_KEY` / `BASE_URL` / `MODEL` | 实际完整变量为 `DEEPSEEK_API_KEY`、`DEEPSEEK_BASE_URL`、`DEEPSEEK_MODEL` |
| `AGENT_MAX_TOOL_ROUNDS` | 默认 4；mock 限制循环，LangChain 限制 executor 迭代 |
| `MAX_HISTORY_MESSAGES` | 默认 20；模型读取最近 N 条并恢复时间顺序，详情读取范围不变 |
| `GITHUB_REPO_URL` / `GITHUB_BRANCH` | 代码工具的远程仓库和分支，默认 QDmqf/chat-admin 的 main |
| `REPO_CACHE_DIR` / `REPO_CACHE_TTL_SECONDS` | 缓存目录及刷新周期，默认相对 Agent 目录和 300 秒 |

配置由 `pydantic-settings` 加载，进程内缓存；修改后重启 Agent。真实模型运行失败会返回错误，不会自动用规则答案冒充模型结果。`AGENT_PORT` 是配置/日志字段，npm 脚本显式指定了 `--port 8000`，更改端口还需同步启动命令与代理。

## 最小手动验收

以下是开发者联调步骤，不代表本次已执行真实业务操作。写入用例会产生实际数据，应使用开发账号和测试数据。

| 场景 | 操作 | 期望结果 |
| --- | --- | --- |
| 初次对话 | 查询当前的待支付订单 | 新建会话、工具进度、最终回复；刷新可恢复消息 |
| 继续追问 | 同一会话再次提问 | 复用 conversationId；留意规则模式和历史截断限制 |
| 日志查询 | 帮我排查最近的接口错误日志 | 调用日志工具，显示证据或真实无记录结果 |
| 订单预览 | 创建订单，客户 测试客户，手机号 13800000000，产品 测试产品，金额 99 | 显示待确认卡，确认前业务订单未新增 |
| 取消动作 | 点击取消 | 状态 cancelled，业务订单未新增 |
| 并发操作 | 同时确认同一动作，或一边确认一边取消 | 一个请求持锁执行，竞争请求提示正在处理；不重复业务写入 |
| 确认动作 | 重新生成预览并确认执行 | Express 新增测试订单，动作 confirmed，历史有结果提示 |
| 无助手权限 | 使用没有 agent:use 的账号 | 页面/API 拒绝访问 |
| 无工具权限 | 有助手权限但无订单权限 | meta 无对应工具，不能借助手访问订单 |
| 账号隔离 | 另一账号访问原会话 ID | 详情 404；聊天用 error 事件拒绝 |
| 停止与恢复 | 生成中停止，再刷新详情 | 连接中断；数据库可能已有记录，已发生的业务不回滚 |
| 代码查询 | 查询订单相关代码实现 | 首次下载快照；返回远程路径及行号，而非本地未提交改动 |

mock 只对固定关键词/格式路由，不能用它验证真实模型的工具选择或多轮理解。十五个工具均可注册到真实模型，但规则规划器不会自然语言触发每个工具的全部能力。

## 按现象定位代码

| 现象 | 优先检查 | 原因或处理方向 |
| --- | --- | --- |
| 页面没有入口或 403 | routes、路由守卫、用户权限、`auth.py` | agent:use 与各业务权限分开 |
| 401 | 登录令牌、Express `/auth/profile`、前端是否使用 mock 登录 | Python 复用 Express 身份，fetch 不走 Axios 拦截器 |
| Agent 启动失败 | 数据库连接、DB 配置、依赖版本、8000 端口 | 启动先连库并建表，失败时不会提供 API |
| 健康 ok 但查询失败 | Express 服务、`EXPRESS_API_BASE`、JWT、具体业务权限 | health 处理函数不检查所有上游 |
| 工具报连接/超时错误 | `express_client._request` | 统一为 UpstreamError；实际 HTTP 映射取决于发生在鉴权、工具还是 SSE 阶段 |
| 回复不逐 token 出现 | `langchain_agent.stream` 与 `_chunks` | 当前是完整答案落库后展示分片 |
| 卡片失败后仍显示 pending | 确认接口响应、刷新当前会话 | API 失败不返回更新后的卡片，前端 catch 不自动同步详情 |
| 确认提示正在处理 | `actions._action_lock`、`Database.named_lock` | 另一请求持有同一动作的 MySQL 命名锁，稍后刷新状态；无需再次生成动作 |
| 确认报错却可能已有业务数据 | 先查订单/角色及 Agent 状态 | 业务写入与动作状态保存没有跨服务事务，先核对再决定是否重试 |
| 新改的代码查不到 | `repo_search.ensure_repo`、远程分支与缓存 | 工具只查远程快照，TTL 刷新也需有下一次工具访问 |
| 长会话缺少更早内容 | `MAX_HISTORY_MESSAGES` 与 `store.list_messages` | 当前模型只读取最近 N 条；窗口外的早期内容不会自动带入 |
| 刷新后没有工具步骤 | `conversation_detail` | 当前只返回消息与动作，工具原始记录在独立表 |

## 新增能力时的修改位置

这是后续开发路线，本次没有新增工具或改变接口。

新增只读业务工具：先确认 Express 已有接口与权限，再增加 `ExpressClient` 方法、工具 handler 与 `TOOLS` 注册项。真实模型通过注册表自动取得工具；规则模式还需在 `llm.py` 补关键词路由和摘要。若要界面展示友好名称，应同步两个编排文件的 `_tool_label`。校验有权限、无权限、参数错误及上游失败。

新增写入能力：必须采用 preview 工具保存动作，再在 `execute_pending_action` 中添加类型分发和确认权限，补 `actions.py` 结果提示以及前端 `AgentActionType`、结果文案。先明确并发、幂等、超时与状态恢复策略。不能把业务写入直接放进模型可自动调用的 handler。

修改 SSE 字段：同步两个后端分支、`src/api/agent.ts`、页面 `handleEvent` 和相关类型。新增状态还要确认数据库 ENUM、前端状态文案及旧数据兼容。

## 本地检查命令

```bash
npm run type-check
npm run build
# 历史窗口与动作竞争回归：内存 SQL 和锁替身，不连接业务数据库或模型 API
PYTHONPATH=agent-service agent-service/.venv/bin/python -m unittest discover -s agent-service/tests -v
# 可选：真实 MySQL 验证跨进程互斥、任务取消释放和独立连接；只获取临时命名锁
PYTHONPATH=agent-service AGENT_TEST_MYSQL_LOCKS=1 agent-service/.venv/bin/python -m unittest discover -s agent-service/tests -p test_mysql_locks.py -v
# Python 只做语法检查，不启动服务，不写数据库
PYTHONPYCACHEPREFIX=/tmp/chat-admin-agent-pycache agent-service/.venv/bin/python -m compileall -q agent-service/app
```

MySQL 命名锁只在同一 MySQL 实例内共享；所有 Agent worker 应连接同一实例。锁连接独立于业务连接池，需在数据库连接预算中考虑并发确认数。该锁不替代跨服务业务幂等：连接丢失、进程崩溃或业务成功但状态保存失败时，仍应先核对业务结果再重试。

正式联调需要独立启动依赖和登录账号。注释整理不需要新建业务测试数据，也不需要运行清空 Agent 数据的脚本。
