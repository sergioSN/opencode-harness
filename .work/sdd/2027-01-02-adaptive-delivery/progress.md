# SDD ledger

Base 6d3a0e5ae9c9f10028ed9a2bd2b7db08b1893f97 contrastada con origin/main.

- T1–T3 en curso. H1 (sesiones reales), fuente de CI, protecciones remotas y
  autorización de integración quedan pendientes.
- Dependencias: Python estándar, Git/Bash/Make; no se añaden ni actualizan
  paquetes. CI existente conserva sus dependencias; mantenimiento de avisos y
  versiones de runtime/CI no verificado dentro de este alcance.
- Hazards: no verificar fuentes externas desde JSON. Mantener separación entre
  evidencia y permiso. No modificar otros componentes paralelos ni sus pins.

## Resultado

- T1, 4342df2: regla global, SDD/directo respetados; 2b40abb enlaces opcionales.
- T2, 8c1fb79/c06901c: 7 casos de comportamiento adicionales, 19 eval tests;
  revisor independiente sin bloqueantes en F2.
- T3, 723e846/c4f5d26: candidato local de evidencia, revisor P1/P2 corregidos
  (filtros/includes/submódulos, stat/mtime, grafts, bits POSIX), 14/14 CLI.
- Gate 723e846: 128 unitarias (122 correctas, 6 fallos preexistentes
  reproducidos en base), 19/19 evals, 10/10 shell, quickstart 17/17 por cliente.
  Gate c4f5d26: tests de merge-ready/evals y diff correctos. Gate integrado pendiente.
- No se ejecutó Claude, modelos de pago, herramientas externas ni cambios
  en perfiles activos. H1 sesiones reales, CI/estado remoto y autorizaciones de
  integración quedan pendientes. No se publica ni fusiona desde este componente.
