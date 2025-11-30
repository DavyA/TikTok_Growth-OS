import os
from functools import lru_cache

from dotenv import load_dotenv


load_dotenv()


class Settings:
    def __init__(self) -> None:
        self.database_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/tiktok_growth_os")
        self.redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self.tiktok_client_key = os.getenv("TIKTOK_CLIENT_KEY", "")
        self.tiktok_client_secret = os.getenv("TIKTOK_CLIENT_SECRET", "")
        self.tiktok_redirect_uri = os.getenv("TIKTOK_REDIRECT_URI", "")
        self.tiktok_webhook_secret = os.getenv("TIKTOK_WEBHOOK_SECRET", "")
        self.app_env = os.getenv("APP_ENV", "local")
        self.export_bucket_path = os.getenv("EXPORT_BUCKET_PATH", "./exports")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
