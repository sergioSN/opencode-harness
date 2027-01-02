---
name: ship-change
description: Usa SDD completo por petición expresa, reglas de negocio, permisos, autenticación, persistencia, migraciones, contratos, arquitectura o entregas coordinadas entre equipos o sesiones. Respeta exigencias superiores del proyecto.
---

# Cerrar un cambio (SDD)

## Cuándo usarlo

Aplica los criterios compartidos de `AGENTS.md`. Un solo cambio de permisos
requiere este flujo. El número de archivos por sí solo no lo activa.
Usa SDD completo incluso en una errata si el usuario lo pide, si invoca
`ship-change` o si una regla del proyecto lo exige.

Solo si no se cumple ningún criterio de SDD, usa el flujo directo para una
corrección clara de bajo riesgo o el plan ligero con revisión previa para
cambios habituales. En ambos casos conserva
pruebas, revisión de solo lectura y verificación, sin iniciar estas fases.

## Fases

### 0. Alcance

Resume en una frase qué cambia, qué no cambia y cómo se reconocerá que terminó. Si el alcance cubre subsistemas independientes, divídelo en specs antes de planificar.

### 1. Diseño y spec

Aclara propósito, usuario, restricciones, casos límite y criterios de éxito antes de implementar. Pregunta las decisiones que cambian el comportamiento; registra supuestos sólo cuando no alteren el diseño.

Escribe una spec de fase en `docs/specs/YYYY-MM-DD-<slug>-design.md`. Usa `references/spec-plan.md`. Incluye problema, alcance, diseño, casos límite, decisiones pendientes y responsables, opciones descartadas, aceptación automática y humana. En cambios sustanciales, asigna IDs a los criterios y enlaza cada uno con su test o evidencia manual en la entrega; registra al responsable y pide aprobación antes de modificar un criterio material. Una spec de fase puede alimentar varios planes.

Si el cambio depende de elegir una interfaz de módulo o un seam de pruebas, usa `codebase-design` para comparar opciones antes de aprobar la spec.

### 2. Plan

Escribe un plan de tanda en `docs/plans/YYYY-MM-DD-<slug>-plan.md`. Descompón el trabajo en tareas ordenadas; cada tarea nombra archivos exactos, interfaces, pruebas y el cambio que deja el repo en verde. Usa `references/spec-plan.md`.

### Parada 1: consolidar la revisión antes de editar

Presenta spec y plan juntos: alcance/exclusiones, criterios, riesgos, UX y
preguntas materiales con recomendación y gate. Espera la decisión necesaria;
si el usuario ya aprobó el mismo alcance y criterios, reutilízala. No pidas
otra aprobación por cada brief ni por continuar el trabajo reversible. En el
flujo directo no crees esta parada artificial; para plan ligero agrupa el plan
en la conversación, sin artefactos SDD. Si cambian criterios materiales o
surgen permisos, costes o consecuencias no cubiertas, pausa la parte afectada
y consulta la nueva decisión antes de actuar.

### 3. Tareas

Guarda los artefactos en `.work/sdd/YYYY-MM-DD-<slug>/`:

- `task-N-brief.md`: contrato, archivos, interfaces, pasos y acciones que la tarea no autoriza; usa `references/brief.md`.
- `task-N-report.md`: resultado, desviaciones y supuestos o defectos del brief que se descubrieron.
- `review-<shaA>..<shaB>.diff`: entrada de review para el rango de commits de la tarea.
- `progress.md`: estado, hazards, hallazgos diferidos y escalaciones; usa `references/ledger.md`.

Al empezar una tarea, lee su brief y revisa los hazards abiertos. Si uno afecta la tarea, arréglalo primero. Trabaja en ciclos red-green pequeños con `tdd`; usa `diagnosing-bugs` cuando el bug no tenga causa o reproducción fiables. Respeta el brief, conserva cambios ajenos del working tree y añade sólo las rutas nombradas, nunca `git add -A`.

Si divides una tarea entre varios agentes, usa la sección `Delegación` del brief para dar a cada uno objetivo, contexto/restricciones, rutas de escritura exclusivas, dependencias/contrato y entregable. **No asignes rutas de escritura solapadas**: un verificador puede compartirlas sólo en lectura. Si el trabajo necesita escritores en las mismas rutas o depende de cambios aún no integrados, secuéncialo en vez de paralelizarlo. El coordinador integra las entregas y sigue siendo responsable del gate completo. Cada entrega declara estado `done|blocked|partial`, resumen de máximo 10 líneas y comandos/resultados; incorpora el detalle largo en `task-N-report.md`.

Cada tarea es un commit revisable y deja el repo en verde. Tras implementarla, ejecuta sus verificaciones y aplica `code-review` al diff y, si el entorno lo permite, solicita una revisión separada de sólo lectura. Anota el resultado y cada hallazgo diferido en el ledger antes de seguir.

Cuando el error tenga consecuencias costosas o exista desacuerdo material,
solicita una segunda opinión de solo lectura (Wiseman) sobre la misma revisión,
spec, diff y pruebas. Usa revisor independiente disponible y autorizado; no
contrates modelos ni conviertas una autorrevisión en independiente. Contrasta
los hallazgos con hechos y registra cómo se resolvió el desacuerdo. Si la
independencia requerida falta o el desacuerdo material persiste, marca el gate
pendiente y no declares el cambio listo.

### 4. Cierre (parada 2, entrega verificable)

Ejecuta el gate del proyecto en el orden documentado: tests, build, lint y end-to-end si el cambio afecta rutas públicas, paneles o autenticación. Usa `verification` antes de declarar éxito y `code-review` para la review final del rango completo.

- Actualiza la documentación `@linked` y `docs/index.md` en el mismo cambio lógico cuando corresponda.
- Contrasta la documentación con el `AGENTS.md` del proyecto; una contradicción es un defecto que hay que resolver.
- Las afirmaciones sobre tamaño o rendimiento requieren cifras medidas.
- Presenta una tabla (o lista breve) criterio → evidencia observada → estado,
  con SHA de la revisión y gates completos o pendientes. Separa fallos técnicos
  de las pruebas/decisiones que sólo puede resolver la persona, registra dueño
  y próximo paso. Si no queda una, no exijas aprobación de cierre.
- Captura/página/vídeo sólo si ayuda a entender o probar; no expongas datos ni
  sustituyas evidencia de ejecución por una explicación visual.
- Si el proyecto opta por `merge-ready`, verifica contrato de gates/criterios,
  evidencia vinculada al SHA, base y revisión; no lo confundas con permiso de
  integrar o prueba del estado remoto. Si cambia un SHA, revalida.
- No hagas merge, push, publiques, despliegues ni cambies cuentas externas sin autorización explícita del usuario para esa acción.

Una vez cerrado el cambio, registra sólo las mejoras reutilizables del flujo y propónlas por separado para revisión, sin cambiar el arnés desde el proyecto.

## Reglas contra fugas

1. **Todo hallazgo diferido tiene destino.** Asígnale una tarea o registra por qué se rechazó; nunca lo dejes como “diferido” a secas.
2. **Revisa hazards al empezar cada tarea.** Un estado intermedio roto sigue abierto hasta que se arregle o se rechace con motivo y responsable.
3. **Un doc que contradice al `AGENTS.md` es un defecto.** Resuelve la contradicción al encontrarla.
4. **Un test que nunca falló no está demostrado.** Comprueba el red esperado antes de confiar en el verde.
5. **Las afirmaciones de tamaño o rendimiento necesitan medidas.** Registra valores antes/después cuando corresponda.
6. **Las escalaciones de producto tienen sección propia en el ledger.** No las entierres en el informe de una tarea.

## Cuándo parar y preguntar

- La spec contradice el comportamiento real y no hay un valor por defecto seguro.
- Una tarea se convierte en tareas independientes o la interfaz ya no coincide con el plan.
- Falla un gate y la causa no está clara.
- El cambio contradice una instrucción explícita del proyecto.
