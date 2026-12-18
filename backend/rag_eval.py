from backend.app.knowledge.retriever import retrieve


EVALUATION_CASES = [
    {
        "id": "ETCH-01",
        "category": "etch",
        "query": "ETCH chamber pressure keeps rising, is the vacuum pump degrading?",
        "equipment_type": "ETCH",
        "alarm_code": "E2034",
        "required": [
            ["case_001_e2034_vacuum_pump.md", "Root Cause"],
            ["etch_pressure_sop.md", "3. Vacuum Pump Check"],
        ],
        "must_not": [],
    },
    {
        "id": "ETCH-02",
        "category": "etch",
        "query": "RF power fluctuation alarm, generator output unstable",
        "equipment_type": "ETCH",
        "alarm_code": "E1051",
        "required": [
            ["case_003_e1051_rf_power_fluctuation.md", "Root Cause"],
            ["rf_power_fluctuation_sop.md", "4. RF Generator Check"],
        ],
        "must_not": [],
    },
    {
        "id": "ETCH-03",
        "category": "etch",
        "query": "chamber over temperature alarm caused by cooling loop",
        "equipment_type": "ETCH",
        "alarm_code": "E2011",
        "required": [
            ["case_005_e2011_chamber_overtemp.md", "Root Cause"],
            ["chamber_overtemp_sop.md", "3. Cooling Loop Check"],
        ],
        "must_not": [],
    },
    {
        "id": "ETCH-04",
        "category": "etch",
        "query": "wafer not clamped, ESC clamp power abnormal root cause",
        "equipment_type": "ETCH",
        "alarm_code": "E3305",
        "required": [
            ["case_011_e3305_esc_clamp_fault.md", "Root Cause"],
            ["esc_clamp_sop.md", "3. Clamp Power Check"],
        ],
        "must_not": [],
    },
    {
        "id": "CVD-01",
        "category": "cvd",
        "query": "CVD wafer temperature non-uniformity root cause, heater zone difference",
        "equipment_type": "CVD",
        "alarm_code": "E2022",
        "required": [
            ["case_014_e2022_wafer_temperature_nonuniformity.md", "Root Cause"],
            ["cvd_temperature_uniformity_sop.md", "3. Heater Zone Check"],
        ],
        "must_not": [
            "etch_pressure_sop.md",
            "rf_power_fluctuation_sop.md",
            "case_001_e2034_vacuum_pump.md",
        ],
    },
    {
        "id": "CVD-02",
        "category": "cvd",
        "query": "particle count high after deposition, chamber cleaning interval check",
        "equipment_type": "CVD",
        "alarm_code": "E5100",
        "required": [
            ["case_013_e5100_particle_count_high.md", "Root Cause"],
            ["particle_defect_sop.md", "4. Cleaning Interval Check"],
        ],
        "must_not": [
            "etch_pressure_sop.md",
            "chamber_leak_rate_sop.md",
        ],
    },
    {
        "id": "CVD-03",
        "category": "cvd",
        "query": "showerhead degradation symptoms causing film thickness variation",
        "equipment_type": "CVD",
        "alarm_code": None,
        "required": [
            [
                "showerhead_maintenance.md",
                "2. Typical Symptoms of Showerhead Degradation",
            ],
        ],
        "must_not": [
            "rf_power_fluctuation_sop.md",
            "esc_clamp_sop.md",
            "etch_pressure_sop.md",
        ],
    },
    {
        "id": "ALL-01",
        "category": "all",
        "query": "preventive maintenance interval, how often each PM task runs",
        "equipment_type": None,
        "alarm_code": None,
        "required": [
            ["pm_schedule_guide.md", "2. PM Intervals"],
        ],
        "must_not": [],
    },
    {
        "id": "ALL-02",
        "category": "all",
        "query": "which high-risk actions require human approval before execution",
        "equipment_type": None,
        "alarm_code": None,
        "required": [
            ["high_risk_action_approval_sop.md", "2. High-Risk Actions"],
        ],
        "must_not": [],
    },
    {
        "id": "ALL-03",
        "category": "all",
        "query": "how to calibrate chamber sensors and when recalibration is needed",
        "equipment_type": None,
        "alarm_code": None,
        "required": [
            ["sensor_calibration_guide.md", "5. Recommended Maintenance"],
        ],
        "must_not": [],
    },
    {
        "id": "NEG-01",
        "category": "negative",
        "query": "CVD chamber gas supply pressure low, what to check first",
        "equipment_type": "CVD",
        "alarm_code": "E1105",
        "required": [
            ["gas_supply_pressure_sop.md", "2. Initial Checks"],
        ],
        "must_not": [
            "case_008_e1105_gas_supply_pressure.md",
            "case_004_e1102_gas_flow_drift.md",
        ],
    },
    {
        "id": "NEG-02",
        "category": "negative",
        "query": "E9999 alarm, what does it mean and how to triage",
        "equipment_type": "CVD",
        "alarm_code": "E9999",
        "required": [
            ["alarm_triage_sop.md", "3. Initial Triage"],
        ],
        "must_not": [
            "case_001_e2034_vacuum_pump.md",
            "case_003_e1051_rf_power_fluctuation.md",
            "case_013_e5100_particle_count_high.md",
            "particle_defect_sop.md",
        ],
    },
]


def _unique_sources(results: list[dict]) -> list[str]:
    sources = []

    for result in results:
        source = result["source"]

        if source not in sources:
            sources.append(source)

    return sources


def _match_required(
    results: list[dict],
    source: str,
    section: str | None,
) -> dict | None:
    """
    在小节级别判断某条期望是否命中。

    section 为 None 时退化为文档级通配，只要该文档任一小节出现即可。
    """

    for result in results:
        if result["source"] != source:
            continue

        if section is None or result["section"] == section:
            return result

    return None


def evaluate(top_k: int = 3) -> dict:
    total_cases = len(EVALUATION_CASES)
    passed_cases = 0
    required_hits = 0
    required_total = 0
    violation_cases = 0

    print("=== RAG Evaluation (section-level) ===")
    print(f"Total cases: {total_cases}")
    print(f"top_k: {top_k}")

    for case in EVALUATION_CASES:
        results = retrieve(
            query=case["query"],
            top_k=top_k,
            equipment_type=case["equipment_type"],
            alarm_code=case["alarm_code"],
        )

        hit = []
        missed = []

        for source, section in case["required"]:
            matched = _match_required(results, source, section)

            if matched:
                hit.append(f"{source} > {section}")
            else:
                missed.append(f"{source} > {section}")

        required_hits += len(hit)
        required_total += len(case["required"])

        sources = _unique_sources(results)
        violations = [s for s in case["must_not"] if s in sources]

        if violations:
            violation_cases += 1

        case_pass = not missed and not violations

        if case_pass:
            passed_cases += 1

        print("\n" + "=" * 60)
        print(f"{case['id']}  [{case['category']}]  ->  {'PASS' if case_pass else 'FAIL'}")
        print(f"Query: {case['query']}")
        print(f"Filter: equipment_type={case['equipment_type']} alarm_code={case['alarm_code']}")
        print(f"Hit: {hit}")
        print(f"Missed: {missed}")

        if case["must_not"]:
            print(f"MustNot (doc-level): {case['must_not']}")
            print(f"Violations: {violations}")

        print("Retrieved:")

        for rank, result in enumerate(results, start=1):
            print(
                "  {rank}. {score:.3f}  {source}  |  {title}".format(
                    rank=rank,
                    score=result["score"],
                    source=result["source"],
                    title=(result.get("title_path") or "")[:78],
                )
            )

    full_hit_rate = passed_cases / total_cases if total_cases else 0.0
    required_recall = required_hits / required_total if required_total else 0.0

    print("\n" + "=" * 60)
    print("=== Evaluation Summary ===")
    print(f"FullHit@{top_k}: {passed_cases}/{total_cases} = {full_hit_rate:.2%}")
    print(f"SectionRecall@{top_k}: {required_hits}/{required_total} = {required_recall:.2%}")
    print(f"MustNotViolationCases: {violation_cases}/{total_cases}")

    return {
        "top_k": top_k,
        "total_cases": total_cases,
        "passed_cases": passed_cases,
        "full_hit_rate": full_hit_rate,
        "required_hits": required_hits,
        "required_total": required_total,
        "section_recall": required_recall,
        "violation_cases": violation_cases,
    }


if __name__ == "__main__":
    evaluate(top_k=3)