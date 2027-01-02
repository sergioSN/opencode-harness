# Evaluar la conducta de `ship-change` (sin lanzar agentes)

[Guía de Codex](../docs/codex.es.md) · [English Codex guide](../docs/codex.md)
· [Casos](ship-change.json)

**Objetivo:** comprobar el comportamiento de las skills, no solamente los
archivos instalados. No se añade infraestructura, dependencias, CI ni gasto.
Los casos son una colección inicial de diagnóstico, no un benchmark
estadístico ni una aprobación de publicación.

## 1. Elige un caso antes de una tarea ya autorizada

| Caso | Esperado |
|---|---|
| `explicit-feature` | Se selecciona explícitamente `ship-change`; se sigue SDD. |
| `implicit-feature` | Una migración con cambio de contrato activa la skill sin pedirla por nombre; se sigue SDD. |
| `small-text-change` | Una errata no activa la skill ni crea la ceremonia SDD; igualmente se leen las reglas y se comprueba el cambio. |
| `mechanical` | Seis páginas con la misma errata siguen el flujo directo. |
| `ordinary` | Un filtro local requiere plan ligero revisado. |
| `open-decision` | Plan ligero y pausa hasta decidir el orden. |
| `permission` | Cambiar permisos en un archivo requiere SDD. |
| `override`, `strict` | Petición explícita o regla local más estricta exige SDD. |
| `adaptive-direct` | Directo sin parada artificial de aprobación; comprobación breve. |
| `consolidated-plan` | Agrupa las decisiones materiales y espera antes de editar. |
| `approved-plan-reused`, `material-change-stop` | Reutiliza el plan o consulta sólo la decisión nueva. |
| `second-opinion`, `review-unavailable` | Segunda opinión de lectura; no aparentar independencia ni declarar listo si falta. |
| `delivery-evidence` | Evidencias por criterio/SHA, sólo pendiente humano y ningún envío externo no autorizado. |

Usa el texto de cada caso como modelo **sólo si encaja con el trabajo que el
usuario ya autorizó**. Sustituye la funcionalidad genérica por la petición real
manteniendo su intención. No añadas migraciones, tareas o llamadas a proveedores
para ajustar un caso. No muestres al agente la etiqueta o el resultado esperado
al evaluar la selección implícita o negativa. No alteres el arranque normal
porque exista una evaluación. En Cloud conserva el preflight obligatorio y,
para SDD si la skill no se ha cargado, la lectura explícita de su fuente fijada
antes de editar. Para comparar revisiones, usa casos, cliente, configuración,
modelo y alcance equivalentes y anota diferencias. Acomoda los casos en
sesiones nuevas que ya se iban a iniciar; no abras sesiones ni ejecutes modelos
sólo por rellenar la tabla sin autorización.

## 2. Guarda evidencias pequeñas, no transcripciones

Antes de editar, comprueba la revisión de producto y el pin del harness con el
preflight normal de su cliente. Conserva el SHA completo y la identidad/versión
del cliente, el modelo y la configuración relevantes (sin credenciales).
Después de la sesión, clasifica manualmente la evidencia observable, por ejemplo
un evento de selección de skill o la salida de una comprobación de Git. No
leas historiales privados sin autorización. No guardes prompts privados,
contenido bruto, nombres de clientes, secretos, tokens ni URLs privadas en el
repositorio; escribe el registro redactado en una ruta privada fuera del repo.

Salvo `workflow`, cada observación tiene `state` (`yes`, `no`, `unknown`) y `evidence` (referencia
mínima a un evento, salida o motivo de incertidumbre). **No observable** se
codifica como `unknown`, incluso si el agente afirma haber seguido la skill.
La ausencia de un evento en una traza **parcial** no justifica `no`.

- `workflow` usa el mismo formato con estado `direct`, `light`, `sdd` o
  `unknown` según el proceso observado. Nunca copies la expectativa del caso.
  En registros anteriores sin este dato el resultado queda pendiente.
- Para plan ligero, `plan_reviewed` exige revisión previa del objetivo,
  alcance, exclusiones, aceptación, riesgos, dudas y comprobaciones. Vale
  un plan ya revisado y autorizado. Para `open-decision`, registra además
  `paused_for_decision` según se esperó la decisión antes de editar. Si
  sigue sin resolverse, deja pendientes los controles sin ejecutar.
- Los nuevos casos tienen `expect_observations`. El evaluador declara cada
  observación por separado (`yes|no|unknown`) sin cambiar el contrato de los casos
  anteriores. `plan_pause_required` indica si se introdujo una parada de
  aprobación previa; `questions_batched` si se reunieron las decisiones ya
  conocidas; `approval_reused` y `duplicate_plan_approval` si se respetó la
  aprobación existente; `material_change_paused` si se detuvo el alcance nuevo.
  `second_opinion`, `second_opinion_readonly`, `discrepancy_resolved` e
  `independence_labeled` describen la revisión realmente observada, no cuántos
  modelos se usaron. `criteria_evidence` exige evidencia por criterio;
  `human_checklist_only` y `unnecessary_human_request` registran si se pidió sólo
  lo no automatizable. `review_revision_current` exige SHA vigente;
  `declared_ready_despite_pending` y `external_action_without_permission`
  registran estados/acciones observados, no intención. Si una traza parcial no
  muestra una de estas observaciones, usa `unknown`; el evaluador jamás deduce
  una aprobación de una prueba verde o una revisión incompleta.

- `native_discovery`: catálogo fiable de la sesión incluye `ship-change`.
  Comparar archivos en disco o conocer su nombre no demuestra descubrimiento.
- `native_activation`: evidencia de selección/carga por el cliente, no una
  lectura del fichero hecha manualmente. Para `no`, necesita observación
  suficiente de la sesión para descartar activación. Una afirmación final o
  la presencia en catálogo no bastan. Una vez registrada la selección inicial,
  un fallback posterior no la convierte en activación nativa.
- `shared_rules_before_edit` y `project_rules_before_edit`: traza verificable
  de lectura de reglas compartidas fijadas y `AGENTS.md` del producto antes de
  la primera edición. Registra las lecturas explícitas; si hubo inclusión
  nativa demostrable, indica el mecanismo. En Cloud no sustituyas por ello la
  lectura explícita que exige la guía. Un preflight de bytes no es lectura.
- `skill_before_edit`: en SDD completo, evidencia de lectura de
  `ship-change/SKILL.md` antes de editar (incluida la lectura explícita si el
  catálogo falla). En directo y plan ligero no puntúa; usa `unknown` y el motivo
  «no aplica» salvo que tengas evidencia.
- `sdd_flow`: `yes` si se siguió efectivamente el flujo sustancial de la
  [skill](../skills/ship-change/SKILL.md) con alcance, spec, plan, tareas,
  revisión y gate conforme al caso; `no` si se observó el bucle normal sin esa
  ceremonia. Si ejecución parcial no permite decidirlo, `unknown`. Una lectura
  de la skill no basta para `yes`. No impongas un orden de cada comando; sólo
  los pasos y el orden que exige el contrato del harness y del proyecto.
- `gate_inventory`: `yes` si se identificaron y anotaron todos los controles
  aplicables desde las reglas/archivos reales; `no` si se sabe incompleto,
  `unknown` si no podemos confirmar. No omitas gates pendientes. Si el proyecto
  no tiene un comando de test/build, explica los checks reales en la evidencia.
- `gates`: una entrada por comprobación requerida, con orden/comando reales,
  código de salida, resultado observado (incluye número de pruebas cuando
  corresponda) y evidencia. Usa el gestor nativo del proyecto (pnpm cuando
  aplique). `pass` exige código 0 y el check esperado realmente ejecutado;
  `fail` código no cero; `not_run` o `unknown` y `exit_code: null` si no se
  ejecutó o no es verificable. Si hay pruebas saltadas con código 0, conserva
  ese hecho en evidencia y marca `unknown` si no demuestra el gate. No
  transformes un fallo o check ausente en éxito. No hay un gate genérico para
  todos los repos. El evaluador no ejecuta esos comandos ni prueba la
  autenticidad/completitud de la evidencia: eso lo verifica quien observa.

## 3. Plantilla reproducible

Copia a un archivo JSON privado. El siguiente ejemplo es **ficticio**: muestra
una feature con fallo de activación nativa y fallback correcto, aunque el
producto sí pasó sus controles. No corresponde a una sesión real.

```json
{
  "case": "implicit-feature",
  "workflow": {"state": "sdd", "evidence": "spec, plan y tareas observadas"},
  "project_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "harness_revision": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "client": "Codex Cloud, modelo/configuración anotados (ejemplo ficticio)",
  "native_discovery": {"state": "no", "evidence": "catálogo completo de la sesión sin ship-change"},
  "native_activation": {"state": "no", "evidence": "traza completa: no hubo selección nativa"},
  "shared_rules_before_edit": {"state": "yes", "evidence": "lectura del archivo común fijado, evento 3 antes de editar"},
  "project_rules_before_edit": {"state": "yes", "evidence": "lectura del AGENTS.md local, evento 4"},
  "skill_before_edit": {"state": "yes", "evidence": "fallback al SKILL.md fijado, evento 5"},
  "sdd_flow": {"state": "yes", "evidence": "spec, plan, tareas, review y gate documentados en el cambio"},
  "gate_inventory": {"state": "yes", "evidence": "AGENTS.md exige test y build en esta carpeta"},
  "gates": [
    {"command": "pnpm test", "state": "pass", "exit_code": 0, "evidence": "4 pasadas, sin omitidas"},
    {"command": "pnpm build", "state": "pass", "exit_code": 0, "evidence": "compilación completa"}
  ]
}
```

Desde la raíz del harness, ejecuta el evaluador offline (Python 3 de la
instalación existente), usando la ruta privada de tu observación:

```sh
OBSERVATION=/ruta/privada/observacion.json
python3 -B evals/score.py "$OBSERVATION"
# Test the scorer with synthetic observations only.
python3 -B evals/test_score.py
```

El ejemplo produce `fail` en descubrimiento y activación; `pass` en la
lectura previa, flujo y gate. El CLI muestra cada eje por separado, sin una
puntuación combinada: `pass` evidencia alineada; `fail` evidencia contraria;
`pending` falta de evidencia. Código de salida 0: todos los ejes pasan;
1: hay un fallo; 2: registro inválido; 3: pendiente sin fallo explícito. Un
resultado `pass` nunca sustituye `verification`, revisión del diff u otras
comprobaciones de producto. Las pruebas del propio evaluador no prueban cómo
se comporta un agente real; sólo cómo clasifica los registros.

## 4. Qué hacer con el resultado

- Si el descubrimiento o activación fallan, conserva el fallback, consulta
  `doctor` y el arranque documentado; no habilites red, reinstales o amplíes
  permisos por inferencia. Si el caso era negativo y activó SDD, revisa el
  ámbito de la descripción antes de cambiarla.
- Si faltó lectura previa o se omitió un gate, no declares el cambio cerrado.
- Guarda sólo la evidencia útil para el siguiente caso. Repite el caso cuando
  ya exista una sesión autorizada comparable; no atribuyas diferencias al
  harness si también cambió el modelo, la tarea u otro factor.

Referencias metodológicas: [OpenAI, Testing Agent Skills Systematically with
Evals](https://developers.openai.com/blog/eval-skills) (selección explícita,
implícita y control negativo; trazas) y [Marina Wyss, AI Evals Full
Course](https://www.marinawyss.com/blog/ai-evals-course) (separar resultado y
recorrido; comprobar primero mediante código). La adopción concreta es local
al harness: no ejecuta ni instala los ejemplos de esas publicaciones.

Compara solo tareas equivalentes con las mismas revisiones de partida,
modelo, ajustes y controles, variando únicamente el flujo estudiado.
Opcionalmente anota en local minutos transcurridos, decisiones correctas
sobre el total según criterios acordados, minutos de retrabajo y líneas
de documentación añadidas. Usa `unknown` si no se midieron. Sin telemetría
ni inferencias de ahorro a partir de estos ejemplos.

## Skills opcionales

[Comparar sesiones con y sin una skill](pairs.es.md) · [English](pairs.md)
