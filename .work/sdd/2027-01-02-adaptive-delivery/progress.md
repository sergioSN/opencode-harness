# SDD ledger

Base 6d3a0e5ae9c9f10028ed9a2bd2b7db08b1893f97 contrastada con origin/main.

- T1–T3 en curso. H1 (sesiones reales), fuente de CI, protecciones remotas y
  autorización de integración quedan pendientes.
- Dependencias: Python estándar, Git/Bash/Make; no se añaden ni actualizan
  paquetes. CI existente conserva sus dependencias; mantenimiento de avisos y
  versiones de runtime/CI no verificado dentro de este alcance.
- Hazards: no verificar fuentes externas desde JSON. Mantener separación entre
  evidencia y permiso. No modificar otros componentes paralelos ni sus pins.
