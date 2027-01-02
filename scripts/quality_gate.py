"""Evaluate host-verified quality evidence without executing commands or services."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from guard_qa_common import INVALID, emit, identifiers, read_document, receipt, sha, version
from routine_policy import counter, fields, identifier, require


SONAR = "sonarqube"
STATUSES = ("passed", "failed", "pending", "skipped")


def validate_check(check):
    fields(check, "id source status exit_code artifact_sha256")
    identifier(check["id"])
    source, state = check["source"], check["status"]
    require(source in ("local", SONAR) and state in STATUSES)
    require((source == SONAR) == (check["id"] == SONAR))
    code, digest = check["exit_code"], check["artifact_sha256"]
    if state in ("pending", "skipped"):
        require(code is None and digest is None)
    else:
        sha(digest, 64)
        if source == SONAR:
            require(code is None)
        else:
            counter(code)
            require((code == 0) == (state == "passed"))


def evaluate(document):
    version(document, "version policy evidence")
    policy, evidence = document["policy"], document["evidence"]
    fields(policy, "project_id revision required_local_checks sonarqube_configured")
    fields(evidence, "project_id revision checks")
    for scope in (policy, evidence):
        identifier(scope["project_id"])
        sha(scope["revision"])
    required = policy["required_local_checks"]
    identifiers(required)
    require(required and SONAR not in required and type(policy["sonarqube_configured"]) is bool)
    require(isinstance(evidence["checks"], list))
    observed = {}
    for check in evidence["checks"]:
        validate_check(check)
        require(check["id"] not in observed)
        observed[check["id"]] = check

    if evidence["project_id"] != policy["project_id"]:
        return "project"
    if evidence["revision"] != policy["revision"]:
        return "revision"
    if not policy["sonarqube_configured"] and SONAR in observed:
        return "sonar_unconfigured"
    required_set = set(required) | ({SONAR} if policy["sonarqube_configured"] else set())
    if not required_set <= observed.keys():
        return "missing"
    if any(check["status"] != "passed" for check in observed.values()):
        return "not_passed"
    return "passed"


def main():
    result = {"version": 1, "status": "blocked", "reason": "invalid", "receipt": None}
    try:
        require(len(sys.argv) == 1)
        doc = read_document()
        reason = evaluate(doc)
        result.update(reason=reason, receipt=receipt("harness-quality-v1", doc),
                      status="ready" if reason == "passed" else "blocked")
    except INVALID:
        pass
    emit(result)
    if result["reason"] == "invalid":
        return 2
    return int(result["status"] != "ready")


if __name__ == "__main__":
    sys.exit(main())
