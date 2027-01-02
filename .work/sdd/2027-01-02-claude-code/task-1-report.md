# Informe tarea 1

Piloto local opt-in preparado en `e70180928122fbcf6ce4256f01e709a4445edadb`.
La base es origin/main `c8980a445dae60f2583b38d055df23fd3aeac842`.
No se ejecutó Claude ni se hicieron llamadas de pago. No se publicaron commits,
no se habilitaron hooks, settings, ni se alteraron perfiles/pins existentes.
C1–C4: pruebas offline y verificación de disco realizadas. H1 queda pendiente.

## Evidencia del primer incremento

- Red: `test_preview_install_verify_doctor_role_allowlists` falló en main al
  no existir `.claude/agents/reviewer.md` después de pedir CLIENT=claude.
- `python3 -B tests/test_claude_adapter.py`: 6 pruebas OK.
- `make quickstart CLIENT=claude` y `make quickstart`: 17 ficheros verificados
  cada uno, catálogo en sesión y activación pendientes.
- `python3 -B -m unittest discover -s tests`: 113 pruebas, 6 fallos.
  Las mismas 6 pruebas de `test_routine_reader.py` fallan en base main sin
  cambio alguno de rutina: `/tmp/.git` existe en este entorno y la protección
  de snapshot devuelve `checkout`. Los otros 107 tests pasan (incluido el catálogo).
- `python3 -B -m unittest discover -s evals`: 18 pruebas OK.
- `for test in tests/*.sh; do bash "$test" || exit 1; done`: 10 suites OK.
- `doctor --client claude --revision c8980a445... --home <perfil vacío>`:
  código 1 por falta de adaptador, 0 entradas en disco.
- `git diff --check`: correcto; árbol limpio del primer incremento.

## Revisión estática

El adaptador reutiliza el mapa de archivos versionados y las comprobaciones
preexistentes de colisión, lectura de Git y symlinks. `revision` coincide con
HEAD antes de instalar. No se copia el AGENTS.md completo: se extrae su bloque
común, igual que Codex. Reviewer y janitor solo declaran Read/Grep/Glob;
la política efectiva del cliente en vivo sigue pendiente. La sesión principal
recibe el resultado de revisión y ejecuta la limpieza confirmada.

El coordinador revisó el diff de Makefile/instalador/perfiles/doctor/tests/docs
y ejecutó `make quickstart CLIENT=claude` sobre e701809 (17/17). No halló
bloqueantes del piloto. Pidió aclarar AGENTS.md fallback, configuración local
y que el catálogo JSON v1 no incluye Claude; se incorporan esas aclaraciones
en la revisión documental.

## Pendiente

- H1: prueba con cuenta Claude expresamente autorizada, skills de la sesión,
  orígenes/nombres, permisos efectivos del revisor.
- Suite íntegra en entorno limpio sin checkout ancestral.
- Decisión de adopción/publicación.
- Extensión posterior del catálogo, paquetes, actualización y Claude Cloud.
- Auditoría de dependencias CI existente: no consultada en este piloto sin
  dependencias nuevas (se mantiene el riesgo y se revisaría por separado).
