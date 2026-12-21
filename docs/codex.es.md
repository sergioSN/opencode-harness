# ai-de-harness en Codex local y Codex Cloud

[English](codex.md) · [Guía de uso](../README.es.md)

Ambos entornos usan el mismo adaptador. Después de la preparación común, sigue
el recorrido que corresponda:

- **En tu equipo**, sigue la [instalación en Codex local](#instalación-en-codex-local) y abre una sesión nueva.
- **En Codex Cloud**, empieza por el [contrato del proyecto](#contrato-de-un-proyecto), prepara el entorno y verifica el arnés al abrir cada tarea.

## Preparación común

Necesitas Git, Python 3 y un checkout del repositorio canónico del arnés con
sus objetos Git. Comprueba la procedencia de la copia y el SHA completo del
commit revisado antes de ejecutar su instalador.

El instalador lee los archivos de ese commit. En el perfil predeterminado
instala las reglas comunes en `~/.codex/AGENTS.md`, los tres perfiles TOML en
`~/.codex/agents/` y las seis skills con sus referencias en `~/.agents/skills/`.
Las reglas y los comandos propios del proyecto se mantienen en su `AGENTS.md`.

En ambos recorridos, ejecuta primero la previsualización, revisa cuántos archivos
se instalarán y usa `--apply` para escribirlos. Después, `--verify` comprueba
que los archivos instalados coinciden con la revisión elegida. Repetir la
instalación de la misma revisión conserva los archivos idénticos. Si el
instalador detecta contenido distinto, un enlace simbólico de destino o un
`AGENTS.override.md`, revisa el conflicto o usa un perfil limpio.

## Instalación en Codex local

Desde la raíz del checkout revisado del arnés, selecciona la revisión con
`--revision`. Este recorrido funciona sin crear un manifiesto de proyecto.

```sh
rev=$(git rev-parse HEAD)
python3 scripts/install-codex.py --revision "$rev"
python3 scripts/install-codex.py --revision "$rev" --apply
python3 scripts/install-codex.py --revision "$rev" --verify
```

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
  "source": "https://github.com/sergioSN/opencode-harness",
  "revision": "<SHA revisado de 40 caracteres en minúsculas>"
}
```

El `AGENTS.md` del proyecto conserva sólo instrucciones locales (dominio,
estructura, comandos reales, límites de datos y de publicación), más un
puntero corto. Ejemplo, antes de las reglas locales:

```markdown
## Guía compartida

Usa ai-de-harness en el SHA de `.harness-lock.json`. En Codex Cloud,
ejecuta su comprobación explícita de arranque y lee la guía compartida
antes de editar. Usa estas instrucciones para los detalles del proyecto.
```

El campo `source` identifica la fuente canónica esperada, pero validar esa
cadena no prueba que una copia fuera obtenida de allí. Verifica la procedencia
al adquirir el checkout: úsalo sólo si llegó por el conector autorizado desde
el repositorio canónico o por una copia aprobada de esa misma procedencia, y
contrasta el SHA completo con el commit que revisaste.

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
   python3 "$HARNESS_CHECKOUT/scripts/install-codex.py" --project "$PWD"
   # Ejecuta la instalación sólo después de revisar la previsualización:
   python3 "$HARNESS_CHECKOUT/scripts/install-codex.py" --project "$PWD" --apply
   ```

### Inicio explícito de cada tarea en Codex Cloud

No des por hecho que la capa global aparezca en el contexto de la tarea. En
el ensayo publicado, los archivos estaban presentes, pero ni las reglas
globales ni la skill se descubrieron de forma nativa al empezar. Tampoco se
pudo invocar Start skill directamente. La comprobación manual sí pudo leer
los archivos preparados, el SHA completo y las instrucciones del proyecto.

Publica la configuración y abre una **tarea nueva**. Comprueba qué agentes
expone la tarea antes de delegar. Desde la raíz del
proyecto, ejecuta:

```sh
python3 "$HARNESS_CHECKOUT/scripts/install-codex.py" --project "$PWD" --verify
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
python3 scripts/harness.py doctor --project "$PROYECTO"
# Para una instalación local sin manifiesto
python3 scripts/harness.py doctor --revision "$REVISION" --home "$PERFIL"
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
  indica el informe. Lee las reglas del proyecto, las comunes y, para cambios
  de alcance, `ship-change/SKILL.md`. Confirma la disponibilidad de los agentes
  en el cliente antes de delegar.

El código de salida es cero si pasan las comprobaciones solicitadas. Una lista
aportada sólo confirma nombres. La verificación en disco tampoco demuestra
que el cliente haya leído las reglas. Para comprobar los cinco enlaces y los
recursos comunes de OpenCode, añade `--client opencode`. Se respeta
`OPENCODE_CONFIG_DIR` salvo que indiques `--home`, que selecciona
`$PERFIL/.config/opencode`. Usa `make check` para consultar el servicio real.

## Actualizaciones y alcance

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
