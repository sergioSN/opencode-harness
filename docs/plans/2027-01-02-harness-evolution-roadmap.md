# Evolución del harness: menos interrupciones, más evidencia

Propuesta de evolución, no autorización para publicar ni ejecutar acciones externas.
Base contrastada: main, `c8980a445dae60f2583b38d055df23fd3aeac842` (2 de enero de 2027).

## Diferencias respecto al flujo de referencia

| Capacidad | Estado actual | Propuesta |
|---|---|---|
| Aprobación inicial | Flujo directo, plan ligero y SDD por riesgo; consulta ante decisión material | Agrupar preguntas y criterios en una parada para cambios no triviales; preservar el directo |
| Pruebas y correcciones | TDD, gate y vuelta al revisor; criterios SDD con IDs | Hacer visible la relación criterio → prueba → resultado también al cerrar |
| Segunda opinión | Revisor de solo lectura y revisión del diseño | Segunda opinión separada, solo por riesgo/discordancia y dentro del presupuesto |
| SAST | Gate del proyecto y revisión de dependencias | Interfaz declarativa para controles ya instalados; no requerir SaaS, licencias o CI nuevos |
| Merge | Publicación requiere autorización; rutina no permite merge/push | Estado merge-ready verificable; no fusionar automáticamente por defecto |
| Guard | Restricciones de los agentes y política de rutinas separada | Política del repo y adaptador de enforcement real según cliente; no prometer control sin enforcement |
| Evidencia final | Resultado de pruebas y limitaciones | Entrega corta con criterios, gate, revisión, riesgos y comprobaciones humanas; fotos/video solo si aportan valor |
| Reanudación | Política de rutinas y lector offline con recibos; no orquestador universal | Reanudar solo tarea identificada, desde checkpoint verificable, con permisos y presupuesto actuales |
| Reglas y skills | Catálogo offline fijado a revisión, con cuándo usar y evitar | Mantener una fuente común y expandir soporte Claude con adaptador propio |

## Fases propuestas

1. **Adaptador Claude Code** (SDD separado). Generar reglas y seis skills comunes desde una revisión fijada; agentes nativos, reviewer de solo lectura; preview/instalación/doctor/verify; respetar perfil existente; pruebas offline con perfiles temporales. Descubrimiento y ejecución real requieren evidencia separada.
2. **Entrega verificable en dos paradas.** Conservar Directo/Plan ligero/SDD. Para trabajos no triviales, checklist inicial consolidado y cierre con criterios, pruebas, diff, riesgos y comprobaciones humanas. Añadir casos de evaluación existentes sin llamadas nuevas a modelos. Criterio: un caso trivial no debe escalar, un caso con decisión sin resolver no debe editar, un caso crítico debe mantener trazabilidad.
3. **Guard y QA.** Diseñar contrato de intención y operación, límites locales, mecanismos de enforcement por cliente, y pruebas de denegación. Preferir gate del proyecto; análisis SonarQube solo cuando está configurado. No instalar servicios ni activar gasto. Criterio: un intento de push a rama protegida, una acción no autorizada y un control fallido no pueden ser etiquetados como listos por el mecanismo evaluado. No afirmar aislamiento universal si el cliente no lo permite.
4. **Segunda opinión y merge-ready.** Decidir por impacto y discrepancia; revisión sin escritura, evidencia y revisión del mismo SHA. Estado `merge-ready` no es una fusión. Criterio: cambio de SHA o gate pendiente invalida el resultado; sin segundo revisor, no simular su aprobación.
5. **Thread-watch.** Reutilizar contrato y lector de rutinas, registrar estado, propuesta de acción, receipt y reintentos; solo reanudar cuando se confirme estado y permiso vigente. Criterio: no repetir operaciones con resultado incierto, respetar revocación y coste desconocido, comprobar duplicados. Sin automatizar merge, push, despliegue o llamadas de pago.

Cada fase debe probar compatibilidad de los clientes anteriores, no modificar los pins de consumidores ni ejecutar herramientas de terceros sin autorización. La propuesta no cambia la política de despliegues ni concede permisos globales. La activación en proyectos se decide por separado.

## Puertas de aceptación

- Prueba reproducible y gate del repo en cada fase; las evaluaciones de comportamiento se mantienen separadas del descubrimiento de skills.
- Revisiones independientes solo cuando estén realmente disponibles; nunca confundir revisión propia con externa.
- Sin cambios en perfiles de usuario, secretos, servicios ni presupuestos en la fase de desarrollo.
- Las decisiones de merge automático, proveedores de análisis y políticas de ejecución que concedan permisos quedan pendientes de aprobación explícita.

Fuentes: repositorio actual (`AGENTS.md`, `skills/ship-change/SKILL.md`, `skills/verification/SKILL.md`, `docs/routine-policy.es.md`, `docs/routine-reader.es.md`, `docs/skill-catalog.es.md`, `evals/README.md`) y documentación oficial de Claude Code: [extensiones](https://code.claude.com/docs/en/features-overview), [skills](https://code.claude.com/docs/en/skills), [hooks](https://code.claude.com/docs/en/hooks), [subagentes](https://code.claude.com/docs/en/sub-agents).
