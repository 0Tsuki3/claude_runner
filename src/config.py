from __future__ import annotations

import logging
from functools import lru_cache

from pydantic_settings import BaseSettings

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    environment: str = "local"
    gcp_project_id: str = "kurukuru-data-platform"

    anthropic_api_key: str = ""
    claude_model: str = "claude-sonnet-4-20250514"
    claude_max_tokens: int = 4096

    firestore_collection: str = "claude_runner_history"

    secret_manager_secret_name: str = "anthropic-api-key"

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()


def resolve_api_key(settings: Settings | None = None) -> str:
    """Anthropic API Key を取得する。

    ローカル環境では環境変数/.env から、本番では Secret Manager から取得する。
    """
    s = settings or get_settings()

    if s.anthropic_api_key:
        return s.anthropic_api_key

    if s.environment == "local":
        raise ValueError(
            "ANTHROPIC_API_KEY が設定されていません。.env ファイルを確認してください。"
        )

    return _fetch_secret(s.gcp_project_id, s.secret_manager_secret_name)


def _fetch_secret(project_id: str, secret_name: str) -> str:
    from google.cloud import secretmanager

    client = secretmanager.SecretManagerServiceClient()
    name = f"projects/{project_id}/secrets/{secret_name}/versions/latest"

    response = client.access_secret_version(request={"name": name})
    payload = response.payload.data.decode("UTF-8")
    logger.info("Secret Manager から API Key を取得しました: %s", secret_name)
    return payload
