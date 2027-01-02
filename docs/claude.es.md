# ai-dev-harness en Claude Code (local)

[English](claude.md) · [Guía de uso](../README.es.md)

El adaptador reutiliza las reglas compartidas de `AGENTS.md`, las seis skills
con sus referencias y los tres roles, sin depender de Codex ni OpenCode.
Claude Code debe estar instalado y configurado por separado. Estas órdenes
solo trabajan con archivos locales; no arrancan Claude ni consumen tokens.

## Instalar y verificar

Revisa la procedencia y el commit completo de la copia del arnés (Git,
Bash, GNU Make y Python 3). Usa primero un perfil temporal que se elimina
tras la verificación. Codex sigue siendo el cliente predeterminado.

```sh
rev=$(git rev-parse HEAD)
make quickstart CLIENT=claude
make preview CLIENT=claude PROFILE="$HOME" REVISION="$rev"
make install CLIENT=claude PROFILE="$HOME" REVISION="$rev" APPLY=1
make verify CLIENT=claude PROFILE="$HOME" REVISION="$rev"
make profile-doctor CLIENT=claude PROFILE="$HOME" REVISION="$rev"
```

La única orden del ejemplo que escribe en tu perfil es `make install` con
`APPLY=1`. Instala 17 ficheros versionados en `PROFILE/.claude`: `CLAUDE.md`
(reglas comunes), `skills/` (las mismas seis de Codex, incluyendo metadatos de
otros clientes que Claude no utiliza) y `agents/` (perfiles Markdown nativos).
No modifica settings, credenciales, reglas locales, otros perfiles ni proyectos.
Rechaza pins anteriores al adaptador, archivos distintos, skills con extras
y enlaces simbólicos en rutas de instalación. Si ya hay un CLAUDE.md, conserva
el original y elige una raíz aislada o revisa la integración manualmente.

Para un proyecto con `.harness-lock.json` y `AGENTS.md`, puedes pasar
`PROJECT=/ruta/al/proyecto` en lugar de `REVISION`. Consulta el [contrato
común del proyecto](codex.es.md#contrato-de-un-proyecto). La guía enlazada en
AGENTS.md, si existe, sigue siendo la de Codex del pin; no se cambia.
El proyecto puede cargar `AGENTS.md` en clientes recientes. Verifícalo en
`/memory`. Si el cliente no lo carga, integra `@AGENTS.md` manualmente en su
`CLAUDE.md`, sin borrar las instrucciones que ya tenga. No hace falta duplicar
las reglas. El instalador solo conoce el perfil `PROFILE/.claude`. Para
un perfil de prueba aislado utiliza `CLAUDE_CONFIG_DIR=<perfil>/.claude` al
lanzar tu cliente, previa revisión. Un directorio configurado distinto no se
descubre automáticamente.

## Comprobar la sesión real

Después de instalar, abre una sesión nueva con un cliente compatible y revisa
las instrucciones efectivas con `/memory`, las skills disponibles y el listado
de agentes. En particular, comprueba los homónimos (puede existir un
`code-review` incluido por Claude) y las reglas locales. Una lista de nombres
no prueba la procedencia: pide que identifique la ruta gestionada, invoca la
skill revisada explícitamente y comprueba su uso. Usa el diagnóstico CLI con
las listas observadas y `--strict`, sin deducir activación de la instalación:

```sh
python3 -B scripts/harness.py doctor --client claude --revision "$rev" --home "$HOME" \
  --visible-skills ship-change,tdd,diagnosing-bugs,codebase-design,code-review,verification \
  --visible-agents developer,reviewer,janitor --strict
```

- `developer` implementa y prueba con las herramientas del cliente autorizadas.
- `reviewer` solo tiene lectura, búsqueda y listado. Pásale el diff y los
  commits como entrada. Comprueba en una sesión real que no puede editar ni delegar.
- `janitor` propone el inventario; la sesión principal únicamente ejecuta la
  limpieza tras comprobarlo y recibir confirmación explícita.

El primer piloto prueba archivos y permisos declarados, no el runtime de
Claude. No habilita bypass de permisos, hooks ni automatización de merge.
Los paquetes de skills opcionales, catálogo JSON, actualización asistida y
Claude Code en la nube quedan fuera de este piloto. El flujo manual desde las
skills compartidas sigue disponible sin cliente específico.

Documentación oficial: [instrucciones](https://code.claude.com/docs/en/memory),
[skills](https://code.claude.com/docs/en/skills),
[subagentes](https://code.claude.com/docs/en/sub-agents).
