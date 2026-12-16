import json

try:
    import httpx2 as _http
except ImportError:
    import httpx as _http

from backend.app.config import get_settings
from backend.app.llm.schemas import DiagnosisResult

from openai import OpenAI


settings = get_settings()

MODEL = settings.llm_model

BASE_URL = settings.llm_base_url

CONNECT_TIMEOUT = 5.0

WRITE_TIMEOUT = 10.0

POOL_TIMEOUT = 5.0


_client: OpenAI | None = None


def build_timeout() -> _http.Timeout:
    """
    构造分项超时。

    必须使用 OpenAI SDK 内部所用的那个 HTTP 模块：
    openai 3.x 基于 httpx2，若传入 httpx 的 Timeout，
    httpx2 会因类型不匹配直接抛出 TypeError。

    connect 与 read 必须分开：
    connect 只覆盖建连，容器网络不可达时
    应在数秒内失败，而不是等满 read 超时。
    """

    return _http.Timeout(
        connect=CONNECT_TIMEOUT,
        read=settings.llm_timeout,
        write=WRITE_TIMEOUT,
        pool=POOL_TIMEOUT,
    )


def get_client() -> OpenAI:
    """
    返回进程内共享的 OpenAI Client。

    首次调用时才读取 API Key 并建立连接，
    保证 import 阶段没有副作用。
    """

    global _client

    if _client is None:
        api_key = settings.llm_api_key

        if not api_key:
            raise RuntimeError(
                "DEEPSEEK_API_KEY is not configured."
            )

        _client = OpenAI(
            api_key=api_key,
            base_url=settings.llm_base_url,
            timeout=build_timeout(),
            max_retries=settings.llm_max_retries,
        )

    return _client


def __getattr__(name: str):
    """
    兼容旧的 `from llm_client import client` 写法。
    """

    if name == "client":
        return get_client()

    raise AttributeError(
        f"module {__name__!r} has no attribute {name!r}"
    )


def ask_llm(prompt: str) -> str:
    response = get_client().chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
    )

    content = response.choices[0].message.content

    if content is None:
        raise RuntimeError("LLM returned empty content.")

    return content


def ask_llm_json(prompt: str) -> DiagnosisResult:
    response = get_client().chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        response_format={
            "type": "json_object",
        },
    )

    content = response.choices[0].message.content

    if content is None:
        raise RuntimeError("LLM returned empty content.")

    data = json.loads(content)

    return DiagnosisResult.model_validate(data)