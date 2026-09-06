import os
import json
from backend.app.llm.schemas import DiagnosisResult


from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()


api_key = os.getenv("DEEPSEEK_API_KEY")

if not api_key:
    raise RuntimeError(
        "DEEPSEEK_API_KEY is not configured."
    )


client = OpenAI(
    api_key=api_key,
    base_url="https://api.siliconflow.cn/v1",
)


def ask_llm(prompt: str) -> str:
    response = client.chat.completions.create(
        model="deepseek-ai/DeepSeek-V4-Flash",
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
    response = client.chat.completions.create(
        model="deepseek-ai/DeepSeek-V4-Flash",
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