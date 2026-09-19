TEST_CASES = [
    {
        "case_id": "E2034-001",
        "question": "为什么 ETCH_01 最近一直出现 E2034？",
        "equipment_name": "ETCH_01",
        "alarm_code": "E2034",
        "expected_root_cause_keywords": [
            "vacuum pump",
            "pump",
            "真空泵",
        ],
        "expected_evidence_keywords": [
            "pressure",
            "pump current",
            "E2034",
        ],
    },
]