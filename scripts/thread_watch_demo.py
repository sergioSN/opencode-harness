"""Synthetic in-memory host demo: no real sessions, files or effects."""

import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from thread_watch import Denied, digest, propose


def reserve(db, reviewed_input, proposal):
    """Simulate a host transaction in a single-task synthetic fixture."""
    expected = reviewed_input["expected"]["receipt"]
    policy_digest = digest(reviewed_input["policy"])
    with db:
        # Match current authority and both-scope accounting along with the receipt.
        # The new durable state and dispatch journal would be written atomically.
        updated = db.execute(
            "UPDATE task SET receipt=?, checkpoint=? "
            "WHERE receipt=? AND policy=? AND authorized=1",
            (proposal["receipt"], json.dumps(proposal["checkpoint"]),
             expected, policy_digest),
        )
        if updated.rowcount != 1:
            return False
        db.execute("INSERT INTO dispatch(id) VALUES (?)", (proposal["id"],))
    # No actual dispatch: this example only records a synthetic dispatch count.
    return True


def run(item):
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE task(receipt TEXT, checkpoint TEXT, policy TEXT, authorized INTEGER)")
        db.execute("CREATE TABLE dispatch(id TEXT PRIMARY KEY)")
        db.execute("INSERT INTO task VALUES (?,?,?,1)", (item["expected"]["receipt"],
                   json.dumps(item["checkpoint"]), digest(item["policy"])))
        candidate = propose(item)["reservation"]
        first = reserve(db, item, candidate)
        replay = reserve(db, item, candidate)
        current_receipt, checkpoint = db.execute("SELECT receipt,checkpoint FROM task").fetchone()
        checkpoint = json.loads(checkpoint)
        current = dict(item, checkpoint=checkpoint, expected=dict(
            item["expected"], generation=checkpoint["generation"], receipt=current_receipt))
        try:
            propose(current)
        except Denied as error:
            interrupted_after_reserve = str(error)
        else:
            raise RuntimeError("reservation incorrectly allowed")
        return {"first_reservation": first, "duplicate_reservation": replay,
                "dispatch_count": db.execute("SELECT count(*) FROM dispatch").fetchone()[0],
                "retry_without_reconciliation": interrupted_after_reserve}


def main():
    if len(sys.argv) != 1:
        return 2
    fixture = Path(__file__).resolve().parents[1] / "docs/thread-watch.json"
    result = run(json.loads(fixture.read_text(encoding="utf-8")))
    print(json.dumps(result, sort_keys=True))
    return int(result != {"first_reservation": True, "duplicate_reservation": False,
                          "dispatch_count": 1, "retry_without_reconciliation": "not_interrupted"})


if __name__ == "__main__":
    sys.exit(main())
