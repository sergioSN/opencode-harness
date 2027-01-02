# ai-dev-harness

[English](README.md) · [Codex](docs/codex.es.md) · [Claude Code](docs/claude.es.md) · [OpenCode](NOTAS.md#guía-de-instalación-de-opencode)

Un flujo de trabajo reutilizable para que los agentes de IA implementen, prueben y revisen cambios en Codex, OpenCode y Claude Code (piloto local).

Si alternas entre repositorios o trabajas con varios agentes, puedes compartir el proceso de revisión y mantener los comandos y las restricciones de cada proyecto en su propio `AGENTS.md`.

<a name="qué-contiene"></a>
<a name="agentes-de-opencode-y-codex"></a>
<a name="calidad-del-código-y-dependencias"></a>

## Cómo se trabaja con el arnés

**Ejemplo.** Una búsqueda pierde el filtro al volver atrás. Pide a `developer` una prueba que reproduzca el fallo y el cambio mínimo. Pide a `reviewer` que revise el diff sin editar y repite las pruebas del proyecto. `janitor` puede proponer una limpieza tras la integración, siempre con confirmación.

| Skills incluidas | Para qué sirven |
| --- | --- |
| `diagnosing-bugs` · `tdd` | Aislar la causa y avanzar con pruebas pequeñas |
| `codebase-design` · `ship-change` | Revisar interfaces y coordinar entregas con SDD completo |
| `code-review` · `verification` | Detectar regresiones y comprobar resultados antes de dar el trabajo por terminado |

Una corrección clara puede ir directa. Para el trabajo habitual, revisa un plan breve. Reserva el [SDD completo](skills/ship-change/SKILL.md) para riesgos críticos, cambios coordinados o petición expresa. `/ship` adapta el flujo en OpenCode. Pide SDD completo en `/ship` o invoca `ship-change` incluso para una errata.

En cambios no triviales, concentra las decisiones en la revisión inicial del plan y deja para el cierre solo las comprobaciones humanas pendientes. En cambios de alto riesgo o con conclusiones discrepantes, pide una segunda opinión independiente de solo lectura y no simules que existe si no está disponible.

| Control opcional desde el checkout revisado | Qué comprueba offline |
| --- | --- |
| `make guard` / `make quality-gate` | [Política de operación y evidencia de calidad](docs/guard-qa.es.md), incluido SAST si ya está configurado. |
| `make merge-ready` | [Candidato a integración](docs/merge-ready.es.md) ligado al SHA y a los controles requeridos; no fusiona. |
| `make thread-watch` / `make thread-watch-demo` | [Recuperación acotada](docs/thread-watch.es.md); el anfitrión debe verificar y reservar la reanudación. |

Estos controles requieren entradas verificadas por un anfitrión de confianza. No autorizan efectos ni los ejecutan; no instalan hooks, arrancan modelos, reanudan sesiones reales ni activan despliegues. Un pin nuevo no demuestra activación en un cliente.

<a name="codex-local-y-codex-cloud"></a>
<a name="opencode-y-openchamber"></a>

## Instalar

En Linux o WSL con Git, Bash, GNU Make y Python 3, revisa el código antes de ejecutar la prueba.

```sh
git clone https://github.com/sergioSN/ai-dev-harness.git
cd ai-dev-harness
make quickstart
make help
```

La prueba instala, verifica y diagnostica un perfil temporal que se elimina al salir. No toca el perfil activo. Usa `make docs` para localizar las guías.

| Entorno | Siguiente paso |
| --- | --- |
| [Codex local y Windows](docs/codex.es.md#instalación-en-codex-local) | Previsualiza con `make preview PROFILE="$HOME" REVISION="$(git rev-parse HEAD)"`. |
| [Codex Cloud](docs/codex.es.md#contrato-de-un-proyecto) | Fija un commit por proyecto. Verifica el perfil al empezar cada tarea. |
| [Claude Code](docs/claude.es.md) | Prueba un perfil local con `make quickstart CLIENT=claude`; verifica la sesión real por separado. |
| [OpenCode](NOTAS.md#guía-de-instalación-de-opencode) | Revisa [la configuración](opencode.jsonc). `make setup` cambia enlaces globales e instala herramientas. |
| [OpenChamber](NOTAS.md#uso-de-los-lanzadores-de-opencode-y-openchamber) | Usa el catálogo del OpenCode conectado. |

[El diagnóstico](docs/codex.es.md#diagnóstico-por-proyecto) compara el perfil con el pin del proyecto. Comprueba el catálogo en el cliente y el uso en la sesión. La instalación no garantiza activación.

<a name="comprobar-y-actualizar-el-arnés-de-un-proyecto"></a>
<a name="uso-de-los-lanzadores-de-opencode-y-openchamber"></a>
<a name="sincronizar-copias-de-sesiones-wslwindows"></a>
<a name="si-algo-falla"></a>
<a name="skills-opcionales-para-otros-proyectos"></a>

## Guías

[Actualizaciones](docs/codex.es.md#actualización-asistida) · [Lanzadores](NOTAS.md#uso-de-los-lanzadores-de-opencode-y-openchamber) · [Copias de sesiones](NOTAS.md#sincronizar-copias-de-sesiones-wslwindows) · [Diagnóstico](NOTAS.md#si-algo-falla) · [Límites de las rutinas](docs/routine-policy.es.md)

**Skills opcionales.** No hace falta instalar skills externas. Puedes consultar [improve-codebase-architecture](https://github.com/mattpocock/skills) para arquitectura, [Impeccable](https://github.com/pbakaus/impeccable) para dar coherencia a la interfaz y [Hallmark](https://github.com/Nutlope/hallmark/tree/04977e15f3dfd6ee4b74c887dac3eb52665d6c92/skills/hallmark) para páginas nuevas. [Ejemplos de diseño](NOTAS.md#hallmark)

Consulta [cuándo usar cada skill](docs/skill-catalog.es.md) sin conexión con `make catalog`. Los [paquetes de texto opcionales](docs/skill-bundle.es.md) tienen su propia revisión.

## Contribuir

Consulta [qué archivos, guías y pruebas actualizar](CONTRIBUTING.es.md) según el cambio.

<a name="notas"></a>
<a name="licencia"></a>
<a name="codex-local-y-codex-cloud-1"></a>
<a name="opencode-y-openchamber-1"></a>

[Licencia MIT](LICENSE) · [Avisos de terceros](THIRD_PARTY_NOTICES.md)
