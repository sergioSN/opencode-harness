# ai-de-harness

Este arnés reúne las reglas, las guías de trabajo y las herramientas que puedes
reutilizar al desarrollar en varios proyectos. OpenCode carga la configuración
compartida, OpenChamber ofrece una interfaz para trabajar con OpenCode y Codex
Cloud puede instalar las reglas y guías desde una revisión fijada. El repositorio
conserva el nombre técnico `opencode-harness` por compatibilidad.

## Cómo se trabaja con el arnés

Para corregir un fallo, el agente lee el `AGENTS.md` del proyecto, identifica
el comando de prueba, reproduce el síntoma y comprueba el arreglo. Las skills
son guías para cada paso, desde el diagnóstico hasta la verificación. Para un
cambio de mayor alcance, `ship-change` organiza la especificación, el plan, las
tareas y la revisión. En OpenCode puedes iniciar ese flujo con `/ship <feature>`.

## Qué contiene

| Pieza | Dónde encontrarla |
|---|---|
| Reglas compartidas y convenciones para trabajar en cada repositorio | [AGENTS.md](AGENTS.md) |
| Guías de desarrollo con pruebas, diagnóstico, diseño, revisión, verificación y entrega de cambios | [skills/](skills/) |
| Agentes de OpenCode y comando para iniciar un cambio | [agents/](agents/) y [commands/ship.md](commands/ship.md) |
| Configuración de OpenCode, plugins y servidores MCP | [opencode.jsonc](opencode.jsonc) |
| Lanzadores de OpenCode y OpenChamber, instalación y mantenimiento | [Makefile](Makefile) y [scripts/](scripts/) |
| Adaptador para instalar y verificar el arnés en Codex Cloud | [Guía de Codex Cloud](docs/codex-cloud.md) |

### Los agentes de OpenCode

| Agente | Qué hace |
|---|---|
| `developer` | Lleva un cambio de principio a fin: test antes que código, docs sincronizadas, verde al terminar. |
| `reviewer` | Revisa un diff: bugs, tests que faltan, commits no atómicos, afirmaciones sin cifras detrás. **Solo lectura.** |
| `janitor` | Limpia lo que deja una rama mergeada: worktree, rama local, rama remota y sesiones. **Borra**, así que primero informa. |

El flujo global define el método, no los comandos de tu proyecto: cada agente
descubre los tests leyendo tu `AGENTS.md` y tu `Makefile`, y dice de dónde los
ha sacado. Lo específico se queda en el `AGENTS.md` de cada repo, que es la
fuente de verdad del proyecto.

## Instalar

### OpenCode y OpenChamber

OpenCode lee los ajustes de `~/.config/opencode/`. La instalación local enlaza esa configuración con los archivos versionados de este repositorio.

Hace falta WSL, Linux o macOS; el binario de opencode **v2** en el `PATH`; y
`make`, `git` y `node`.

```sh
git clone https://github.com/sergioSN/opencode-harness.git
cd opencode-harness
make setup    # enlaza la config, instala la CLI de codegraph, y comprueba
make check    # el estado real, preguntando al propio opencode
```

Los lanzadores de OpenChamber necesitan además su UI web
(`npm --prefix ~/.local i -g @openchamber/web`) y la Desktop instalada **en
Windows**. Sin nada de eso, la config y los agentes siguen funcionando.

> **Dónde lo clones importa.** Los Makefiles de tus proyectos apuntan a este repo
> por ruta, así que si no está donde esperan, fallan con un error que no se
> entiende solo. Si vienes del repo anterior, `make setup` deja un symlink en la
> ruta antigua y tus Makefiles siguen funcionando sin tocarlos.

### Codex Cloud

El [piloto para Codex Cloud](docs/codex-cloud.md) reutiliza el flujo y las
skills comunes de este repo desde una revisión fijada. No modifica la
configuración de OpenCode ni los lanzadores de OpenChamber. La prueba de
instalación se puede ejecutar con `bash tests/test-codex-adapter.sh`.

## Uso de los lanzadores

```sh
make opencode            PROJECT=...   # el TUI
make opencode-web        PROJECT=...   # la web de opencode, en el 4096
make openchamber-desktop PROJECT=...   # ventana nativa
make openchamber-web     PROJECT=...   # la UI de OpenChamber, en el 3001
make stop                               # para los dos servidores
make status                             # qué hay en marcha
```

Los cuatro lanzadores y los alias `desktop` y `web` necesitan `PROJECT=` para
identificar el proyecto. Puedes consultar los servicios con `make status` y
detenerlos con `make stop` desde el directorio del arnés.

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

El flujo de este repo es autónomo: `make setup`, `make check` y `/ship` usan las
skills locales incluidas aquí. No hace falta instalar catálogos externos para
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

| Síntoma | Causa |
|---|---|
| La web de opencode carga y no muestra nada | Falta la contraseña; mira lo que imprimió el target. |
| `openchamber: not found` | Target de Make ejecutado sin `PATH` explícito. |
| `Unable to locate the opencode CLI` | Falta `OPENCODE_BINARY` en el `.bat` de la Desktop. |
| La Desktop de OpenChamber abre sin sesiones | No está conectada al server de WSL: se abrió con su propio server de Windows. |
| `[ipc] rejected ... from non-local origin` | Se cargó la UI remota en vez de la empaquetada. |
| Las dos mitades van de versiones distintas | Se actualizó una y no la otra: `make upgrade UPGRADE_FLAGS=--allow-major`. |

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

MIT. Ver [LICENSE](LICENSE).
