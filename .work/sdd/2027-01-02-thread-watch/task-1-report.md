# Task 1 report

Base: 6d3a0e5ae9c9f10028ed9a2bd2b7db08b1893f97 (origin/main). Implementation:
dd9a64a6fa2c2f3e6f4e2700b02e0611c1782e8b. Synthetic fixtures only.

| Acceptance | Evidence |
| --- | --- |
| T1: deterministic reservation | test_retry_reservation_deterministic, test_first_attempt_does_not_spend_retry, test_synthetic_host_cas_demo |
| T2: bind identities, prevent stale state | test_stale_identity_and_receipt, test_action_and_accounting_binding, test_invalid_and_duplicate_json |
| T3: no uncertain/applied/external retries | test_uncertain_applied_and_noninterrupted, test_no_external_action_even_when_scope_permits |
| T4: current routine policy and accounting | test_revocation_and_policy, test_action_and_accounting_binding |
| T5: runnable offline entry point | test_local_read_and_plan, synthetic demo and fixture CLI |

Red: initial tests failed without implementation (8 tests, 14 errors).
Green: final focused suite 10/10.
Observed:
- `python3 -I -B scripts/thread_watch.py < docs/thread-watch.json` exits 0,
  proposes reservation only, next generation/attempts and both counters.
- `python3 -I -B scripts/thread_watch_demo.py` exits 0, first reservation true,
  duplicate false, dispatch count 1, unreconciled retry stopped.
- `python3 -B tests/test_thread_watch.py` 10/10.
- `make quickstart` 17/17 verified; no real client launched.
- `python3 -B -m unittest discover -s tests`: 125 total, 119 passed,
  6 failures, all in test_routine_reader because checkout protection rejects
  the environment's temporary storage ancestry. Running the same
  `python3 -B -m unittest discover -s tests -p test_routine_reader.py`
  on unchanged base reproduced all six exact failure names/reasons (8 total).
  No relaxation of protection or test skipping.
- `python3 -B -m unittest discover -s evals` 18/18.
- all ten shell suites passed; `git diff --check` clean.

No new dependencies, package installation, network model calls or profile
changes. No paid services. Self-review of strict JSON fields, identity,
receipt, scope budgets and proposal-only boundary; independent review
pending coordinator. Host CAS demo is synthetic, in-memory and single-task.
State persistence, actual authority, accounting across threads, effect
reconciliation and real client resumption are host responsibilities.
