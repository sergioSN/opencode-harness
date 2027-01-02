# Plan: adaptador local Claude Code

Spec: [2027-01-02-claude-code-design.md](../specs/2027-01-02-claude-code-design.md).
Base revisada: `c8980a445dae60f2583b38d055df23fd3aeac842`, origin/main.

| # | Tarea | Archivos | Gate |
| --- | --- | --- | --- |
| 1 | Adaptar el perfil y las entradas de instalación/doctor; documentar alcance | `claude/agents/{developer,reviewer,janitor}.md`, `scripts/{harness_profile.py,harness.py,install-codex.py}`, `Makefile`, `README{,.es}.md`, `docs/{claude,codex}{,.es}.md`, `CONTRIBUTING{,.es}.md`, `tests/test_claude_adapter.py`, `tests/test_make.py` | C1–C4 y suite existente |

No cambia datos, estructura de pins ni publicación. El piloto deja una rama
local comprobada; el mantenedor revisará la adopción y la prueba en vivo H1.
