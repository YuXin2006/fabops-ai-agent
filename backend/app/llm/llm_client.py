import os
import json

from backend.app.llm.schemas import DiagnosisResult

from dotenv import load_dotenv
from openai import OpenAI


MODEL = "deepseek-ai/DeepSeek-V4-Flash"

BASE_URL = "https://api.siliconflow.cn/v1"


_client: OpenAI | None = None


def get_client() -> OpenAI:
    """
    返回进程内共享的 OpenAI Client。

    首次调用时才读取 API Key 并建立连接，
    保证 import 阶段没有副作用。
    """

    global _client

    if _client is None:
        load_dotenv()

        api_key = os.getenv("DEEPSEEK_API_KEY")

        if not api_key:
            raise RuntimeError(
                "DEEPSEEK_API_KEY is not configured."
            )

        _client = OpenAI(
            api_key=api_key,
            base_url=BASE_URL,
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