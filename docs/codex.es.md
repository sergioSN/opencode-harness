# ai-dev-harness en Codex local y Codex Cloud

[English](codex.md) · [Guía de uso](../README.es.md)

Ambos entornos usan el mismo adaptador. Después de la preparación común, sigue
el recorrido que corresponda:

- **En tu equipo**, sigue la [instalación en Codex local](#instalación-en-codex-local) y abre una sesión nueva.
- **En Codex Cloud**, empieza por el [contrato del proyecto](#contrato-de-un-proyecto), prepara el entorno y verifica el arnés al abrir cada tarea.

El piloto para [Claude Code](claude.es.md) es independiente; Codex sigue siendo el cliente predeterminado.

## Preparación común

Necesitas Git, Python 3 y un checkout del repositorio canónico del arnés con
sus objetos Git. Comprueba la procedencia de la copia y el SHA completo del
commit revisado antes de ejecutar su instalador.

El instalador lee los archivos de ese commit. En el perfil predeterminado
instala las reglas comunes en `~/.codex/AGENTS.md`, los tres perfiles TOML en
`~/.codex/agents/` y las seis skills con sus referencias en `~/.agents/skills/`.
Las reglas y los comandos propios del proyecto se mantienen en su `AGENTS.md`.

En ambos recorridos, ejecuta primero la previsualización, revisa cuántos archivos
se instalarán y usa `make install` con `APPLY=1` para escribirlos. Después, `make verify` comprueba
que los archivos instalados coinciden con la revisión elegida. Repetir la
instalación de la misma revisión conserva los archivos idénticos. Si el
instalador detecta contenido distinto, un enlace simbólico de destino o un
`AGENTS.override.md`, revisa el conflicto o usa un perfil limpio.

## Instalación en Codex local

En Linux o WSL con Bash y GNU Make, ejecuta `make quickstart` en el checkout revisado para probar un perfil temporal que se elimina al terminar. Para un perfil persistente elige una carpeta existente. El ejemplo apunta al perfil personal. Revisa la vista previa antes de instalar. Solo la orden con `APPLY=1` escribe.

```sh
rev=$(git rev-parse HEAD)
make preview PROFILE="$HOME" REVISION="$rev"
make install PROFILE="$HOME" REVISION="$rev" APPLY=1
make verify PROFILE="$HOME" REVISION="$rev"
make profile-doctor PROFILE="$HOME" REVISION="$rev"
```

Sin Make o con un pin anterior, consulta [Python y PowerShell](#sin-make). Para [paquetes opcionales](skill-bundle.es.md), usa un checkout revisado compatible con `make bundle` sin cambiar el pin.

Abre una sesión nueva de un cliente compatible con subagentes personalizados.
Pide que delegue la revisión de un diff a `reviewer`. Sus comandos locales se
ejecutan con `sandbox_mode = "read-only"`. El perfil `developer` implementa
cambios y `janitor` pide confirmación antes de limpiar ramas o worktrees.
Los permisos de herramientas externas se administran en el cliente.

## Preparación de Codex Cloud

### Contrato de un proyecto

Adopta un proyecto a la vez. La raíz contiene una referencia versionada
`.harness-lock.json`:

```json
{
  "source": "https://github.com/sergioSN/ai-dev-harness",
  "revision": "<SHA revisado de 40 caracteres en minúsculas>"
}
```

El `AGENTS.md` del proyecto conserva sólo instrucciones locales (dominio,
estructura, comandos reales, límites de datos y de publicación), más un
puntero corto. Ejemplo, antes de las reglas locales:

```markdown
## Guía compartida

Usa ai-dev-harness en el SHA de `.harness-lock.json`. En Codex Cloud,
ejecuta su comprobación explícita de arranque y lee la guía compartida
antes de editar. Usa estas instrucciones para los detalles del proyecto.
```

Usa la URL canónica de `ai-dev-harness` en instalaciones nuevas. Conserva el alias `opencode-harness` si el instalador fijado solo acepta la URL anterior. Antes de cambiar el origen, actualiza el instalador a una revisión compatible con ambos nombres y verifica el perfil. Al actualizar la revisión se conserva el origen de cada guía. Este lector acepta exactamente

- `https://github.com/sergioSN/opencode-harness`
- `https://github.com/sergioSN/ai-dev-harness`

La actualización conserva delimitadores Markdown, fragmentos y enlaces a repositorios con nombres similares. La guía del arnés debe usar el commit fijado y la ruta de esa revisión (`docs/codex-cloud.md` o `docs/codex.md`).

El campo `source` identifica la fuente canónica esperada, pero validar esa
cadena no prueba que una copia fuera obtenida de allí. Verifica la procedencia
al adquirir el checkout: úsalo sólo si llegó por el conector autorizado desde
el repositorio canónico o por una copia aprobada de esa misma procedencia, y
contrasta el SHA completo con el commit que revisaste.

Ejecuta `make catalog` en la copia revisada del arnés para consultar
[recomendaciones sin conexión](skill-catalog.es.md). Valida una copia
guardada con `make catalog-check` y una revisión de confianza. Comprueba
la visibilidad y el uso por separado en la sesión actual de Codex.

Para un complemento revisado de proyecto, consulta [paquetes sin conexión](skill-bundle.es.md).

Las skills locales en `.agents/skills/` se reservan para procesos propios
del proyecto. No se copian al repo las reglas ni las skills comunes. No
elimines reglas locales de despliegue, privacidad, seguridad o pruebas al
deduplicar. Commits de tipo `ci:` y ramas `ci/` son compatibles con las
reglas compartidas.

### Instalar en el entorno de Cloud

1. Crea un entorno privado para el proyecto desde **Settings → Codex Cloud →
   Environments**. Mantén su repo como principal. Prepara por el conector
   de GitHub autorizado o por una copia aprobada un checkout del harness
   con sus objetos Git en disco. No añadas un segundo repositorio ni acceso
   de red permanente si ya puedes poner la copia durante la preparación.
2. Deja el checkout del harness en el commit exacto indicado en el manifiesto.
   Comprueba y revisa ese commit y su instalador: no ejecutes código descargado
   sin revisión, ni uses `main` ni un tag móvil.
3. En el entorno de preparación (o su **Install script** revisado), usa Python
   3 y Git preexistentes. `HARNESS_CHECKOUT` apunta al checkout preparado, no
   al repo del producto. Estas órdenes se ejecutan desde la raíz del producto:

   ```sh
   # Después de comprobar que el script coincide con el código revisado:
   make -C "$HARNESS_CHECKOUT" preview PROJECT="$PWD" PROFILE="$HOME"
   # Ejecuta la instalación sólo después de revisar la previsualización:
   make -C "$HARNESS_CHECKOUT" install PROJECT="$PWD" PROFILE="$HOME" APPLY=1
   ```

### Inicio explícito de cada tarea en Codex Cloud

No des por hecho que la capa global aparezca en el contexto de la tarea. En
el ensayo publicado, los archivos estaban presentes, pero ni las reglas
globales ni la skill se descubrieron de forma nativa al empezar. Tampoco se
pudo invocar Start skill directamente. La comprobación manual sí pudo leer
los archivos preparados, el SHA completo y las instrucciones del proyecto.

Usa **Save and publish** si procede para publicar la configuración y abre una **tarea nueva**. Comprueba qué agentes
expone la tarea antes de delegar. Desde la raíz del
proyecto, ejecuta:

```sh
make -C "$HARNESS_CHECKOUT" verify PROJECT="$PWD" PROFILE="$HOME"
```

Después de verificar, pide a Codex que lea las reglas comunes y locales desde
las rutas indicadas, y, cuando aplique, que abra `ship-change/SKILL.md` dentro
de las skills comunes y siga sus referencias. Antes de editar, debe indicar
el SHA completo, el número de ficheros verificados, una regla global y una
regla específica. Si la comprobación falla, no avances alegando que Codex ya
cargó el harness. No confundas `--verify` (comparar los bytes instalados) con
leer las reglas en la conversación.

**Sin acceso de red durante la tarea:** esta comprobación no hace descargas.
El checkout fijado **con sus objetos Git** y los archivos instalados deben
estar disponibles en el entorno publicado; con sólo el manifiesto del
proyecto no basta. Ejecuta el primer arranque en el proyecto piloto y confirma
el montaje antes de ampliar el uso. Una republicación del entorno no modifica
las tareas existentes.

### Comprobar la revisión del producto en Cloud

Verificar el pin del harness no verifica qué versión del producto tienes.
Si la tarea no puede hacer `git fetch --all`, confirma desde el conector
autorizado el repo canónico, el ref objetivo y su SHA vigente. Registra el
origen y momento del refresco del snapshot, y comprueba que la base de trabajo
local corresponde al SHA confirmado. El acceso del conector para esta
verificación funciona fuera de la VM que ejecuta la tarea. Si la base no está
confirmada o falta el commit debido, detente e informa antes de crear ramas
o redactar o actualizar specs y planes. No se relajan controles de CI,
seguridad o publicación.

## Diagnóstico por proyecto

En local y en Cloud, ejecuta `doctor` desde una copia revisada del arnés que
contenga los objetos Git de la revisión del proyecto. La herramienta puede
estar en un commit posterior, incluso si el proyecto aún usa la versión de
seis skills sin perfiles TOML. El instalador sigue exigiendo el SHA exacto.

```sh
make profile-doctor PROJECT="$PROYECTO" PROFILE="$HOME"
```

- `--home` es la carpeta que contiene `.codex/` y `.agents/`. Por defecto
  se usa el directorio personal. El diagnóstico compara los archivos completos
  y comprueba los enlaces a la guía de Codex en el `AGENTS.md` del proyecto.
  Basta con remitir al manifiesto si prefieres evitar repetir el SHA.
- Añade `--require node --require npm` si son los ejecutables que exige el
  proyecto. Se comprueba su presencia en el PATH sin ejecutarlos. Verifica
  por separado las versiones, las dependencias y las pruebas del proyecto.
- El catálogo queda pendiente hasta que aportes lo que muestra la sesión con
  `--visible-skills` y `--visible-agents`, cada lista separada por comas.
  Una lista vacía se indica con `""`. Si falta una skill, abre la ruta que
  indica el informe. Lee las reglas del proyecto, las comunes y, para SDD
  completo, `ship-change/SKILL.md`. Confirma la disponibilidad de los agentes
  en el cliente antes de delegar.

### Informes sin conexión para rutinas

Ejecuta `python3 scripts/harness.py doctor --project "$PROYECTO" --json`.
Una invocación válida imprime un objeto con `schema_version` 1, cliente y
revisión solicitada (null si se desconoce). Código 0 (`status=ok`) indica
que pasaron los controles solicitados. Código 1 (`failed`) incluye errores
de pin, guía, ejecutables ausentes (contador `missing_tools`) y comprobaciones
fallidas. Omite la opción para consultar rutas y errores locales.

- `installation` indica verified, failed o unknown si se interrumpió el diagnóstico.
- `visibility.skills` y `visibility.agents` indican visible o missing según
  las listas aportadas, unknown sin lista o not_applicable sin roles previstos.
- `manual_fallback` enumera las skills ausentes del catálogo cuyo SKILL.md
  puede leerse en un perfil verificado. Una lista vacía no recomienda acciones.
- `activation` queda en unknown. Demostrar uso exige evidencia independiente
  de la sesión. El comando no ejecuta evaluaciones de comportamiento.

Usa `--strict` para exigir `--visible-skills` y `--visible-agents` cuando
correspondan. En revisiones sin perfiles de agentes basta la lista de skills.
Una lista omitida queda en unknown. Una vacía o parcial falla en ambos modos.
`visibility_evidence` registra `provided_list` o `none` para cada catálogo.
El comando no demuestra descubrimiento nativo.

`errors` queda vacío si todo pasa. Los códigos estables de fallo omiten rutas
y mensajes de excepción.

- `pin_invalid`, `git_objects`, `guide_invalid` y `profile_invalid` identifican
  la etapa de validación fallida.
- `skills_required` y `agents_required` indican listas omitidas en modo estricto.
- `skills_missing` y `agents_missing` indican listas incompletas.
- `tool_missing` indica que falta al menos un ejecutable.

El código de salida es cero si pasan las comprobaciones solicitadas. Una lista
aportada sólo confirma nombres. La verificación en disco tampoco demuestra
que el cliente haya leído las reglas. Para comprobar los cinco enlaces y los
recursos comunes de OpenCode, añade `--client opencode`. Se respeta
`OPENCODE_CONFIG_DIR` salvo que indiques `--home`, que selecciona
`$PERFIL/.config/opencode`. Usa `make check` para consultar el servicio real.

## Evaluar la conducta de las skills en sesiones existentes

Para skills opcionales de proyecto, [compara dos observaciones existentes sin conexión](../evals/pairs.es.md).

Comprobar archivos, ver el nombre de una skill y pasar pruebas del producto son
señales distintas. Usa los [casos de selección del flujo](../evals/README.md)
(directo, plan ligero y SDD completo). Registra por separado el descubrimiento y la activación
nativa, la lectura antes de editar, el flujo apropiado y el gate real del
proyecto. Si la traza no demuestra algo, anótalo como no observable. Reutiliza
sesiones ya autorizadas y evalúa sólo observaciones mínimas redactadas, offline.
No hace falta lanzar nuevos modelos, jobs de CI ni cambiar el arranque de Cloud.

## Actualizaciones y alcance

Para cambios no triviales utiliza la revisión inicial consolidada y la entrega
de evidencia prevista por las reglas compartidas. Los controles offline
[Guard y QA](guard-qa.es.md), [merge-ready](merge-ready.es.md) y
[thread-watch](thread-watch.es.md) se ejecutan desde un checkout revisado del
arnés en el pin correspondiente. El perfil instalado no configura hooks ni un
orquestador; respeta los permisos efectivos del cliente y no autoriza efectos.

### Actualización asistida

En local y en Cloud, trabaja con una copia Git del proyecto por vez. Mantén
el perfil actual y guarda su SHA y procedencia. Desde una copia revisada del
arnés que contenga ambos commits, asigna a `PROYECTO` la ruta de la copia
del proyecto y a `NUEVA` el SHA completo de destino. Revisa antes el diff
entre el commit del manifiesto y el de destino.

```sh
python3 scripts/harness.py doctor --project "$PROYECTO"
python3 scripts/harness.py update --project "$PROYECTO" --to "$NUEVA"
```

La vista previa compara los archivos gestionados en ambos commits. `+`
indica altas, `-` bajas y `~` cambios. El parche sólo sustituye el SHA de
`.harness-lock.json` y los enlaces a la guía de Codex que duplican el pin en
`AGENTS.md`. Al cambiar entre `docs/codex-cloud.md` y `docs/codex.md` conserva
los fragmentos `#…`. Comprueba que las secciones siguen existiendo. Si ya hay
un enlace que contradice el manifiesto, resuelve la discrepancia primero.

### Ensayar en una copia limpia

Elige una carpeta nueva fuera de los dos repositorios y de los perfiles.
Mantén privado el ensayo, porque el parche puede incluir instrucciones del
proyecto. Tanto el manifiesto como `AGENTS.md` deben estar versionados y sin
cambios pendientes. La opción `--whitespace=nowarn` evita que la configuración
de Git elimine espacios de Markdown al aplicar o revertir el parche.

```sh
ENSAYO="$(mktemp -d)/ensayo"
python3 scripts/harness.py update --project "$PROYECTO" --to "$NUEVA" --prepare "$ENSAYO"
cat "$ENSAYO/project.patch"
git -C "$PROYECTO" apply --whitespace=nowarn --check "$ENSAYO/project.patch"
```

`--prepare` crea el parche y verifica un perfil independiente con los datos
del commit de destino. El proyecto, el perfil activo y los enlaces de
OpenCode quedan intactos. Si ya está fijada la revisión solicitada, no se
genera nada. Tras revisar el parche, aplícalo en la copia de prueba.

```sh
git -C "$PROYECTO" apply --whitespace=nowarn "$ENSAYO/project.patch"
python3 scripts/harness.py doctor --project "$PROYECTO" --home "$ENSAYO/profile"
```

Ejecuta los controles propios del proyecto. Para deshacer el ensayo antes de
integrarlo, revierte sólo el parche revisado y verifica el perfil original.

```sh
git -C "$PROYECTO" apply --whitespace=nowarn -R --check "$ENSAYO/project.patch"
git -C "$PROYECTO" apply --whitespace=nowarn -R "$ENSAYO/project.patch"
python3 scripts/harness.py doctor --project "$PROYECTO"
```

### Adoptar el cambio

Con el ensayo en verde, lleva el cambio de pin a una PR propia del proyecto.
Prepara un perfil limpio con el checkout en el SHA exacto y verifica la
instalación antes de usarlo. En local, abre una sesión nueva. En Cloud,
verifica antes de republicar el entorno y comprueba el arranque en una tarea
nueva. Las tareas existentes conservan su estado. Para volver atrás después
de integrar, repite el proceso indicando el SHA anterior como destino.

### Límites

- Incorpora primero proyectos activos y con autorización. No reactives proyectos
  archivados o antiguos ni cambies sus automatizaciones para desplegar el arnés.
- Para explorar el catálogo de Matt Pocock, revisa contenido y licencia, fija
  una revisión y prueba una skill por vez si cubre una necesidad real. Las
  publicaciones en un tracker requieren autorización propia.

Fuentes de OpenAI: [Entornos en la nube](https://learn.chatgpt.com/docs/environments/cloud-environments),
[descubrimiento de AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
y [ubicaciones de skills](https://learn.chatgpt.com/docs/build-skills).


## Sin Make

Para Windows con Git y Python 3, usa PowerShell desde el checkout revisado. Ejemplo con perfil temporal. Verifica el resultado de cada orden antes de continuar. Conserva el directorio solo mientras lo necesites.

```powershell
$dir = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString()))
$rev = git rev-parse HEAD
py -3 -B scripts/install-codex.py --home $dir.FullName --revision $rev
py -3 -B scripts/install-codex.py --home $dir.FullName --revision $rev --apply
py -3 -B scripts/install-codex.py --home $dir.FullName --revision $rev --verify
py -3 -B scripts/harness.py doctor --home $dir.FullName --revision $rev
```

En Cloud sin Make o con un pin anterior, usa Python desde la raíz del proyecto. Separa instalación y verificación en las mismas fases indicadas arriba.

```sh
python3 "$HARNESS_CHECKOUT/scripts/install-codex.py" --project "$PWD"
python3 "$HARNESS_CHECKOUT/scripts/install-codex.py" --project "$PWD" --apply
python3 "$HARNESS_CHECKOUT/scripts/install-codex.py" --project "$PWD" --verify
python3 "$HARNESS_CHECKOUT/scripts/harness.py" doctor --project "$PWD"
```
