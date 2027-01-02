# Contribuir a ai-dev-harness

[English](CONTRIBUTING.md) · [Inicio](README.es.md)

Actualiza juntas las filas pertinentes. Usa ejemplos ficticios y evita perfiles locales o trazas reales.

| Cambio | Archivos y comprobaciones |
| --- | --- |
| Comando u opción | Actualiza la CLI en scripts/, Makefile y su ayuda, ambos README, las guías de cada entorno en ambos idiomas y las pruebas de CLI. Ejecuta make help y los ejemplos. |
| Perfil, skill o agente | Comprueba skills/, agents/, codex/agents/, claude/agents/, scripts/harness_profile.py, manifiestos, instalador y diagnóstico. Prueba colisiones y pins anteriores. Actualiza ambas guías. |
| Entorno o configuración | Revisa opencode.jsonc, lanzadores, NOTES.md y NOTAS.md o ambas guías de Codex. Comprueba compatibilidad sin mover pins de consumidores. |
| Seguridad o licencia | Revisa reglas, permisos, procedencia, LICENSE y THIRD_PARTY_NOTICES.md. Añade pruebas de rechazo y pide revisión independiente. |
| Interfaz de producto | Contribuye en el repositorio del producto. Mantén sus datos fuera del arnés. |

Ejecuta las pruebas sin conexión en una copia limpia con Git, Python 3, Bash y GNU Make.

```sh
make quickstart
python3 -B -m unittest discover -s tests
python3 -B -m unittest discover -s evals
for test in tests/*.sh; do bash "$test" || exit 1; done
git diff --check
```

Indica las pruebas observadas y qué quedó pendiente. Las comprobaciones de OpenCode en vivo pueden recargar el servicio. Ejecútalas aparte.
