from backend.app.llm.llm_client import ask_llm_json


def main() -> None:
    prompt = """
你是一名半导体 Fab 设备故障分析助手。

请分析下面的设备异常情况。

【设备信息】
设备名称：ETCH_01
设备类型：ETCH
当前状态：RUNNING

【报警信息】
报警代码：E2034
报警信息：Chamber Pressure Abnormal
最近一段时间该报警重复出现 5 次。

【传感器趋势】
Pressure：持续升高
Pump Current：持续升高
RF Power：逐渐下降
Temperature：基本稳定

【维护记录】
最近一次 Vacuum Pump Inspection：
90 天前

【Lot 信息】
最近几个 Lot 的 Cycle Time：
42.5
44.2
47.8
    
请严格按照下面的 JSON 结构返回结果。

不要增加任何其他字段。
不要使用 analysis 字段。
不要把多个字段合并成一个字段。

{
  "equipment": "ETCH_01",
  "alarm_code": "E2034",
  "root_causes": [
    {
      "cause": "故障原因",
      "confidence": 0.72
    }
  ],
  "evidence": [
    "判断依据1",
    "判断依据2"
  ],
  "recommendations": [
    "检查步骤1",
    "检查步骤2"
  ],
  "uncertainty": [
    "当前无法确定的内容"
  ]
}

要求：

1. equipment 必须是设备名称。
2. alarm_code 必须是报警代码。
3. root_causes 必须是数组。
4. root_causes 每个元素必须包含 cause 和 confidence。
5. confidence 必须是 0 到 1 之间的数字。
6. evidence 必须是字符串数组。
7. recommendations 必须是字符串数组。
8. uncertainty 必须是字符串数组。
9. 不要输出 Markdown。
10. 不要输出 ```json。
11. 只返回 JSON。
12. 不要编造没有提供的数据。
"""
    result = ask_llm_json(prompt)

    print("Diagnosis Result:")
    print(result)

    print("\nFirst Root Cause:")
    print(result.root_causes[0].cause)

    print("\nConfidence:")
    print(result.root_causes[0].confidence)

if __name__ == "__main__":
    main()