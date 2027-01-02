# T1: regla global adaptativa

Rango `6d3a0e5..4342df2`; evidencia `review-6d3a0e5..4342df2.diff`.
La primera parada agrupa decisiones de plan ligero/SDD y no obliga a frenar un
cambio directo sin ambigüedad. La segunda entrega criterios, gates y pendientes
humanos, con segunda opinión de lectura por riesgo/discrepancia. La autonomía
no concede autorización de integración/publicación. Los verificadores
opcionales se referencian en `2b40abb` sin activar hooks ni suponer que el
anfitrión puede confirmar resultados.

Checks de regla existentes: `test-agent-commit-example.sh` y
`test-agent-working-tree-safety.sh` pasan. Sin supuestos erróneos en el brief.
El comportamiento de las nuevas reglas se evalúa en T2. No se editaron
perfiles de consumidores ni se hizo push/merge.
