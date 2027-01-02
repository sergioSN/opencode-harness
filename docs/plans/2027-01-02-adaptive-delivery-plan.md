# Plan: dos paradas y evidencia de merge

Specs: [workflow](../specs/2027-01-02-adaptive-delivery-design.md),
[merge-ready](../specs/2027-01-02-merge-ready-design.md).
Base verificada 6d3a0e5ae9c9f10028ed9a2bd2b7db08b1893f97.

| # | Tarea | Archivos | Gate |
| --- | --- | --- | --- |
| 1 | Regla global adaptativa (commit propio) | `AGENTS.md` | W1–W5; gate reglas existente |
| 2 | Consolidar SDD, evidencia, evals sin ejecución | `skills/ship-change/SKILL.md`, `skills/ship-change/references/spec-plan.md`, `skills/verification/SKILL.md`, `evals/{ship-change.json,score.py,test_score.py,README.md}` | W1–W5, tests sintéticos |
| 3 | Verificador independiente opt-in | `scripts/merge_ready.py`, `tests/test_merge_ready.py`, `docs/merge-ready{,.es}.md` | M1–M5, gate offline del repo |

No cambia datos ni perfiles existentes, no se activan hooks ni se publican
resultados. Makefile/README y catálogo quedan a cargo del coordinador para no
solapar escritura entre tareas. No se consumen modelos de pago, no hay push ni merge.
