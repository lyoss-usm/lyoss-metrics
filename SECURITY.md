# Política de seguridad

## Reportar una vulnerabilidad

Si encuentras una vulnerabilidad, **no abras un issue público**. Usa el reporte privado de GitHub:
pestaña *Security* → *Report a vulnerability*.

Se responderá en la medida de lo posible. Es un proyecto mantenido por voluntarios.

## Alcance

Este repositorio contiene el recolector de métricas de GitHub, el modelo de datos y la documentación. No contiene credenciales:
las claves viven en Secret Manager y los archivos `.env` están excluidos del control de versiones.

Si ves un secreto expuesto en el historial, repórtalo por el mismo canal.
