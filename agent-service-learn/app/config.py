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
  db_post: str = "3307"
  db_user: str = "chat_admin"
  db_password: str = "chat_admin_dev_2026"
  db_name: str = "chat_admin"

settings = Settings()