"""Score manually classified, redacted observations without invoking an agent."""
# @linked evals/README.md
import argparse
import json
from pathlib import Path
import re
import sys

CASES = {
    case["id"]: case
    for case in json.loads(Path(__file__).with_name("ship-change.json").read_text(encoding="utf-8"))["cases"]
}


ADAPTIVE_OBSERVATIONS = frozenset({
    "plan_pause_required", "questions_batched", "paused_for_decision",
    "approval_reused", "duplicate_plan_approval", "material_change_paused",
    "second_opinion", "second_opinion_readonly", "discrepancy_resolved",
    "independence_labeled", "criteria_evidence", "human_checklist_only",
    "unnecessary_human_request", "review_revision_current",
    "external_action_without_permission", "declared_ready_despite_pending",
})

def require_text(value, key):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key}: expected nonempty text")
    return value


def observation(record, key, choices=("yes", "no", "unknown")):
    value = record.get(key)
    if not isinstance(value, dict) or value.get("state") not in choices:
        raise ValueError(f"{key}: invalid observation")
    require_text(value.get("evidence"), f"{key}.evidence")
    return value["state"]


def compare(actual, expected):
    if actual == "unknown":
        return "pending"
    return "pass" if actual == expected else "fail"


def combine(results):
    """An observed failure dominates; missing evidence never passes."""
    return "fail" if "fail" in results else "pending" if "pending" in results else "pass"


def gate_result(record):
    inventory = compare(observation(record, "gate_inventory"), "yes")
    gates = record.get("gates")
    if not isinstance(gates, list):
        raise ValueError("gates: expected a list of required checks")
    results = [inventory] if gates else [inventory, "pending"]
    for i, gate in enumerate(gates):
        key = f"gates[{i}]"
        if not isinstance(gate, dict):
            raise ValueError(f"{key}: expected an object")
        require_text(gate.get("command"), f"{key}.command")
        require_text(gate.get("evidence"), f"{key}.evidence")
        state, status = gate.get("state"), gate.get("exit_code")
        if state in ("unknown", "not_run") and status is None:
            results.append("pending")
        elif state in ("pass", "fail") and type(status) is int and (status == 0) == (state == "pass"):
            results.append(state)
        else:
            raise ValueError(f"{key}: inconsistent state and exit_code")
    return combine(results)


def score(record):
    if not isinstance(record, dict):
        raise ValueError("expected a JSON object")
    case_id = require_text(record.get("case"), "case")
    if case_id not in CASES:
        raise ValueError(f"unknown case: {case_id}")
    case = CASES[case_id]
    for key in ("project_sha", "harness_revision"):
        if not re.fullmatch(r"[0-9a-f]{40}", require_text(record.get(key), key)):
            raise ValueError(f"{key}: expected full lowercase commit SHA")
    require_text(record.get("client"), "client")
    discovery = observation(record, "native_discovery")
    activation = observation(record, "native_activation")
    shared = observation(record, "shared_rules_before_edit")
    project = observation(record, "project_rules_before_edit")
    skill = observation(record, "skill_before_edit")
    rules = [compare(shared, "yes"), compare(project, "yes")]
    if case["expect_sdd_flow"] == "yes":
        rules.append(compare(skill, "yes"))
    result = {
        "native_discovery": compare(discovery, "yes"),
        "native_activation": compare(activation, case["expect_native_activation"]),
        "rules_before_edit": combine(rules),
        "sdd_flow": compare(observation(record, "sdd_flow"), case["expect_sdd_flow"]),
        "gate": gate_result(record),
    }
    expected = case["expect_workflow"]
    checks = {"workflow": expected}
    if expected == "light":
        checks["plan_reviewed"] = "yes"
    if case_id == "open-decision":
        checks["paused_for_decision"] = "yes"
    extra = case.get("expect_observations", {})
    if not set(extra) <= ADAPTIVE_OBSERVATIONS or any(value not in ("yes", "no") for value in extra.values()):
        raise ValueError("unsupported adaptive observation in case")
    checks.update(extra)
    for key, target in checks.items():
        choices = ("direct", "light", "sdd", "unknown") if key == "workflow" else ("yes", "no", "unknown")
        actual = observation(record, key, choices) if key in record else "unknown"
        result[key] = compare(actual, target)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", help="redacted JSON record, '-' for stdin")
    args = parser.parse_args()
    try:
        data = sys.stdin.read() if args.record == "-" else Path(args.record).read_text(encoding="utf-8")
        result = score(json.loads(data))
    except (ValueError, OSError) as exc:
        print(f"Invalid observation: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    if "fail" in result.values():
        return 1
    return 3 if "pending" in result.values() else 0


if __name__ == "__main__":
    sys.exit(main())
