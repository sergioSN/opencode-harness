# Merge-ready: comprobar la evidencia, no fusionar

[English](merge-ready.md) · [SDD y entrega](../skills/ship-change/SKILL.md)

Un repositorio puede optar por esta comprobación **local y de sólo lectura**.
No se activa por defecto ni ejecuta tests, CI, hooks, merge, push o despliegue.
La revisión del plan fija el inventario real de controles, criterios de
aceptación y política de review antes de implementar. Los resultados se
recopilan del trabajo autorizado sobre la revisión candidata exacta. La persona
que revisa el plan conserva el SHA-256 del contrato, fuera de las modificaciones
del implementador. Guarda ambos JSON redactados fuera del repositorio.

## Contrato revisado (JSON v1)

Ejemplo sintético; sustituye los SHAs por Git y los controles por los del
proyecto. Un `target_ref` es una rama local o remota local **no simbólica**
(`refs/heads/main`, `refs/remotes/origin/main`), y debe resolver al SHA base
revisado. No se consulta el servidor. `enabled: true` documenta el opt-in
acordado; la herramienta no verifica quién lo concedió.

```json
{
  "version": 1,
  "enabled": true,
  "base_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "target_ref": "refs/remotes/origin/main",
  "gates": [
    {"id": "unit", "command": "pnpm test"},
    {"id": "build", "command": "pnpm build"}
  ],
  "criteria": [
    {"id": "C1", "description": "Filtra por título", "kind": "automated", "gates": ["unit", "build"]},
    {"id": "H1", "description": "Comprobar accesibilidad física", "kind": "human", "gates": []}
  ],
  "review_policy": {"independent_required": true, "second_opinion_required": false}
}
```

Incluye todos los gates aplicables, también controles de calidad y regresión
si forman parte del contrato del proyecto; si el repositorio no tiene un
comando de tests, acuerda una comprobación real en su lugar. Cada ID de criterio
es distinto; los automáticos enlazan sus gates exactos y los humanos representan
sólo pruebas o decisiones que no puede completar el agente. Debe haber al menos
un gate y un criterio. Los comandos son **etiquetas de evidencia**, no scripts
que el verificador ejecuta. Los nombres de gates y criterios son identificadores
cortos (`A-Z`, `a-z`, `0-9`, `_`, `-`; hasta 63 caracteres, empiezan por
alfanumérico).

La segunda opinión de solo lectura procede si el plan la exige o existe
una discrepancia material. Frente a un riesgo alto/costoso, acuerda cómo
obtenerla dentro de permisos/presupuesto. Si falta la independencia exigida,
no reemplaces el resultado con una autorrevisión etiquetada como independiente.

## Evidencia observada (JSON v1)

Ejemplo sintético del mismo contrato. Sustituye `contract_sha256` por la
huella aprobada real; cada fila lleva los SHAs de su ejecución/observación. Los
textos de evidencia son referencias breves redactadas a resultados observados,
no comandos ni pruebas autenticadas. No guardes nombres reales, secretos,
URLs privadas, logs completos ni datos de usuarios.

```json
{
  "version": 1,
  "contract_sha256": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
  "head_sha": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "base_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "gates": [
    {"id":"unit","command":"pnpm test","head_sha":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","base_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":"pass","exit_code":0,"evidence":"12 pruebas pasaron; ejecución observada"},
    {"id":"build","command":"pnpm build","head_sha":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","base_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":"pass","exit_code":0,"evidence":"Build observado sin errores"}
  ],
  "criteria": [
    {"id":"C1","head_sha":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","base_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":"pass","evidence":"Filtro probado en el check unit"},
    {"id":"H1","head_sha":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","base_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":"pending","evidence":"Falta comprobación presencial"}
  ],
  "review": {
    "reviewer":"reviewer-a", "kind":"independent",
    "head_sha":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "base_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "standards":"clean", "spec":"clean", "evidence":"Diff de la revisión exacta"
  },
  "discrepancy": false,
  "second_opinion": null
}
```

- Gate `pass`: código 0 y ejecución requerida realmente observada, no un
  comando que salió verde saltando los checks. `fail`: código entero no cero;
  `unknown`/`not_run`: código `null`. Evidencia `pending` o gate omitido no pasan.
- Criterio `pass|fail|pending`: prueba o aceptación observada; uno automático no
  pasa si faltan o fallan sus gates. Conserva uno humano pendiente hasta que
  se complete auténticamente; nunca lo conviertas en verde por conveniencia.
- Review: `review` nulo si falta; `kind` es `independent` o `self`. Sus dos ejes
  (`standards`, `spec`) son `clean` (sin hallazgos materiales pendientes; deja
  constancia de cualquier rechazo/diferimiento aceptado), `findings` o
  `pending`. La identidad del revisor es una etiqueta seudónima, no autenticada.
- `discrepancy: true` exige una segunda opinión de lectura con identidad
  distinta de la primaria, estado limpio en ambos ejes y resolución explícita.
  Si `second_opinion_required` es verdadero, también se exige aunque no haya
  discrepancia registrada. `second_opinion` tiene los mismos campos que
  `review`, más `reason` (texto) y `discrepancy_resolved` (booleano que debe ser
  verdadero para indicar que no queda discrepancia material). No ocultes
  desacuerdos ni fabules independencia.

Los campos exactos de v1 son obligatorios (salvo que review/second_opinion sean
literalmente `null`); no se aceptan filas/IDs extra, claves duplicadas, estados
ambiguos ni registros superiores a 64 KiB. No se leen archivos/URLs referidos
por `evidence`.

## Verificar el snapshot local

Con checkout confiable y revisado, calcula la huella de los bytes del contrato
al aprobarlo. Usa la huella que guardó el revisor, no la vuelvas a calcular a
ciegas sobre un contrato cambiado. Desde el checkout del arnés:

```sh
python3 -B scripts/merge_ready.py --project /ruta/proyecto \
  --contract /ruta/contrato-revisado.json --contract-sha256 "$APPROVED_SHA256" \
  --evidence /ruta/evidencia-observada.json
```

`--evidence -` permite leer sólo la evidencia de stdin. Prueba reproducible
sin credenciales/servidor: `python3 -B tests/test_merge_ready.py` crea un Git
sintético y comprueba que las refs, índice y archivos quedan intactos.

Comprueba que HEAD y rama local de destino coincidan con el contrato/registro,
que la base sea antecesora, exista un cambio efectivo y no haya cambios locales
ni no rastreados (los archivos ignorados no forman parte del status normal de
Git). Bloquea operaciones de Git pendientes, entradas del índice marcadas
assume-unchanged/skip-worktree y refs simbólicas. Antes de status, rechaza
configuración local/worktree con includes o filtros clean/process/smudge
y submódulos no inspeccionados (gitlinks), pues status podría ejecutar código
configurado. Git global/sistema y redirecciones de entorno no se utilizan;
fija trustctime, checkStat e ignoreStat para no ocultar cambios con mtime;
filemode y symlinks se fuerzan a true para no ocultar cambios POSIX. Esto puede
bloquear conservadoramente checkouts en sistemas de archivos sin esos atributos;
el piloto requiere un entorno que los soporte.
Rechaza `info/grafts`, que podría alterar la ascendencia aparente. Ejecuta
con un PATH/binario Git de confianza y un checkout/configuración sin escritores
concurrentes.
Repite el snapshot al final.
Sólo usar con configuración Git revisada; no es un sandbox de repositorios
no confiables ni una garantía contra modificaciones concurrentes tras salir.
Los resultados sólo describen ese snapshot y las evidencias suministradas.

| Estado / código | Significado |
| --- | --- |
| `candidate` / 0 | Snapshot local y evidencias aportadas coherentes: no acredita las fuentes de evidencia ni el permiso de integración. |
| `blocked` / 1 | No habilitado, cambio de SHA/base, árbol no limpio, falta criterio, gate o revisión, discrepancia pendiente. |
| `invalid` / 2 | Contrato/huella, esquema o datos incoherentes, lectura inválida. |

La salida JSON siempre marca `remote_state: unverified`, `evidence_origin:
submitted_unverified`, `authorization: not_granted`. Enumera motivos por ID,
no el contenido de logs. Un candidato sin comprobación adicional no prueba que
los checks de CI hayan ocurrido realmente, que la rama remota siga igual, ni
que los permisos/protecciones permitan fusionar. Al cambiar el SHA, la base,
el contrato o la evidencia relevante, reevalúa. Si el usuario autoriza una
integración, verifica sus condiciones y estado remoto actuales en ese momento;
la CLI por diseño no fusiona ni publica nunca.
