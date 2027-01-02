# Guard y evidencia de calidad

[English](guard-qa.md)

El guard es una comprobación determinista, no una autorización automática ni
un sustituto del sandbox o la protección de ramas. Ambas herramientas
funcionan sin conexión, sin ejecutar órdenes aportadas, contactar servicios
ni cambiar proyectos.

Desde una revisión comprobada del arnés, ejecuta los ejemplos **ficticios**:

```sh
python3 -I -B scripts/guard.py < docs/guard.json
python3 -I -B scripts/quality_gate.py < docs/quality-gate.json
```

Un resultado positivo del ejemplo no demuestra aprobación de un proyecto
real. El anfitrión aporta por separado las políticas y evidencias reales.

## Guard v1

El JSON estricto contiene versión, política y acción. La política vincula el
ID del proyecto y SHA completo en hexadecimal minúsculo (40 caracteres), un
indicador de parada, permisos exactos por operación, destinos excluidos y
refs canónicas protegidas (`refs/heads/main`, `refs/heads/develop`).
La acción identifica el mismo proyecto y revisión, una operación, un destino
opaco exacto, una ref canónica de rama o null y una cota en céntimos entera,
o null si es desconocida. IDs con minúsculas, dígitos, guiones y guiones bajos;
los destinos separan segmentos por barras. No utiliza datos secretos.

Operaciones locales admitidas: `read`, `plan`, `edit` y `check`, solo en
un área aislada autorizada y de coste cero demostrado. Por ejemplo, el permiso
`demo/src` no permite `demo/src/fichero` ni `demo/private`. Una exclusión
veta su destino y sus descendientes. Se rechazan push y merge protegidos.
Se rechazan **todos** los push, fusiones, despliegues, operaciones destructivas,
pagos, mensajes externos, shell/MCP arbitrarios y operaciones desconocidas,
también en ramas feature. Esto no revoca autorizaciones humanas separadas
fuera del arnés: impide que esta interfaz las conceda implícitamente.

Código 0 + `decision: allow` significa que los datos declarados cumplen los
límites locales declarados. Código 1, denegación; 2, entrada inválida.
El llamador debe denegar una salida ausente, inesperada, entrada malformada,
campos desconocidos, claves repetidas o tamaño superior a 64 KiB. El
comprobante SHA-256 vincula dominio y documento validado; no es firma ni
autorización.

## Límites efectivos por cliente

- **Codex / OpenCode:** conservar permisos/sandbox de cliente y protección de
  ramas. Un anfitrión o dispatcher de confianza puede llamar al guard tipado
  *antes* de ejecutar una operación mapeada. No confiar en la clasificación
  que haga el propio agente. Las instrucciones o la instalación de una skill
  no activan ningún hook. No se instala ni se afirma ningún hook automático.
- **Claude Code (perfil Bash restringido a diagnóstico):** el hook nativo
  opcional `PreToolUse` puede rechazar peticiones Bash desconocidas.
  Solo admite `git rev-parse HEAD` exacto en primer plano y sin desactivar
  sandbox; nunca emite aprobación nativa. Se deniega incluso `git status`: los
  filtros clean/process locales del repositorio podrían ejecutar código.
  Bloquea comandos compuestos, wrappers, push y otras órdenes, incluidas las
  pruebas. Para desarrollo y pruebas, usa el runner autorizado por separado
  o una sesión de developer autorizada. No confiar en este filtro si el agente
  puede modificar aliases/configuración o el script protegido.

En un perfil Claude **desechable**, el propietario puede configurar a mano
el hook síncrono Bash desde una ruta absoluta de confianza tras comprobar
que el cliente instalado admite la configuración. No copiar a un perfil
activo ni permitir que el agente lo cambie. `onFailure` requiere soporte del
cliente; verificar bloqueo real ante fallo antes de depender de él:

```json
{
  "hooks": {
    "PreToolUse": [{
      "matcher": "Bash",
      "hooks": [{
        "type": "command",
        "command": "/usr/bin/python3 -I -B '/trusted/harness/scripts/guard.py' --claude-bash-hook",
        "onFailure": "block"
      }]
    }]
  }
}
```

Comprobación sintética sin arrancar Claude:

```sh
printf '%s\n' '{"hook_event_name":"PreToolUse","tool_name":"Bash","tool_input":{"command":"git push origin main"}}' |
  python3 -I -B scripts/guard.py --claude-bash-hook
# código 2; no se ejecuta push
```

Solo controla Bash, no otros canales/herramientas, ni hooks o políticas
modificados. Activación y bloqueo de una herramienta real, y comportamiento
en caso de fallo del hook, quedan sin verificar en cliente real.
Consulta la [referencia oficial de hooks Claude Code](https://code.claude.com/docs/en/hooks)
para confirmar semántica y versión del cliente.

## Evidencia de calidad v1

Usa las órdenes existentes de test/build/lint/e2e y los análisis ya aprobados
del proyecto según proceda. El **runner de confianza** los ejecuta por
separado y registra resultados reales del commit exacto. No se añade un
ejecutor genérico de comandos.

Política: ID de proyecto, SHA exacto, lista única no vacía de IDs
`required_local_checks` y booleano `sonarqube_configured`. Evidencia: ID de
proyecto, SHA exacto y un registro por control. Control local finalizado:
código de salida entero real (cero únicamente con passed) y SHA-256 del
artefacto de resultado del runner. Pending/skipped llevan código y digest
null. SonarQube se identifica con ID/source `sonarqube`, sin código de salida
shell; anfitrión/propietario debe obtener y verificar el quality gate mediante
una integración previa aprobada. Sin configuración se rechaza la evidencia
Sonar; con configuración es obligatoria. No se configura servidor, licencia,
servicio CI, subida ni petición de pago.

Código 0 + `status: ready` exige todos los resultados necesarios y ningún
control adicional fallido, pendiente u omitido, proyecto/SHA coincidentes
y evidencia consistente. Código 1 bloquea; 2 invalida. El comprobante vincula
la entrada, no garantiza origen. Un SHA cambiado, árbol sucio o política
modificada invalida evidencias previas: el anfitrión lo comprueba antes de
cada resultado. No fabricar un comprobante positivo con datos del agente ni
interpretar ready como autorización de fusión.

## Supuestos de confianza (ambos)

El anfitrión protege ejecutable revisado, política, mapeo de destinos
canónicos, coste y evidencias de runner fuera del alcance de escritura del
agente y supervisa la herramienta real. Gestiona concurrencia, revocación,
sandbox efectivo y autorizaciones posteriores por separado. Estas
comprobaciones puras no autentican al remitente, prueban origen de
evidencias, reservan presupuesto ni aíslan procesos por sí solas.
Mantén ajustes específicos de proyectos fuera de ejemplos del arnés público.
