from typing import Any


class FabOpsState:
    """
    FabOps Agent 在一次任务执行过程中的状态。

    State 用来保存：
    - 用户任务相关信息
    - Tool 查询结果
    - RAG 检索结果
    - 最终诊断结果
    """

    def __init__(self):
        # =========================
        # 1. 当前任务基本信息
        # =========================

        self.equipment_name: str | None = None
        self.alarm_code: str | None = None

        # =========================
        # 2. MES / Equipment 数据
        # =========================

        self.equipment_status: dict[str, Any] | None = None

        self.recent_alarms: list[dict[str, Any]] = []

        self.sensor_data: list[dict[str, Any]] = []

        self.maintenance_records: list[dict[str, Any]] = []

        self.recent_lots: list[dict[str, Any]] = []

        # =========================
        # 3. RAG 检索结果
        # =========================

        self.retrieved_knowledge: list[dict[str, Any]] = []

        # =========================
        # 4. 最终诊断结果
        # =========================

        self.diagnosis: dict[str, Any] | None = None