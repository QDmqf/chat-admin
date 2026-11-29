# 助手能力目录及具体处理函数。TOOLS 把名称、用途、参数、所需权限和 Python 函数绑定起来。
# 模型只能提出调用哪个已注册工具；服务端校验后才执行 handler，不能让模型直接运行任意代码。
# preview 开头的函数只保存待确认动作，真正写业务在 execute_pending_action。
# 新手阅读配套：docs/agent/python-reading.md 与 backend-walkthrough.md。

import json
import re
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Dict, List, Optional, Set

from .auth import AgentPrincipal
from .express_client import UpstreamError, express
from .repo_search import RepoError, repo_search
from .store import action_record, create_action

ORDER_STATUS_LABELS = {
    "paid": "已支付",
    "pending": "待支付",
    "refunding": "退款中",
    "closed": "已关闭",
}
PAY_METHODS = ["微信支付", "支付宝", "银行卡", "余额支付"]
CHANNELS = ["官网自助", "销售直签", "代理商", "小程序"]


class ToolError(Exception):
    pass


# 每次调用携带用户身份、会话及追踪 ID；JWT 只用于请求 Express，不作为模型参数暴露。
# 将身份、会话 ID 和追踪 ID 打包，省去每个工具单独传三个参数。
@dataclass
class ToolContext:
    principal: AgentPrincipal
    conversation_id: int
    trace_id: str


Handler = Callable[[Dict[str, Any], ToolContext], Awaitable[Dict[str, Any]]]


# 注册项把模型可见描述/参数 schema 与服务端权限、handler 绑定在一起。
# 一项能力的配置对象。parameters 告诉模型应提供哪些参数；handler 是真正执行的 Python 函数。
# permission 由服务端检查；kind=write 在本项目表示生成写预览，不代表自动写业务。
@dataclass
class Tool:
    name: str
    description: str
    parameters: Dict[str, Any]
    permission: str
    handler: Handler
    kind: str = "read"

    # 将内部 Tool 对象转换成模型可识别的 function 定义，只包含名称、描述与参数 schema。
    def definition(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


# 生成 JSON Schema 参数说明，required 指明必填字段；实际业务约束仍由 handler/Express 校验。
def _schema(properties: Dict[str, Any], required: Optional[List[str]] = None) -> Dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": required or [],
        "additionalProperties": False,
    }


# 从参数字典取文本，处理缺省/None/空白和长度；required=True 时缺值抛 ToolError。
def _str_arg(
    args: Dict[str, Any],
    key: str,
    *,
    required: bool = False,
    default: str = "",
    max_length: int = 160,
) -> str:
    value = args.get(key, default)
    if value is None:
        value = default
    if not isinstance(value, str):
        value = str(value)
    value = value.strip()
    if required and not value:
        raise ToolError(f"缺少参数：{key}")
    return value[:max_length]


# 把 ID 或条数转换成整数，并校验最低值；返回 None 表示可选参数未提供。
def _int_arg(args: Dict[str, Any], key: str, *, required: bool = False, minimum: int = 1) -> Optional[int]:
    value = args.get(key)
    if value in (None, ""):
        if required:
            raise ToolError(f"缺少参数：{key}")
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ToolError(f"参数 {key} 必须是整数")
    if number < minimum:
        raise ToolError(f"参数 {key} 必须大于等于 {minimum}")
    return number


# 将金额文本转成数字，支持逗号和人民币符号，保留两位小数。
def _float_arg(args: Dict[str, Any], key: str, *, required: bool = False) -> Optional[float]:
    value = args.get(key)
    if value in (None, ""):
        if required:
            raise ToolError(f"缺少参数：{key}")
        return None
    try:
        number = float(str(value).replace(",", "").replace("¥", "").strip())
    except (TypeError, ValueError):
        raise ToolError(f"参数 {key} 必须是数字")
    return round(number, 2)


# 为列表查询补默认条数，并限制最多 20；它不保证 handler 最终一定返回这么多记录。
def _page_size(args: Dict[str, Any], default: int = 10) -> int:
    value = _int_arg(args, "pageSize", minimum=1) or default
    return min(value, 20)


def _no_upstream(call: Awaitable[Any]) -> Awaitable[Any]:
    return call


# 查询适配层：限制返回数量和堆栈长度，避免把整个日志库放进模型上下文。
# 输入关键词、traceId、状态码等筛选条件；调用 Express 并精简日志字段及堆栈。
# 返回 total 和 logs，total 是匹配总数，不是当前展示条数。
async def search_error_logs(args: Dict[str, Any], ctx: ToolContext) -> Dict[str, Any]:
    params = {
        "keyword": _str_arg(args, "keyword", max_length=120),
        "traceId": _str_arg(args, "traceId", max_length=64),
        "statusCode": _str_arg(args, "statusCode", max_length=3),
        "pageSize": _page_size(args),
    }
    data = await express.error_logs(ctx.principal.token, params, ctx.trace_id)
    logs = []
    for item in (data or {}).get("list", [])[:12]:
        logs.append(
            {
                "id": item.get("id"),
                "traceId": item.get("traceId"),
                "username": item.get("username"),
                "method": item.get("method"),
                "path": item.get("path"),
                "statusCode": item.get("statusCode"),
                "message": item.get("message"),
                "errorStack": (item.get("errorStack") or "")[:1800],
                "createdAt": item.get("createdAt"),
            }
        )
    return {"total": int((data or {}).get("total") or 0), "logs": logs}


# 查询业务操作审计，返回操作者、模块、动作、请求路径、结果和追踪标识等证据。
async def search_operation_logs(args: Dict[str, Any], ctx: ToolContext) -> Dict[str, Any]:
    params = {
        "keyword": _str_arg(args, "keyword", max_length=120),
        "traceId": _str_arg(args, "traceId", max_length=64),
        "userId": _str_arg(args, "userId", max_length=20),
        "status": _str_arg(args, "status", max_length=16),
        "pageSize": _page_size(args),
    }
    data = await express.operation_logs(ctx.principal.token, params, ctx.trace_id)
    logs = []
    for item in (data or {}).get("list", [])[:12]:
        logs.append(
            {
                "id": item.get("id"),
                "traceId": item.get("traceId"),
                "username": item.get("operator"),
                "module": item.get("module"),
                "action": item.get("action"),
                "method": item.get("method"),
                "path": item.get("path"),
                "status": item.get("status"),
                "message": item.get("message"),
                "ip": item.get("ip"),
                "createdAt": item.get("createdAt"),
            }
        )
    return {"total": int((data or {}).get("total") or 0), "logs": logs}


# 查询登录行为，能按失败状态筛选；这里不会重新执行登录或修改账号。
async def search_login_logs(args: Dict[str, Any], ctx: ToolContext) -> Dict[str, Any]:
    params = {
        "keyword": _str_arg(args, "keyword", max_length=120),
        "status": _str_arg(args, "status", max_length=16),
        "pageSize": _page_size(args),
    }
    data = await express.login_logs(ctx.principal.token, params, ctx.trace_id)
    logs = []
    for item in (data or {}).get("list", [])[:12]:
        logs.append(
            {
                "id": item.get("id"),
                "username": item.get("username"),
                "ip": item.get("ip"),
                "location": item.get("location"),
                "browser": item.get("browser"),
                "os": item.get("os"),
                "status": item.get("status"),
                "createdAt": item.get("createdAt"),
            }
        )
    return {"total": int((data or {}).get("total") or 0), "logs": logs}


# args.traceId 是被诊断的链路；ctx.trace_id 是本次查询请求链路，两者用途不同。
# 使用同一个被诊断 traceId 查错误日志和操作日志，将结果合并为证据对象。
async def diagnose_trace(args: Dict[str, Any], ctx: ToolContext) -> Dict[str, Any]:
    trace_id = _str_arg(args, "traceId", required=True, max_length=64)
    error_data = await express.error_logs(
        ctx.principal.token,
        {"traceId": trace_id, "pageSize": 5},
        ctx.trace_id,
    )
    operation_data = await express.operation_logs(
        ctx.principal.token,
        {"traceId": trace_id, "pageSize": 10},
        ctx.trace_id,
    )
    errors = (error_data or {}).get("list", [])
    operations = (operation_data or {}).get("list", [])
    return {
        "traceId": trace_id,
        "errorCount": len(errors),
        "error": errors[0] if errors else None,
        "operations": operations,
        "evidence": [
            f"trace_id={trace_id}",
            f"error_logs={len(errors)} 条",
            f"operation_logs={len(operations)} 条",
        ],
    }


# 订单等查询复用 Express 的筛选、权限与数据序列化，不直接访问业务表。
# 将模型参数映射为 Express 查询条件，返回 total 和 orders；不在 Python 里直接执行订单 SQL。
async def search_orders(args: Dict[str, Any], ctx: ToolContext) -> Dict[str, Any]:
    params = {
        "keyword": _str_arg(args, "keyword", max_length=100),
        "status": _str_arg(args, "status", max_length=20),
        "pageSize": _page_size(args),
    }
    data = await express.list_orders(ctx.principal.token, params, ctx.trace_id)
    return {
        "total": int((data or {}).get("total") or 0),
        "orders": (data or {}).get("list", [])[:12],
    }


# 要求 orderId 为正整数，读取单个订单，返回 {order: 订单对象}。
async def get_order(args: Dict[str, Any], ctx: ToolContext) -> Dict[str, Any]:
    order_id = _int_arg(args, "orderId", required=True)
    return {"order": await express.get_order(ctx.principal.token, int(order_id), ctx.trace_id)}


# 按关键词、状态、角色或部门查用户；数据边界仍取决于 Express 的权限与接口规则。
async def search_users(args: Dict[str, Any], ctx: ToolContext) -> Dict[str, Any]:
    params = {
        "keyword": _str_arg(args, "keyword", max_length=100),
        "status": _str_arg(args, "status", max_length=16),
        "roleCode": _str_arg(args, "roleCode", max_length=32),
        "department": _str_arg(args, "department", max_length=64),
        "pageSize": _page_size(args),
    }
    data = await express.list_users(ctx.principal.token, params, ctx.trace_id)
    return {
        "total": int((data or {}).get("total") or 0),
        "users": (data or {}).get("list", [])[:12],
    }


# 要求 userId 为正整数，读取用户详情；不要把它与当前登录用户 principal.id 混淆。
async def get_user(args: Dict[str, Any], ctx: ToolContext) -> Dict[str, Any]:
    user_id = _int_arg(args, "userId", required=True)
    return {"user": await express.get_user(ctx.principal.token, int(user_id), ctx.trace_id)}


# 查询角色列表并保留名称、code、成员数和权限，供解释或权限预览使用。
async def list_roles(args: Dict[str, Any], ctx: ToolContext) -> Dict[str, Any]:
    roles = await express.list_roles(ctx.principal.token, ctx.trace_id)
    return {
        "roles": [
            {
                "id": role.get("id"),
                "name": role.get("name"),
                "code": role.get("code"),
                "description": role.get("description"),
                "memberCount": role.get("memberCount"),
                "status": role.get("status"),
                "permissions": role.get("permissions") or [],
            }
            for role in roles
        ]
    }


# 读取有效权限树，为角色创建/授权提供可用权限码。
async def get_permissions(args: Dict[str, Any], ctx: ToolContext) -> Dict[str, Any]:
    tree = await express.permission_tree(ctx.principal.token, ctx.trace_id)
    return {"permissions": tree}


# 仓库来源由服务配置固定；搜索实现只读取远程下载的缓存，不检索开发工作区。
# 校验搜索文本和结果上限后委托 repo_search；本函数不直接遍历开发目录。
async def search_repo_code(args: Dict[str, Any], ctx: ToolContext) -> Dict[str, Any]:
    query = _str_arg(args, "query", required=True, max_length=200)
    limit = min(_int_arg(args, "limit", minimum=1) or 8, 12)
    return await repo_search.search_code(query, limit=limit)


# 校验路径与行号后委托 repo_search.read_file；startLine/endLine 是面向人的 1 起始行号。
async def read_repo_file(args: Dict[str, Any], ctx: ToolContext) -> Dict[str, Any]:
    path = _str_arg(args, "path", required=True, max_length=300)
    start_line = _int_arg(args, "startLine", minimum=1) or 1
    end_line = _int_arg(args, "endLine", minimum=start_line) if args.get("endLine") else None
    return await repo_search.read_file(path, start_line=start_line, end_line=end_line)


# 递归遍历权限树，把叶子节点的权限码映射为中文标题，便于校验并显示预览。
async def _permission_titles(token: str, trace_id: str) -> Dict[str, str]:
    tree = await express.permission_tree(token, trace_id)
    titles: Dict[str, str] = {}

    def walk(nodes: List[Dict[str, Any]]) -> None:
        for node in nodes:
            children = node.get("children") or []
            if not children:
                titles[str(node.get("key"))] = str(node.get("title") or node.get("key"))
            walk(children)

    walk(tree)
    return titles


# 写预览第一步：校验字段并存入 Agent 动作表；这里不调用 express.create_order。
# 从 args 提取并校验客户、手机号、产品、金额与枚举，再组装 payload 和 preview。
# 调用 create_action 保存 Agent 动作，返回 pending_confirmation；不会调用 Express 创建订单。
async def preview_create_order(args: Dict[str, Any], ctx: ToolContext) -> Dict[str, Any]:
    customer = _str_arg(args, "customer", required=True, max_length=50)
    phone = _str_arg(args, "phone", required=True, max_length=11)
    if not re.match(r"^1[3-9]\d{9}$", phone):
        raise ToolError("手机号格式不正确，需要 11 位中国大陆手机号")
    product = _str_arg(args, "product", required=True, max_length=100)
    amount = _float_arg(args, "amount", required=True)
    if amount is None or amount <= 0:
        raise ToolError("订单金额必须大于 0")
    status = _str_arg(args, "status", default="pending", max_length=20)
    if status not in ORDER_STATUS_LABELS:
        raise ToolError("订单状态必须是 paid、pending、refunding 或 closed")
    pay_method = _str_arg(args, "payMethod", default="微信支付", max_length=20)
    if pay_method not in PAY_METHODS:
        raise ToolError(f"支付方式必须是：{'、'.join(PAY_METHODS)}")
    channel = _str_arg(args, "channel", default="官网自助", max_length=20)
    if channel not in CHANNELS:
        raise ToolError(f"来源渠道必须是：{'、'.join(CHANNELS)}")

    # 参数已规范化，下面分开组装执行字段 payload 与展示字段 preview。
    payload = {
        "customer": customer,
        "phone": phone,
        "product": product,
        "amount": amount,
        "status": status,
        "payMethod": pay_method,
        "channel": channel,
    }
    # 只把动作存入 Agent 表，返回 action.id 供之后的确认 URL 使用。
    action = await create_action(
        ctx.conversation_id,
        ctx.principal.id,
        "create_order",
        f"创建订单：{customer} / {product}",
        payload,
        {
            "type": "create_order",
            "title": "待创建订单",
            "fields": [
                {"label": "客户", "value": customer},
                {"label": "手机号", "value": phone},
                {"label": "产品", "value": product},
                {"label": "金额", "value": f"¥{amount:,.2f}"},
                {"label": "状态", "value": ORDER_STATUS_LABELS[status]},
                {"label": "支付方式", "value": pay_method},
                {"label": "来源渠道", "value": channel},
            ],
            "notice": "确认后 Agent 将调用 Express 创建正式订单，并写入操作日志。",
        },
    )
    return {
        "status": "pending_confirmation",
        "action": action,
        "message": "已生成订单预览，请用户确认后再执行。",
    }


# 创建角色预览还需读取现有角色和权限树，检查 code 唯一性与权限标识有效性。
# 校验角色字段、现有 code 与权限码，再生成角色创建预览。
# 预览时的唯一性检查不能取代最终 Express/数据库的校验。
async def preview_create_role(args: Dict[str, Any], ctx: ToolContext) -> Dict[str, Any]:
    name = _str_arg(args, "name", required=True, max_length=50)
    code = _str_arg(args, "code", required=True, max_length=20).lower()
    if not re.match(r"^[a-z][a-z0-9_]{2,19}$", code):
        raise ToolError("角色标识必须为 3-20 位小写字母、数字或下划线，且以字母开头")
    description = _str_arg(args, "description", required=True, max_length=255)
    color = _str_arg(args, "color", default="#6366f1", max_length=7)
    if not re.match(r"^#[0-9a-fA-F]{6}$", color):
        raise ToolError("角色颜色必须是 #RRGGBB 格式")
    permissions = args.get("permissions") or ["profile:view"]
    if not isinstance(permissions, list):
        raise ToolError("permissions 必须是权限标识数组")
    permissions = list(dict.fromkeys(str(item) for item in permissions))
    roles = await express.list_roles(ctx.principal.token, ctx.trace_id)
    if any(role.get("code") == code for role in roles):
        raise ToolError(f"角色标识 {code} 已存在")
    titles = await _permission_titles(ctx.principal.token, ctx.trace_id)
    invalid = [code_item for code_item in permissions if code_item not in titles]
    if invalid:
        raise ToolError(f"包含无效权限标识：{', '.join(invalid)}")
    payload = {
        "name": name,
        "code": code,
        "description": description,
        "color": color,
        "status": "active",
        "permissions": permissions,
    }
    action = await create_action(
        ctx.conversation_id,
        ctx.principal.id,
        "create_role",
        f"创建角色：{name}",
        payload,
        {
            "type": "create_role",
            "title": "待创建角色",
            "fields": [
                {"label": "名称", "value": name},
                {"label": "标识", "value": code},
                {"label": "说明", "value": description},
                {
                    "label": "权限",
                    "value": "、".join(f"{item}（{titles[item]}）" for item in permissions),
                },
            ],
            "notice": "确认后 Agent 将调用 Express 创建角色，并为角色绑定权限。",
        },
    )
    return {
        "status": "pending_confirmation",
        "action": action,
        "message": "已生成角色预览，请用户确认后再执行。",
    }


# 这是替换完整权限集合，不能理解成增量添加；admin 角色禁止修改。
# 读取目标角色和权限树，禁止改 admin，将“原权限/新权限”都放进预览。
# permissions 是最终完整列表，空列表可能请求清空，而不是“维持现有权限”。
async def preview_set_role_permissions(args: Dict[str, Any], ctx: ToolContext) -> Dict[str, Any]:
    role_id = _int_arg(args, "roleId", required=True)
    permissions = args.get("permissions")
    if not isinstance(permissions, list):
        raise ToolError("permissions 必须是权限标识数组")
    permissions = list(dict.fromkeys(str(item) for item in permissions))
    roles = await express.list_roles(ctx.principal.token, ctx.trace_id)
    role = next((item for item in roles if int(item.get("id") or 0) == int(role_id)), None)
    if not role:
        raise ToolError(f"角色 {role_id} 不存在或当前账号无权查看")
    if role.get("code") == "admin":
        raise ToolError("超级管理员角色权限不可修改")
    titles = await _permission_titles(ctx.principal.token, ctx.trace_id)
    invalid = [item for item in permissions if item not in titles]
    if invalid:
        raise ToolError(f"包含无效权限标识：{', '.join(invalid)}")
    payload = {
        "roleId": int(role_id),
        "roleName": role.get("name") or "",
        "roleCode": role.get("code") or "",
        "permissions": permissions,
    }
    action = await create_action(
        ctx.conversation_id,
        ctx.principal.id,
        "set_role_permissions",
        f"调整角色权限：{role.get('name')}",
        payload,
        {
            "type": "set_role_permissions",
            "title": "待调整角色权限",
            "fields": [
                {"label": "角色", "value": f"{role.get('name')}（{role.get('code')}）"},
                {
                    "label": "当前权限",
                    "value": "、".join(role.get("permissions") or []) or "无",
                },
                {
                    "label": "调整后权限",
                    "value": "、".join(f"{item}（{titles[item]}）" for item in permissions) or "无",
                },
            ],
            "notice": "确认后 Agent 将调用 Express 替换该角色的权限集合。",
        },
    )
    return {
        "status": "pending_confirmation",
        "action": action,
        "message": "已生成权限调整预览，请用户确认后再执行。",
    }


# 只是构造 Tool 对象的简写，注册表调用它时不会执行对应 handler。
def _tool(
    name: str,
    description: str,
    parameters: Dict[str, Any],
    permission: str,
    handler: Handler,
    kind: str = "read",
) -> Tool:
    return Tool(name, description, parameters, permission, handler, kind)


# 工具总注册表。新增工具需同时提供 schema、权限与 handler；kind=write 表示预览工具。
TOOLS: Dict[str, Tool] = {
    "search_error_logs": _tool(
        "search_error_logs",
        "查询 Express 记录的业务异常日志，可按关键词、traceId、HTTP 状态码筛选。用于定位 4xx/5xx 错误。返回证据列表。",
        _schema(
            {
                "keyword": {"type": "string", "description": "错误信息、路径、用户名或 trace_id 关键词"},
                "traceId": {"type": "string", "description": "精确 trace_id"},
                "statusCode": {"type": "string", "description": "HTTP 状态码，例如 500"},
                "pageSize": {"type": "integer", "minimum": 1, "maximum": 20},
            }
        ),
        "monitor:log:list",
        search_error_logs,
    ),
    "search_operation_logs": _tool(
        "search_operation_logs",
        "查询操作审计日志，可按关键词、trace_id、用户、成功/失败筛选。用于还原用户操作链路。",
        _schema(
            {
                "keyword": {"type": "string", "description": "模块、动作、路径、IP、消息关键词"},
                "traceId": {"type": "string", "description": "精确 trace_id"},
                "userId": {"type": "string", "description": "操作人 ID"},
                "status": {"type": "string", "enum": ["success", "failed"]},
                "pageSize": {"type": "integer", "minimum": 1, "maximum": 20},
            }
        ),
        "monitor:log:list",
        search_operation_logs,
    ),
    "search_login_logs": _tool(
        "search_login_logs",
        "查询登录日志，用于排查登录失败、IP 与设备异常。",
        _schema(
            {
                "keyword": {"type": "string", "description": "用户名、IP、地点、浏览器关键词"},
                "status": {"type": "string", "enum": ["success", "failed"]},
                "pageSize": {"type": "integer", "minimum": 1, "maximum": 20},
            }
        ),
        "monitor:log:list",
        search_login_logs,
    ),
    "diagnose_trace": _tool(
        "diagnose_trace",
        "按 trace_id 联合查询错误日志与操作日志，返回一次请求的完整诊断证据。优先用这个工具定位具体接口异常。",
        _schema({"traceId": {"type": "string", "description": "完整 trace_id"}}, ["traceId"]),
        "monitor:log:list",
        diagnose_trace,
    ),
    "search_orders": _tool(
        "search_orders",
        "查询订单列表，支持关键词（订单号/客户/手机号/产品/渠道）和状态筛选。",
        _schema(
            {
                "keyword": {"type": "string"},
                "status": {"type": "string", "enum": list(ORDER_STATUS_LABELS.keys())},
                "pageSize": {"type": "integer", "minimum": 1, "maximum": 20},
            }
        ),
        "business:order:list",
        search_orders,
    ),
    "get_order": _tool(
        "get_order",
        "按订单 ID 查询订单详情。",
        _schema({"orderId": {"type": "integer", "minimum": 1}}, ["orderId"]),
        "business:order:list",
        get_order,
    ),
    "search_users": _tool(
        "search_users",
        "查询系统用户，支持关键词、状态、角色标识、部门筛选。",
        _schema(
            {
                "keyword": {"type": "string"},
                "status": {"type": "string", "enum": ["active", "disabled"]},
                "roleCode": {"type": "string"},
                "department": {"type": "string"},
                "pageSize": {"type": "integer", "minimum": 1, "maximum": 20},
            }
        ),
        "system:user:list",
        search_users,
    ),
    "get_user": _tool(
        "get_user",
        "按用户 ID 查询用户详情。",
        _schema({"userId": {"type": "integer", "minimum": 1}}, ["userId"]),
        "system:user:list",
        get_user,
    ),
    "list_roles": _tool(
        "list_roles",
        "查询全部角色及其权限标识。创建角色或调整权限前先用它确认角色 ID、code 和当前权限。",
        _schema({}),
        "system:role:list",
        list_roles,
    ),
    "get_permissions": _tool(
        "get_permissions",
        "查询权限树和有效权限标识，用于分配权限前校验。",
        _schema({}),
        "system:role:list",
        get_permissions,
    ),
    "search_repo_code": _tool(
        "search_repo_code",
        "在远程 GitHub 仓库 QDmqf/chat-admin 的 main 分支中检索代码，返回文件、行号和代码片段。这是代码分析的唯一来源，不能读取本地工作区。",
        _schema(
            {
                "query": {"type": "string", "description": "代码关键词，多个词用空格分隔"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 12},
            },
            ["query"],
        ),
        "agent:use",
        search_repo_code,
    ),
    "read_repo_file": _tool(
        "read_repo_file",
        "读取远程 GitHub 仓库中某个文件的行区间。只能读取克隆缓存里的仓库内容，不能读取宿主工作区。",
        _schema(
            {
                "path": {"type": "string", "description": "仓库相对路径，例如 server/src/app.js"},
                "startLine": {"type": "integer", "minimum": 1},
                "endLine": {"type": "integer", "minimum": 1},
            },
            ["path"],
        ),
        "agent:use",
        read_repo_file,
    ),
    "preview_create_order": _tool(
        "preview_create_order",
        "创建订单前生成预览和待确认动作。严禁声称订单已创建；必须先让用户确认，确认由前端按钮触发。",
        _schema(
            {
                "customer": {"type": "string", "description": "客户姓名"},
                "phone": {"type": "string", "description": "11 位手机号"},
                "product": {"type": "string", "description": "购买产品"},
                "amount": {"type": "number", "description": "订单金额，大于 0"},
                "status": {
                    "type": "string",
                    "enum": list(ORDER_STATUS_LABELS.keys()),
                    "description": "订单状态，默认 pending",
                },
                "payMethod": {"type": "string", "enum": PAY_METHODS},
                "channel": {"type": "string", "enum": CHANNELS},
            },
            ["customer", "phone", "product", "amount"],
        ),
        "business:order:add",
        preview_create_order,
        kind="write",
    ),
    "preview_create_role": _tool(
        "preview_create_role",
        "创建角色前生成预览和待确认动作。权限标识必须来自 get_permissions 返回的代码。",
        _schema(
            {
                "name": {"type": "string"},
                "code": {"type": "string", "description": "3-20 位小写字母、数字或下划线"},
                "description": {"type": "string"},
                "color": {"type": "string", "description": "#RRGGBB，默认 #6366f1"},
                "permissions": {"type": "array", "items": {"type": "string"}},
            },
            ["name", "code", "description"],
        ),
        "system:role:list",
        preview_create_role,
        kind="write",
    ),
    "preview_set_role_permissions": _tool(
        "preview_set_role_permissions",
        "调整角色权限前生成预览和待确认动作。权限标识必须来自 get_permissions。",
        _schema(
            {
                "roleId": {"type": "integer", "minimum": 1},
                "permissions": {"type": "array", "items": {"type": "string"}},
            },
            ["roleId", "permissions"],
        ),
        "system:role:list",
        preview_set_role_permissions,
        kind="write",
    ),
}


# 第一层过滤：只把用户有权使用的工具交给规划器/模型。
def tool_definitions(principal: AgentPrincipal) -> List[Dict[str, Any]]:
    return [
        tool.definition()
        for tool in TOOLS.values()
        if principal.has(tool.permission)
    ]


def get_tool(name: str) -> Optional[Tool]:
    return TOOLS.get(name)


def _compact(value: Any, limit: int = 12000) -> str:
    text = json.dumps(value, ensure_ascii=False, default=str)
    if len(text) > limit:
        return text[:limit] + "...[truncated]"
    return text


# 第二层检查：即使模型伪造/猜中工具名，也必须通过服务端权限校验。
# 按名称找注册项，复核用户权限和参数类型后 await handler。
# 模型提出的调用不是可信授权；未知工具、无权限和非法参数都会被拒绝。
async def execute_tool(name: str, arguments: Dict[str, Any], context: ToolContext) -> Dict[str, Any]:
    tool = TOOLS.get(name)
    if not tool:
        raise ToolError(f"未知工具：{name}")
    if not context.principal.has(tool.permission):
        raise ToolError(f"没有执行 {name} 的权限（需要 {tool.permission}）")
    if not isinstance(arguments, dict):
        raise ToolError("工具参数必须是 JSON 对象")
    try:
        return await tool.handler(arguments, context)
    except UpstreamError:
        raise
    except RepoError as exc:
        raise ToolError(f"代码检索失败：{exc}") from exc


# 由 actions.confirm_action 在共享锁内调用；重新检查归属、状态和当前权限，执行数据库 payload。
# 仅由持锁的人工确认流程调用。再次检查归属、pending 和动作类型对应权限。
# 使用已保存 payload 调 Express；上游失败保存 failed，成功保存 confirmed 和 result。
# 业务写入与 Agent 状态是两个服务的独立提交，锁不提供跨服务事务。
async def execute_pending_action(action_id: int, principal: AgentPrincipal, trace_id: str) -> Dict[str, Any]:
    from .store import get_action, update_action_status

    action = await get_action(action_id, principal.id)
    if not action:
        raise ToolError("待确认动作不存在")
    if action["status"] == "confirmed":
        return action
    if action["status"] != "pending":
        raise ToolError(f"动作当前状态为 {action['status']}，不能执行")
    action_type = action["type"]
    permissions = {
        "create_order": "business:order:add",
        "create_role": "system:role:list",
        "set_role_permissions": "system:role:list",
    }
    permission = permissions.get(action_type)
    if not permission or not principal.has(permission):
        raise ToolError(f"没有执行该动作的权限（需要 {permission or '未知权限'}）")
    # 调用方共享锁覆盖业务写入及动作状态保存；两者仍没有跨服务事务。
    payload = action.get("payload") or {}
    try:
        if action_type == "create_order":
            result = await express.create_order(principal.token, payload, trace_id)
        elif action_type == "create_role":
            result = await express.create_role(principal.token, payload, trace_id)
        elif action_type == "set_role_permissions":
            result = await express.set_role_permissions(
                principal.token,
                int(payload["roleId"]),
                payload.get("permissions") or [],
                trace_id,
            )
        else:
            raise ToolError("不支持的待确认动作类型")
    except UpstreamError as exc:
        await update_action_status(action_id, principal.id, "failed", error_message=exc.message)
        raise ToolError(exc.message) from exc
    updated = await update_action_status(action_id, principal.id, "confirmed", result=result)
    return updated or action
