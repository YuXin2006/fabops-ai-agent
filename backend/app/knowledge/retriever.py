import threading
from typing import Any

from backend.app.config import get_settings


settings = get_settings()

DEFAULT_QDRANT_URL = settings.qdrant_url
DEFAULT_COLLECTION_NAME = settings.qdrant_collection
EMBEDDING_MODEL_NAME = settings.embedding_model


_embedding_model: Any = None
_embedding_model_lock = threading.Lock()
_qdrant_client: Any = None
_qdrant_client_lock = threading.Lock()


def get_embedding_model() -> Any:
    """
    返回进程内共享的 Embedding Model。

    惰性加载，避免 import 阶段就加载大模型。
    加载需要数秒到数十秒，因此用锁保证并发首次调用只加载一次。
    """

    global _embedding_model

    if _embedding_model is None:
        with _embedding_model_lock:
            if _embedding_model is None:
                from sentence_transformers import SentenceTransformer

                try:
                    _embedding_model = SentenceTransformer(
                        EMBEDDING_MODEL_NAME,
                        local_files_only=True,
                    )

                except Exception:
                    _embedding_model = SentenceTransformer(
                        EMBEDDING_MODEL_NAME
                    )

    return _embedding_model


def get_qdrant_client() -> Any:
    """
    返回进程内共享的 Qdrant Client。

    惰性创建，避免 import 阶段就建立连接。
    """

    global _qdrant_client

    if _qdrant_client is None:
        with _qdrant_client_lock:
            if _qdrant_client is None:
                from qdrant_client import QdrantClient

                _qdrant_client = QdrantClient(
                    url=settings.qdrant_url,
                    trust_env=False,
                )

    return _qdrant_client


def retrieve(
    query: str,
    top_k: int = 3,
    equipment_type: str | None = None,
    alarm_code: str | None = None,
) -> list[dict[str, Any]]:
    """
    从 FabOps 知识库检索最相关的知识片段。

    只返回可序列化的基础数据类型，
    便于写入 Agent State 与 Evaluation Trace。
    """

    from qdrant_client.models import (
        FieldCondition,
        Filter,
        IsEmptyCondition,
        MatchValue,
        PayloadField,
    )

    query_vector = get_embedding_model().encode(
        query,
        normalize_embeddings=True,
    ).tolist()

    conditions = []

    if equipment_type:
        conditions.append(
            Filter(
                should=[
                    FieldCondition(
                        key="equipment_type",
                        match=MatchValue(
                            value=equipment_type
                        ),
                    ),
                    IsEmptyCondition(
                        is_empty=PayloadField(
                            key="equipment_type"
                        )
                    ),
                ]
            )
        )

    if alarm_code:
        conditions.append(
            Filter(
                should=[
                    FieldCondition(
                        key="alarm_code",
                        match=MatchValue(value=alarm_code),
                    ),
                    IsEmptyCondition(
                        is_empty=PayloadField(
                            key="alarm_code"
                        )
                    ),
                ]
            )
        )

    query_filter = (
        Filter(must=conditions)
        if conditions
        else None
    )

    results = get_qdrant_client().query_points(
        collection_name=settings.qdrant_collection,
        query=query_vector,
        query_filter=query_filter,
        limit=top_k,
    ).points

    return [
        {
            "score": result.score,
            "content": result.payload.get("content"),
            "source": result.payload.get("source"),
            "document_type": result.payload.get(
                "document_type"
            ),
            "section": result.payload.get("section"),
            "title_path": result.payload.get(
                "title_path"
            ),
            "equipment_type": result.payload.get(
                "equipment_type"
            ),
            "alarm_code": result.payload.get("alarm_code"),
        }
        for result in results
    ]