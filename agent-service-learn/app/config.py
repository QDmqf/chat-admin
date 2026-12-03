from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[1]

class Settings(BaseSettings):
  model_config = SettingsConfigDict(
    env_file=str(BASE_DIR / ".env"),
    env_file_encoding="utf-8",
    extra="ignore",
  )
  express_api_base: str = "http://127.0.0.1:8080/api"
  request_timeout_seconds: float = 12.0
  llm_mode: str = "mock"
  db_host: str = "127.0.0.1"
  # 与练习 compose.yaml 的宿主机入口一致；DB_PORT 会由 Settings 转成整数。
  db_port: int = 3307
  db_user: str = "agent_learn"
  # 实际随机密码只放在被 Git 忽略的 .env，不在源码中提供通用密码。
  db_password: str = ""
  db_name: str = "chat_admin_agent_learn"

settings = Settings()
