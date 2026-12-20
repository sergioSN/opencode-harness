# Plan de diagnóstico y actualización por proyecto

[Diseño y aceptación](../specs/2026-12-20-harness-doctor-update-design.md)

1. **D1–D3.** Compartir el inventario del instalador en `scripts/harness_profile.py`
   y añadir `doctor` en `scripts/harness.py`. Verificar `scripts/install-codex.py`,
   `tests/test-codex-adapter.sh` y `tests/test_harness.py`. Incluir el módulo en
   los cambios que prueban el sandbox en `.github/workflows/codex-reviewer.yml`.
   Documentar el punto de entrada en `README.md` y `docs/codex.md`.
2. **U1–U2.** Añadir `update` en `scripts/harness.py` usando el inventario
   compartido. Ampliar `tests/test_harness.py`, `README.md` y `docs/codex.md`.
   Probar el parche y su inverso, y la protección de los perfiles.
3. **P1.** Ensayar en copias aisladas, revisar el rango y ejecutar los contratos
   de shell y la suite de Python. Integrar el arnés tras las comprobaciones.

Cada proyecto conserva su revisión hasta que se apruebe su propia actualización.
La vuelta atrás usa el parche inverso y el perfil anterior.
