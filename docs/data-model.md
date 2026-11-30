# Modelo de datos (raw)

Las tablas raw son espejo de la API: sin campos calculados y solo `INSERT`. Todas llevan las columnas de control `extraction_id`, `run_at`, `task` y `page_number` (aquí solo se listan en `extractions`); ver [ingestion.md](ingestion.md) para su uso. Las particiones usan la fecha UTC de `run_at`.

Los campos marcados *null* admiten nulos. Los campos marcados *(request)* se toman del request, no de la respuesta.

El DDL está en [`sql/ddl`](../sql/ddl).

## extractions

| Tipo | Campo | Descripción |
| --- | --- | --- |
| INT64 | extraction_id | id de la ejecucion de recoleccion |
| TIMESTAMP | run_at | Fecha y hora UTC en la que se ejecuto el inicio de la recoleccion (es el mismo valor para todas las filas de la misma extraccion) |
| STRING | task | identificador de la tarea (ver [ingestion.md](ingestion.md)) |
| STRING | endpoint | Endpoint / Recurso consultado en la llamada (/graphql para graphql) |
| INT64 | page_number | Numero secuencial de la llamada |
| BOOLEAN | has_more | si hay mas paginas despues de recibir la respuesta (false indica que es la ultima pagina y la tarea termino completa) |
| STRING | cursor | cursor enviado, null para REST |
| INT64 | code | Codigo de respuesta HTTP (0 si es la fila de terminacion de la extraccion) |
| STRING | message | mensaje de error HTTP o GraphQL, null si no hay error |
| STRING | result | resultado de la llamada succeeded / failed |

## repos

Se obtiene listando los repos disponibles en GET /orgs/{org}/repos

| Tipo | Campo | Descripción |
| --- | --- | --- |
| INT64 | id | id del repositorio |
| STRING | name | nombre del repositorio |
| STRING | full_name | nombre completo con owner incluido |
| STRING | visibility | visibilidad explicita public,private,internal |
| STRING *null* | description | descripcion del repo |
| BOOLEAN | fork | true si es un fork |
| BOOLEAN | archived | true si el repo esta en modo solo lectura |
| BOOLEAN | disabled | true si el repo esta deshabilitado |
| BOOLEAN | is_template | true si el repo es una plantilla |
| INT64 | stargazers_count | numero de estrellas del repo |
| INT64 | forks_count | numero de forks hecho al repo |
| INT64 | open_issues_count | issues y prs abiertas del repo |
| INT64 | size | tamaño en KB del repo |
| TIMESTAMP | created_at | Fecha y hora de creacion |
| TIMESTAMP | updated_at | Fecha y hora de la ultima actualizacion de metadatos o codigo |
| TIMESTAMP | pushed_at | Fecha y hora del ultimo push enviado a cualquier rama |
| BOOLEAN | has_issues | tiene issues habilitadas |
| BOOLEAN | has_projects | tiene projects habilitados |
| BOOLEAN | has_wiki | tiene wiki habilitada |
| BOOLEAN | has_pages | tiene github pages activado |
| BOOLEAN | has_discussions | tiene discusiones habilitadas |
| BOOLEAN | allow_forking | se permite realizar forks al repo |
| STRING *null* | language | Lenguaje principal detectado |
| ARRAY<STRING> | topics | Lista de tags asignados al repo |
| STRING | default_branch | nombre de la rama por defecto |
| STRING *null* | license_key (license.key) | Identificador corto de la licencia |
| STRING | custom_active (custom_properties.active) | El proyecto esta marcado como activo a la fecha "true" o "false" |
| STRING | custom_help (custom_properties.help) | El proyecto esta marcado como que necesita apoyo/ayuda "true" o "false" |
| STRING | custom_display (custom_properties.display) | Nick del repositorio para vistas publicas |

## trending_repos

Se obtiene listando los repos disponibles en GET /search/repositories con parametros de query para las fechas de creacion, orden por "attribute" y limite por "top_limit". Esto es una aproximacion de trending, ya que GH no expone un endpoint para acceder a los globales.

| Tipo | Campo | Descripción |
| --- | --- | --- |
| STRING | attribute | atributo por el cual se define la obtencion de "trending", ej: stars |
| INT64 | top_limit | limite de repositorios pedidos en la recoleccion del dato (>=100) |
| INT64 | top_ord | posicion en el top pedido en la recoleccion del dato |
| INT64 | id | id del repositorio |
| STRING | name | nombre del repositorio |
| STRING | full_name | nombre completo con owner incluido |
| STRING | visibility | visibilidad explicita public,private,internal |
| STRING *null* | description | descripcion del repo |
| BOOLEAN | fork | true si es un fork |
| BOOLEAN | archived | true si el repo esta en modo solo lectura |
| BOOLEAN | disabled | true si el repo esta deshabilitado |
| BOOLEAN | is_template | true si el repo es una plantilla |
| INT64 | stargazers_count | numero de estrellas del repo |
| INT64 | forks_count | numero de forks hecho al repo |
| INT64 | open_issues_count | issues y prs abiertas del repo |
| INT64 | size | tamaño en KB del repo |
| TIMESTAMP | created_at | Fecha y hora de creacion |
| TIMESTAMP | updated_at | Fecha y hora de la ultima actualizacion de metadatos o codigo |
| TIMESTAMP | pushed_at | Fecha y hora del ultimo push enviado a cualquier rama |
| BOOLEAN | has_issues | tiene issues habilitadas |
| BOOLEAN | has_projects | tiene projects habilitados |
| BOOLEAN | has_wiki | tiene wiki habilitada |
| BOOLEAN | has_pages | tiene github pages activado |
| BOOLEAN | has_discussions | tiene discusiones habilitadas |
| BOOLEAN | allow_forking | se permite realizar forks al repo |
| STRING *null* | language | Lenguaje principal detectado |
| ARRAY<STRING> | topics | Lista de tags asignados al repo |
| STRING | default_branch | nombre de la rama por defecto |
| STRING *null* | license_key (license.key) | Identificador corto de la licencia |

## users

Obtenido desde GET /orgs/{org}/members

| Tipo | Campo | Descripción |
| --- | --- | --- |
| INT64 | id | id del usuario |
| STRING | login | nombre del usuario |
| STRING | type | tipos de miembro de la organizacion |

## actions

Obtenido desde GET /repos/{owner}/{repo}/actions/runs

| Tipo | Campo | Descripción |
| --- | --- | --- |
| INT64 | id | id de la ejecucion del workflow de GH Actions |
| INT64 | repo_id (repository.id) | id del repositorio donde ocurrio el workflow |
| STRING | name | nombre del workflow |
| STRING | status | estado de la ejecucion |
| STRING *null* | conclusion | resultado de la ejecucion success,failure,cancelled |
| TIMESTAMP | created_at | inicio de la action |
| TIMESTAMP | updated_at | cuando termino o actualizo su estado por ultima vez |

## commits

Obtenido desde GraphQL

| Tipo | Campo | Descripción |
| --- | --- | --- |
| STRING | sha | hash que identifica al commit |
| INT64 | repo_id | id del repositorio al que pertenece *(request)* |
| STRING *null* | user_login (author.user.login) | nombre del autor |
| TIMESTAMP | commit_date (author.date) | Fecha y hora en que se hizo el commit |

## pull_requests

Obtenido desde GraphQL

| Tipo | Campo | Descripción |
| --- | --- | --- |
| INT64 | id | id de la PR |
| INT64 | number | numero correlativo de la PR en el repo |
| INT64 | repo_id | id del repositorio donde se abrio la PR *(request)* |
| STRING | user_login (author.login) | nombre de quien abrio la PR |
| STRING | state | estado de la PR open,closed |
| TIMESTAMP | created_at | fecha de creacion de la PR |
| TIMESTAMP *null* | merged_at | fecha en que se integro el codigo relacionado |
| TIMESTAMP *null* | closed_at | fecha en que se cerro la PR con o sin merge |

## issues

Obtenido desde GraphQL

| Tipo | Campo | Descripción |
| --- | --- | --- |
| INT64 | id | id de la issue |
| INT64 | number | numero correlativo de la issue en el repo |
| INT64 | repo_id | id del repositorio al que pertenece *(request)* |
| STRING | user_login (author.login) | nombre de quien abrio la issue |
| STRING | state | estado de la issue open,closed |
| TIMESTAMP | created_at | fecha en la que se abrio la issue |
| TIMESTAMP *null* | closed_at | fecha en la que se cerro la issue |

## traffic_views

Obtenido desde GET /repos/{owner}/{repo}/traffic/views

| Tipo | Campo | Descripción |
| --- | --- | --- |
| INT64 | repo_id | id del repositorio |
| TIMESTAMP | timestamp (views[].timestamp) | Fecha del bloque de vistas UTC |
| INT64 | count (views[].count) | Cantidad total de vistas en ese dia |
| INT64 | uniques (views[].uniques) | Cantidad de visitantes unicos en ese dia |

## traffic_clones

Obtenido desde GET /repos/{owner}/{repo}/traffic/clones

| Tipo | Campo | Descripción |
| --- | --- | --- |
| INT64 | repo_id | id del repositorio |
| TIMESTAMP | timestamp (clones[].timestamp) | Fecha del bloque de clones UTC |
| INT64 | count (clones[].count) | Cantidad de clonaciones en ese dia |
| INT64 | uniques (clones[].uniques) | Cantidad de usuarios unicos que clonaron |

## traffic_referrers

Obtenido desde GET /repos/{owner}/{repo}/traffic/popular/referrers

| Tipo | Campo | Descripción |
| --- | --- | --- |
| INT64 | repo_id | id del repositorio |
| STRING | referrer | Dominio que origino la visita |
| INT64 | count | Vistas totales desde esa fuente |
| INT64 | uniques | Visitantes unicos desde esa fuente |

## traffic_paths

Obtenido desde GET /repos/{owner}/{repo}/traffic/popular/paths

| Tipo | Campo | Descripción |
| --- | --- | --- |
| INT64 | repo_id | id del repositorio |
| STRING | path | ruta dentro del repositorio |
| STRING | title | titulo de la pagina o archivo |
| INT64 | count | vistas totales a esa ruta |
| INT64 | uniques | visitantes unicos a esa ruta |
