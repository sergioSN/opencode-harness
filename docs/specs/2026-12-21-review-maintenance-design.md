# Revisión y mantenimiento durante el desarrollo

## Problema

Una regla de negocio nueva puede duplicar una función que queda fuera del diff.
Señalarla no aclara quién debe corregirla o qué debe volver a probar. Tampoco
hay una comprobación común de dependencias durante el desarrollo.

## Alcance y diseño

El contrato se aplica al mismo cambio en OpenCode y Codex local y Cloud.
El revisor compara el cambio con el código que ya resuelve el problema.
El implementador conserva una referencia de comportamiento, aplica la
corrección acotada y devuelve el resultado a revisión. Si se pidió solo
una revisión, la entrega termina en el informe.

El flujo usa las skills existentes. La comprobación de dependencias tiene
lugar dentro de la tarea, con las herramientas del proyecto. No se crean
servicios programados, no se cambian permisos de publicación y no se
actualizan las dependencias de otro proyecto al instalar el arnés.

## Casos límite y alternativas descartadas

- Dos cálculos de aspecto similar pueden responder a reglas distintas.
  Una abstracción común en ese caso acoplaría decisiones independientes.
- Permitir que el revisor escriba o ejecute cualquier comando Git quitaría
  independencia a la comprobación. El coordinador puede darle el diff completo.
- Sin catálogo de agentes se sigue la misma secuencia y se declara la
  autorrevisión. Sin fuente de avisos queda pendiente la comprobación.
- Un salto incompatible, una migración o una actualización sin pruebas
  requieren una decisión explícita antes de asumir el riesgo.

## Decisiones pendientes

Ninguna sobre el contrato. Cada proyecto decide la adopción y la publicación
de sus actualizaciones de dependencias.

## Aceptación

| ID | Comprobación | Responsable |
|---|---|---|
| R1 | Verificar el rechazo de permisos de escritura y de excepciones amplias en el perfil del revisor. | Implementador |
| R2 | Probar que los dos clientes derivan la revisión y el cambio a las mismas guías. | Implementador |
| R3 | Revisar un ejemplo con una copia real y una similitud accidental, antes y después del cambio. | Revisor |
| D1 | Distinguir avisos, versiones nuevas y comprobaciones pendientes en un proyecto con varias raíces y otro sin gestor. | Implementador |
| D2 | Verificar que la instalación conserva seis skills, tres perfiles y los controles de revisión. | Implementador |
| H1 | Confirmar que el informe deja claro quién edita, qué se ha probado y qué riesgos quedan abiertos. | Responsable del proyecto |
