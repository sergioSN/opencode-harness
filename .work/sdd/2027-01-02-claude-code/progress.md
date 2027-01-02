# Ledger

- Base origin/main verificada (c8980a445dae60f2583b38d055df23fd3aeac842).
- Tarea 1: en curso; H1 queda pendiente de cliente autorizado.
- Dependencias: perfil se ejecuta con biblioteca estándar Python/Bash/Git/Make;
  no se añaden ni actualizan dependencias. La auditoría de dependencias de CI
  existentes queda fuera del piloto; no se han consultado avisos de CI.
- Hazards: nombres de skill nativos y override de proyecto deben verificarse
  en la sesión real; no activar en perfiles de consumidores.
- Primer incremento e70180928122fbcf6ce4256f01e709a4445edadb: prueba y revisión
  estática completadas; 6/6 tests nuevos, 18/18 evals, 10/10 suites shell.
- Gate completo no verde: 6 fallos preexistentes reproducidos en base por
  protección de `routine_reader.py` en entorno con `/tmp/.git`.
- Revisión independiente del coordinador del primer incremento sin hallazgos
  bloqueantes; quickstart comprobado 17/17. H1 pendiente; no publicar ni activar.
