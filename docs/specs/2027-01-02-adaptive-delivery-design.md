# Dos paradas adaptativas y entrega verificable

## Problema

El flujo compartido ya distingue directo, plan ligero y SDD, pero no define
cómo agrupar decisiones antes de editar, cómo pedir otra opinión ante un
riesgo costoso ni qué mostrar en el cierre sin exigir reuniones adicionales.

## Alcance

- **Sí**: consolidar una primera revisión de plan/dudas cuando resulte
  aplicable y una entrega final con evidencia; mantener el flujo directo y
  la autonomía entre paradas; segunda opinión de solo lectura según riesgo.
- **No**: pedir aprobación rutinaria en cada fase; aprobar en nombre del
  usuario decisiones materiales; ejecutar merges, pushes o despliegues;
  contratar revisores/modelos; generar página/vídeo obligatorios o modificar
  autorización vigente. Los gates de seguridad siguen intactos.

## Diseño

**Parada 1, antes de editar:** para plan ligero y SDD, presenta en una sola
petición objetivo, alcance/exclusiones, criterios verificables, riesgos,
decisiones de UX relevantes, preguntas materiales y recomendación. Incluye
precondiciones de publicación explícitas. Reutiliza una aprobación existente
si cubre el mismo alcance y criterios; no solicites otra por cada documento,
rotación o task. Para directo sin ambigüedad, reproduce/comprueba, edita y
verifica sin una parada artificial. Si existe decisión material o una regla
local más estricta, se detiene el trabajo afectado.

**Entre paradas:** los implementadores resuelven bloqueos reversibles, gates,
revisiones y correcciones sin pedir nuevas decisiones ya acordadas. Una
sesión de revisión read-only distinta revisa Standards y Spec. Para riesgos
altos/costosos o desacuerdo sustantivo, solicita segunda opinión independiente
(Wiseman) si está disponible dentro de permisos/presupuesto. No encadena votos
ni impone marcas/modelos. Toda discrepancia relevante se resuelve con evidencia;
si sigue incierta, se detiene lo afectado. Si la independencia exigida no está
disponible, la aceptación queda pendiente; no llamar independiente a revisarse
uno mismo. Los cambios materiales del plan, permisos, coste o consecuencias
imprevistas requieren una nueva decisión explícita antes de continuarlos.

**Parada 2, entrega:** relaciona cada criterio material con el check o evidencia
observados para la revisión exacta. Informa gates completos, fallos, skips y
veredicto de revisión; sólo solicita comprobaciones/decisiones que precisan a
la persona. Puede terminar sin pregunta si no quedan pendientes humanos. Una
página, captura o vídeo sólo cuando aporta valor (UX, demo, explicación),
con datos sintéticos/redactados. No confundir documentación con prueba física.
Un check incompleto no se vuelve manual por conveniencia.

## Casos límite

- Errata de seis páginas: directo, sin aprobación de plan obligatoria.
- Ya hay aceptación del plan: no repetir preguntas, respetar decisiones.
- Nuevo requisito de autenticación durante el cambio: reevaluar y consultar.
- Revisor faltante: autorrevisión etiquetada; si riesgo/política exige
  independencia, no aceptarlo como sustituto.
- Discrepancia entre revisor y test: explicar y conseguir evidencia que la
  resuelva, no elegir el veredicto más favorable.
- Gate parcial/fallido: usuario no recibe «hecho»; permanece técnico pendiente.

## Decisiones pendientes

| Decisión | Bloquea | Responsable | Antes de |
| --- | --- | --- | --- |
| Qué cambios requieren una segunda opinión adicional en cada producto, más allá del mínimo de riesgo y desacuerdo | Política local más estricta | Mantenedor del proyecto | Antes de ampliar permisos/reglas locales |

## Alternativas descartadas

| Opción | Motivo |
| --- | --- |
| Forzar exactamente dos interacciones siempre | Contradice directo y puede omitir nuevas decisiones materiales |
| Exigir dos modelos/proveedores y votar | Coste, privacidad y falsa seguridad; independencia viene de evidencia/rol |
| Vídeo en toda entrega | Coste y ruido; un diff o test basta para muchos cambios |

## Aceptación

| ID | Evidencia automatizada o reproducible |
| --- | --- |
| W1 | Los escenarios directos conservan flujo directo y ausencia de plan obligatorio. |
| W2 | Los escenarios de plan consolidado, aprobación reutilizada y cambio material distinguen evidencia observada/ausente. |
| W3 | Revisor independiente no disponible, opinión por riesgo/discrepancia y revisión pendiente se puntúan explícitamente. |
| W4 | Entrega con criterios→evidencia y sólo pendientes humanos; evidencia desconocida no puntúa como verde. |
| W5 | No se confunde autonomía con autorización de push/merge/deploy; evaluaciones sin ejecución externa. |

Aceptación humana H1: ejecutar los casos al realizar trabajos autorizados en
sesiones reales (Codex/OpenCode/Claude local), conservar evidencias pequeñas y
comprobar la experiencia de una mejora directa y una tarea con decisión. No se
abren sesiones ni se consumen tokens adicionales sólo para llenar la tabla.
