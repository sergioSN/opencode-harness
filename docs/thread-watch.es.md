# Thread-watch: proponer una reanudación local segura

[English](thread-watch.md) · [Entrada de ejemplo](thread-watch.json) ·
[Política de rutinas](routine-policy.es.md) · [Lector Git](routine-reader.es.md)

Ejecuta sin conexión con Python 3 desde una revisión comprobada:

```sh
python3 -I -B scripts/thread_watch.py < docs/thread-watch.json
python3 -I -B scripts/thread_watch_demo.py
```

El ejemplo representa una edición local interrumpida cuyo intento previo
se ha confirmado como no aplicado. La primera orden propone una reserva;
la segunda demuestra una única entrada de envío simulada en una transacción
SQLite en memoria: primera reserva aceptada, duplicado denegado y
reanudación de reserva no reconciliada denegada. Ninguna ejecuta una tarea
real, guarda estado persistente, descubre sesiones ni contacta con clientes
o servicios.

## Entrada v1 y decisión

JSON UTF-8 de hasta 65 536 bytes, con los campos exactos del ejemplo, sin
duplicados y contadores enteros no negativos (no booleanos). El anfitrión
de confianza construye la petición, no el agente que solicita reanudar.

- **checkpoint**: proyecto, identificadores de tarea y acción, SHA-1 Git
  completo, generación creciente, operación, destino, estado, resultado
  observado, intentos y última contabilidad conocida de ambos ámbitos.
- **expected**: identidad/generación y comprobante actuales conservados por
  separado (SHA-256 del checkpoint en JSON compacto, claves ordenadas,
  escape ASCII y sin salto final). El anfitrión verifica independientemente
  proyecto real, revisión, tarea, acción y generación vigentes.
- **authorization_current**: verdadero solo si el anfitrión ha comprobado
  autorización vigente; falso deniega incluso con política sin cambios.
- **policy**: [rutina v1](routine-policy.es.md) actual, ambos ámbitos con
  gasto reservado y reintentos. Proyecto, operación y destino coinciden con
  el checkpoint; retry equivale a `attempts > 0`. Solo lectura, plan y
  edición local aislada. No admite abrir PR, publicar, push, merge,
  despliegue, llamada a un modelo ni operación externa. Coste desconocido
  se deniega siempre.

Solo es elegible `interrupted` con `not_started` (cero intentos) o
`not_applied` (uno o más). Este último consume un reintento en ambos
ámbitos; exige evidencia del sistema de registro. La ausencia de una
respuesta no lo demuestra. `applied`, `unknown`, `reserved`, `complete`,
`running` y `paused` no autorizan reintentos. La contabilidad no puede
retroceder; incluye intentos y reservas de ambos ámbitos. Se conservan
los significados de parada, permisos exactos, exclusión, modo y
presupuesto. Detente ante fallo de acceso o salida no reconocida.

Código 0: `decision: propose_reservation` y `reservation` propuesta con
`expected_receipt`, `id` determinista, `checkpoint` actualizado y nuevo
`receipt`. Incrementa generación e intentos, fija estado `reserved` y
resultado `unknown`, reserva el coste máximo actual e incrementa ambos
contadores de reintento si corresponde. Código 1: motivo de denegación
estable; 2: `invalid`. Repetir exactamente la entrada devuelve la misma
propuesta, no una segunda ejecución.

## Contrato del anfitrión y recuperación

La propuesta no es permiso, envío ni prueba de un cambio de estado. El
anfitrión conserva estado autoritativo, verifica comprobantes, permisos,
revisión viva y correspondencia del recurso, y concilia resultados
inciertos con el sistema de registro. Antes de actuar, compara y sustituye
atómicamente el comprobante actual, la revisión de política/autorización y
ambas cuentas, reserva la cota, persiste el nuevo checkpoint y el ID único
de envío y solo entonces despacha como máximo una vez. Protege registros
contra restauraciones y copias concurrentes. Si la finalización queda
incierta tras un reinicio, detente: no repitas una reserva pendiente.
Solo tras reconciliar independientemente, marca lo aplicado como completo
sin repetir; si se confirma que no se aplicó, crea un checkpoint nuevo
autorizado, incrementa generación, conserva contabilidad y obtén un
comprobante vigente. Una acción distinta requiere identidad y permiso
propios.

La demo SQLite prueba una reserva condicional y rechazo de duplicados en
una tarea y un par de ámbitos ficticios. No es un orquestador productivo,
un registro persistente de contabilidad multitarea ni integración nativa
con Codex/Claude/OpenCode. SHA-256 vincula contenido a una referencia de
confianza, no autentica, demuestra frescura ni evita retrocesos. El
anfitrión garantiza esas propiedades y establece permisos y costes
reales. No ejecutes una acción externa por el mero resultado de este
script; detente si no puedes verificar cualquier requisito.
