# 配置读取层。Settings 声明配置字段及默认值，实际值可以由环境变量或 Agent 的 .env 提供。
# settings 是创建好的配置对象，其他文件通过 settings.xxx 读取，修改配置后需重启进程。
# 新手阅读配套：docs/agent/python-reading.md 与 backend-walkthrough.md。

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[1]


# 继承 BaseSettings 后，字段声明同时定义配置名称、类型与默认值。
# .env 的位置由本文件 BASE_DIR 决定，不依赖启动终端恰好在哪个目录。
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    agent_port: int = 8000
    request_timeout_seconds: float = 12.0
    cors_origins: str = "http://127.0.0.1:5173,http://localhost:5173"

    express_api_base: str = "http://127.0.0.1:3000/api"

    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str = "chat_admin"
    db_password: str = "chat_admin_dev_2026"
    db_name: str = "chat_admin"

    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com/v1"
    deepseek_model: str = "deepseek-chat"
    llm_mode: str = "auto"  # auto | mock | deepseek
    llm_temperature: float = 0.2
    llm_max_tokens: int = 1400

    # 编排轮数与历史条数分别控制工具循环和上下文长度；历史取数顺序由 store 决定。
    agent_max_tool_rounds: int = 4
    max_history_messages: int = 20

    github_repo_url: str = "https://github.com/QDmqf/chat-admin.git"
    github_branch: str = "main"
    github_token: str = ""
    repo_cache_dir: str = ".cache/chat-admin-repo"
    repo_cache_ttl_seconds: int = 300
    repo_max_file_bytes: int = 160_000

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def repo_cache_path(self) -> Path:
        path = Path(self.repo_cache_dir)
        return path if path.is_absolute() else BASE_DIR / path

    # 按配置值与 Key 是否存在推导实际模式；@property 使调用方用属性形式读取。
    @property
    # auto 有 Key 才走真实模型；显式 deepseek 缺 Key、未知值都回退 mock。
    def effective_llm_mode(self) -> str:
        mode = self.llm_mode.strip().lower()
        if mode not in {"auto", "mock", "deepseek"}:
            return "mock"
        if mode == "deepseek" and not self.deepseek_api_key:
            return "mock"
        if mode == "auto":
            return "deepseek" if self.deepseek_api_key else "mock"
        return mode


# lru_cache(maxsize=1) 在进程内复用配置实例；不同 worker 各自拥有一份。
@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
