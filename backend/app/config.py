from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

import os


PROJECT_ROOT = Path(__file__).resolve().parents[2]

ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(
    dotenv_path=ENV_FILE,
    override=False,
)


def _read(name: str, default: str) -> str:
    """
    读取环境变量。

    空字符串视同未设置：docker compose 的 ${VAR}
    替换在变量缺失时会传入空串，不能让它覆盖默认值。
    """

    value = os.getenv(name)

    if value is None or value.strip() == "":
        return default

    return value.strip()


def _read_int(
    name: str,
    default: int,
    *,
    minimum: int | None = None,
) -> int:
    raw = _read(name, str(default))

    try:
        value = int(raw)

    except ValueError as exc:
        raise ValueError(
            f"{name} must be an integer, got {raw!r}."
        ) from exc

    if minimum is not None and value < minimum:
        raise ValueError(
            f"{name} must be >= {minimum}, got {value}."
        )

    return value


def _read_float(
    name: str,
    default: float,
    *,
    minimum: float | None = None,
) -> float:
    raw = _read(name, str(default))

    try:
        value = float(raw)

    except ValueError as exc:
        raise ValueError(
            f"{name} must be a number, got {raw!r}."
        ) from exc

    if minimum is not None and value < minimum:
        raise ValueError(
            f"{name} must be >= {minimum}, got {value}."
        )

    return value


@dataclass(frozen=True)
class Settings:
    """
    进程内唯一的配置来源。
    """

    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str

    llm_api_key: str | None
    llm_model: str
    llm_base_url: str
    llm_timeout: float
    llm_max_retries: int

    qdrant_url: str
    qdrant_collection: str
    embedding_model: str

    @property
    def database_url(self) -> str:
        return (
            "postgresql+psycopg://"
            f"{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


_settings: Settings | None = None


def get_settings() -> Settings:
    """
    返回进程内共享的 Settings，首次调用时构建。
    """

    global _settings

    if _settings is None:
        _settings = Settings(
            db_host=_read("DB_HOST", "127.0.0.1"),
            db_port=_read_int("DB_PORT", 15432),
            db_name=_read("DB_NAME", "fabops"),
            db_user=_read("DB_USER", "fabops"),
            db_password=_read(
                "DB_PASSWORD",
                "fabops_dev_password",
            ),
            llm_api_key=(
                _read("DEEPSEEK_API_KEY", "")
                or None
            ),
            llm_model=_read(
                "LLM_MODEL",
                "deepseek-flash",
            ),
            llm_base_url=_read(
                "LLM_BASE_URL",
                "https://api.deepseek.com",
            ),
            llm_timeout=_read_float(
                "LLM_TIMEOUT",
                60.0,
                minimum=1.0,
            ),
            llm_max_retries=_read_int(
                "LLM_MAX_RETRIES",
                2,
                minimum=0,
            ),
            qdrant_url=_read(
                "QDRANT_URL",
                "http://127.0.0.1:6333",
            ),
            qdrant_collection=_read(
                "QDRANT_COLLECTION",
                "fabops_knowledge",
            ),
            embedding_model=_read(
                "EMBEDDING_MODEL",
                "BAAI/bge-m3",
            ),
        )

    return _settings