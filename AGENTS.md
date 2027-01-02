# Instrucciones globales

Este fichero está enlazado en `~/.config/opencode/AGENTS.md`, así que OpenCode
lo carga en **todos** proyectos, antes que los `AGENTS.md` de cada repo.

Contiene el flujo de trabajo global y hechos verificados de esta máquina. Tus
preferencias personales (estilo de commits, cómo preguntar, qué no tocar)
irían aquí abajo: esta parte global no puede competir con el `AGENTS.md` de un
repo, que siempre se carga después.

## Hay un flujo de trabajo global: úsalo en vez de improvisar

En `~/.config/opencode/` hay cuatro piezas que se cargan en **todos** los
proyectos:

| Qué | Para qué |
|---|---|
| Agente `developer` | Implementa, refactoriza y verifica el cambio con pruebas y documentación sincronizada |
| Agente `reviewer` | Revisa en solo lectura. Tiene denegadas la edición y la delegación. La shell admite dos consultas concretas de `git diff` |
| Agente `janitor` | Limpia lo que deja una rama mergeada: worktree, rama local, rama remota y sesiones. Borra, así que primero informa |
| Skill `ship-change` | El SDD completo (spec → plan → tareas con briefs → review → ledger) para cambios críticos o coordinados |
| Comando `/ship` | Arranca el bucle con el estado de git ya en el prompt |

No los reimplementes ni los describas de memoria: están versionados aquí, y este
repo es la configuración global de opencode.

**El `AGENTS.md` de cada proyecto manda sobre ellos** para todo lo específico de
ese repo: los comandos de test reales, las reglas de negocio, qué no tocar. El
agente global define el bucle, no los comandos de tu proyecto.

<!-- BEGIN SHARED HARNESS RULES -->
## Flujo compartido de desarrollo

Lee primero las reglas específicas y el estado del proyecto. Conserva cambios
previos. Elige el flujo antes de editar según el riesgo y las decisiones,
sin usar el número de archivos como umbral. Respeta requisitos más estrictos
del proyecto y vuelve a evaluar si cambia el alcance.

- **SDD completo** con `ship-change` si se pide expresamente o se modifican
  reglas de negocio, permisos, autenticación, datos persistentes, migraciones,
  contratos o arquitectura. También si hay que coordinar entregas entre
  equipos o sesiones. Basta un archivo crítico.
- **Directo** para correcciones claras y de bajo riesgo, incluida una misma
  errata en varias páginas. Reproduce el fallo o define la comprobación.
- **Plan ligero** por defecto para el resto. Antes de editar, comparte y
  revisa un plan breve en la conversación con objetivo, alcance y exclusiones,
  criterios verificables, riesgos, preguntas materiales y cómo comprobarlo.
  No requiere crear documentos SDD.

### Parada 1: plan y decisiones, cuando aplique

Directo no necesita una aprobación de plan artificial si el cambio es claro y
no hay decisiones materiales pendientes. En plan ligero y SDD, reúne antes de
editar el objetivo, alcance/exclusiones, criterios verificables, riesgos,
decisiones de UX relevantes, preguntas materiales con una recomendación y
comprobaciones. Presenta el conjunto en una sola revisión y consulta las
preguntas que cambian el comportamiento. Si el mismo plan ya está autorizado,
no repitas la aprobación. Agrupa las preguntas que ya conoces, no las anticipes
inventando requisitos futuros.

Entre paradas, resuelve bloqueos reversibles, gates, correcciones y revisión
sin interrumpir por cada paso previamente acordado. Cualquier decisión nueva
que cambie materialmente el alcance, aceptación, permisos, coste o efectos
externos detiene sólo el trabajo afectado hasta consultar. Si una rutina no
puede consultar, déjala pendiente. Conserva sus límites y permisos; reducir
interrupciones no amplía autorizaciones.

Aplica pruebas primero cuando corresponda y verifica en el punto de entrada
real. Las skills `tdd`, `diagnosing-bugs`,
`codebase-design`, `code-review` y `verification` son el flujo común.
No dependas de lanzadores ni de nombres de agente para ejecutar ese flujo.

Al empezar cada tarea de desarrollo, sigue `Dependency maintenance` de
`verification`. Comprueba versiones y avisos de seguridad por separado.
Repite la comprobación si cambian las dependencias e informa de lo pendiente.
Mantén las actualizaciones en cambios propios y dentro del alcance autorizado.

Antes de añadir lógica, busca si ya existe la misma regla. Con las pruebas
en verde, aplica `code-review`. El revisor trabaja en solo lectura. Quien
implementa refactoriza lo necesario, repite las pruebas y devuelve el diff
a revisión. Si falta un revisor independiente, identifica la autorrevisión.
Cuando se pida solo una revisión, entrega los hallazgos sin editar.

Ante riesgo alto o costoso (por ejemplo, permisos, pérdida de datos, migración
irreversible o una decisión arquitectónica difícil de revertir) o discrepancia
material de spec/review, pide una segunda opinión de solo lectura (Wiseman)
si hay un revisor independiente disponible y autorizado. No impongas un
modelo/proveedor ni gasto. Dale el mismo SHA, criterios, diff y evidencia;
resuelve discrepancias contrastando hechos, no votando. Si la independencia
es exigida y no está disponible o sigue un desacuerdo material, el trabajo
queda pendiente de esa comprobación; etiqueta la autorrevisión como tal.

### Verificadores opcionales en el checkout revisado

Si existe el checkout revisado del arnés y un anfitrión de confianza aporta
políticas y evidencias verificadas, consulta `docs/guard-qa.es.md` y
`docs/thread-watch.es.md` de ese checkout. `scripts/guard.py` comprueba una
operación propuesta, `scripts/quality_gate.py` contrasta el inventario de
checks con resultados observados para el SHA y `scripts/thread_watch.py`
comprueba checkpoint, identidad, autorización, resultado y presupuesto antes
de proponer una reserva de reanudación. Los veredictos no son permisos,
no disparan operaciones y no se ejecutan hooks ni se reanudan sesiones por
instalar las skills. El anfitrión debe comprobar la evidencia y reservar
atómicamente antes de cualquier reintento; ausencia de respuesta no prueba
que un intento no ocurrió. Si no existen el checkout o evidencia fiable, usa
los controles nativos autorizados, declara las comprobaciones pendientes y
no sustituyas esos límites por un veredicto simulado. Incluye SonarQube sólo
si ya está configurado y autorizado; no lo instales ni contrates como gate
por defecto.

### Parada 2: entrega y comprobaciones humanas

Actualiza la documentación enlazada desde el código y ejecuta los controles
reales del proyecto. En una entrega material relaciona cada criterio con su
prueba/evidencia de la revisión exacta, gates ejecutados/no ejecutados y
resultado de la revisión. Para directo basta una comprobación breve; no
inventes documentos. Separa trabajo técnico pendiente de la lista de pruebas
o decisiones que sólo la persona puede resolver. Si no queda ninguna de
estas últimas, finaliza sin pedir aprobación rutinaria. Una página, captura o
vídeo sólo si ayuda a entender/probar el cambio y no expone datos; no es una
prueba adicional por sí sola.

Un repositorio puede optar por verificar `merge-ready`: las evidencias del
contrato aprobado deben corresponder al HEAD/base exactos y a sus gates y
criterios, con revisión vigente y sin hallazgos materiales pendientes. No
confundas una validación de evidencias aportadas con una atestación remota.
Si cambian los SHAs o el contrato hay que revalidar. Listo para revisión o
integración no significa integrado. No hagas merge, push, publiques,
despliegues ni modifiques servicios externos sin autorización explícita y
vigente para la acción correspondiente.

### Commits: convencionales, atómicos y en inglés

Está aquí, y no solo en la skill, por una razón concreta: la regla del
`developer` y la del brief de `ship-change` solo se cargan cuando estás
ejecutando ese bucle dentro de un proyecto. **Mantener este repo, o cualquier
otro, también es escribir commits**, y ahí no se cargan. Este fichero es el
único que se lee en todas las sesiones, así que la base va aquí.

**Conventional Commits.** El asunto sigue `type(scope): imperative summary`; tanto
el asunto como el cuerpo se escriben en inglés.

```
feat(auth): refresh the token before it expires
fix(db): surface migration errors
docs(readme): explain why the service uses port 4096
chore(config): align agent model settings
```

Tipos: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`,
`chore`, `revert`, `ci`. El `scope` es el ámbito del proyecto (`auth`, `db`, `ui`…); si
el proyecto declara los suyos, se usan esos.

**Atómicos.** Un commit, un cambio lógico. Dos reglas que se comprueban:

- Si el asunto necesita «and» —`fix(auth): refresh token and add retry`—,
  normalmente son dos commits.
- Si puedes decir «este commit se revierte sin tocar el otro», son dos.

Un commit atómico se revierte entero y el repo sigue compilando. Esa es la
prueba, y es más fiable que la intuición.

**El cuerpo explica el porqué; el asunto dice el qué.** El asunto va en
imperativo y sin punto. Si el *porqué* no cabe en una línea, explícalo en el
cuerpo, también en inglés.

El `AGENTS.md` de cada proyecto define lo específico de ese repo: comandos de
test, reglas de negocio y archivos que no se deben tocar. Puede añadir
restricciones, pero no rebajar el mínimo global de commits en inglés y ramas
prefijadas por tipo de cambio.

### Branches: prefijo por tipo de cambio

Nombra cada rama nueva como `<type>/<short-kebab-case>`. El prefijo describe el
tipo de cambio, no el producto, equipo ni componente:

- `feature/`: funcionalidad o capacidad nueva.
- `fix/`: corrige bugs; `bugfix/` es alias aceptado, pero se prefiere `fix/` para nuevas ramas.
- `hotfix/`: corrección urgente y muy acotada; no es sinónimo de un fix pequeño.
- Para otros trabajos, usa el tipo correspondiente: `docs/`, `style/`, `refactor/`,
  `perf/`, `test/`, `build/`, `chore/` o `revert/`. Usa `ci/` para CI.

Pon el producto o área después del tipo. Por ejemplo, la nueva funcionalidad de
aprendizaje infantil va en `feature/openchamber-child-learning-ux`, no en
`openchamber/child-learning-ux`. Una corrección de esa área sería
`fix/openchamber-drawing-controls`; una corrección urgente, `hotfix/session-auth-expired`.

### Actualiza la base antes de crear ramas o specs/planes

Antes de crear una rama o redactar/actualizar una spec o un plan, comprueba la
base más reciente para no diseñar trabajo sobre código obsoleto:

1. Ejecuta `git fetch --all` cuando el entorno tenga acceso Git autorizado, e
   identifica el remoto de integración del proyecto (normalmente `origin`).
   Revisa `git status` y conserva todo el trabajo local. En Codex Cloud sin
   acceso Git, acepta sólo un snapshot preparado por una vía autorizada.
   Confirma, antes de crear la rama o tocar la spec/plan, el repo canónico,
   el ref objetivo, su SHA vigente y el origen y momento del refresco.
   Contrasta el ref/SHA con una fuente autorizada (por ejemplo, el conector
   de GitHub) y verifica que la base local corresponde al commit confirmado.
   Si no puedes comprobar la frescura, detente e informa; no crees la rama
   ni redactes o actualices la spec o el plan sobre una base incierta.
2. Trabajo normal: elige la rama upstream más reciente, priorizando `develop`, luego `main` y `master`.
   Si sólo existe `develop` local sin upstream, pregunta;
   no supongas que está al día.
3. Crea la rama nueva directamente desde esa base. Si ya estás en una rama,
   incorpora los cambios recientes de esa base antes de redactar/actualizar una
   spec o un plan, siguiendo la política del proyecto. No uses reset, checkout
   forzado ni descartes cambios locales.
4. Si el árbol sucio o una divergencia impiden actualizar sin riesgo, para y
   pide una decisión; no continúes con una base obsoleta.

**Hotfix:** `hotfix/*` sale siempre de la última `main` upstream; si no existe,
desde `master`, aunque exista `develop`. Si esa base no puede identificarse o
actualizarse con seguridad, pregunta antes de crear la rama o redactar el plan.

### Cambios locales y trabajo sin commit

Antes de editar, registra `git status --short` y separa el estado previo del
trabajo que empieces ahora. **El origen no se deduce de `git status`.**
Sin evidencia, no llames los cambios "ajenos" ni "del usuario". Si no has confirmado
el origen, di "cambios locales previos, de origen no confirmado" y describe sólo
su estado y rutas.

Trata los cambios previos y los ficheros sin seguimiento fuera del alcance
confirmado como protegidos. No los sobrescribas, formatees, renombres, elimines,
guardes en stash, añadas al índice ni incluyas en commits/push salvo que la tarea
los nombre y el usuario autorice esa acción.
Añade sólo las rutas autorizadas por la tarea; nunca `git add -A`. Si una
operación de rama, merge o actualización puede afectar esas rutas, para y
pregunta antes de continuar.

Un push publica commits; no incluye cambios sin commit ni ficheros sin
seguimiento. Si el usuario pide «subir todos los cambios» y hay rutas locales sin commit,
pregunta qué rutas quiere incluir antes de prepararlas. Al informar, di qué quedó
local y sin publicar, sin atribuir su autoría si no está confirmada.

**El diff se lee entero antes de commitear**, y el `AGENTS.md` no se toca en un
commit «de paso»: va en su propio.

Esto no compite con el `AGENTS.md` de un proyecto: si un proyecto declara otra
cosa, manda el suyo. Lo que no puede hacer es decir menos de lo que dice esto.

Y lo revisa el `reviewer`, que mira dos cosas: que el mensaje diga «optimizado»
o «arreglado» sin la cifra que lo demuestra, y que el diff mezcle cambios sin
relación entre sí.

<!-- END SHARED HARNESS RULES -->

### Las listas de opencode van por el service, no por el disco

`opencode debug agents`, `opencode mcp list` y `opencode plugin list` **no leen
los ficheros**: preguntan al service en background, que guarda un snapshot de la
config. Por eso pueden mentir aunque el disco esté bien.

Tres casos distintos, y confundirlos cuesta mucho rato:

| Síntoma | Causa | Arreglo |
|---|---|---|
| Catálogo con los 4+3 de fábrica, `mcp list` dice que no hay servidores | Service desfasado | `opencode reload` |
| Catálogo **vacío**, y `reload` no lo arregla | Service muerto | `pkill -f 'opencode serve --service'` y deja que la CLI lo levante |
| Catálogo vacío justo después de arrancar | El service tarda unos segundos en cargar | Espera antes de preguntar |

Ese último es el que más engaña: el service se levanta por demanda, así que la
primera consulta le llega mientras todavía carga y parece un fallo de config que
no existe.

**Consecuencia práctica: antes de concluir que algo no está configurado,
comprueba si el service lo está diciendo.** Un `plugin list` que sale vacío, un
`mcp list` sin servidores o un `debug agents` con 7 son todos el mismo síntoma.

### `~/.agents/skills/` también es un sitio global

Además de `~/.config/opencode/`, opencode lee `~/.agents/skills/`, y ahí tienes
skills globales (`firebase-*`, `tailwind-css-patterns`, `supabase-*`,
`frontend-design`, `typescript-advanced-types`…). El log avisa con
`duplicate skill name` cuando un proyecto trae el mismo skill en
`.agents/skills/`: no es un error, pero el que gana es el global.

## Entorno

### El shell de fuera es PowerShell, y rompe cosas

El terminal de este harness es PowerShell, no bash. Al ejecutar comandos de
WSL **usa siempre**:

```sh
wsl -d Ubuntu --exec <comando> <args sin comillas>
```

Lo que PowerShell manipula por su cuenta y llega corrupto a WSL:

- comillas dobles y simples anidadas
- `$` (expande variables de PowerShell)
- `(`, `)`, `?`, `!`, `;`, `&`
- redirecciones y pipes

No uses `<<<` (here-strings de bash): no existen ahí. Cuando un comando tenga
comillas o caracteres raros, **escribe el script a un fichero y ejecútalo**;
eso funciona siempre:

```sh
# en vez de pelearte con el escapado
wsl -d Ubuntu --exec bash /ruta/al/script.sh
```

Dentro de esos scripts sí puedes usar bash normal: here-docs, `$(...)`,
comillas, pipes.

### El PATH no interactivo está incompleto

Una shell no interactiva de WSL **no** trae `~/.local/bin` ni
`~/.opencode/bin`. Esto ya rompió el launcher de openchamber una vez y
escondió `gh` durante meses. En scripts y Makefiles, fija el PATH:

```sh
export PATH="$HOME/.opencode/bin:$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
```

### `npm` global sin `--prefix` instala donde no toca

El `npm` del PATH es el de Hermes, y sus instalaciones globales van a
`/usr/local`, lo que duplica binarios. Usa siempre:

```sh
npm --prefix ~/.local i -g <paquete>
```

### Ficheros que no existen o no hacen lo que parecen

- `/usr/bin/timeout` es un **symlink roto**. No lo uses.
- `openchamber logs` es un `tail -f` y bloquea. Para mirar:
  `tail -n 30 /tmp/openchamber-serve.log`
- `~/.local/bin/openchamber-desktop` apunta a un directorio que ya no existe.

### La versión de opencode no tiene una fuente única, a propósito

- local: `v2.0.18`
- `npm view opencode-ai`: `1.18.32`
- `gh api repos/sst/opencode/releases/latest`: `v1.18.32`
- pero la lista de tags llega a `v2.0.18`

La causa: **v2 se publica como prerelease**, así que "latest release" de GitHub
se queda atrás. **Nunca decidas una actualización con "latest release"**: mira
los tags, o usa el mecanismo de `scripts/upgrade.sh` del repo `_openchamber`,
que bloquea los saltos de versión mayor sin `--allow-major`.

### opencode está duplicado entre WSL y Windows

Está en `%USERPROFILE%\.opencode\bin\opencode.exe`, con **config aparte**.
Actualizar el de WSL no toca el de Windows, y viceversa. Además,
`opencode debug config` muestra un origen de configuración en
`/mnt/c/Users/<usuario>/.opencode` que se escanea desde WSL: si algo parece
aparecer dos veces, mira ahí primero.

### Editar `.bat` sin romper los finales de línea

Los `.bat` de los launchers están en CRLF. La herramienta de edición normal
estrofa el salto de línea y ensucia el fichero entero de diffs. Parchéalos con
un script de perl y commitea solo el diff real.

### `make` es el único verificador fiable de tabuladores

Si una receta del Makefile lleva espacios en vez de tabulador, `make -n` falla
con "missing separator". No lo deduzcas del aspecto del fichero: ejecútalo.

### Los mensajes de commit, a fichero

`git commit -m "..."` con PowerShell expande `$HOME` dentro de las comillas y
te commitea una ruta nueva. Escribe el mensaje a un fichero temporal y usa
`git commit -F <fichero>`.

## Contribuciones a este repositorio

Solo al modificar ai-dev-harness, sigue [la matriz de contribución](CONTRIBUTING.es.md).
En el mismo cambio, sincroniza CLI y Makefile con la ayuda, README, guías EN/ES y pruebas.
Para perfiles, skills o agentes revisa además fuentes, manifiestos, instalación y diagnóstico.
Para configuración revisa compatibilidad y pins. Para seguridad o licencias revisa reglas,
procedencia y THIRD_PARTY_NOTICES.md. Las interfaces de producto van en sus propios repositorios.
