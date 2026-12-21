# ai-de-harness

[English](README.md) · [Instalar](#instalar) · [Guía de Codex](docs/codex.es.md) · [Notas](NOTAS.md)

Este repositorio reúne las reglas, los agentes y las guías que usamos para desarrollar
y revisar cambios con OpenCode y Codex. Puedes trabajar con Codex en local o en
Codex Cloud. Si usas OpenCode, también encontrarás lanzadores para OpenChamber.

## Cómo se trabaja con el arnés

Para corregir un fallo, el agente lee el `AGENTS.md` del proyecto, identifica
el comando de prueba, reproduce el síntoma y comprueba el arreglo. Las skills
son guías para cada paso, desde el diagnóstico hasta la verificación. Para un
cambio de mayor alcance, `ship-change` organiza la especificación, el plan, las
tareas y la revisión. En OpenCode puedes iniciar ese flujo con `/ship <feature>`.
En Codex local y Cloud puedes pedir «Usa la skill `ship-change` para este cambio».

## Qué contiene

| Pieza | Dónde encontrarla |
|---|---|
| Reglas compartidas y convenciones para trabajar en cada repositorio | [AGENTS.md](AGENTS.md) |
| Guías de desarrollo con pruebas, diagnóstico, diseño, revisión, verificación y entrega de cambios | [skills/](skills/) |
| Perfiles de los agentes | [OpenCode](agents/) · [Codex](codex/agents/) |
| Comando `/ship` de OpenCode | [commands/ship.md](commands/ship.md) |
| Configuración de OpenCode, plugins y servidores MCP | [opencode.jsonc](opencode.jsonc) |
| Lanzadores de OpenCode y OpenChamber, instalación y mantenimiento | [Makefile](Makefile) y [scripts/](scripts/) |
| Adaptador y perfiles de agentes para Codex local y Cloud | [Guía de Codex local y Codex Cloud](docs/codex.es.md) |

### Agentes de OpenCode y Codex

Puedes usar estos tres agentes en ambos clientes. OpenCode carga sus perfiles
en Markdown y el adaptador de Codex instala sus equivalentes en TOML.

| Agente | Qué hace |
|---|---|
| `developer` | Implementa el cambio, refactoriza con las pruebas en verde, actualiza la documentación y verifica el resultado. |
| `reviewer` | Revisa en **solo lectura**. Señala errores, duplicaciones, nombres confusos, pruebas ausentes y afirmaciones sin evidencia. Vuelve a revisar las correcciones. |
| `janitor` | Tras integrar una rama, identifica las ramas y los worktrees que se pueden eliminar y pide confirmación antes de borrarlos. En OpenCode también puede limpiar las sesiones asociadas. |

El flujo global define el método, no los comandos de tu proyecto: cada agente
descubre los tests leyendo tu `AGENTS.md` y tu `Makefile`, y dice de dónde los
ha sacado. Lo específico se queda en el `AGENTS.md` de cada repo, que es la
fuente de verdad del proyecto.

### Calidad del código y dependencias

Al empezar una tarea de desarrollo, el agente sigue la guía
[verification](skills/verification/SKILL.md#dependency-maintenance) y
comprueba por separado qué versiones han quedado atrás y cuáles tienen
avisos de seguridad. Si falta acceso a una fuente, queda constancia de lo
que no se pudo comprobar. Las actualizaciones autorizadas se prueban en
cambios separados. El arnés no activa bots ni programa tareas periódicas.

Con [code-review](skills/code-review/SKILL.md), el revisor compara el cambio
con el código existente. Si un cálculo de envío repite una tarifa que ya tiene su
propia función, `reviewer` señala ambas ubicaciones. `developer` reutiliza
la función, repite las mismas pruebas y devuelve el cambio a revisión.
Si pides solo una revisión, recibes el informe sin cambios en los archivos.

## Instalar

### OpenCode y OpenChamber

OpenCode lee los ajustes de `~/.config/opencode/`. La instalación local enlaza esa configuración con los archivos versionados de este repositorio.

Usa WSL, Linux o macOS con las herramientas de GNU. Necesitas OpenCode **v2** en el `PATH`, Bash, Make, Git, Python 3, Node.js y npm. Revisa [la configuración](opencode.jsonc) antes de enlazar el perfil global.

> **Claude Code.** Esta configuración fija `@openchamber/opencode-claude@1.4.1`. El [aviso de npm](https://www.npmjs.com/package/@openchamber/opencode-claude) indica que el complemento está obsoleto y que OpenCode ofrece soporte nativo desde la versión 2.2.3. Revisa tu versión y tu configuración antes de usarlo.

```sh
git clone https://github.com/sergioSN/opencode-harness.git
cd opencode-harness
mkdir -p "$HOME/projects"  # directorio del enlace de compatibilidad
make setup    # enlaza la config, instala la CLI de codegraph, y comprueba
make check    # el estado real, preguntando al propio opencode
```

Para usar OpenChamber instala la interfaz web con `npm --prefix ~/.local i -g @openchamber/web`. El lanzador de escritorio requiere además WSL y OpenChamber Desktop instalado **en Windows**. Las reglas y los agentes de OpenCode funcionan sin OpenChamber.

> **Dónde lo clones importa.** Los Makefiles de tus proyectos apuntan a este repo
> por ruta, así que si no está donde esperan, fallan al buscar los lanzadores. Si vienes del repo anterior, `make setup` deja un symlink en la
> ruta antigua y tus Makefiles siguen funcionando sin tocarlos.

### Codex local y Codex Cloud

El adaptador instala las reglas comunes, seis skills y los perfiles TOML de
`developer`, `reviewer` y `janitor`. En el cliente local, pide por ejemplo
que delegue la revisión del diff a `reviewer`.

- **Codex local.** Instala el arnés desde una revisión fijada y abre una sesión nueva. [Instalación en Codex local](docs/codex.es.md#instalación-en-codex-local).
- **Codex Cloud.** Prepara el entorno con la revisión que fija el proyecto y verifica la instalación al iniciar la tarea. [Guía para proyectos en Cloud](docs/codex.es.md#contrato-de-un-proyecto).

## Comprobar y actualizar el arnés de un proyecto

Desde este repositorio, indica la raíz del proyecto que contiene
`.harness-lock.json`. En el ejemplo, el proyecto también necesita Node.

```sh
python3 scripts/harness.py doctor --project "$PROYECTO" --require node
python3 scripts/harness.py doctor --project "$PROYECTO" --client opencode
```

El primer comando comprueba Codex local o Cloud. El segundo revisa los
enlaces y los archivos de OpenCode sin consultar ni reiniciar su servicio.
Ambos comparan el perfil con la revisión del proyecto sin escribir ni
descargar nada. Consulta [cómo comprobar el catálogo y localizar las reglas](docs/codex.es.md#diagnóstico-por-proyecto).

Para revisar el paso de un proyecto a otro commit, indica su SHA completo.

```sh
python3 scripts/harness.py update --project "$PROYECTO" --to "$NUEVA"
```

La vista previa muestra el cambio de revisión, los enlaces que habría que
ajustar y las diferencias entre perfiles de Codex. Sigue la
[actualización asistida](docs/codex.es.md#actualización-asistida) para preparar
un parche reversible y un perfil de prueba sin tocar el que usas a diario.

## Uso de los lanzadores de OpenCode y OpenChamber

```sh
make opencode            PROJECT=...   # el TUI
make opencode-web        PROJECT=...   # la web de opencode, en el 4096
make openchamber-web     PROJECT=...   # la UI de OpenChamber, en el 3001
make stop                               # para los dos servidores
make status                             # qué hay en marcha
```

**Guarda los cambios en todas las ventanas de OpenChamber Desktop antes de iniciarlo desde WSL.** El lanzador de Windows fuerza el cierre de los procesos de OpenChamber. Comprueba que WSL encuentre `cmd.exe` y pasa a Make el `PATH` de la sesión para que pueda ejecutarlo.

```sh
command -v cmd.exe && make openchamber-desktop PROJECT="$PROYECTO" PATH="$PATH"
```

Los cuatro lanzadores y los alias `desktop` y `web` necesitan `PROJECT=` para
identificar el proyecto. Puedes consultar los servicios con `make status` y
detenerlos con `make stop` desde el directorio del arnés.

Los lanzadores web y de escritorio comprueban las actualizaciones al arrancar. Usa `SKIP_UPGRADE=1` para omitir la comprobación.

**`opencode-web` te imprime una contraseña.** `opencode serve` arranca
autenticado y su API responde `401` sin ella, así que el target la captura del
log y te la enseña. Sin eso tendrías una web en blanco sin explicación.

### Sincronizar copias de sesiones WSL/Windows

Desde Ubuntu/WSL, con OpenCode V2 instalado en ambos entornos y sus servicios
locales disponibles, ejecuta:

```sh
make sync-sessions                    # previsualiza ambas direcciones
make sync-sessions APPLY=1            # sincroniza ambas direcciones
make sync-sessions APPLY=1 DIRECTION=wsl-to-windows
make sync-sessions APPLY=1 DIRECTION=windows-to-wsl
```

La herramienta usa la API HTTP completa de ambos servicios: consulta el de Windows
mediante un puente local PowerShell porque `localhost` de Windows no es accesible
directamente desde WSL. Así no usa el export truncado de la CLI ni manipula SQLite.
Importa en orden padre/hija. **Nunca reutiliza el ID original ni sobrescribe una
sesión**: cada contenido nuevo crea una sesión copia con ID determinista propio.
Las repeticiones son idempotentes. Al detectar que cambiaron tanto el origen como
su última copia, registra la divergencia y no propaga esa versión automáticamente.
Las copias no se re-sincronizan hacia el origen como sesiones nuevas.

Solo procesa directorios existentes cuya ubicación física puede verificarse:
traduce Linux/UNC WSL y rutas de unidades montadas con `wslpath`; omite las rutas
que no se pueden traducir o validar. No configura equivalencias arbitrarias de
raíces. No sincroniza borrados de sesiones.

La procedencia queda en `~/.local/state/opencode/session-sync.json`: IDs y hashes
SHA-256 de los exports de origen y destino, nunca los mensajes. El manifiesto y el
bloqueo tienen permisos privados; no ejecutes dos sincronizaciones concurrentes.
La vista previa no importa ni escribe procedencia. Los errores no muestran el
cuerpo de conversaciones ni credenciales.

Los exports se obtienen por API sin truncamiento. Para enviar a Windows se usa un
JSON temporal privado en WSL (necesario para no superar el límite de argumentos
de Windows), que se elimina al cerrar la petición; una terminación abrupta puede
dejarlo en el directorio temporal. El manifiesto no guarda contenido de sesiones.
El servicio WSL se lee desde
`~/.local/state/opencode/service.json`; el puente consulta el archivo equivalente
del perfil Windows. No envía sesiones a RuleSync ni a ningún servicio externo.
Requiere Python 3, interop WSL, PowerShell de Windows, `wslpath` y ambos servicios
de OpenCode disponibles.

## Skills opcionales para otros proyectos

OpenCode usa las skills incluidas en este repositorio. El adaptador instala
las mismas seis skills en Codex local y Codex Cloud. No hace falta instalar catálogos externos para
desarrollar con el arnés.

Si ya usas otros catálogos, pueden complementar el flujo cuando una tarea lo
requiera:

| Catálogo | Cuándo puede ayudar |
|---|---|
| [Matt Pocock — Skills for Real Engineers](https://github.com/mattpocock/skills) | Skills adicionales como `improve-codebase-architecture`, `triage` o `retro`. Este repo ya incluye adaptaciones locales de TDD, diagnóstico, diseño de módulos, review y verificación. |
| [Impeccable](https://github.com/pbakaus/impeccable) | Diseño, crítica y auditoría de interfaces en proyectos con UI. Este arnés no tiene una interfaz de producto propia. |

Son recomendaciones opcionales, no dependencias: no se instalan ni se exigen
en `make setup` o `make check`, y el SDD local funciona aunque no estén
disponibles.

## Si algo falla

### Codex local y Codex Cloud

Si falta una skill o un agente, comprueba los archivos instalados con
`--verify` según la guía de tu entorno. En Codex local, abre una sesión
nueva tras instalar los perfiles. En Cloud, comprueba qué agentes expone la
tarea y sigue el [inicio explícito de cada tarea](docs/codex.es.md#inicio-explícito-de-cada-tarea-en-codex-cloud)
si el catálogo omite una skill.

### OpenCode y OpenChamber

| Síntoma | Causa |
|---|---|
| La web de opencode carga y no muestra nada | Falta la contraseña; mira lo que imprimió el target. |
| `openchamber: not found` | Target de Make ejecutado sin `PATH` explícito. |
| `Unable to locate the opencode CLI` | Falta `OPENCODE_BINARY` en el `.bat` de la Desktop. |
| La Desktop de OpenChamber abre sin sesiones | No está conectada al server de WSL: se abrió con su propio server de Windows. |
| `[ipc] rejected ... from non-local origin` | Se cargó la UI remota en vez de la empaquetada. |
| Las dos mitades van de versiones distintas | Revisa [cómo se actualizan](NOTAS.md#actualizaciones-automáticas) y comprueba ambas instalaciones antes de permitir un cambio de versión mayor. |

```sh
make check   # pregunta a opencode qué ve, y dice qué está mal
```

Logs:

```sh
wsl -d Ubuntu -e tail -n 30 /tmp/openchamber-serve.log
wsl -d Ubuntu -e tail -n 30 /tmp/opencode-serve/4096.log
```

## Notas

Ocho reglas operativas de opencode que este repo sigue, con el porqué de cada una, en
[NOTAS.md](NOTAS.md). La que más cuesta: `opencode debug agents` y compañía no
leen el disco, preguntan al service en background, así que pueden mentir aunque
todo esté bien en el fichero.

## Licencia

[Licencia MIT](LICENSE) · [Avisos de terceros](THIRD_PARTY_NOTICES.md)
