# Diagnóstico y actualización por proyecto

## Problema

El instalador exige que el checkout coincida con el pin. Un equipo con varias
revisiones necesita saber cuál pide cada proyecto y ensayar el cambio sin
sobrescribir su perfil actual. Una guía enlazada en `AGENTS.md` puede seguir
apuntando al SHA anterior incluso si el perfil nuevo pasa la verificación.

## Alcance y diseño

Una CLI de Python y Git trabaja con objetos locales. El diagnóstico compara el
proyecto y el perfil con el commit fijado, incluso si la herramienta es más
reciente. Distingue los archivos, las herramientas solicitadas en el PATH y
los nombres observados en el catálogo del cliente. El adaptador de Codex y la
CLI comparten el inventario de archivos y la validación del manifiesto.

La actualización parte de un SHA completo revisado. Muestra el diff y, por
petición explícita, prepara un perfil de Codex aislado y un parche reversible
para una sola copia del proyecto. El usuario decide cuándo aplicar el parche,
usar el perfil, revisar el cambio en una PR y publicar su entorno.

## Casos límite y aceptación automática

- D1. Diagnosticar sin escrituras dos generaciones del adaptador, con y sin
  perfiles TOML. Un archivo ausente, modificado o redirigido falla.
- D2. Informar de reglas, skills, agentes y ejecutables. Un catálogo ausente
  queda pendiente. Si falta una skill en el catálogo, indicar cómo leerla.
- D3. Detectar vínculos de la guía a otra revisión o ruta, y aceptar proyectos
  que remitan únicamente al manifiesto.
- U1. Preparar un perfil verificable y un parche de alcance limitado.
  La previsualización y el retorno al SHA anterior conservan los datos locales.
- U2. Rechazar fuentes, revisiones y destinos inválidos, colisiones y
  personalizaciones en conflicto. Repetir el mismo cambio debe ser seguro.

Las pruebas usan las CLI y Git en directorios temporales. El equipo mantiene
los criterios en esta spec. Los comandos de negocio siguen en cada proyecto.

## Aceptación manual

P1. Ejecutar el diagnóstico, preparar, aplicar, verificar y revertir en dos
copias reales de distinta estructura. Comparar los archivos originales, pasar
las pruebas locales de cada proyecto y revisar el diff público por privacidad.

## Decisiones descartadas

Actualizar al último commit automáticamente perdería la revisión explícita.
Editar el perfil en uso haría que un cambio en un proyecto afectara a otros.
Ejecutar instaladores obtenidos del manifiesto durante el diagnóstico mezclaría
una comprobación de lectura con la ejecución de código del proyecto.

## Decisiones pendientes

Ninguna.
