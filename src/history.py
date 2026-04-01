from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from src.config import Settings, get_settings
from src.runner import RunResult

logger = logging.getLogger(__name__)


def _get_firestore_client():
    from google.cloud import firestore
    return firestore.AsyncClient()


_client = None


async def get_client():
    global _client
    if _client is None:
        _client = _get_firestore_client()
    return _client


async def save_run_result(result: RunResult, settings: Settings | None = None) -> str | None:
    """タスク実行結果を Firestore に保存する。

    ローカル環境で Firestore に接続できない場合はログ出力のみ行う。
    """
    s = settings or get_settings()

    doc_data: dict[str, Any] = {
        "task_name": result.task_name,
        "status": result.status,
        "final_text": result.final_text[:5000],
        "turns": result.turns,
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
        "elapsed_seconds": result.elapsed_seconds,
        "error": result.error,
        "created_at": datetime.now(timezone.utc),
    }

    if s.environment == "local":
        logger.info(
            "Firestore 保存スキップ (local): task=%s, status=%s, tokens=%d+%d",
            result.task_name,
            result.status,
            result.input_tokens,
            result.output_tokens,
        )
        return None

    try:
        client = await get_client()
        collection = client.collection(s.firestore_collection)
        doc_ref = collection.document()
        await doc_ref.set(doc_data)
        logger.info("Firestore に履歴を保存: %s", doc_ref.id)
        return doc_ref.id
    except Exception:
        logger.exception("Firestore への保存に失敗")
        return None


async def get_history(
    limit: int = 20,
    task_name: str | None = None,
    settings: Settings | None = None,
) -> list[dict[str, Any]]:
    """タスク実行履歴を Firestore から取得する。"""
    s = settings or get_settings()

    if s.environment == "local":
        logger.info("Firestore 取得スキップ (local)")
        return []

    try:
        client = await get_client()
        query = client.collection(s.firestore_collection)

        if task_name:
            query = query.where("task_name", "==", task_name)

        query = query.order_by("created_at", direction="DESCENDING").limit(limit)

        docs = []
        async for doc in query.stream():
            data = doc.to_dict()
            data["id"] = doc.id
            if "created_at" in data and hasattr(data["created_at"], "isoformat"):
                data["created_at"] = data["created_at"].isoformat()
            docs.append(data)

        return docs
    except Exception:
        logger.exception("Firestore からの取得に失敗")
        return []
