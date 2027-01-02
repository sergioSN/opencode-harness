# Verificar la evidencia de merge sin ejecutar integración

## Problema

«Listo para merge» no puede inferirse de un único test verde ni de un diff
revisado antes de nuevos commits. Cada repositorio puede optar por verificar
un contrato aprobado de criterios/gates sobre un SHA concreto; el resultado
nunca concede autorización para fusionar.

## Alcance

- **Sí**: `scripts/merge_ready.py`, validador offline read-only de un contrato
  revisado más su registro de evidencias, atados a revisión base y HEAD exactos,
  con árbol limpio y rama de integración local coincidente; resultado candidato,
  bloqueado o entrada inválida.
- **No**: ejecutar gates desde JSON, emitir/validar atestaciones criptográficas,
  leer logs arbitrarios o secretos referidos por el manifiesto, actualizar
  ramas, consultar servidores, verificar CI remoto o reglas de protección,
  cambiar acceso, merge, push o deploy. No instalar hooks ni activar esta
  comprobación por defecto.

## Diseño

El contrato JSON v1 incluye `enabled`, `base_sha`, `target_ref`, SHA-256 de su
contenido revisado (conservado fuera del contrato), inventario exacto de gates
(`id`, `command` como texto), criterios (`id`, `description`, `kind`, `gates`),
`review_policy` (`independent_required`, `second_opinion_required`). Al menos
un criterio y un gate reales. Cada criterio automático enlaza uno o varios
gates del contrato; un criterio humano no enlaza gates. `target_ref` es una
referencia local explícita de rama o remoto (no alias/revisión libre).

El registro JSON v1 contiene `contract_sha256`, `head_sha`, `base_sha`, listas
de resultados de gates, criterios, dos ejes de review y segunda opinión cuando
requerida. Cada fila de evidencia se vincula al mismo `head_sha`, `base_sha`.
Gates `pass|fail|unknown|not_run` con código de salida coherente, comandos
exactos del contrato y referencia textual a la evidencia (recogida por el
revisor/coordinador autorizado). Criterios `pass|fail|pending`, textos de
evidencia; el automático no pasa si falla/falta cualquiera de sus gates.
Review primario `independent|self` y `clean|findings|pending` por eje;
segunda opinión independiente distinta, motivo y resolución. Un hallazgo
material pendiente o discrepancia no resuelta no permite estar preparado.
Se exige independencia adicional cuando así se acordó o el registro declara
un desacuerdo. El verificador no inventa la independencia ni comprueba
el contenido de una prueba o evidencia: sólo valida su contrato y coherencia.

CLI: `python3 -B scripts/merge_ready.py --project ROOT --contract PATH
--contract-sha256 SHA256 --evidence PATH`. La huella del contrato debe obtenerse
cuando se revisa el plan y mantenerse fuera de la edición del implementador.
Conserva archivos privados fuera del repo. La CLI no escribe ni ejecuta los
comandos de evidencia. Requiere root Git revisado, HEAD y ref locales exactos,
base antecesora de HEAD y cambios efectivos, árbol limpio, sin operaciones de
merge/rebase/cherry-pick pendientes; repite preflight al terminar. No incluye
rutas/comandos privados en errores. Consulta Git con no-optional-locks,
fsmonitor desactivado, no-replace-objects, sin lazy fetch ni protocolos,
trustctime/checkStat/ignoreStat seguros. Sin config global/sistema heredada.
Antes de status inspecciona nombres de configuración local/worktree sin includes;
rechaza includes, filtros ejecutables y gitlinks/submódulos no verificados.
Bloquea grafts antes de comprobar ancestry; usa un binario Git/PATH confiable y
no admite escritores concurrentes de su config durante la comprobación. Sólo
usar en checkout y configuración Git revisados; no es un sandbox.

Salida JSON v1: estado `candidate|blocked|invalid` y motivos identificados sin
secretos, SHA y huella revisados cuando válidos. `candidate` significa que
**las evidencias aportadas** y snapshot local son coherentes, no que fueron
verificadas independientemente ni que el servidor esté actualizado. Exit
0 candidato, 1 bloqueado, 2 entrada inválida. El integrador debe validar fuente
real de resultados/gates y volver a verificar el estado remoto al recibir la
autorización separada pertinente para cualquier acción. `candidate` nunca se
interpreta como permiso.

## Casos límite

- Desactivado, sin inventario, IDs duplicados, campos extra o tipos inválidos:
  rechazar sin ejecutar nada. Un repo sin opt-in no cambia su flujo habitual.
- `HEAD`/base/huella distintos, gates omitidos o evidencia para SHA anterior:
  bloquea. Códigos inconsistentes: formato inválido, nunca éxito.
- Gate desconocido/incompleto, review no independiente cuando obligatoria,
  discrepancia sin cerrar, criterio humano pendiente: bloquea.
- `target_ref` local ausente, adelantada, no antecesora; cambios locales
  (incluye no rastreados y submódulos), operaciones Git pendientes: bloquea.
- Duplicación de claves JSON y tamaño desproporcionado: inválido; no eco de
  evidencia sensible. Los comandos no son instrucciones para la CLI.

## Decisiones pendientes

| Decisión | Bloquea | Responsable | Antes de |
| --- | --- | --- | --- |
| Activar y definir gates reales en proyecto consumidor | Uso real | Mantenedor | Antes de usar resultado para una integración |
| Verificar estado/protecciones remotas y aprobar merge/push/deploy | Acción externa | Usuario autorizado | Justo antes de la acción |

## Alternativas descartadas

| Opción | Motivo |
| --- | --- |
| Ejecutar cualquier comando de gate recibido por JSON | Permite efectos no autorizados y confunde verificación con ejecución |
| Sólo comprobar `git status` y `test` | Omite criterios, review, base y SHA de evidencia |
| Hacer merge automático al pasar | Una comprobación no concede permisos ni verifica las protecciones remotas |

## Aceptación

| ID | Evidencia automatizada |
| --- | --- |
| M1 | Snapshot Git sintético limpio, contrato/huella y evidencia completos dan candidato (0) sin cambiar archivos/ref. |
| M2 | Cambio HEAD/base/ref, árbol sucio, untracked, operación Git o base no antecesora bloquean (1). |
| M3 | Gates omitidos, desconocidos, fallidos, stale, criterio manual pendiente, review/findings/discrepancia bloquean. |
| M4 | JSON duplicado/inválido, comandos/IDs ajenos, contradicción estado-exit y huella no revisada son rechazados (sin ejecutar ni exponer contenido). |
| M5 | Dos reviews independientes cuando obligatorias, identidades distintas, y resolución explícita para aceptar. |

Aceptación humana: un repositorio piloto opt-in contrasta los registros con
logs de CI, revisa el SHA y permisos remotos, y decide una integración separada.
No se realiza en este incremento.
