# Adaptador local de Claude Code al arnés compartido

## Problema

La instalación y el diagnóstico documentan Codex y OpenCode, pero no
Claude Code. Queremos reutilizar las seis skills y el mismo flujo de trabajo
sin bifurcar las reglas ni alterar los perfiles ya instalados.

## Alcance

- **Sí**: perfil personal local/WSL de Claude Code en una raíz existente;
  reglas comunes derivadas del mismo bloque de `AGENTS.md`, seis skills y
  tres perfiles nativos; previsualizar, instalar, verificar y diagnosticar.
- **No**: instalar Claude, consumir tokens, modificar credenciales/settings,
  hooks, plugins, permisos del cliente, proyectos, pins de consumidores ni
  publicar nada. No promete compatibilidad de nube, paquetes opcionales ni
  nuevos contratos del catálogo JSON o del actualizador (tanda posterior).

## Diseño

Usar el instalador existente (`--client claude`) y su prevalidación de
revisión y colisiones. El Makefile conserva Codex por defecto y acepta
`CLIENT=claude` en las cinco operaciones de perfil. El mismo `doctor`
acepta el cliente, verifica bytes y separa visibilidad declarada de activación.
El mapa de destino de Claude es `.claude/CLAUDE.md`, `.claude/skills/` y
`.claude/agents/`; los contenidos compartidos se leen de objetos Git del pin.
No se copian instrucciones específicas de OpenCode ni perfiles de otros
clientes. Se conservan todos los archivos de las seis skills, incluidos sus
metadatos auxiliares de otros clientes, inactivos en Claude. Los perfiles Markdown adaptan la función de los TOML:
`developer` implementa/tests, `reviewer` solo `Read/Grep/Glob` recibe el diff
como entrada (sin shell), y `janitor` solo propone limpieza: la sesión principal
la ejecutará tras la confirmación correspondiente. Ningún agente recibe permisos
adicionales ni modo de bypass. No se toca `.claude/settings.json`.

La raíz del proyecto conserva `.harness-lock.json` y `AGENTS.md`. La guía
recomienda verificar que el cliente realmente carga AGENTS.md o, si no, añadir
manualmente `@AGENTS.md` en el CLAUDE.md existente tras revisarlo. El instalador
no escribe los archivos de proyecto. Si ya hay instrucciones de Claude,
no las sobrescribe ni presume que contienen el flujo. La API y las reglas de
un agente no garantizan la política efectiva de otras herramientas del cliente.

Fuentes oficiales: [skills](https://code.claude.com/docs/en/skills),
[subagentes](https://code.claude.com/docs/en/sub-agents),
[instrucciones](https://code.claude.com/docs/en/memory).

## Casos límite

- Pin anterior al adaptador: error explícito; no move pins o crea un perfil.
- Perfil distinto, árbol de skill con extras o symlink: rechazo antes de escribir.
- Instalación repetida: no escribe de nuevo; cambios en archivos se detectan.
- CLAUDE_CONFIG_DIR, reglas locales, skills homónimas (p. ej. code-review)
  y perfiles de proyecto pueden alterar el catálogo. Doctor no simula detección.
- Falta de binario, catálogo o sesión autenticada: no confundir instalación
  con visibilidad o ejecución real. La verificación en vivo queda pendiente.

## Decisiones pendientes

| Decisión | Bloquea | Responsable | Antes de |
| --- | --- | --- | --- |
| Aprobar adopción en entornos reales y perfiles activos | Activación | Sergio | Cualquier instalación real |
| Cómo extender catálogo/paquetes opcionales/actualización y reglas de proyecto en Claude Cloud | Siguiente fase | Sergio | Antes de cambiar esos contratos |

## Alternativas descartadas

| Opción | Motivo |
| --- | --- |
| Copiar todo AGENTS.md | Incluye hechos y comandos específicos de OpenCode/WSL |
| Fork de skills para cada cliente | Divergencia de reglas, pruebas y actualizaciones |
| Instalar CLAUDE.md en cada repositorio | Modifica consumidores sin autorización |
| Habilitar Bash del revisor o hooks globales | Destruye el aislamiento o amplía la autorización; no necesario para el piloto |

## Aceptación

| ID | Evidencia automatizada |
| --- | --- |
| C1 | Make previsualiza, instala y verifica 17 ficheros desde el commit aprobado en perfil temporal; doctor confirma instalación pero no activación. |
| C2 | Colisiones, symlinks, pins incompatibles y cambios de bytes se rechazan antes de escribir. |
| C3 | Perfiles Codex siguen contando 17 ficheros, se conserva OpenCode y el proyecto; las skills son idénticas a los originales. |
| C4 | Reviewer y janitor con allowlist de lectura; no se crean settings, credenciales ni hooks. |

Aceptación humana H1: con una cuenta Claude que el usuario autorice, comprobar
las seis skills y tres roles en sesión nueva, invocar la skill instalada y
probar que reviewer no puede editar ni delegar. No se consumen tokens en C1-C4;
H1 no queda probado con tests estáticos y no autoriza activar el perfil.
