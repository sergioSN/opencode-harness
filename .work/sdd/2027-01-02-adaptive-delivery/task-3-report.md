# T3: merge-ready local

Rango `c06901c..c4f5d26`; evidencia `review-c06901c..c4f5d26.diff`.
El checker no ejecuta gates/merge ni autentica resultados. Valida contrato
opt-in, hash aprobado, revisión y base exactas, inventario completo de gates,
criterios, reviews y discrepancias. Emite un candidato local, nunca permiso.
No se instala ni se conecta a servicios externos.

## Red-green y review

- El primer test falló al no existir el CLI, luego los siete tests de
  contrato pasaron; un gate desconocido/fallido, revisión desfasada y evidencia
  humana pendiente bloquean, así como SHA/base incorrectos o árbol sucio.
- Red observado: assume-unchanged/skip-worktree ocultaban cambios, y una ref
  simbólica podía representar el destino. Ahora se bloquea.
- Review P1: `git status` puede ejecutar filtros configurados. Test inicial
  falló al no bloquearlos. Se añadió inspección de nombres de configuración
  sin includes; se bloquean includes, filtros ejecutables y gitlinks antes de
  `status`. Global/system e herencia Git no se usan; test marker ausente,
  con config de worktree y redirección de global.
- Review P2: `trustctime=false`/`checkStat=minimal` ocultaban cambios del mismo
  mtime/tamaño; se reprodujo el candidato incorrecto y corrigió. `info/grafts`
  podía falsificar ascendencia local; red y green sin aceptar grafts.
- Review P2: `filemode=false` ocultaba cambios del bit ejecutable. Caso red y
  verde fijando filemode/symlinks a true. Bloqueo conservador si el sistema
  de archivos no soporta atributos POSIX.

Independencia: revisión externa a la implementación solicitada al coordinador
revisor para los SHAs de código. La matriz CI, observaciones de repositorio
piloto y condiciones remotas se conservan pendientes, no se reetiquetan como
aceptación. El checker exige un checkout y binario Git revisados, sin actores
concurrentes modificando la configuración; no es un sandbox.

## Gate

`723e846`: quickstart Codex/Claude 17 ficheros cada uno; 128 pruebas unitarias,
122 correctas y 6 fallos de `routine_reader` (entorno `/tmp/.git`, mismos seis
fallos de ocho reproducidos en base 6d3a0e5 sin cambios); 19/19 evaluaciones y
10/10 scripts shell. Los seis fallos no se omiten ni se declaran verdes.
`c4f5d26`: 14/14 nuevas pruebas CLI (incluye metadatos POSIX corregidos),
19/19 evaluaciones y `git diff --check base..HEAD` limpio. El gate integrado
ha de volver a comprobarse después de combinar los componentes.
