"""Offline deny-by-default host filter and opt-in Claude Bash diagnostic hook."""
import re
import sys
from pathlib import Path

# With -I, explicitly import only the helpers in this reviewed checkout.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from guard_qa_common import INVALID, emit, read_document, receipt, sha, version
from routine_policy import counter, destination, fields, identifier, require


LOCAL_OPERATIONS = {"read", "plan", "edit", "check"}
# Exact strings, deliberately no shell parsing or configurable arbitrary commands.
DIAGNOSTICS = frozenset({
    "git --no-optional-locks -c core.fsmonitor=false status --short",
    "git rev-parse HEAD",
})
HOOK_FIELDS = {
    "command", "description", "timeout", "run_in_background", "dangerouslyDisableSandbox"
}


def branch_ref(ref):
    require(isinstance(ref, str) and re.fullmatch(r"refs/heads/[A-Za-z0-9._/-]+", ref))
    suffix = ref.removeprefix("refs/heads/")
    require(not suffix.endswith(".") and ".." not in suffix)
    require(all(p and not p.startswith(".") and not p.endswith(".lock") for p in suffix.split("/")))


def destinations(values):
    require(isinstance(values, list))
    for value in values:
        destination(value)
    require(len(values) == len(set(values)))


def validate_policy(policy):
    fields(policy, "project_id revision stop allow exclude protected_branches")
    identifier(policy["project_id"])
    sha(policy["revision"])
    require(type(policy["stop"]) is bool and isinstance(policy["allow"], dict))
    for operation, targets in policy["allow"].items():
        require(operation in LOCAL_OPERATIONS)
        destinations(targets)
    destinations(policy["exclude"])
    branches = policy["protected_branches"]
    require(isinstance(branches, list))
    for branch in branches:
        branch_ref(branch)
    require(len(branches) == len(set(branches)))


def evaluate(document):
    version(document, "version policy action")
    policy, action = document["policy"], document["action"]
    validate_policy(policy)
    fields(action, "project_id revision operation destination branch cost_bound_cents")
    identifier(action["project_id"])
    sha(action["revision"])
    identifier(action["operation"])
    destination(action["destination"])
    op = action["operation"]
    branch = action["branch"]
    if branch is not None:
        branch_ref(branch)
    if op in ("push", "merge"):
        require(branch is not None)
    if action["cost_bound_cents"] is not None:
        counter(action["cost_bound_cents"])

    if policy["stop"]:
        return "stopped"
    if policy["project_id"] != action["project_id"]:
        return "project"
    if policy["revision"] != action["revision"]:
        return "revision"
    if op in ("push", "merge") and branch in policy["protected_branches"]:
        return "protected_branch"
    if op not in LOCAL_OPERATIONS:
        return "critical_effect"
    if action["cost_bound_cents"] is None:
        return "unknown_cost"
    if action["cost_bound_cents"] != 0:
        return "cost"
    target = action["destination"]
    if any(target == excluded or target.startswith(excluded + "/") for excluded in policy["exclude"]):
        return "excluded"
    if target not in policy["allow"].get(op, []):
        return "grant"
    return "within_limits"


def check_claude_hook(event):
    """Only decide diagnostic Bash admission; native permissions still apply."""
    require(isinstance(event, dict))
    require(event.get("hook_event_name") == "PreToolUse" and event.get("tool_name") == "Bash")
    args = event.get("tool_input")
    require(isinstance(args, dict) and set(args) <= HOOK_FIELDS)
    require(isinstance(args.get("command"), str))
    if "description" in args:
        require(isinstance(args["description"], str))
    if "timeout" in args:
        require(type(args["timeout"]) is int and 0 < args["timeout"] <= 120000)
    require(args.get("run_in_background", False) is False)
    require(args.get("dangerouslyDisableSandbox", False) is False)
    return args["command"] in DIAGNOSTICS


def hook_main():
    try:
        if check_claude_hook(read_document()):
            # Empty stdout + exit 0 does not approve any tool call.
            return 0
    except INVALID:
        pass
    print("Harness guard: Bash diagnostic command denied; use an authorized runner.", file=sys.stderr)
    return 2


def main():
    if sys.argv[1:] == ["--claude-bash-hook"]:
        return hook_main()
    result = {"version": 1, "decision": "deny", "reason": "invalid", "receipt": None}
    try:
        require(len(sys.argv) == 1)
        doc = read_document()
        reason = evaluate(doc)
        result.update(reason=reason, receipt=receipt("harness-guard-v1", doc),
                      decision="allow" if reason == "within_limits" else "deny")
    except INVALID:
        pass
    emit(result)
    if result["reason"] == "invalid":
        return 2
    return int(result["decision"] != "allow")


if __name__ == "__main__":
    sys.exit(main())
