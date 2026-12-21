# Revisión y mantenimiento en ambos clientes

[Diseño y criterios](../specs/2026-12-21-review-maintenance-design.md)

## Orden de trabajo

1. **R1.** Restringir las consultas de Git en `agents/reviewer.md`.
   Verificar el catálogo en `scripts/check-perms.py` y documentar el orden
   en `NOTES.md` y `NOTAS.md`. Ejecutar `tests/test_check_perms.py`.
2. **R2 y R3.** Definir el ciclo en `skills/code-review/SKILL.md` y aclarar
   la fase de refactorización de `skills/tdd/SKILL.md`. Conectar
   `agents/developer.md`, `agents/reviewer.md`, `codex/agents/developer.toml`
   y `codex/agents/reviewer.toml`. Probar `tests/test-local-skill-catalog.sh`
   y revisar el cambio de ejemplo.
3. **D1.** Incluir el mantenimiento en `skills/verification/SKILL.md` y su
   revisión en `skills/code-review/SKILL.md`. Ampliar
   `tests/test-local-skill-catalog.sh` y comprobar los dos casos de uso.
4. **D2.** Conectar ambos pasos desde el bloque compartido de `AGENTS.md`.
   Verificar el perfil instalado con `tests/test-codex-adapter.sh`.
5. **H1.** Explicar el flujo en `README.md` y `README.es.md`. Completar las
   pruebas del repositorio y revisar el rango integrado.

## Datos y adopción

No hay migraciones. Integrar primero el arnés y después proponer la revisión
fijada en cada proyecto. Conservar el perfil previo para volver atrás.
