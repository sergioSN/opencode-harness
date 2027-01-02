# T2: SDD, evidencia y evaluación de comportamiento

Rango `4342df2..c06901c`; evidencia `review-4342df2..c06901c.diff`.
Se amplían `ship-change`, `verification` y siete escenarios nuevos sintéticos
sin cambiar los nueve casos previos. Evidencia ausente queda pendiente;
un gate verde no es aprobación ni prueba independencia o ejecución externa.
Se documenta el uso de guard/quality/thread-watch sólo con checkout revisado y
evidencia obtenida de anfitrión confiable, sin activación automática.

Red: los nuevos casos fallaban con `KeyError` al no puntuar observaciones
adaptativas. Green: `python3 -B -m unittest discover -s evals`, 19/19.
`tests/test-sdd-contract.sh` pasa. Las nuevas observaciones son sintéticas:
no certifican conducta real del cliente. El revisor independiente no encontró
bloqueantes en F2. H1 del spec se conserva para sesiones reales autorizadas.
