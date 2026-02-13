"""Environment-based settings loaded from .env via python-dotenv."""

import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv

# Load .env from project root (two levels up from this file)
_env_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(_env_path)


class Settings:
    """Application settings backed by environment variables."""

    @property
    def ad_default_domain(self) -> str:
        return os.getenv("AD_DEFAULT_DOMAIN", "")

    @property
    def ad_default_base_dn(self) -> str:
        return os.getenv("AD_DEFAULT_BASE_DN", "")

    @property
    def allowed_users(self) -> List[str]:
        raw = os.getenv("ALLOWED_USERS", "")
        return [u.strip() for u in raw.split(",") if u.strip()]


settings = Settings()
