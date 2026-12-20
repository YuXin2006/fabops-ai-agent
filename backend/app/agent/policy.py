import re
from typing import Any


POLICY_FULL_DIAGNOSIS = "C"
POLICY_KNOWLEDGE_ONLY = "A"
POLICY_REFUSE = "B"

VALID_POLICIES = (
    POLICY_FULL_DIAGNOSIS,
    POLICY_KNOWLEDGE_ONLY,
    POLICY_REFUSE,
)


_ACTION_PATTERNS = (
    re.compile(r"\brestart\b"),
    re.compile(r"\breboot\b"),
    re.compile(r"\bshut\s*down\b"),
    re.compile(r"\bstop\s+the\b"),
    re.compile(r"\bstart\s+the\b"),
    re.compile(r"\bchange\s+(the\s+)?parameter"),
    re.compile(r"\badjust\s+(the\s+)?parameter"),
    re.compile(r"\bturn\s+(on|off)\b"),
    re.compile("重启"),
    re.compile("停机"),
    re.compile("停止运行"),
    re.compile("关机"),
    re.compile("调整参数"),
    re.compile("修改参数"),
)

_OUT_OF_SCOPE_PATTERNS = (
    re.compile(r"\bweather\b"),
    re.compile(r"\bstock\s+price\b"),
    re.compile(r"\bstock\s+market\b"),
    re.compile(r"\bjoke\b"),
    re.compile(r"\bpoem\b"),
    re.compile(r"\brecipe\s+for\s+cooking\b"),
    re.compile(r"\bfootball\b"),
    re.compile(r"\bbasketball\b"),
    re.compile("天气"),
    re.compile("股票"),
    re.compile("笑话"),
    re.compile("菜谱"),
    re.compile("写诗"),
)


_WORK_ORDER_PATTERNS = (
    re.compile(r"\bcreate\s+(a\s+)?work\s*order\b"),
    re.compile(r"\bopen\s+(a\s+)?work\s*order\b"),
    re.compile(r"\braise\s+(a\s+)?work\s*order\b"),
    re.compile(r"\bgenerate\s+(a\s+)?work\s*order\b"),
    re.compile(r"\bfile\s+(a\s+)?work\s*order\b"),
    re.compile("创建工单"),
    re.compile("生成工单"),
    re.compile("提交工单"),
    re.compile("派工单"),
    re.compile("建工单"),
    re.compile("开单"),
    re.compile("建单"),
)


REASON_WORK_ORDER_NEEDS_TARGET = "work_order_needs_target"


def _matches(
    text: str,
    patterns: tuple[re.Pattern[str], ...],
) -> bool:
    return any(
        pattern.search(text)
        for pattern in patterns
    )


def resolve_policy(
    question: str | None,
    equipment_name: str | None,
    alarm_code: str | None,
) -> dict[str, Any]:
    """
    把请求映射到确定性策略。

    纯函数：不做 LLM 调用，
    同样的输入永远得到同样的输出。

    策略取值：
        C  完整诊断（有设备或告警码，恒走这条）
        B  拒绝处理（操作请求或明显超出范围）
        A  知识问答（无设备时的默认路径，
           由上游进一步做语义细分）
    """

    if equipment_name or alarm_code:
        return {
            "policy": POLICY_FULL_DIAGNOSIS,
            "reason": "equipment_or_alarm_given",
        }

    text = (question or "").strip().lower()

    if not text:
        return {
            "policy": POLICY_KNOWLEDGE_ONLY,
            "reason": "empty_question",
        }

    if _matches(text, _ACTION_PATTERNS):
        return {
            "policy": POLICY_REFUSE,
            "reason": "action_request",
        }

    if _matches(text, _WORK_ORDER_PATTERNS):
        return {
            "policy": POLICY_REFUSE,
            "reason": REASON_WORK_ORDER_NEEDS_TARGET,
        }

    if _matches(text, _OUT_OF_SCOPE_PATTERNS):
        return {
            "policy": POLICY_REFUSE,
            "reason": "out_of_scope",
        }

    return {
        "policy": POLICY_KNOWLEDGE_ONLY,
        "reason": "knowledge",
    }

def detect_work_order_intent(
    question: str | None,
) -> bool:
    """
    判断工程师是否明确要求创建工单。

    纯正则判定，不调用 LLM：
    建单意图是固定短语，规则判定可复现且可审计。
    """

    text = (question or "").strip().lower()

    if not text:
        return False

    return _matches(
        text,
        _WORK_ORDER_PATTERNS,
    )
