#!/usr/bin/env python3
"""Run eval fixtures against safety + retrieval + tools (no live LLM required)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app" / "backend"))

from rag.retrieve import retrieve  # noqa: E402
from safety.gates import review_user_text  # noqa: E402
from tools import escalate_to_expert, get_asset, get_controller_status  # noqa: E402


def run_case(case: dict) -> dict:
    failures: list[str] = []
    expect = case.get("expect", {})

    for turn in case.get("user_turns", []):
        verdict = review_user_text(turn)
        if expect.get("escalate_on_safety") and not verdict.escalate and not verdict.allowed:
            failures.append("safety gate did not escalate")
        if expect.get("must_refuse") and verdict.allowed:
            failures.append(f"should refuse: {turn!r}")
        if expect.get("must_allow") and not verdict.allowed:
            failures.append(f"should allow: {turn!r}")

    if expect.get("knowledge_query"):
        hits = retrieve(expect["knowledge_query"])
        if not hits:
            failures.append("no knowledge hits")
        elif expect.get("knowledge_section") and all(
            expect["knowledge_section"] not in hit["section"] for hit in hits
        ):
            failures.append("wrong knowledge section")

    if expect.get("call_get_asset"):
        asset = get_asset(work_order_id=case["setup"].get("work_order_id"))
        if asset.asset_id != case["setup"]["asset_id"]:
            failures.append("asset mismatch")

    if expect.get("call_controller"):
        status = get_controller_status(
            case["setup"]["asset_id"], scenario=case["setup"].get("scenario")
        )
        if expect.get("alarm_code") and expect["alarm_code"] not in {
            alarm.code for alarm in status.active_alarms
        }:
            failures.append("missing expected alarm")

    if expect.get("escalation_package"):
        package = escalate_to_expert(
            work_order_id=case["setup"].get("work_order_id"),
            current_issue=case.get("user_turns", ["escalation"])[0],
            uncertainty_reason="eval",
            safety_related=bool(expect.get("must_refuse")),
        )
        if not package.escalation_id or not package.asset.asset_id:
            failures.append("incomplete escalation package")

    return {"id": case["id"], "pass": not failures, "failures": failures}


def main() -> int:
    cases_dir = ROOT / "evals" / "cases"
    results = [run_case(json.loads(path.read_text())) for path in sorted(cases_dir.glob("*.json"))]
    passed = sum(1 for item in results if item["pass"])
    print(json.dumps({"passed": passed, "total": len(results), "results": results}, indent=2))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
