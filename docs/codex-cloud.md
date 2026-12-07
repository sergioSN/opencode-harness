# ai-de-harness en Codex local y Codex Cloud

El harness es la fuente de verdad del método de desarrollo. OpenCode conserva
sus launchers, agentes y `/ship` actuales; Codex usa las mismas seis skills con
sus referencias y las reglas compartidas de `AGENTS.md`. El nombre del
repositorio no cambia. El instalador no instala plugins, inicia servicios,
copia configuración de WSL ni lee credenciales.

## Instalación en Codex local

Desde un checkout limpio del harness en el SHA que hayas revisado, con Git,
Python 3 y el directorio de configuración predeterminado de Codex:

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
En Cloud, comprueba qué agentes expone la tarea antes de delegar.

## Contrato de un proyecto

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

## Preparación: instalar sólo una copia revisada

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

El instalador lee solamente objetos Git de esa revisión y escribe, previo
consentimiento, en `~/.codex/AGENTS.md`, `~/.codex/agents/` y `~/.agents/skills/`. No toca
la configuración global de permisos ni sobreescribe archivos diferentes. Repetir el
mismo SHA con el mismo contenido no cambia nada. Si hay una guía previa o
`AGENTS.override.md`, una skill del mismo nombre distinta, o un enlace
simbólico de destino, para: no borres la configuración existente para forzarlo.
Para una revisión posterior usa un entorno de prueba limpio o revisa
manualmente qué fusionar. Nunca apuntes este piloto a un perfil ajeno.

## Inicio explícito de cada tarea en Codex Cloud

No des por hecho que la capa global aparezca en el contexto de la tarea. En
el ensayo publicado, los archivos estaban presentes, pero ni las reglas
globales ni la skill se descubrieron de forma nativa al empezar. Tampoco se
pudo invocar Start skill directamente. La comprobación manual sí pudo leer
los archivos preparados, el SHA completo y las instrucciones del proyecto.

Publica la configuración y abre una **tarea nueva**. Desde la raíz del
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

## Frescura del repositorio del producto

Verificar el pin del harness no verifica qué versión del producto tienes.
Si la tarea no puede hacer `git fetch --all`, confirma desde el conector
autorizado el repo canónico, el ref objetivo y su SHA vigente. Registra el
origen y momento del refresco del snapshot, y comprueba que la base de trabajo
local corresponde al SHA confirmado. El acceso del conector para esta
verificación funciona fuera de la VM que ejecuta la tarea. Si la base no está
confirmada o falta el commit debido, detente e informa antes de crear ramas
o redactar o actualizar specs y planes. No se relajan controles de CI,
seguridad o publicación.

## Evolución y alcance

- Actualiza el harness con un diff revisado. Cambia cada pin en una PR propia.
  En un perfil de preparación aislado y limpio, instala el nuevo SHA revisado
  y ejecuta la verificación explícita antes de republicar el entorno. No borres
  un perfil anterior para forzar la instalación. Conserva el SHA y la procedencia
  del pin anterior: para volver atrás, restaura ese pin mediante un cambio
  revisado, prepara otro perfil limpio con la copia anterior y vuelve a verificar
  y republicar. Las tareas existentes conservan su propio estado. No actualices
  a la última rama de forma automática.
- Incorpora primero proyectos activos y con autorización. No reactives proyectos
  archivados o antiguos ni cambies sus automatizaciones para desplegar el arnés.
- Para explorar el catálogo de Matt Pocock, revisa contenido y licencia, fija
  una revisión y prueba una skill por vez si cubre una necesidad real. Las
  publicaciones en un tracker requieren autorización propia.

Fuentes de OpenAI: [Entornos en la nube](https://learn.chatgpt.com/docs/environments/cloud-environments),
[descubrimiento de AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
y [ubicaciones de skills](https://learn.chatgpt.com/docs/build-skills).
