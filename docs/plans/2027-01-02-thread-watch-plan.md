# Thread-watch implementation plan

Base: main 6d3a0e5ae9c9f10028ed9a2bd2b7db08b1893f97, verified against origin.
Scope: phase 5 of the evolution roadmap. Independent of guard and merge-ready.

1. Define strict input/output and evidence criteria in the SDD design.
2. Add CLI-level tests for authorized recovery (red), uncertain results,
   identity/receipt tampering, duplicate reservation, revocation, strict
   schema and budget/retry conditions.
3. Reuse routine_policy evaluation; compute receipt and proposed reservation
   in memory; implement fail-closed CLI and no execution code.
4. Publish synthetic JSON and bilingual operational docs, including host CAS
   requirements. Run focused tests and repository offline gates; report
   baseline/environment failures distinctly. Deliver local atomic commit
   and verified bundle for coordinator integration.
