"""Propose reservation for a confirmed local interruption, without execution."""

import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from routine_policy import (MAX_BYTES, counter, destination, evaluate, fields,
                            identifier, require, unique_object)

LOCAL_OPERATIONS = ("read", "plan", "edit")
IDENTITY = ("project_id", "task_id", "action_id", "revision", "generation")
COUNTERS = ("routine_spent_cents", "project_spent_cents",
            "routine_retries", "project_retries")


class Denied(Exception):
    """Stable reason for a validly formed but ineligible proposal."""


def digest(document):
    raw = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(raw.encode("ascii")).hexdigest()


def validate_identity(item):
    for name in IDENTITY[:3]:
        identifier(item[name])
    require(isinstance(item["revision"], str) and
            re.fullmatch(r"[a-f0-9]{40}", item["revision"]))
    counter(item["generation"])


def validate_checkpoint(checkpoint):
    fields(checkpoint, " ".join((*IDENTITY, "operation", "destination", "status",
                                 "outcome", "attempts", *COUNTERS)))
    validate_identity(checkpoint)
    identifier(checkpoint["operation"])
    destination(checkpoint["destination"])
    require(checkpoint["status"] in ("interrupted", "reserved", "complete", "running", "paused"))
    require(checkpoint["outcome"] in ("not_started", "not_applied", "applied", "unknown"))
    counter(checkpoint["attempts"])
    for name in COUNTERS:
        counter(checkpoint[name])


def propose(document):
    fields(document, "version checkpoint expected authorization_current policy")
    require(type(document["version"]) is int and document["version"] == 1)
    require(type(document["authorization_current"]) is bool)
    checkpoint, expected = document["checkpoint"], document["expected"]
    validate_checkpoint(checkpoint)
    fields(expected, " ".join((*IDENTITY, "receipt")))
    validate_identity(expected)
    require(isinstance(expected["receipt"], str) and
            re.fullmatch(r"[a-f0-9]{64}", expected["receipt"]))
    if (expected["receipt"] != digest(checkpoint) or
            any(checkpoint[k] != expected[k] for k in IDENTITY)):
        raise Denied("stale_checkpoint")
    if not document["authorization_current"]:
        raise Denied("authorization")
    if checkpoint["status"] != "interrupted":
        raise Denied("not_interrupted")
    outcome, attempts = checkpoint["outcome"], checkpoint["attempts"]
    if outcome not in ("not_started", "not_applied"):
        raise Denied("unreconciled_result")
    require((outcome == "not_started") == (attempts == 0))
    if checkpoint["operation"] not in LOCAL_OPERATIONS:
        raise Denied("unsupported")

    policy = document["policy"]
    # Reuse the routine contract, including strict validation of current scopes.
    reason = evaluate(policy)
    action = policy["action"]
    retry = attempts > 0
    if (any(action[k] != checkpoint[k] for k in ("project_id", "operation", "destination"))
            or action["retry"] != retry):
        raise Denied("action_mismatch")
    for scope in ("routine", "project"):
        current = policy[scope]
        if (current["spent_cents"] < checkpoint[scope + "_spent_cents"] or
                current["retries"] < max(checkpoint[scope + "_retries"], attempts - 1)):
            raise Denied("accounting_rollback")
    if reason != "within_limits":
        raise Denied(reason)

    # A proposal only: its required atomic host transaction has not happened.
    reserved = dict(checkpoint, status="reserved", outcome="unknown",
                    generation=checkpoint["generation"] + 1, attempts=attempts + 1)
    for scope in ("routine", "project"):
        current = policy[scope]
        reserved[scope + "_spent_cents"] = current["spent_cents"] + action["cost_bound_cents"]
        reserved[scope + "_retries"] = current["retries"] + int(retry)
    reservation = dict(expected_receipt=expected["receipt"],
                       checkpoint=reserved, receipt=digest(reserved))
    reservation["id"] = digest({"contract": "thread-watch-v1", "input": document,
                                "reservation": reservation})
    return {"version": 1, "decision": "propose_reservation", "reason": "within_limits",
            "reservation": reservation}


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES and len(sys.argv) == 1)
        result = propose(json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object))
    except Denied as error:
        print(json.dumps({"version": 1, "decision": "deny", "reason": str(error)}))
        return 1
    except (ValueError, TypeError, RecursionError, OSError):
        print(json.dumps({"version": 1, "decision": "deny", "reason": "invalid"}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
