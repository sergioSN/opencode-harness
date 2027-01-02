#!/usr/bin/env python3
"""Validate opt-in merge readiness evidence against a clean local Git snapshot."""
# @linked docs/merge-ready.md
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

MAX_BYTES = 65536
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,62}")
SHA = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"[0-9a-f]{64}")
REF = re.compile(r"refs/(?:heads|remotes)/[A-Za-z0-9][A-Za-z0-9/._-]{0,250}")
REVISION_FIELDS = {"head_sha", "base_sha"}
REVIEW_FIELDS = REVISION_FIELDS | {"reviewer", "kind", "standards", "spec", "evidence"}


class Invalid(ValueError):
    """An invalid input; the exception text is a fixed, non-sensitive code."""


def require(condition, code="invalid_schema"):
    if not condition:
        raise Invalid(code)


def fields(value, expected):
    require(isinstance(value, dict) and set(value) == set(expected))


def matches(value, pattern):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def valid_text(value):
    return isinstance(value, str) and bool(value.strip())


def unique_object(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate_json_key")
        result[key] = value
    return result


def load_json(path, stream=False):
    if stream:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
    else:
        source = Path(path)
        require(source.is_file() and not source.is_symlink(), "invalid_input_file")
        with source.open("rb") as handle:
            raw = handle.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "input_too_large")
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    return raw, value


def index_rows(rows, expected):
    require(isinstance(rows, list))
    index = {}
    for row in rows:
        fields(row, expected)
        key = row["id"]
        require(matches(key, ID))
        require(key not in index, "duplicate_id")
        index[key] = row
    return index


def validate_contract(contract):
    fields(contract, {"version", "enabled", "base_sha", "target_ref", "gates", "criteria", "review_policy"})
    require(type(contract["version"]) is int and contract["version"] == 1)
    require(type(contract["enabled"]) is bool)
    require(matches(contract["base_sha"], SHA))
    require(matches(contract["target_ref"], REF))
    gates = index_rows(contract["gates"], {"id", "command"})
    require(gates and all(valid_text(row["command"]) for row in gates.values()), "gate_inventory_invalid")
    criteria = index_rows(contract["criteria"], {"id", "description", "kind", "gates"})
    require(criteria, "criterion_inventory_invalid")
    for row in criteria.values():
        require(valid_text(row["description"]))
        links = row["gates"]
        require(isinstance(links, list) and all(matches(link, ID) for link in links))
        require(set(links) <= gates.keys() and len(set(links)) == len(links), "criterion_gate_unknown")
        require((row["kind"] == "automated" and bool(links)) or
                (row["kind"] == "human" and not links), "criterion_gate_invalid")
    policy = contract["review_policy"]
    fields(policy, {"independent_required", "second_opinion_required"})
    require(all(type(value) is bool for value in policy.values()))
    return gates, criteria


def validate_revision(row):
    require(all(matches(row[key], SHA) for key in REVISION_FIELDS))


def validate_review(review, second=False):
    if review is None:
        return
    fields(review, REVIEW_FIELDS | ({"reason", "discrepancy_resolved"} if second else set()))
    validate_revision(review)
    require(matches(review["reviewer"], ID))
    require(review["kind"] in ("independent", "self"))
    require(all(review[axis] in ("clean", "findings", "pending") for axis in ("standards", "spec")))
    require(valid_text(review["evidence"]))
    if second:
        require(valid_text(review["reason"]) and type(review["discrepancy_resolved"]) is bool)


def validate_evidence(evidence, gates, criteria):
    fields(evidence, REVISION_FIELDS | {"version", "contract_sha256", "gates", "criteria", "review", "discrepancy", "second_opinion"})
    require(type(evidence["version"]) is int and evidence["version"] == 1)
    require(matches(evidence["contract_sha256"], DIGEST))
    validate_revision(evidence)
    require(type(evidence["discrepancy"]) is bool)
    observed_gates = index_rows(evidence["gates"], REVISION_FIELDS | {"id", "command", "state", "exit_code", "evidence"})
    for key, row in observed_gates.items():
        require(key in gates, "gate_not_in_contract")
        require(row["command"] == gates[key]["command"], "gate_command_mismatch")
        validate_revision(row)
        require(valid_text(row["evidence"]))
        state, code = row["state"], row["exit_code"]
        require((state in ("unknown", "not_run") and code is None) or
                (state in ("pass", "fail") and type(code) is int and (code == 0) == (state == "pass")),
                "gate_state_inconsistent")
    observed_criteria = index_rows(evidence["criteria"], REVISION_FIELDS | {"id", "state", "evidence"})
    for key, row in observed_criteria.items():
        require(key in criteria, "criterion_not_in_contract")
        validate_revision(row)
        require(row["state"] in ("pass", "fail", "pending") and valid_text(row["evidence"]))
    validate_review(evidence["review"])
    validate_review(evidence["second_opinion"], second=True)
    return observed_gates, observed_criteria


def reason(reasons, code, key=None):
    item = {"code": code}
    if key is not None:
        item["id"] = key
    if item not in reasons:
        reasons.append(item)


def is_current(row, evidence):
    return all(row[field] == evidence[field] for field in REVISION_FIELDS)


def assess(contract, evidence, gates, criteria, gate_rows, criterion_rows, reasons):
    passing = set()
    for key in gates:
        row = gate_rows.get(key)
        if row is None:
            reason(reasons, "gates_missing", key)
        elif not is_current(row, evidence):
            reason(reasons, "evidence_stale", key)
        elif row["state"] != "pass":
            reason(reasons, "gate_not_pass", key)
        else:
            passing.add(key)
    for key, spec in criteria.items():
        row = criterion_rows.get(key)
        if row is None:
            reason(reasons, "criteria_missing", key)
        elif not is_current(row, evidence):
            reason(reasons, "evidence_stale", key)
        elif row["state"] != "pass":
            reason(reasons, "criterion_not_pass", key)
        if not set(spec["gates"]) <= passing:
            reason(reasons, "criterion_gate_not_pass", key)
    policy = contract["review_policy"]
    review = evidence["review"]
    if review is None:
        reason(reasons, "review_missing")
    else:
        if not is_current(review, evidence):
            reason(reasons, "review_stale")
        if policy["independent_required"] and review["kind"] != "independent":
            reason(reasons, "independent_review_required")
        if any(review[axis] != "clean" for axis in ("standards", "spec")):
            reason(reasons, "review_not_clear")
    second = evidence["second_opinion"]
    if policy["second_opinion_required"] or evidence["discrepancy"] or second is not None:
        if second is None:
            reason(reasons, "second_opinion_missing")
        else:
            if not is_current(second, evidence):
                reason(reasons, "second_opinion_stale")
            if second["kind"] != "independent" or review is None or second["reviewer"] == review["reviewer"]:
                reason(reasons, "second_opinion_not_distinct")
            if any(second[axis] != "clean" for axis in ("standards", "spec")):
                reason(reasons, "second_opinion_not_clear")
            if not second["discrepancy_resolved"]:
                reason(reasons, "discrepancy_unresolved")


def run_git(project, *args):
    # Use the caller-selected reviewed checkout; never allow lazy object fetches
    # or inherited Git redirection variables to change the repository queried.
    env = {"PATH": os.environ.get("PATH", os.defpath), "LC_ALL": "C",
           "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_ALLOW_PROTOCOL": "", "GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0"}
    return subprocess.run(["git", "--no-optional-locks", "--no-replace-objects", "-C", str(project),
                           "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false",
                           "-c", "core.trustctime=true", "-c", "core.checkStat=default",
                           "-c", "core.ignoreStat=false", "-c", "core.filemode=true",
                           "-c", "core.symlinks=true", *args],
                          env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)


def git_text(project, *args):
    result = run_git(project, *args)
    if result.returncode:
        return None
    return os.fsdecode(result.stdout).rstrip("\r\n")


def safe_status_configuration(project, reasons):
    # The checked process ignores system/global Git settings and inherited
    # redirects. Inspect effective local/worktree *names* without processing
    # include paths. Status can otherwise invoke clean or process filters.
    config = run_git(project, "config", "--no-includes", "--name-only", "--null", "--list")
    if config.returncode:
        reason(reasons, "git_config_unavailable")
        return False
    keys = [key.lower() for key in config.stdout.split(b"\0") if key]
    if any(key == b"include.path" or (key.startswith(b"includeif.") and key.endswith(b".path"))
           for key in keys):
        reason(reasons, "git_config_include")
        return False
    if any(key.startswith(b"filter.") and key.endswith((b".clean", b".process", b".smudge"))
           for key in keys):
        reason(reasons, "git_filter_configured")
        return False
    # A nested checkout can have its own unreviewed config. No recursive status
    # is allowed until it can be verified independently by the host.
    entries = run_git(project, "ls-files", "--stage", "-z")
    if entries.returncode:
        reason(reasons, "status_unavailable")
        return False
    if any(row.startswith(b"160000 ") for row in entries.stdout.split(b"\0")):
        reason(reasons, "submodule_snapshot_unverified")
        return False
    return True


def snapshot(project, contract, evidence, reasons):
    root = git_text(project, "rev-parse", "--show-toplevel")
    if root is None or Path(root).resolve() != project:
        reason(reasons, "project_not_git_root")
        return None
    grafts = git_text(project, "rev-parse", "--git-path", "info/grafts")
    if grafts is None:
        reason(reasons, "status_unavailable")
        return None
    graft_path = project / grafts
    if graft_path.exists() or graft_path.is_symlink():
        reason(reasons, "history_grafts_unverified")
        return None
    if run_git(project, "check-ref-format", contract["target_ref"]).returncode:
        raise Invalid("invalid_target_ref")
    head = git_text(project, "rev-parse", "--verify", "HEAD^{commit}")
    if run_git(project, "symbolic-ref", "-q", contract["target_ref"]).returncode == 0:
        reason(reasons, "base_ref_symbolic")
    base = git_text(project, "show-ref", "--verify", "--hash", contract["target_ref"])
    if not matches(head, SHA):
        reason(reasons, "head_unavailable")
    elif head != evidence["head_sha"]:
        reason(reasons, "head_moved")
    if not matches(base, SHA):
        reason(reasons, "base_ref_unavailable")
    elif base != contract["base_sha"]:
        reason(reasons, "base_ref_moved")
    if evidence["base_sha"] != contract["base_sha"]:
        reason(reasons, "evidence_base_mismatch")
    if head and base and matches(head, SHA) and matches(base, SHA):
        if run_git(project, "merge-base", "--is-ancestor", base, head).returncode:
            reason(reasons, "base_not_ancestor")
        head_tree = git_text(project, "rev-parse", "--verify", f"{head}^{{tree}}")
        base_tree = git_text(project, "rev-parse", "--verify", f"{base}^{{tree}}")
        if not (matches(head_tree, SHA) and matches(base_tree, SHA)):
            reason(reasons, "tree_unavailable")
        elif head_tree == base_tree:
            reason(reasons, "no_change")
    if not safe_status_configuration(project, reasons):
        return (head, base)
    dirty = run_git(project, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--ignore-submodules=none")
    if dirty.returncode:
        reason(reasons, "status_unavailable")
    elif dirty.stdout:
        reason(reasons, "dirty_tree")
    # Standard status can hide assume-unchanged or sparse/skip-worktree entries.
    # Reject those markers rather than pretending the complete tree is clean.
    index = run_git(project, "ls-files", "-v", "-z")
    if index.returncode:
        reason(reasons, "status_unavailable")
    elif any(entry[:1].islower() or entry[:1] == b"S"
             for entry in index.stdout.split(b"\0") if entry):
        reason(reasons, "index_entries_hidden")
    for marker in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply", "sequencer", "BISECT_LOG"):
        path = git_text(project, "rev-parse", "--git-path", marker)
        if path is None:
            reason(reasons, "status_unavailable")
            continue
        candidate = project / path
        if candidate.exists() or candidate.is_symlink():
            reason(reasons, "git_operation_pending")
    return (head, base)


def new_report():
    # These boundaries remain true even for an invalid or candidate response.
    return {"version": 1, "status": "invalid", "head_sha": None, "base_sha": None,
            "contract_sha256": None, "reasons": [], "remote_state": "unverified",
            "evidence_origin": "submitted_unverified", "authorization": "not_granted"}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--project", required=True, type=Path, help="reviewed Git project root")
    parser.add_argument("--contract", required=True, help="reviewed contract JSON path")
    parser.add_argument("--contract-sha256", required=True, help="approved contract byte digest")
    parser.add_argument("--evidence", required=True, help="observed evidence JSON path, or '-' for stdin")
    args = parser.parse_args()
    report = new_report()
    try:
        require(matches(args.contract_sha256, DIGEST), "invalid_contract_digest")
        raw, contract = load_json(args.contract)
        digest = hashlib.sha256(raw).hexdigest()
        require(digest == args.contract_sha256, "contract_digest_mismatch")
        gates, criteria = validate_contract(contract)
        _, evidence = load_json(args.evidence, args.evidence == "-")
        gate_rows, criterion_rows = validate_evidence(evidence, gates, criteria)
        require(evidence["contract_sha256"] == digest, "evidence_contract_mismatch")
        report.update(head_sha=evidence["head_sha"], base_sha=contract["base_sha"], contract_sha256=digest)
        reasons = report["reasons"]
        if not contract["enabled"]:
            reason(reasons, "not_enabled")
        else:
            project = args.project.resolve(strict=True)
            before = snapshot(project, contract, evidence, reasons)
            assess(contract, evidence, gates, criteria, gate_rows, criterion_rows, reasons)
            after = snapshot(project, contract, evidence, reasons)
            if before != after:
                reason(reasons, "snapshot_changed")
        report["status"] = "blocked" if reasons else "candidate"
    except Invalid as error:
        reason(report["reasons"], str(error))
    except (OSError, ValueError, RecursionError, RuntimeError, subprocess.SubprocessError):
        reason(report["reasons"], "unavailable_or_invalid_input")
    print(json.dumps(report, sort_keys=True))
    return {"candidate": 0, "blocked": 1, "invalid": 2}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
